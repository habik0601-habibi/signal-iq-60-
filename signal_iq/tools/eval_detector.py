"""
signal_iq/tools/eval_detector.py
----------------------------------
Measure the vehicle detector on labelled frames (FR-06: mAP, per-frame latency).

Input is a folder of images and a folder of YOLO-format labels (one ``.txt`` per
image, lines ``class cx cy w h`` normalised to 0-1) plus the class names, either
a ``data.yaml`` with ``names:`` or a comma-separated list.  Labels are matched to
detector output by class *name*, so a COCO model can be scored on a local label
set; label classes the model cannot output (e.g. "rickshaw") are reported as such.

Reports per class AP@0.5, mAP@0.5, mAP@0.5:0.95, the error in vehicles counted
per frame (what the signal controller actually uses), and mean latency.

Usage::

    python -m signal_iq.tools.eval_detector --images data/labelled/images --labels data/labelled/labels \\
        --names data/labelled/data.yaml --model signal_iq/yolov8n.pt
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Optional

import numpy as np

from signal_iq.config import YOLO_CONFIDENCE_THRESHOLD

# Names some label sets use for the same thing the COCO model calls differently.
ALIASES = {"motorbike": "motorcycle", "bike": "motorcycle", "lorry": "truck", "van": "car", "suv": "car",
           "jeep": "car", "minibus": "bus", "coaster": "bus", "cycle": "bicycle"}
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".bmp"}


def iou(a: list[float], b: list[float]) -> float:
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def average_precision(preds: list[tuple[str, float, list[float]]], gts: dict[str, list[list[float]]],
                      iou_thr: float) -> Optional[float]:
    """
    AP for one class: *preds* are ``(image, confidence, box)``, *gts* maps image -> boxes.
    All-point interpolated area under the precision-recall curve (as in COCO / VOC2010+).
    None when the class has no ground truth.
    """
    n_gt = sum(len(b) for b in gts.values())
    if n_gt == 0:
        return None
    used = {img: [False] * len(boxes) for img, boxes in gts.items()}
    tp = []
    for img, _, box in sorted(preds, key=lambda p: -p[1]):
        best, best_iou = -1, iou_thr
        for k, g in enumerate(gts.get(img, [])):
            o = iou(box, g)
            if o >= best_iou and not used[img][k]:
                best, best_iou = k, o
        if best >= 0:
            used[img][best] = True
            tp.append(1)
        else:
            tp.append(0)
    if not tp:
        return 0.0
    tp_c = np.cumsum(tp)
    recall = tp_c / n_gt
    precision = tp_c / np.arange(1, len(tp) + 1)
    r = np.concatenate([[0.0], recall, [1.0]])
    p = np.concatenate([[1.0], precision, [0.0]])
    for i in range(len(p) - 2, -1, -1):
        p[i] = max(p[i], p[i + 1])
    idx = np.where(r[1:] != r[:-1])[0]
    return float(np.sum((r[idx + 1] - r[idx]) * p[idx + 1]))


def evaluate(predictions: dict[str, list[dict]], ground_truth: dict[str, list[tuple[str, list[float]]]],
             detector_classes: set[str], count_conf: float = YOLO_CONFIDENCE_THRESHOLD) -> dict:
    """
    *predictions*: image -> detector dicts (``class_name``, ``confidence``, ``bbox``).
    *ground_truth*: image -> ``(class_name, [x1, y1, x2, y2])``.
    AP uses every prediction; the count error uses only those at or above *count_conf*,
    the threshold the deployed edge runs at.
    """
    label_classes = sorted({ALIASES.get(c, c) for boxes in ground_truth.values() for c, _ in boxes})
    per_class, thresholds = {}, [round(0.5 + 0.05 * k, 2) for k in range(10)]
    for cls in label_classes:
        gts = {img: [b for c, b in boxes if ALIASES.get(c, c) == cls] for img, boxes in ground_truth.items()}
        preds = [(img, d["confidence"], d["bbox"]) for img, dets in predictions.items()
                 for d in dets if ALIASES.get(d["class_name"], d["class_name"]) == cls]
        aps = [average_precision(preds, gts, t) for t in thresholds]
        per_class[cls] = {
            "instances": sum(len(b) for b in gts.values()),
            "detectable": cls in detector_classes,
            "ap50": round(aps[0], 4),
            "ap50_95": round(float(np.mean(aps)), 4),
        }
    scored = [v for v in per_class.values() if v["detectable"]]
    count_err = [sum(d["confidence"] >= count_conf for d in predictions.get(img, [])) - len(boxes)
                 for img, boxes in ground_truth.items()]
    return {
        "images": len(ground_truth),
        "map50": round(float(np.mean([v["ap50"] for v in scored])), 4) if scored else None,
        "map50_95": round(float(np.mean([v["ap50_95"] for v in scored])), 4) if scored else None,
        "count_mae": round(float(np.mean(np.abs(count_err))), 3) if count_err else None,
        "count_bias": round(float(np.mean(count_err)), 3) if count_err else None,
        "per_class": per_class,
    }


def load_names(spec: str) -> list[str]:
    path = Path(spec)
    if path.is_file():
        import yaml

        names = yaml.safe_load(path.read_text())["names"]
        return [names[k] for k in sorted(names)] if isinstance(names, dict) else list(names)
    return [n.strip() for n in spec.split(",")]


def load_labels(label_file: Path, names: list[str], width: int, height: int) -> list[tuple[str, list[float]]]:
    out = []
    if not label_file.is_file():
        return out
    for line in label_file.read_text().splitlines():
        parts = line.split()
        if len(parts) < 5:
            continue
        cls, cx, cy, w, h = int(parts[0]), *map(float, parts[1:5])
        out.append((names[cls].lower(), [(cx - w / 2) * width, (cy - h / 2) * height,
                                         (cx + w / 2) * width, (cy + h / 2) * height]))
    return out


def main() -> None:
    import cv2

    from signal_iq.detection.detector import VehicleDetector

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--images", required=True)
    ap.add_argument("--labels", required=True)
    ap.add_argument("--names", required=True, help="data.yaml with names:, or 'car,bus,truck,...'")
    ap.add_argument("--model", default="signal_iq/yolov8n.pt")
    ap.add_argument("--conf", type=float, default=0.001, help="low threshold so the PR curve is complete")
    ap.add_argument("--out", default="", help="optional JSON file for the results")
    args = ap.parse_args()

    names = load_names(args.names)
    detector = VehicleDetector(model_path=args.model, confidence=args.conf)
    detector_classes = {n.lower() for n in detector._model.names.values()}
    preds, gts, times = {}, {}, []
    images = sorted(p for p in Path(args.images).iterdir() if p.suffix.lower() in IMAGE_EXT)
    if not images:
        raise SystemExit("No images found.")
    for img_path in images:
        frame = cv2.imread(str(img_path))
        if frame is None:
            continue
        h, w = frame.shape[:2]
        gts[img_path.name] = load_labels(Path(args.labels) / f"{img_path.stem}.txt", names, w, h)
        t0 = time.perf_counter()
        preds[img_path.name] = detector.detect(frame)
        times.append((time.perf_counter() - t0) * 1000)

    result = evaluate(preds, gts, detector_classes)
    result["latency_ms_mean"] = round(float(np.mean(times[1:] or times)), 1)   # first call includes warm-up
    result["model"] = args.model
    print(json.dumps(result, indent=2))
    if args.out:
        Path(args.out).write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
