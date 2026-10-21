import base64

from fastapi.testclient import TestClient

from signal_iq.api import main as api
from signal_iq.controller.phase_executor import PhaseExecutor
from signal_iq.edge.edge_runner import Clock, EdgeController
from signal_iq.edge.perception import Perception
from signal_iq.outputs.signal_output import SimulatedOutput
from signal_iq.rl.baselines import FixedTimePolicy


class FakePerception(Perception):
    mode = "shadow"
    source = "test"

    def observe(self):
        return [5.0, 1.0, 3.0, 0.0], [4.0, 0.0, 2.0, 0.0]

    def frames(self):
        return {"lane_0": base64.b64encode(b"\xff\xd8jpeg").decode()}


def make_edge():
    return EdgeController(FakePerception(), FixedTimePolicy(), SimulatedOutput(), PhaseExecutor(),
                          None, Clock(8.0), "int-test")


def test_edge_report_shape():
    rep = make_edge().step(None)
    assert rep["mode"] == "shadow" and rep["control"] == "ai"
    assert set(rep["signal_state"]) == {"lane_0", "lane_1", "lane_2", "lane_3"}
    assert rep["decision"]["approach"] in range(4)


def test_edge_applies_operator_commands_once():
    edge = make_edge()
    edge.step({"id": 1, "type": "force", "lane": 2, "duration": 30})
    assert edge.control == "override"
    for _ in range(6):
        edge.step({"id": 1, "type": "force", "lane": 2, "duration": 30})
    assert edge.executor.lights()[2] == "G"

    edge.step({"id": 2, "type": "all_red"})
    for _ in range(6):
        edge.step({"id": 2, "type": "all_red"})
    assert edge.executor.lights() == ("R",) * 4 and edge.control == "all_red"

    edge.step({"id": 3, "type": "auto"})
    assert edge.control == "ai"
    for _ in range(3):
        edge.step(None)
    assert "G" in edge.executor.lights()


def _fresh_client():
    api.app_state.__init__()
    return TestClient(api.app)   # no context manager: skips loading YOLO in lifespan


def test_server_relays_override_and_streams_edge_state():
    client = _fresh_client()
    iid = api.INTERSECTION_ID
    rep = make_edge().step(None)
    rep["intersection_id"] = iid

    assert client.post("/edge/report", json=rep).json() == {"command": None}
    status = client.get("/intersections").json()[iid]
    assert status["online"] and status["mode"] == "shadow" and status["frames"] == ["lane_0"]

    r = client.post("/override", json={"lane_id": "lane_3", "duration": 20})
    assert r.status_code == 200 and "via edge" in r.json()["message"]
    cmd = client.post("/edge/report", json=rep).json()["command"]
    assert cmd["type"] == "force" and cmd["lane"] == 3

    assert client.post("/override/all-red").json()["command"]["type"] == "all_red"
    assert client.post("/override/release").json()["command"]["type"] == "auto"

    frame = client.get(f"/edge/{iid}/frame/lane_0")
    assert frame.status_code == 200 and frame.headers["content-type"] == "image/jpeg"

    msg = api._live_message(iid)
    assert msg.edge["online"] and msg.lane_metrics["lane_0"].queue_length == 4.0
    assert client.get("/signal").status_code == 200


def test_all_red_rejected_when_edge_offline():
    client = _fresh_client()
    assert client.post("/override/all-red").status_code == 409


def test_override_countdown_shows_override_time_left_not_max_green():
    edge = make_edge()
    edge.step({"id": 1, "type": "force", "lane": 2, "duration": 30})
    for _ in range(8):
        rep = edge.step({"id": 1, "type": "force", "lane": 2, "duration": 30})
    lane = rep["signal_state"]["lane_2"]
    assert lane["signal"] == "GREEN"
    assert 0 < lane["remaining"] <= 30
