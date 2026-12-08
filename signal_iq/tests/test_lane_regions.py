"""Lane regions (M-03): drawn on the dashboard, stored on the server, sent to the edge, used for counting."""

import numpy as np
from fastapi.testclient import TestClient

from signal_iq.api import main as api
from signal_iq.api.lane_regions import validate
from signal_iq.edge.perception import VideoPerception, assign_lane
from signal_iq.tests.test_tier1_features import ScriptedPerception, ServerAdapter, drive, make_edge

LEFT = [[0.0, 0.0], [0.5, 0.0], [0.5, 1.0], [0.0, 1.0]]
RIGHT = [[0.5, 0.0], [1.0, 0.0], [1.0, 1.0], [0.5, 1.0]]


def test_assign_lane_uses_the_ground_point():
    polys = [LEFT, [[0.5, 0.5], [1.0, 0.5], [1.0, 1.0], [0.5, 1.0]]]
    assert assign_lane([10, 10, 40, 40], polys, 100, 100) == 0
    assert assign_lane([60, 70, 90, 95], polys, 100, 100) == 1
    assert assign_lane([60, 10, 90, 40], polys, 100, 100) is None      # right half, but above the lane: ignored


def test_validate_rejects_bad_polygons():
    assert validate({"lane_0": [LEFT]}) == {"lane_0": [LEFT]}
    for bad in ({"lane_9": [LEFT]}, {"lane_0": [LEFT[:2]]}, {"lane_0": [[[0.1, 1.4], [0, 0], [1, 0]]]}):
        try:
            validate(bad)
            raise AssertionError(f"accepted {bad}")
        except ValueError:
            pass


class _Feed:
    def __init__(self, frame):
        self.frame = frame

    def read(self):
        return self.frame

    def read_after(self, gap):
        return self.frame


def _camera(dets):
    vp = VideoPerception.__new__(VideoPerception)
    vp.send_frames, vp._frames, vp.tracking = True, {}, False
    vp._last = ([0.0] * 4, [0.0] * 4)
    vp.feeds = [_Feed(np.zeros((100, 200, 3), np.uint8)) for _ in range(4)]
    vp.lane_regions = [[] for _ in range(4)]
    vp._detect = lambda frame, i=0: [dict(d) for d in dets]
    return vp


def test_camera_counts_per_lane_and_ignores_vehicles_outside_lanes():
    dets = [{"bbox": [10, 50, 40, 90], "confidence": 0.9, "class_name": "car"},      # left lane
            {"bbox": [20, 20, 60, 60], "confidence": 0.9, "class_name": "car"},      # left lane
            {"bbox": [120, 40, 160, 80], "confidence": 0.9, "class_name": "bus"},    # right lane
            {"bbox": [130, 0, 150, 10], "confidence": 0.9, "class_name": "car"}]     # above both lanes
    vp = _camera(dets)
    counts, _ = vp.observe()
    assert counts == [4.0] * 4 and vp.lane_breakdown() is None          # no regions: whole frame

    lanes_low = [[x, max(y, 0.15)] for x, y in RIGHT]                    # right lane starts 15% down
    vp.set_lane_regions({"lane_0": [LEFT, lanes_low]})
    counts, queues = vp.observe()
    assert counts[0] == 3.0 and counts[1] == 4.0                         # camera 0 drops the car above the lanes
    assert [ln["count"] for ln in vp.lane_breakdown()[0]] == [2, 1]
    assert vp.lane_breakdown()[1] == []
    assert vp.frames()["lane_0"]                                         # annotated with the lanes


def test_lanes_saved_on_dashboard_reach_the_edge():
    tc = TestClient(api.app)
    perception = ScriptedPerception()
    got = []
    perception.set_lane_regions = got.append
    edge = make_edge(perception, client=ServerAdapter(tc))
    drive(edge, 2)
    regions = {"lane_2": [LEFT, RIGHT]}
    r = tc.put("/lanes", json={"regions": regions})
    assert r.status_code == 200 and r.json()["version"] == 1
    reply = tc.post("/edge/report", json=edge.step(None)).json()
    assert reply["lane_regions"] == regions and reply["lane_regions_version"] == 1
    edge.apply_config(reply)
    assert got == [regions] and edge.lane_regions_version == 1
    reply = tc.post("/edge/report", json=edge.step(None)).json()
    assert "lane_regions" not in reply                                    # sent once per version
    assert tc.get("/lanes").json()["edge_version"] == 1
    assert tc.put("/lanes", json={"regions": {"lane_0": [[[0, 0], [1, 1]]]}}).status_code == 422
    assert "lane_regions_saved" in [e["kind"] for e in tc.get("/events").json()]


def test_per_lane_counts_reach_the_dashboard():
    tc = TestClient(api.app)
    report = make_edge(ScriptedPerception()).step(None)
    report["lanes"]["lane_0"]["lanes"] = [{"count": 3, "stopped": 1}, {"count": 2, "stopped": 0}]
    assert tc.post("/edge/report", json=report).status_code == 200
    lanes = tc.get("/metrics").json()["lanes"]["lane_0"]["lanes"]
    assert lanes == [{"count": 3, "stopped": 1}, {"count": 2, "stopped": 0}]
