"""Tier-1 completion features: traffic log + analytics, login/roles, emergency priority,
camera reconnect, model checkpoints, density labels, congestion alerts, detector evaluation."""

import base64
import time

import pytest
from fastapi.testclient import TestClient

from signal_iq.api import main as api
from signal_iq.controller.phase_executor import PhaseExecutor
from signal_iq.detection.state_extractor import density_level
from signal_iq.edge import perception as perception_mod
from signal_iq.edge.edge_runner import Clock, EdgeController
from signal_iq.edge.perception import FrameSource, Perception
from signal_iq.outputs.signal_output import SimulatedOutput
from signal_iq.rl.baselines import FixedTimePolicy
from signal_iq.rl.model_registry import ModelRegistry
from signal_iq.tools.eval_detector import average_precision, evaluate


class ScriptedPerception(Perception):
    """Fixed counts/queues; emergency confidences can be changed by the test."""
    mode = "simulation"
    source = "test"

    def __init__(self, counts=(4, 2, 6, 1), queues=(3, 1, 5, 0)):
        self.counts, self.queues = list(counts), list(queues)
        self.ev = [0.0] * 4
        self.cams = None

    def observe(self):
        return list(self.counts), list(self.queues)

    def emergencies(self):
        return list(self.ev)

    def camera_status(self):
        return self.cams


class ServerAdapter:
    def __init__(self, client):
        self.client, self.online = client, True

    def report(self, payload):
        return self.client.post("/edge/report", json=payload).json().get("command")


def make_edge(perception=None, client=None):
    return EdgeController(perception or ScriptedPerception(), FixedTimePolicy(), SimulatedOutput(),
                          PhaseExecutor(start_approach=0), client, Clock(8.0), api.INTERSECTION_ID)


def drive(edge, n, cmd_box=None):
    cmd_box = cmd_box if cmd_box is not None else {"cmd": None}
    lights = []
    for _ in range(n):
        report = edge.step(cmd_box["cmd"])
        cmd_box["cmd"] = edge.client.report(report) if edge.client else None
        if edge.client is None or edge.client.online:
            del edge.pending_events[:len(report["events"])]
        lights.append(edge.executor.lights())
    return lights


# ---------------------------------------------------------------------------
# Traffic log, analytics, exports
# ---------------------------------------------------------------------------

def test_edge_reports_are_logged_and_served_as_analytics_and_exports(monkeypatch):
    monkeypatch.setattr(api, "DB_SAMPLE_EVERY_S", 0.0)       # store every report
    tc = TestClient(api.app)
    edge = make_edge(client=ServerAdapter(tc))
    drive(edge, 20)

    data = tc.get("/analytics", params={"minutes": 60}).json()
    assert set(data["lanes"]) == {"lane_0", "lane_1", "lane_2", "lane_3"}
    assert data["lanes"]["lane_2"]["avg_queue"] == 5.0
    assert data["lanes"]["lane_2"]["avg_count"] == 6.0
    assert 0 < sum(s["green_share"] for s in data["lanes"].values()) <= 1.0001
    assert data["decisions"] >= 4 and data["series"] and "lane_0_queue" in data["series"][0]
    assert data["events"].get("edge_online") == 1

    assert tc.post("/override", json={"lane_id": "lane_1", "duration": 20}).status_code == 200
    events = tc.get("/events").json()
    assert events[0]["kind"] == "override_force" and events[0]["lane"] == "lane_1"
    assert events[0]["user"] == "local"

    csv_text = tc.get("/export/samples.csv").text
    assert csv_text.splitlines()[0].startswith("ts,intersection_id,lane,count,queue")
    assert len(csv_text.splitlines()) > 20
    assert "override_force" in tc.get("/export/events.csv").text
    pdf = tc.get("/export/report.pdf", params={"minutes": 60})
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"


def test_edge_going_silent_is_logged_and_alerted(monkeypatch):
    tc = TestClient(api.app)
    edge = make_edge(client=ServerAdapter(tc))
    drive(edge, 2)
    api.app_state.edge_seen[api.INTERSECTION_ID] -= 60      # pretend the last report was a minute ago
    api._check_edges()
    assert tc.get("/events", params={"kind": "edge_offline"}).json()
    assert api._alerts(api.INTERSECTION_ID)[0]["kind"] == "edge_offline"


def test_density_labels():
    assert [density_level(c) for c in (0, 7, 8, 14, 15, 30)] == ["Low", "Low", "Medium", "Medium", "High", "High"]


def test_congestion_alert_after_hold_time_and_clears(monkeypatch):
    api.app_state.settings.values["congestion_hold_s"] = 0.0     # below the screen's minimum, test only
    tc = TestClient(api.app)
    perception = ScriptedPerception(queues=(14, 0, 0, 0))
    edge = make_edge(perception, client=ServerAdapter(tc))
    drive(edge, 2)
    msg = api._live_message(api.INTERSECTION_ID)
    assert any(a["kind"] == "congestion" and a["lane"] == "lane_0" for a in msg.alerts)
    assert msg.lane_metrics["lane_0"].density_level == "Low"
    perception.queues = [2, 0, 0, 0]
    drive(edge, 1)
    assert not any(a["kind"] == "congestion" for a in api._alerts(api.INTERSECTION_ID))
    kinds = [e["kind"] for e in tc.get("/events").json()]
    assert "congestion" in kinds and "congestion_cleared" in kinds


# ---------------------------------------------------------------------------
# Login and roles
# ---------------------------------------------------------------------------

def test_login_roles_and_tokens(monkeypatch):
    monkeypatch.setattr(api, "AUTH_ENABLED", True)
    tc = TestClient(api.app)
    drive(make_edge(client=ServerAdapter(tc)), 2)        # an edge online, so overrides are relayed
    users = api.app_state.users
    users.set_user("op", "op-pass", "operator")
    users.set_user("watch", "watch-pass", "viewer")

    assert tc.post("/auth/login", json={"username": "op", "password": "wrong"}).status_code == 401
    assert tc.post("/override", json={"lane_id": "lane_1", "duration": 20}).status_code == 401
    assert tc.get("/analytics").status_code == 401

    viewer = tc.post("/auth/login", json={"username": "watch", "password": "watch-pass"}).json()
    assert viewer["role"] == "viewer"
    vh = {"Authorization": f"Bearer {viewer['token']}"}
    assert tc.get("/analytics", headers=vh).status_code == 200
    assert tc.post("/override", json={"lane_id": "lane_1", "duration": 20}, headers=vh).status_code == 403
    assert tc.get("/auth/users", headers=vh).status_code == 403
    # Download links carry the token in the query string
    assert tc.get("/export/events.csv", params={"token": viewer["token"]}).status_code == 200

    op = tc.post("/auth/login", json={"username": "op", "password": "op-pass"}).json()
    oh = {"Authorization": f"Bearer {op['token']}"}
    assert tc.post("/override", json={"lane_id": "lane_1", "duration": 20}, headers=oh).status_code == 200
    assert tc.get("/events", headers=oh).json()[0]["user"] == "op"

    body, sig = op["token"].split(".")
    assert tc.get("/auth/me", headers={"Authorization": f"Bearer {body}x.{sig}"}).status_code == 401
    assert users.verify(users.issue("op", "operator", hours=-1)) is None          # expired
    users.remove_user("op")
    assert tc.get("/auth/me", headers=oh).status_code == 401                         # deleted user


def test_demo_accounts_are_created_with_hashed_passwords():
    users = api.app_state.users
    assert set(users.users) == {"admin", "operator", "viewer"}
    assert all("hash" in u and "password" not in u for u in users.users.values())
    from signal_iq.config import DEFAULT_USERS

    pw, role = DEFAULT_USERS["admin"]
    assert users.check("admin", pw) == role and users.check("admin", "nope") is None


# ---------------------------------------------------------------------------
# Emergency priority
# ---------------------------------------------------------------------------

def test_detected_emergency_vehicle_gets_priority_then_ai_resumes():
    perception = ScriptedPerception()
    edge = make_edge(perception)
    drive(edge, 12)                                   # approach 0 green, past min green
    perception.ev[2] = 0.95
    drive(edge, 2)
    assert edge.control == "ai"                        # needs 3 consecutive observations
    lights = drive(edge, 6)
    assert edge.control == "emergency" and edge.emergency["source"] == "detector"
    assert lights[-1] == ("R", "R", "G", "R")
    assert all(sum(c != "R" for c in l) <= 1 for l in lights)   # clearance still enforced

    perception.ev[2] = 0.0                             # vehicle has passed
    drive(edge, 15)
    assert edge.control == "ai" and edge.emergency is None
    assert edge.last_emergency["reason"] == "vehicle cleared the junction"
    assert edge.last_emergency["held_s"] >= 10


def test_low_confidence_or_flickering_detection_does_not_trigger():
    perception = ScriptedPerception()
    edge = make_edge(perception)
    perception.ev[1] = 0.5                            # below EMERGENCY_CONFIDENCE_THRESHOLD
    drive(edge, 6)
    assert edge.control == "ai"
    for k in range(8):                                # seen every other second
        perception.ev[1] = 0.95 if k % 2 == 0 else 0.0
        drive(edge, 1)
    assert edge.control == "ai"


def test_operator_all_red_outranks_detected_emergency():
    perception = ScriptedPerception()
    edge = make_edge(perception)
    edge.step({"id": 1, "type": "all_red"})
    perception.ev[3] = 0.99
    for _ in range(8):
        edge.step({"id": 1, "type": "all_red"})        # no server: events stay queued
    assert edge.control == "all_red" and edge.executor.lights() == ("R",) * 4
    assert [e["kind"] for e in edge.pending_events].count("emergency_waiting") == 1


def test_operator_emergency_through_server_is_logged_end_to_end():
    tc = TestClient(api.app)
    edge = make_edge(client=ServerAdapter(tc))
    box = {"cmd": None}
    drive(edge, 3, box)
    assert tc.post("/emergency", json={"lane_id": "lane_3", "duration": 15}).status_code == 200
    lights = drive(edge, 8, box)
    assert edge.control == "emergency" and lights[-1] == ("R", "R", "R", "G")
    live = api._live_message(api.INTERSECTION_ID)
    assert live.edge["emergency"]["lane"] == "lane_3"
    assert live.alerts[0]["kind"] == "emergency"
    assert tc.post("/emergency/clear").status_code == 200
    drive(edge, 3, box)
    assert edge.control == "ai"
    kinds = [e["kind"] for e in tc.get("/events").json()]
    for k in ("emergency_request", "emergency_start", "emergency_clear_request", "emergency_end"):
        assert k in kinds


def test_emergency_rejected_when_edge_offline():
    tc = TestClient(api.app)
    assert tc.post("/emergency", json={"lane_id": "lane_0"}).status_code == 409


# ---------------------------------------------------------------------------
# Camera reconnect
# ---------------------------------------------------------------------------

class FakeCap:
    def __init__(self, ok):
        self.ok = ok

    def isOpened(self):
        return self.ok

    def set(self, *a):
        pass

    def get(self, *a):
        return 0

    def grab(self):
        return self.ok

    def retrieve(self):
        import numpy as np
        return (True, np.zeros((4, 4, 3), dtype="uint8")) if self.ok else (False, None)

    def release(self):
        pass


def test_live_camera_down_at_start_reconnects_and_reports_lost_frames(monkeypatch):
    monkeypatch.setattr(perception_mod, "CAMERA_RECONNECT_S", 0.0)
    plan = iter([False, True, True])
    caps = []

    def opener(src):
        caps.append(FakeCap(next(plan)))
        return caps[-1]

    feed = FrameSource("rtsp://cam/1", opener=opener)
    assert not feed.connected                          # down at start does not crash the edge
    assert feed.read() is not None and feed.connected  # reopened on the next read
    caps[-1].ok = False                                # stream dies
    for _ in range(FrameSource.LOST_AFTER_FAILS):
        assert feed.read() is None
    assert not feed.connected
    assert feed.read() is not None and feed.connected  # third opener call succeeds


def test_unopenable_video_file_still_raises():
    with pytest.raises(RuntimeError):
        FrameSource("missing_clip.mp4", opener=lambda s: FakeCap(False))


def test_camera_loss_becomes_an_edge_event():
    perception = ScriptedPerception()
    perception.cams = [True, True, True, True]
    edge = make_edge(perception)
    drive(edge, 1)
    perception.cams = [True, False, True, True]
    edge.step(None)
    perception.cams = [True, True, True, True]
    rep = edge.step(None)
    kinds = [(e["kind"], e["lane"]) for e in rep["events"]]
    assert ("camera_lost", "lane_1") in kinds and ("camera_restored", "lane_1") in kinds


# ---------------------------------------------------------------------------
# Model checkpoints
# ---------------------------------------------------------------------------

def test_registry_keeps_three_checkpoints_and_rolls_back(tmp_path):
    active = tmp_path / "rl_model.zip"
    reg = ModelRegistry(str(tmp_path / "checkpoints"), str(active), keep=3)
    names = []
    for k in range(5):
        active.write_bytes(f"model-{k}".encode())
        names.append(reg.snapshot(note=f"v{k}")["file"])
        time.sleep(0.01)
    entries = reg.entries()
    assert [e["note"] for e in entries] == ["v2", "v3", "v4"]
    assert len(list((tmp_path / "checkpoints").glob("*.zip"))) == 3
    assert reg.snapshot()["note"] == "v4"              # same bytes are not stored twice

    reg.rollback(entries[0]["file"])
    assert active.read_bytes() == b"model-2"
    assert reg.active_entry()["checkpoint"] == entries[0]["file"]
    with pytest.raises(KeyError):
        reg.rollback("nope.zip")


# ---------------------------------------------------------------------------
# Detector evaluation maths
# ---------------------------------------------------------------------------

def test_average_precision_and_count_error():
    gts = {"a": [[0, 0, 10, 10], [20, 20, 30, 30]]}
    perfect = [("a", 0.9, [0, 0, 10, 10]), ("a", 0.8, [20, 20, 30, 30])]
    assert average_precision(perfect, gts, 0.5) == pytest.approx(1.0)
    half = [("a", 0.9, [0, 0, 10, 10])]
    assert average_precision(half, gts, 0.5) == pytest.approx(0.5)
    false_first = [("a", 0.95, [50, 50, 60, 60])] + perfect
    assert 0.5 < average_precision(false_first, gts, 0.5) < 1.0

    preds = {"a": [{"class_name": "car", "confidence": 0.9, "bbox": [0, 0, 10, 10]},
                   {"class_name": "car", "confidence": 0.1, "bbox": [20, 20, 30, 30]}]}
    truth = {"a": [("car", [0, 0, 10, 10]), ("car", [20, 20, 30, 30]), ("rickshaw", [40, 40, 50, 50])]}
    res = evaluate(preds, truth, detector_classes={"car", "truck"})
    assert res["per_class"]["car"]["ap50"] == pytest.approx(1.0)
    assert res["per_class"]["rickshaw"]["detectable"] is False
    assert res["map50"] == pytest.approx(1.0)              # only classes the model can output
    assert res["count_mae"] == 2.0                          # 1 counted at conf 0.40 vs 3 labelled


# ---------------------------------------------------------------------------
# SUMO emergency vehicles
# ---------------------------------------------------------------------------

def test_sumo_injects_emergency_vehicles_that_reach_the_camera_zone():
    pytest.importorskip("libsumo")
    import numpy as np

    from signal_iq.rl.demand import DEFAULT_PROFILES
    from signal_iq.sumo.sumo_sim import SumoSim

    sim = SumoSim(DEFAULT_PROFILES["midday"], np.random.default_rng(3), duration=300, collect_metrics=False,
                  emergency_every=40)
    sim.start()
    ex = PhaseExecutor()
    seen = False
    for _ in range(120):
        ex.tick(1.0, sim.reward_queues())
        sim.step(ex.lights())
        seen = seen or any(sim.emergency_in_zone())
    sim.close()
    assert seen
