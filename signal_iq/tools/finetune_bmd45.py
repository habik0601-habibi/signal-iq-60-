"""
signal_iq/tools/finetune_bmd45.py
-----------------------------------
Fine-tune the edge vehicle detector (YOLOv8n, COCO-pretrained) on BMD-45 training images
(Bengaluru Safe City CCTV, CC BY 4.0, Sharma et al., CVPR Findings 2026).

Why: on BMD-45 validation images the COCO model finds only 22% of vehicles at the deployed
threshold and 6% of motorbikes (results/detector_bmd45_latest.md).

Classes of the fine-tuned model (names chosen so the edge needs no code change, apart from
"rickshaw" being added to VEHICLE_CLASSES):

    car         <- Hatchback, Sedan, SUV, MUV, Van
    motorcycle  <- Two-wheeler (box includes the rider)
    bus         <- Bus, Mini-bus, Tempo-traveller
    truck       <- Truck, LCV
    rickshaw    <- Three-wheeler (auto-rickshaw; Islamabad/Rawalpindi have qingqis)
    bicycle     <- Bicycle
    (BMD "Other" is dropped)

The BMD-45 validation split is never used for training: it stays the test set, scored with
tools/eval_bmd45.py. 10% of the downloaded training images are held out for choosing the best epoch.

    python -m signal_iq.tools.finetune_bmd45 prepare --src signal_iq/data/bmd45_train
    python -m signal_iq.tools.finetune_bmd45 train --epochs 60
"""

from __future__ import annotations

import argparse
import json
import os
import random
import shutil
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
NAMES = ["car", "motorcycle", "bus", "truck", "rickshaw", "bicycle"]
BMD_TO_TRAIN = {
    "hatchback": "car", "sedan": "car", "suv": "car", "muv": "car", "van": "car",
    "two-wheeler": "motorcycle",
    "bus": "bus", "mini-bus": "bus", "tempo-traveller": "bus",
    "truck": "truck", "lcv": "truck",
    "three-wheeler": "rickshaw",
    "bicycle": "bicycle",
}
DEFAULT_OUT = PKG / "data" / "bmd45_yolo"
WEIGHTS_OUT = PKG / "models" / "yolov8n_bmd45.pt"


def yolo_lines(annotations: list[dict], categories: dict[int, str], width: int, height: int) -> list[str]:
    """COCO boxes of one image -> YOLO label lines (class cx cy w h, normalised), unmapped classes dropped."""
    out = []
    for a in annotations:
        cls = BMD_TO_TRAIN.get(categories[a["category_id"]])
        x, y, w, h = a["bbox"]
        if cls is None or w <= 1 or h <= 1:
            continue
        x1, y1 = max(0.0, x), max(0.0, y)
        x2, y2 = min(float(width), x + w), min(float(height), y + h)
        if x2 <= x1 or y2 <= y1:
            continue
        out.append(f"{NAMES.index(cls)} {(x1 + x2) / 2 / width:.6f} {(y1 + y2) / 2 / height:.6f} "
                   f"{(x2 - x1) / width:.6f} {(y2 - y1) / height:.6f}")
    return out


def prepare(src: Path, out: Path, val_frac: float = 0.1, seed: int = 2026) -> Path:
    """Build an Ultralytics dataset (hard links to the PNGs, YOLO labels, data.yaml) from downloaded BMD-45 images."""
    coco = json.loads((src / "_annotations.coco.json").read_text(encoding="utf-8"))
    cats = {c["id"]: c["name"].strip().lower() for c in coco["categories"]}
    wanted = set(json.loads((src / "subset.json").read_text()))
    images = [im for im in coco["images"] if im["file_name"] in wanted and (src / im["file_name"]).is_file()]
    if not images:
        raise SystemExit(f"No downloaded images found in {src}")
    by_image: dict[int, list[dict]] = {}
    for a in coco["annotations"]:
        by_image.setdefault(a["image_id"], []).append(a)
    images.sort(key=lambda im: im["file_name"])
    random.Random(seed).shuffle(images)
    n_val = max(1, int(len(images) * val_frac))
    if out.exists():
        shutil.rmtree(out)
    counts = {"train": 0, "val": 0}
    for k, im in enumerate(images):
        split = "val" if k < n_val else "train"
        name = im["file_name"].replace("/", "_")          # images_003/57.png -> images_003_57.png (folders reuse names)
        img_dst = out / "images" / split / name
        lbl_dst = out / "labels" / split / (Path(name).stem + ".txt")
        img_dst.parent.mkdir(parents=True, exist_ok=True)
        lbl_dst.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.link(src / im["file_name"], img_dst)       # same drive: no extra disk space
        except OSError:
            shutil.copy2(src / im["file_name"], img_dst)
        lbl_dst.write_text("\n".join(yolo_lines(by_image.get(im["id"], []), cats, im["width"], im["height"])) + "\n")
        counts[split] += 1
    yaml = out / "data.yaml"
    yaml.write_text(f"path: {out.as_posix()}\ntrain: images/train\nval: images/val\n"
                    f"names:\n" + "".join(f"  {i}: {n}\n" for i, n in enumerate(NAMES)))
    print(f"prepared {counts['train']} train / {counts['val']} val images in {out}")
    return yaml


def train(data_yaml: Path, epochs: int, imgsz: int, batch: int, workers: int, base: str, resume: bool = False) -> Path:
    from ultralytics import YOLO

    run = PKG / "runs" / "bmd45_yolov8n"
    if resume:      # continue an interrupted run from its last epoch (only memory-related settings can change)
        YOLO(str(run / "weights" / "last.pt")).train(resume=True, workers=workers, cache="ram")
    else:
        YOLO(base).train(data=str(data_yaml), epochs=epochs, imgsz=imgsz, batch=batch, workers=workers, device=0,
                    cache="ram", patience=15, seed=2026, deterministic=False, project=str(PKG / "runs"),
                    name="bmd45_yolov8n", exist_ok=True, plots=True, verbose=True)
    best = run / "weights" / "best.pt"
    WEIGHTS_OUT.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(best, WEIGHTS_OUT)
    print("best weights copied to", WEIGHTS_OUT)
    return WEIGHTS_OUT


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--src", default=str(PKG / "data" / "bmd45_train"))
    p.add_argument("--out", default=str(DEFAULT_OUT))
    p.add_argument("--val-frac", type=float, default=0.1)
    t = sub.add_parser("train")
    t.add_argument("--data", default=str(DEFAULT_OUT / "data.yaml"))
    t.add_argument("--epochs", type=int, default=60)
    t.add_argument("--imgsz", type=int, default=640)
    t.add_argument("--batch", type=int, default=32)
    t.add_argument("--workers", type=int, default=2,
                   help="loader processes; on Windows each holds its own copy of the RAM cache (6 ran out of 16 GB)")
    t.add_argument("--base", default=str(PKG / "yolov8n.pt"))
    t.add_argument("--resume", action="store_true", help="continue runs/bmd45_yolov8n from last.pt")
    args = ap.parse_args()
    if args.cmd == "prepare":
        prepare(Path(args.src), Path(args.out), args.val_frac)
    else:
        train(Path(args.data), args.epochs, args.imgsz, args.batch, args.workers, args.base, args.resume)


if __name__ == "__main__":
    main()
