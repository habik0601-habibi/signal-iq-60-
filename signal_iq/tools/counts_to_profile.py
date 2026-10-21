"""
signal_iq/tools/counts_to_profile.py
--------------------------------------
Turn real footage of the target junction into a demand profile for training.

For one period of the day, give one clip per approach (N, E, S, W).  YOLO +
ByteTrack counts unique vehicles in each clip; unique vehicles / clip length is
that approach's arrival rate.  The result is merged into
``data/demand_profiles.json``, which training and evaluation load in place of
the built-in defaults.

    python -m signal_iq.tools.counts_to_profile --period morning_rush --hours 7 10 \
        --clips am_n.mp4 am_e.mp4 am_s.mp4 am_w.mp4

Repeat for midday, evening_rush and night, then retrain:
    python -m signal_iq.rl.train && python -m signal_iq.rl.evaluate
"""

from __future__ import annotations

import argparse

import cv2

from signal_iq.config import YOLO_MODEL_PATH
from signal_iq.rl.demand import DemandProfile, load_profiles, save_profiles

COCO_VEHICLES = [2, 3, 5, 7]   # car, motorcycle, bus, truck


def arrival_rate(clip: str, model) -> tuple[float, int, float]:
    cap = cv2.VideoCapture(clip)
    if not cap.isOpened():
        raise SystemExit(f"Cannot open {clip}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    seconds = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) / fps
    cap.release()
    if seconds < 60:
        raise SystemExit(f"{clip} is {seconds:.0f}s long; use at least a few minutes per period for a usable rate.")

    ids: set[int] = set()
    for result in model.track(source=clip, stream=True, persist=True, classes=COCO_VEHICLES,
                              tracker="bytetrack.yaml", verbose=False):
        if result.boxes is not None and result.boxes.id is not None:
            ids.update(int(i) for i in result.boxes.id.tolist())
    return len(ids) / seconds, len(ids), seconds


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--period", required=True, help="profile name, e.g. morning_rush, midday, evening_rush, night")
    ap.add_argument("--hours", nargs=2, type=float, required=True, metavar=("START", "END"))
    ap.add_argument("--clips", nargs=4, required=True, metavar=("N", "E", "S", "W"))
    ap.add_argument("--yolo", default=YOLO_MODEL_PATH)
    args = ap.parse_args()

    from ultralytics import YOLO

    rates = []
    for name, clip in zip("NESW", args.clips):
        model = YOLO(args.yolo)           # fresh tracker state per clip
        rate, n, secs = arrival_rate(clip, model)
        print(f"{name}: {n} vehicles in {secs / 60:.1f} min -> {rate:.3f} veh/s ({rate * 3600:.0f} veh/h)")
        rates.append(round(rate, 4))

    profiles = load_profiles()
    profiles[args.period] = DemandProfile(args.period, rates, args.hours[0], args.hours[1])
    save_profiles(profiles)
    print(f"Saved '{args.period}' to data/demand_profiles.json. Retrain to use it.")


if __name__ == "__main__":
    main()
