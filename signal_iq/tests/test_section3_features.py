"""Section-3 features: congestion heatmap, trend indicators, several live junctions,
system settings + account management, and ByteTrack-based stopped/wait bookkeeping."""

import time

from fastapi.testclient import TestClient

from signal_iq.api import main as api
from signal_iq.controller.phase_executor import PhaseExecutor
from signal_iq.edge.edge_runner import Clock, EdgeController
from signal_iq.edge.perception import VehicleTracks, split_stopped
from signal_iq.outputs.signal_output import SimulatedOutput
from signal_iq.rl.baselines import FixedTimePolicy
from signal_iq.tests.test_tier1_features import ScriptedPerception, ServerAdapter, drive


def edge_for(iid, tc, **kw):
    return EdgeController(ScriptedPerception(**kw), FixedTimePolicy(), SimulatedOutput(),
                          PhaseExecutor(start_approach=0), ServerAdapter(tc), Clock(8.0), iid)


# ---------------------------------------------------------------------------
# Heatmap (M-18, reduced form)
# ---------------------------------------------------------------------------

def test_heatmap_cells_per_approach_and_hour(monkeypatch):
    monkeypatch.setattr(api, "DB_SAMPLE_EVERY_S", 0.0)
    api.app_state.settings.values["congestion_hold_s"] = 0.0
    tc = TestClient(api.app)
    drive(edge_for(api.INTERSECTION_ID, tc, queues=(14, 1, 0, 0)), 3)
    cells = tc.get("/analytics", params={"minutes": 60}).json()["heatmap"]
    hour = time.localtime().tm_hour
    north = next(c for c in cells if c["lane"] == "lane_0" and c["hour"] == hour)
    assert north["avg_queue"] == 14 and north["samples"] >= 3 and north["congestion_alerts"] == 1
    assert {c["lane"] for c in cells} == {"lane_0", "lane_1", "lane_2", "lane_3"}


# ---------------------------------------------------------------------------
# Trend indicators (FR-27)
# ---------------------------------------------------------------------------

def test_trend_needs_history_then_reports_direction():
    iid, lane = "int-x", "lane_0"
    hist = api.app_state.count_history.setdefault((iid, lane), api.deque())
    now = time.time()
    hist.append((now, 5.0))
    assert api._trend(iid, lane) == (None, None)            # too little history
    hist.clear()
    for k in range(120, 30, -1):
        hist.append((now - k, 4.0))
    for k in range(30, -1, -1):
        hist.append((now - k, 10.0))
    assert api._trend(iid, lane) == ("up", 6.0)
    hist.clear()
    for k in range(120, -1, -1):
        hist.append((now - k, 6.0))
    assert api._trend(iid, lane)[0] == "steady"


# ---------------------------------------------------------------------------
# Several live junctions
# ---------------------------------------------------------------------------

def test_two_edges_are_independent_and_metrics_cover_both():
    tc = TestClient(api.app)
    a = edge_for("int-001", tc, counts=(3, 3, 3, 3))
    b = edge_for("int-002", tc, counts=(20, 0, 0, 0))
    for _ in range(3):
        drive(a, 1)
        drive(b, 1)
    status = tc.get("/intersections").json()
    assert status["int-001"]["online"] and status["int-002"]["online"]
    assert api._live_message("int-002").lane_metrics["lane_0"].density_level == "High"
    assert api._live_message("int-001").lane_metrics["lane_0"].density_level == "Low"
    # An override goes only to the junction it names.
    r = tc.post("/override", params={"intersection_id": "int-002"}, json={"lane_id": "lane_1", "duration": 20})
    assert r.status_code == 200
    assert api.app_state.commands.get("int-002", {}).get("type") == "force"
    assert "int-001" not in api.app_state.commands
    network = tc.get("/metrics").json()
    one = tc.get("/metrics", params={"intersection_id": "int-002"}).json()
    assert network["lanes"] == {} and set(one["lanes"]) == {"lane_0", "lane_1", "lane_2", "lane_3"}


def test_websocket_streams_the_requested_junction():
    tc = TestClient(api.app)
    drive(edge_for("int-002", tc, counts=(20, 0, 0, 0)), 2)
    with tc.websocket_connect("/ws/live?intersection_id=int-002") as ws:
        assert api.app_state.ws_clients[next(iter(api.app_state.ws_clients))] == "int-002"
        msg = api._live_message("int-002")
        assert msg.edge["online"] and msg.lane_metrics["lane_0"].count == 20
        ws.close()


# ---------------------------------------------------------------------------
# System settings and accounts (FR-32)
# ---------------------------------------------------------------------------

def test_settings_change_applies_and_is_validated():
    tc = TestClient(api.app)
    keys = {s["key"] for s in tc.get("/settings").json()["settings"]}
    assert {"congestion_queue", "density_medium_at", "density_high_at"} <= keys
    assert tc.put("/settings", json={"density_medium_at": 3, "density_high_at": 5}).status_code == 200
    drive(edge_for(api.INTERSECTION_ID, tc, counts=(4, 0, 0, 0)), 1)
    assert api._live_message(api.INTERSECTION_ID).lane_metrics["lane_0"].density_level == "Medium"
    assert tc.put("/settings", json={"density_high_at": 2}).status_code == 422      # High must be above Medium
    assert tc.put("/settings", json={"congestion_queue": 0}).status_code == 422     # out of range
    assert tc.put("/settings", json={"min_green": 1}).status_code == 422            # not editable here
    assert any(e["kind"] == "settings_changed" for e in tc.get("/events").json())


def test_settings_and_accounts_need_admin(monkeypatch):
    monkeypatch.setattr(api, "AUTH_ENABLED", True)
    tc = TestClient(api.app)
    from signal_iq.config import DEFAULT_USERS
    tokens = {}
    for name, (pw, role) in DEFAULT_USERS.items():
        tokens[role] = tc.post("/auth/login", json={"username": name, "password": pw}).json()["token"]
    hdr = {r: {"Authorization": f"Bearer {t}"} for r, t in tokens.items()}
    assert tc.get("/settings", headers=hdr["viewer"]).status_code == 200
    assert tc.put("/settings", json={"congestion_queue": 10}, headers=hdr["operator"]).status_code == 403
    assert tc.post("/auth/users", json={"username": "x1", "password": "secret1", "role": "viewer"},
                   headers=hdr["operator"]).status_code == 403
    r = tc.post("/auth/users", json={"username": "x1", "password": "secret1", "role": "viewer"}, headers=hdr["admin"])
    assert r.status_code == 200 and r.json()["x1"] == "viewer"
    assert tc.post("/auth/login", json={"username": "x1", "password": "secret1"}).status_code == 200
    assert tc.delete("/auth/users/x1", headers=hdr["admin"]).status_code == 200
    admin_name = next(n for n, (_, role) in DEFAULT_USERS.items() if role == "admin")
    assert tc.delete(f"/auth/users/{admin_name}", headers=hdr["admin"]).status_code == 409   # not yourself


# ---------------------------------------------------------------------------
# Tracking bookkeeping (video perception with ByteTrack IDs)
# ---------------------------------------------------------------------------

def test_split_stopped_matches_same_vehicle_by_id():
    first = [{"bbox": [0, 0, 40, 40], "id": 1}, {"bbox": [100, 0, 140, 40], "id": 2}, {"bbox": [300, 0, 340, 40]}]
    # Vehicle 1 stays, vehicle 2 jumps, and an untracked box stays put.
    second = [{"bbox": [1, 0, 41, 40], "id": 1}, {"bbox": [160, 0, 200, 40], "id": 2}, {"bbox": [301, 0, 341, 40]}]
    stopped, ids = split_stopped(first, second)
    assert stopped == 2 and ids == {1}
    # Swapped IDs must not count as stopped even though boxes overlap the old positions.
    swapped = [{"bbox": [100, 0, 140, 40], "id": 1}, {"bbox": [0, 0, 40, 40], "id": 2}]
    assert split_stopped(first[:2], swapped) == (0, set())


def test_vehicle_tracks_time_waits_and_count_departures():
    t = VehicleTracks()
    t.update(0.0, {1, 2, 9}, {1})       # 9 is a one-off fragment
    t.update(2.0, {1, 2}, {1})
    t.update(4.0, {1, 2}, {1, 2})
    assert t.avg_wait(4.0) == (4.0 + 0.0) / 2
    t.update(5.0, {2}, {2})             # 1 out of view (not yet forgotten), 2 still stopped
    assert t.avg_wait(5.0) == 1.0 and t.passed == 0
    t.update(11.0, {2}, set())          # 1 (seen 3 times) gone for > 5 s -> passed; fragment 9 is not; 2 moving
    assert t.passed == 1 and t.avg_wait(11.0) == 0.0
