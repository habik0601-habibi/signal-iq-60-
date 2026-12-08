"""Simulated-junction screen: SUMO vehicle positions reach the dashboard, and an ambulance sent
from the dashboard is detected, given priority green and let through."""

from fastapi.testclient import TestClient

from signal_iq.api import main as api
from signal_iq.controller.phase_executor import PhaseExecutor
from signal_iq.edge.edge_runner import Clock, EdgeController
from signal_iq.edge.perception import SumoPerception
from signal_iq.outputs.signal_output import SimulatedOutput
from signal_iq.rl.baselines import FixedTimePolicy
from signal_iq.tests.test_tier1_features import ServerAdapter, make_edge


def _sumo_edge(tc):
    ex = PhaseExecutor(start_approach=0)
    perception = SumoPerception("midday", ex, seed=3)
    return EdgeController(perception, FixedTimePolicy(), SimulatedOutput(), ex, ServerAdapter(tc), Clock(12.0),
                          api.INTERSECTION_ID)


def test_ambulance_from_dashboard_gets_priority_and_passes():
    tc = TestClient(api.app)
    edge = _sumo_edge(tc)
    cmd = None
    try:
        for _ in range(3):
            cmd = edge.client.report(edge.step(cmd))
        scene = api._live_message(api.INTERSECTION_ID).edge["scene"]
        assert scene["vehicles"] and scene["lefthand"] is True
        vid, x, y, angle, kind, stopped = scene["vehicles"][0]
        assert isinstance(vid, int) and kind in ("car", "moto", "bus", "truck") and stopped in (0, 1)
        assert abs(x) <= scene["radius_m"] and abs(y) <= scene["radius_m"]

        assert tc.post("/simulation/emergency", json={"lane_id": "lane_2"}).status_code == 200
        started = ended = None
        seen_ambulance = False
        for t in range(150):
            report = edge.step(cmd)
            cmd = edge.client.report(report)
            seen_ambulance |= any(v[4] == "emergency" for v in report["scene"]["vehicles"])
            if started is None and edge.control == "emergency":
                started = t
                assert edge.emergency["lane"] == 2 and edge.emergency["source"] == "detector"
            if started is not None and edge.control == "ai":
                ended = t
                break
        assert seen_ambulance and started is not None and ended is not None
        assert edge.last_emergency["reason"] == "vehicle cleared the junction"
        kinds = [e["kind"] for e in tc.get("/events").json()]
        for k in ("simulated_ambulance_request", "emergency_vehicle_sent", "emergency_start", "emergency_end"):
            assert k in kinds
    finally:
        edge.perception.close()


def test_ambulance_request_needs_a_simulation_edge():
    tc = TestClient(api.app)
    assert tc.post("/simulation/emergency", json={"lane_id": "lane_0"}).status_code == 409   # offline
    edge = make_edge(client=ServerAdapter(tc))
    report = edge.step(None)
    report["mode"] = "shadow"                                                                  # camera edge
    edge.client.report(report)
    assert tc.post("/simulation/emergency", json={"lane_id": "lane_0"}).status_code == 409
