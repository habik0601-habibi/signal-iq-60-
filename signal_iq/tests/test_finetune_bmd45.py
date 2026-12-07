"""BMD-45 fine-tune preparation: COCO boxes become YOLO labels with the merged class list."""

import json

from signal_iq.tools.finetune_bmd45 import NAMES, prepare, yolo_lines

CATS = {0: "sedan", 1: "two-wheeler", 2: "three-wheeler", 3: "other", 4: "tempo-traveller"}


def test_yolo_lines_maps_classes_and_drops_other():
    anns = [{"category_id": 0, "bbox": [0, 0, 200, 100]},        # sedan -> car
            {"category_id": 1, "bbox": [1900, 1000, 40, 100]},   # two-wheeler, runs off the frame: clipped
            {"category_id": 2, "bbox": [100, 100, 50, 50]},      # three-wheeler -> rickshaw
            {"category_id": 3, "bbox": [300, 300, 50, 50]},      # other: dropped
            {"category_id": 4, "bbox": [500, 500, 80, 60]}]      # tempo-traveller -> bus
    lines = [line.split() for line in yolo_lines(anns, CATS, 1920, 1080)]
    assert [NAMES[int(p[0])] for p in lines] == ["car", "motorcycle", "rickshaw", "bus"]
    assert lines[0][1:] == ["0.052083", "0.046296", "0.104167", "0.092593"]
    cx, cy, w, h = map(float, lines[1][1:])
    assert abs((cx + w / 2) - 1.0) < 1e-6 and abs((cy + h / 2) - 1.0) < 1e-6   # clipped to the frame edge


def test_prepare_builds_dataset_with_holdout(tmp_path):
    src = tmp_path / "src"
    (src / "images_000").mkdir(parents=True)
    (src / "images_001").mkdir()
    images = []
    for k, folder in enumerate(["images_000"] * 5 + ["images_001"] * 5):
        name = f"{folder}/{k % 5}.png"                            # same file names in both folders
        (src / name).write_bytes(b"png")
        images.append({"id": k, "file_name": name, "width": 1920, "height": 1080})
    coco = {"categories": [{"id": 0, "name": "Sedan"}], "images": images,
            "annotations": [{"image_id": k, "category_id": 0, "bbox": [10, 10, 100, 50]} for k in range(10)]}
    (src / "_annotations.coco.json").write_text(json.dumps(coco))
    (src / "subset.json").write_text(json.dumps([im["file_name"] for im in images]))
    yaml = prepare(src, tmp_path / "out", val_frac=0.2)
    assert len(list((tmp_path / "out" / "images" / "train").iterdir())) == 8
    assert len(list((tmp_path / "out" / "images" / "val").iterdir())) == 2
    assert len(list((tmp_path / "out" / "labels" / "train").glob("*.txt"))) == 8
    assert "rickshaw" in yaml.read_text()
