import numpy as np
import pytest

from signal_iq.detection.lane_mapper import LaneMapper
from signal_iq.detection.state_extractor import StateExtractor


def det(x1, y1, x2, y2):
    return {"bbox": [x1, y1, x2, y2], "confidence": 0.9, "class_name": "car"}


def test_default_lane_mapper_makes_equal_vertical_strips():
    mapper = LaneMapper(frame_width=400, frame_height=300, num_lanes=4)
    lanes = mapper.assign([det(10, 10, 30, 30), det(110, 10, 130, 30), det(310, 10, 330, 30)])
    assert [len(lanes[f"lane_{i}"]) for i in range(4)] == [1, 1, 0, 1]


def test_detection_is_assigned_by_box_centre_not_by_edge():
    mapper = LaneMapper(frame_width=400, frame_height=300, num_lanes=2)
    wide_box_centred_in_lane_1 = det(150, 50, 290, 90)     # centre x = 220, lane_1 starts at 200
    lanes = mapper.assign([wide_box_centred_in_lane_1])
    assert len(lanes["lane_0"]) == 0 and len(lanes["lane_1"]) == 1


def test_custom_polygons_and_detections_outside_all_lanes_are_dropped():
    polygons = [[(0, 0), (100, 0), (100, 100), (0, 100)]]
    mapper = LaneMapper(frame_width=640, frame_height=480, polygons=polygons)
    lanes = mapper.assign([det(10, 10, 30, 30), det(400, 300, 420, 320)])
    assert mapper.num_lanes == 1
    assert len(lanes["lane_0"]) == 1


def test_state_extractor_counts_density_and_queue():
    frame_h = 1000                      # stop line at 0.85 * 1000 = 850
    extractor = StateExtractor(frame_height=frame_h, max_vehicles=20)
    lanes = {
        "lane_0": [det(0, 0, 10, 100), det(0, 700, 10, 900), det(0, 800, 10, 860)],
        "lane_1": [],
    }
    state = extractor.extract(lanes)
    assert state["lane_0"]["count"] == 3
    assert state["lane_0"]["queue_length"] == 2          # bottoms at 900 and 860 are past the stop line
    assert state["lane_0"]["density"] == pytest.approx(3 / 20)
    assert state["lane_1"] == {"count": 0, "density": 0.0, "queue_length": 0}


def test_density_is_capped_at_one():
    extractor = StateExtractor(frame_height=500, max_vehicles=5)
    lanes = {"lane_0": [det(0, 0, 5, 5) for _ in range(12)]}
    assert extractor.extract(lanes)["lane_0"]["density"] == 1.0
