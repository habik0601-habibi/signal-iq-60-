"""Integration scenarios: each crosses a module boundary between team members."""

from pathlib import Path

import cv2
import pytest
from fastapi.testclient import TestClient

from signal_iq.api import main as api
from signal_iq.controller.phase_executor import PhaseExecutor
from signal_iq.detection.detector import VehicleDetector
from signal_iq.detection.lane_mapper import LaneMapper
from signal_iq.detection.state_extractor import StateExtractor
from signal_iq.edge.edge_runner import Clock, EdgeController
from signal_iq.edge.perception import Perception
from signal_iq.edge.server_client import ServerClient
from signal_iq.outputs.signal_output import SimulatedOutput
from signal_iq.rl.baselines import ActuatedPolicy, FixedTimePolicy
from signal_iq.rl.observation import Snapshot

PKG = Path(__file__).resolve().parents[1]


def det(x1, y1, x2, y2):
    return {"bbox": [x1, y1, x2, y2], "confidence": 0.9, "class_name": "car"}


class StaticPerception(Perception):
    mode = "shadow"
    source = "test"

    def __init__(self, counts, queues):
        self.counts, self.queues = counts, queues

    def observe(self):
        return list(self.counts), list(self.queues)


class ServerAdapter:
    """Lets EdgeController talk to the in-process FastAPI app exactly like ServerClient does."""

    def __init__(self, client):
        self.client = client
        self.online = True

    def report(self, payload):
        return self.client.post("/edge/report", json=payload).json().get("command")


def test_detections_flow_through_lane_state_policy_and_safety_layer():
    """Vehicle detection (M1) -> traffic state (M2) -> policy (M5) -> PhaseExecutor (M5) -> lights."""
    h, w = 1000, 400
    mapper = LaneMapper(frame_width=w, frame_height=h, num_lanes=4)
    extractor = StateExtractor(frame_height=h)
    # Lane 2 (third strip) has a long stopped queue; the other approaches are empty.
    detections = [det(210, 600 + 40 * k, 250, 640 + 40 * k) for k in range(8)] + [det(10, 100, 40, 140)]
    state = extractor.extract(mapper.assign(detections))
    assert state["lane_2"]["count"] == 8 and state["lane_0"]["count"] == 1

    executor = PhaseExecutor(start_approach=0)
    for _ in range(12):
        executor.tick(1.0)
    snap = Snapshot(
        counts=[state[f"lane_{i}"]["count"] for i in range(4)],
        queues=[state[f"lane_{i}"]["queue_length"] for i in range(4)],
        green_approach=executor.holder, in_clearance=executor.in_clearance,
        green_elapsed=executor.green_elapsed, since_green=list(executor.since_green), hour=8.0,
    )
    choice = ActuatedPolicy().select(snap)
    assert choice == 2
    executor.request(choice)
    seen = []
    for _ in range(6):
        executor.tick(1.0)
        seen.append(executor.lights())
    assert all(sum(c != "R" for c in lights) <= 1 for lights in seen)
    assert seen[-1] == ("R", "R", "G", "R")


def test_real_yolo_on_a_recorded_clip_produces_a_valid_snapshot():
    """Recorded footage (M1) -> YOLOv8n -> lane state (M2) -> observation vector (M5)."""
    clip = PKG / "videos" / "road_north.mp4"
    weights = PKG / "yolov8n.pt"
    if not clip.is_file() or not weights.is_file():
        pytest.skip("sample clip or YOLO weights not present")
    cap = cv2.VideoCapture(str(clip))
    cap.set(cv2.CAP_PROP_POS_FRAMES, 120)
    ok, frame = cap.read()
    cap.release()
    assert ok
    detections = VehicleDetector(model_path=str(weights)).detect(frame)
    assert len(detections) >= 1
    h, w = frame.shape[:2]
    state = StateExtractor(frame_height=h).extract(LaneMapper(w, h, num_lanes=1).assign(detections))
    assert state["lane_0"]["count"] == len(detections)
    assert 0.0 <= state["lane_0"]["density"] <= 1.0


def test_dashboard_override_reaches_the_signal_through_server_and_edge():
    """Dashboard API (M7) -> central server (M7) -> edge controller (M6) -> safety layer (M5) -> lights."""
    api.app_state.__init__()
    tc = TestClient(api.app)
    edge = EdgeController(StaticPerception([4, 4, 4, 4], [3, 3, 3, 3]), FixedTimePolicy(), SimulatedOutput(),
                          PhaseExecutor(start_approach=0), ServerAdapter(tc), Clock(8.0), api.INTERSECTION_ID)

    pending = {"cmd": None}

    def tick(n):
        history = []
        for _ in range(n):
            report = edge.step(pending["cmd"])
            pending["cmd"] = edge.client.report(report)
            history.append(edge.executor.lights())
        return history

    tick(3)
    assert tc.get("/intersections").json()[api.INTERSECTION_ID]["online"] is True

    assert tc.post("/override", json={"lane_id": "lane_2", "duration": 30}).status_code == 200
    history = tick(12)
    assert edge.control == "override"
    assert history[-1] == ("R", "R", "G", "R")
    assert all(sum(c != "R" for c in lights) <= 1 for lights in history)

    assert tc.post("/override/release").status_code == 200
    tick(3)
    assert edge.control == "ai"
    assert api._live_message(api.INTERSECTION_ID).edge["control"] == "ai"


def test_edge_keeps_controlling_when_the_server_is_unreachable():
    """Edge controller (M6) must not depend on the central server (M7)."""
    client = ServerClient("http://127.0.0.1:9", timeout=0.2)      # nothing listens on port 9
    edge = EdgeController(StaticPerception([6, 0, 0, 0], [5, 0, 0, 0]), FixedTimePolicy(green=10.0),
                          SimulatedOutput(), PhaseExecutor(start_approach=0), client, Clock(8.0), "int-test")
    greens_seen = set()
    for _ in range(40):
        report = edge.step(None)
        assert client.report(report) is None
        greens_seen.add(edge.executor.holder)
    assert client.online is False
    assert len(greens_seen) >= 2                         # the junction kept cycling on its own
    assert edge.decisions >= 8
