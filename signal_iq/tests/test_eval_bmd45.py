"""BMD-45 detector check: rider merging and the ignored-class rule."""

from signal_iq.tools.eval_bmd45 import merge_riders, score


def test_rider_is_merged_into_motorcycle_box():
    dets = [{"class_name": "motorcycle", "confidence": 0.9, "bbox": [100, 150, 140, 200]},
            {"class_name": "person", "confidence": 0.9, "bbox": [105, 110, 135, 180]},     # sitting on it
            {"class_name": "person", "confidence": 0.9, "bbox": [300, 100, 330, 200]}]    # pedestrian elsewhere
    moto = next(d for d in merge_riders(dets) if d["class_name"] == "motorcycle")
    assert moto["bbox"] == [100, 110, 140, 200]


def test_scores_with_mapping_and_ignored_classes():
    gts = {"a.png": [("sedan", [0, 0, 100, 100]), ("two-wheeler", [200, 0, 240, 100]),
                     ("three-wheeler", [400, 0, 460, 60])]}
    preds = {"a.png": [
        {"class_name": "car", "confidence": 0.9, "bbox": [2, 2, 100, 100]},
        {"class_name": "motorcycle", "confidence": 0.8, "bbox": [200, 60, 240, 100]},   # IoU 0.4 alone
        {"class_name": "person", "confidence": 0.8, "bbox": [205, 0, 235, 80]},
        {"class_name": "car", "confidence": 0.7, "bbox": [400, 0, 460, 60]},     # on a three-wheeler: ignored
    ]}
    plain, merged = score(preds, gts, False), score(preds, gts, True)
    assert plain["per_class"]["car"]["ap50"] == 1.0          # the three-wheeler hit is not a false alarm
    assert plain["per_class"]["motorcycle"]["ap50"] == 0.0   # rider-less box misses the rider-inclusive label
    assert merged["per_class"]["motorcycle"]["ap50"] == 1.0
    assert merged["count_bias"] == 0 and merged["recall_at_deployed_conf"] == 1.0
