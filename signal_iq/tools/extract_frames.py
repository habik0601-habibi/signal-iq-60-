"""
signal_iq/tools/extract_frames.py
-----------------------------------
Pull still frames out of junction footage so they can be labelled (for
measuring detector accuracy with ``eval_detector.py``, or fine-tuning).

Frames are saved as JPEGs, evenly spaced in time, ready for a labelling tool
that exports YOLO format (e.g. CVAT, Label Studio, Roboflow).

Usage::

    python -m signal_iq.tools.extract_frames junction_north.mp4 --every 5 --out data/label_frames
"""

from __future__ import annotations

import argparse
from pathlib import Path

import cv2


def extract(video: str, out_dir: str, every_s: float = 5.0, limit: int = 0) -> int:
    cap = cv2.VideoCapture(video)
    if not cap.isOpened():
        raise SystemExit(f"Cannot open {video}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 0
    step = max(1, int(round(fps * every_s)))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stem = Path(video).stem
    saved = 0
    for idx in range(0, total, step):
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, frame = cap.read()
        if not ok:
            break
        cv2.imwrite(str(out / f"{stem}_{idx:06d}.jpg"), frame, [cv2.IMWRITE_JPEG_QUALITY, 92])
        saved += 1
        if limit and saved >= limit:
            break
    cap.release()
    return saved


def main() -> None:
    ap = argparse.ArgumentParser(description="Sample frames from footage for labelling.")
    ap.add_argument("videos", nargs="+")
    ap.add_argument("--every", type=float, default=5.0, help="seconds between saved frames")
    ap.add_argument("--limit", type=int, default=0, help="max frames per video (0 = no limit)")
    ap.add_argument("--out", default="signal_iq/data/label_frames")
    args = ap.parse_args()
    for v in args.videos:
        print(f"{v}: {extract(v, args.out, args.every, args.limit)} frames -> {args.out}")


if __name__ == "__main__":
    main()
