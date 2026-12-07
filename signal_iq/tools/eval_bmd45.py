"""
signal_iq/tools/eval_bmd45.py
-------------------------------
How well the pretrained COCO YOLO models see vehicles in South-Asian Safe City CCTV,
measured on a subset of BMD-45 (Bengaluru Mobility Dataset, CC BY 4.0, CVPR Findings 2026).

BMD-45 has 14 Indian vehicle classes; COCO has car / motorcycle / bus / truck (+ bicycle).
Mapping used here:

    car         <- Hatchback, Sedan, SUV, MUV
    motorcycle  <- Two-wheeler      (BMD boxes include the rider; COCO "motorcycle" boxes
                                     usually do not, so a "rider merged" score is also given)
    bus         <- Bus, Mini-bus
    truck       <- Truck, LCV       (LCV = light commercial: pickups, small goods carriers)
    ignored     <- Three-wheeler, Bicycle, Van, Tempo-traveller, Other
                   (no clean COCO equivalent: a detection on one of these is neither a hit nor
                    a false alarm in the per-class scores)

Reported per model:
  * AP@0.5 and AP@0.5:0.95 per mapped class, and their mean (mAP)
  * class-agnostic "any vehicle" AP over all 14 classes (what the controller relies on: it
    counts vehicles, it does not care whether a car is called a truck)
  * per-image count error at the deployed confidence (0.40) against all labelled vehicles
  * what the model calls BMD three-wheelers (Islamabad/Rawalpindi have qingqis)

    python -m signal_iq.tools.eval_bmd45 --data signal_iq/data/bmd45_subset
"""

from __future__ import annotations

import argparse
import json
import time
from collections import Counter
from pathlib import Path

import cv2
import numpy as np

from signal_iq.config import RESULTS_DIR, YOLO_CONFIDENCE_THRESHOLD
from signal_iq.tools.eval_detector import average_precision, iou

PKG = Path(__file__).resolve().parents[1]
BMD_TO_COCO = {
    "hatchback": "car", "sedan": "car", "suv": "car", "muv": "car",
    "two-wheeler": "motorcycle",
    "bus": "bus", "mini-bus": "bus",
    "truck": "truck", "lcv": "truck",
}
IGNORED = {"three-wheeler", "bicycle", "van", "tempo-traveller", "other"}
SCORED = ["car", "motorcycle", "bus", "truck"]
VEHICLES = {"bicycle", "car", "motorcycle", "bus", "truck", "rickshaw"}   # rickshaw: fine-tuned model only
THRESHOLDS = [round(0.5 + 0.05 * k, 2) for k in range(10)]


def load_subset(data: Path) -> tuple[list[str], dict[str, list[tuple[str, list[float]]]]]:
    coco = json.loads((data / "_annotations.coco.json").read_text(encoding="utf-8"))
    names = {c["id"]: c["name"].strip().lower() for c in coco["categories"]}
    wanted = json.loads((data / "subset.json").read_text())
    by_id = {im["id"]: im["file_name"] for im in coco["images"] if im["file_name"] in set(wanted)}
    gts: dict[str, list[tuple[str, list[float]]]] = {f: [] for f in by_id.values()}
    for a in coco["annotations"]:
        f = by_id.get(a["image_id"])
        if f is None:
            continue
        x, y, w, h = a["bbox"]
        gts[f].append((names[a["category_id"]], [x, y, x + w, y + h]))
    files = [f for f in wanted if f in gts and (data / f).is_file()]
    return files, gts


def merge_riders(dets: list[dict]) -> list[dict]:
    """Grow each motorcycle/bicycle box to include the person riding it (BMD boxes include the rider)."""
    persons = [d["bbox"] for d in dets if d["class_name"] == "person"]
    out = []
    for d in dets:
        if d["class_name"] not in ("motorcycle", "bicycle"):
            out.append(d)
            continue
        x1, y1, x2, y2 = d["bbox"]
        for p in persons:
            cx = (p[0] + p[2]) / 2
            if x1 <= cx <= x2 and p[1] < y1 + 0.5 * (y2 - y1) and p[3] > y1:   # person sits on the vehicle
                x1, y1, x2, y2 = min(x1, p[0]), min(y1, p[1]), max(x2, p[2]), max(y2, p[3])
        out.append({**d, "bbox": [x1, y1, x2, y2]})
    return out


def run_model(weights: str, imgsz: int, data: Path, files: list[str],
              device: str = "cpu") -> tuple[dict[str, list[dict]], float]:
    """Predictions for every image. Works for the COCO models and for the BMD-45 fine-tuned one (own class list)."""
    from ultralytics import YOLO

    model = YOLO(weights)
    names = {int(k): v.lower() for k, v in model.names.items()}
    keep = [k for k, v in names.items() if v in VEHICLES or v == "person"]
    preds, times = {}, []
    for f in files:
        frame = cv2.imread(str(data / f))
        t0 = time.perf_counter()
        r = model.predict(frame, conf=0.001, iou=0.45, imgsz=imgsz, classes=keep, verbose=False,
                          device=device, max_det=300)[0]
        times.append((time.perf_counter() - t0) * 1000)
        preds[f] = [{"class_name": names[int(c)], "confidence": float(s), "bbox": b}
                    for b, c, s in zip(r.boxes.xyxy.tolist(), r.boxes.cls.tolist(), r.boxes.conf.tolist())]
    return preds, float(np.mean(times[1:] or times))


def _drop_on_ignored(preds_c, gts_c, ignored):
    """Detections that sit on an ignored-class vehicle (and on no scored one) are neither hits nor misses."""
    keep = []
    for img, conf, box in preds_c:
        on_ign = any(iou(box, g) >= 0.5 for g in ignored.get(img, []))
        on_gt = any(iou(box, g) >= 0.5 for g in gts_c.get(img, []))
        if on_ign and not on_gt:
            continue
        keep.append((img, conf, box))
    return keep


def score(preds: dict[str, list[dict]], gts: dict[str, list[tuple[str, list[float]]]], rider_merge: bool) -> dict:
    if rider_merge:
        preds = {f: merge_riders(d) for f, d in preds.items()}
    vehicles = {f: [d for d in d_ if d["class_name"] in VEHICLES] for f, d_ in preds.items()}
    ignored = {f: [b for c, b in g if c in IGNORED] for f, g in gts.items()}
    per_class = {}
    for cls in SCORED:
        gts_c = {f: [b for c, b in g if BMD_TO_COCO.get(c) == cls] for f, g in gts.items()}
        preds_c = [(f, d["confidence"], d["bbox"]) for f, ds in vehicles.items() for d in ds if d["class_name"] == cls]
        preds_c = _drop_on_ignored(preds_c, gts_c, ignored)
        aps = [average_precision(preds_c, gts_c, t) for t in THRESHOLDS]
        none = aps[0] is None                    # no labelled vehicle of this class in the subset
        per_class[cls] = {"instances": sum(map(len, gts_c.values())), "ap50": None if none else round(aps[0], 3),
                          "ap50_95": None if none else round(float(np.mean(aps)), 3)}
    # Class-agnostic: every labelled vehicle vs every vehicle detection.
    gts_any = {f: [b for _, b in g] for f, g in gts.items()}
    preds_any = [(f, d["confidence"], d["bbox"]) for f, ds in vehicles.items() for d in ds]
    any_aps = [average_precision(preds_any, gts_any, t) for t in THRESHOLDS]
    # Recall of the deployed setting (conf 0.40) on any vehicle, and the count error per image.
    hits = total = 0
    count_err = []
    for f, g in gts.items():
        dets = [d["bbox"] for d in vehicles[f] if d["confidence"] >= YOLO_CONFIDENCE_THRESHOLD]
        count_err.append(len(dets) - len(g))
        used = [False] * len(dets)
        for _, b in g:
            total += 1
            best = max(((iou(b, d), k) for k, d in enumerate(dets) if not used[k]), default=(0, -1))
            if best[0] >= 0.5:
                used[best[1]] = True
                hits += 1
    return {
        "per_class": per_class,
        "map50": round(float(np.mean([v["ap50"] for v in per_class.values() if v["ap50"] is not None])), 3),
        "map50_95": round(float(np.mean([v["ap50_95"] for v in per_class.values() if v["ap50_95"] is not None])), 3),
        "any_vehicle_ap50": round(any_aps[0], 3),
        "any_vehicle_ap50_95": round(float(np.mean(any_aps)), 3),
        "recall_at_deployed_conf": round(hits / max(total, 1), 3),
        "count_mae": round(float(np.mean(np.abs(count_err))), 2),
        "count_bias": round(float(np.mean(count_err)), 2),
        "mean_vehicles_per_image": round(float(np.mean([len(g) for g in gts.values()])), 2),
    }


ISLAMABAD_MIX = {"car": 0.60, "motorcycle": 0.30, "truck": 0.08, "bus": 0.02}   # data/islamabad_profiles.json


def class_recall(preds: dict[str, list[dict]], gts, conf: float) -> dict[str, float]:
    """Share of labelled vehicles of each mapped class found by any vehicle detection (IoU >= 0.5) at *conf*.
    Class-agnostic on the detection side: for counting, a car called a truck still counts."""
    found, total = Counter(), Counter()
    for f, g in gts.items():
        dets = [d["bbox"] for d in preds[f] if d["class_name"] in VEHICLES and d["confidence"] >= conf]
        used = [False] * len(dets)
        for c, b in sorted(g, key=lambda cb: -(cb[1][2] - cb[1][0]) * (cb[1][3] - cb[1][1])):
            cls = BMD_TO_COCO.get(c, c)
            total[cls] += 1
            best = max(((iou(b, d), k) for k, d in enumerate(dets) if not used[k]), default=(0, -1))
            if best[0] >= 0.5:
                used[best[1]] = True
                found[cls] += 1
    rec = {c: round(found[c] / total[c], 3) for c in total}
    rec["islamabad_weighted"] = round(sum(w * rec.get(c, 0.0) for c, w in ISLAMABAD_MIX.items()), 3)
    return rec


def three_wheeler_labels(preds: dict[str, list[dict]], gts) -> dict[str, int]:
    """What the model calls BMD three-wheelers at the deployed confidence (best-overlapping detection)."""
    seen = Counter()
    for f, g in gts.items():
        dets = [d for d in preds[f] if d["class_name"] in VEHICLES and d["confidence"] >= YOLO_CONFIDENCE_THRESHOLD]
        for c, b in g:
            if c != "three-wheeler":
                continue
            best = max(((iou(b, d["bbox"]), d["class_name"]) for d in dets), default=(0, None))
            seen[best[1] if best[0] >= 0.5 else "missed"] += 1
    return dict(seen)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", default=str(PKG / "data" / "bmd45_subset"))
    ap.add_argument("--configs", nargs="*", default=["yolov8n.pt:640", "yolov8m.pt:640", "yolov8n.pt:1280"],
                    help="weights:imgsz pairs (weights relative to signal_iq/)")
    ap.add_argument("--device", default="cpu", help="cpu, or 0 for the GPU (latency column then is GPU time)")
    ap.add_argument("--tag", default="", help="suffix for the output files, e.g. _finetuned")
    args = ap.parse_args()

    data = Path(args.data)
    files, gts = load_subset(data)
    gts = {f: gts[f] for f in files}
    labels = Counter(c for g in gts.values() for c, _ in g)
    print(f"{len(files)} images, {sum(labels.values())} labelled vehicles", flush=True)
    results = {"images": len(files), "labels": dict(labels.most_common()), "models": {}}
    for cfg in args.configs:
        weights, imgsz = cfg.split(":")
        preds, ms = run_model(str(PKG / weights), int(imgsz), data, files, args.device)
        res = {"latency_ms": round(ms, 1), "plain": score(preds, gts, False), "rider_merged": score(preds, gts, True),
               "three_wheelers_seen_as": three_wheeler_labels(preds, gts),
               "recall": {str(c): class_recall(preds, gts, c) for c in (YOLO_CONFIDENCE_THRESHOLD, 0.25, 0.10)}}
        results["models"][cfg] = res
        print(cfg, json.dumps({k: res["plain"][k] for k in ("map50", "any_vehicle_ap50", "recall_at_deployed_conf",
                                                                   "count_mae", "count_bias")}), flush=True)

    lines = [
        f"# Detector check on BMD-45 ({time.strftime('%Y-%m-%d')})",
        "",
        f"YOLOv8 models on {results['images']} randomly chosen BMD-45 validation images "
        f"(Bengaluru Safe City CCTV, 1920x1080), {sum(labels.values())} labelled vehicles "
        f"({results['models'][args.configs[0]]['plain']['mean_vehicles_per_image']} per image).",
        "Dataset: BMD-45, CC BY 4.0, Sharma et al., CVPR Findings 2026. "
        "yolov8n / yolov8m = pretrained COCO weights; models/yolov8n_bmd45 = yolov8n fine-tuned on BMD-45 training "
        "images (tools/finetune_bmd45.py; the validation images scored here were never used for training).",
        "",
        "Labels in the subset: " + ", ".join(f"{k} {v}" for k, v in labels.most_common()) + ".",
        "",
        "## Summary",
        "",
        "| Model @ input size | mAP@0.5 (4 classes) | mAP@0.5:0.95 | Any-vehicle AP@0.5 | Recall at conf 0.40 | Count error per image (MAE / bias) | "
        f"ms per image ({'CPU' if args.device == 'cpu' else 'GPU'}) |",
        "|---|---|---|---|---|---|---|",
    ]
    for cfg, r in results["models"].items():
        m = r["plain"]
        lines.append(f"| {cfg.replace('.pt', '').replace(':', ' @ ')} | {m['map50']} | {m['map50_95']} | "
                     f"{m['any_vehicle_ap50']} | {m['recall_at_deployed_conf']} | {m['count_mae']} / {m['count_bias']:+} | "
                     f"{r['latency_ms']} |")
    lines += ["", "## Per class AP@0.5 (in brackets: with rider merging, which did not help)", "",
              "| Model | " + " | ".join(SCORED) + " |", "|---|" + "---|" * len(SCORED)]
    for cfg, r in results["models"].items():
        cells = [f"{r['plain']['per_class'][c]['ap50']} ({r['rider_merged']['per_class'][c]['ap50']})" for c in SCORED]
        lines.append(f"| {cfg.replace('.pt', '').replace(':', ' @ ')} | " + " | ".join(cells) + " |")
    inst = results["models"][args.configs[0]]["plain"]["per_class"]
    lines += ["", "Instances: " + ", ".join(f"{c} {inst[c]['instances']}" for c in SCORED) + ".", "",
              "## Share of labelled vehicles found (recall), by class and confidence threshold", "",
              "Islamabad-weighted = car 60%, motorcycle 30%, truck 8%, bus 2% (the estimated Islamabad mix).", "",
              "| Model | Threshold | car | motorcycle | bus | truck | three-wheeler | Islamabad-weighted |",
              "|---|---|---|---|---|---|---|---|"]
    for cfg, r in results["models"].items():
        for thr, rec in r["recall"].items():
            lines.append(f"| {cfg.replace('.pt', '').replace(':', ' @ ')} | {thr} | " + " | ".join(
                str(rec.get(c, "-")) for c in ("car", "motorcycle", "bus", "truck", "three-wheeler", "islamabad_weighted")) + " |")
    lines += ["", "## What the models call three-wheelers (auto-rickshaws), at conf 0.40", ""]
    for cfg, r in results["models"].items():
        lines.append(f"- {cfg}: {r['three_wheelers_seen_as']}")
    lines += [
        "",
        "## Notes",
        "",
        "- Class mapping: car <- Hatchback/Sedan/SUV/MUV; motorcycle <- Two-wheeler; bus <- Bus/Mini-bus; "
        "truck <- Truck/LCV. Three-wheeler, Bicycle, Van, Tempo-traveller and Other have no clean COCO class: they are "
        "left out of the per-class scores (detections on them are not counted as false alarms) but included in the "
        "any-vehicle AP, the recall and the count error.",
        "- BMD-45 two-wheeler boxes include the rider. Growing each detected motorcycle box to include the person on it "
        "was tried and lowered the motorcycle AP, so the plain boxes are reported.",
        "- Count error = vehicles the deployed detector reports (conf >= 0.40) minus labelled vehicles; "
        "negative bias means it undercounts.",
        "- Bengaluru, not Islamabad: similar CCTV viewpoint and South-Asian vehicle mix, but more three-wheelers "
        "than Islamabad. Treat these numbers as indicative for Islamabad Safe City cameras, not as a measurement there.",
    ]
    out = Path(RESULTS_DIR)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    (out / f"detector_bmd45{args.tag}_{stamp}.md").write_text("\n".join(lines) + "\n")
    (out / f"detector_bmd45{args.tag}_{stamp}.json").write_text(json.dumps(results, indent=2))
    (out / f"detector_bmd45{args.tag}_latest.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
