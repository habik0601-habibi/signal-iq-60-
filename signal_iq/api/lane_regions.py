"""
signal_iq/api/lane_regions.py
-------------------------------
Lane regions per camera (SRS M-03 ROI detection).

An operator draws one polygon per lane on each approach's camera view in the dashboard.
Points are stored normalised to 0-1 (independent of the camera resolution) in
``data/lane_regions.json``.  The edge receives them in its report reply whenever the
version changes, counts a vehicle in the lane that contains the bottom centre of its box,
and ignores vehicles outside every lane (parked cars, the opposite carriageway).  An
approach without regions counts the whole frame, as before.
"""

from __future__ import annotations

import json
from pathlib import Path

MAX_LANES_PER_APPROACH = 4
MAX_POINTS = 24
APPROACH_KEYS = [f"lane_{i}" for i in range(4)]


def validate(regions: dict) -> dict:
    """Return a cleaned copy of *regions* or raise ValueError with a message for the operator."""
    clean = {}
    for key, polys in regions.items():
        if key not in APPROACH_KEYS:
            raise ValueError(f"Unknown approach '{key}'.")
        if len(polys) > MAX_LANES_PER_APPROACH:
            raise ValueError(f"At most {MAX_LANES_PER_APPROACH} lanes per approach.")
        out = []
        for k, poly in enumerate(polys):
            if not 3 <= len(poly) <= MAX_POINTS:
                raise ValueError(f"{key} lane {k + 1}: a lane needs 3 to {MAX_POINTS} corner points.")
            pts = []
            for p in poly:
                if len(p) != 2 or not all(0.0 <= float(v) <= 1.0 for v in p):
                    raise ValueError(f"{key} lane {k + 1}: points must lie inside the camera image.")
                pts.append([round(float(p[0]), 4), round(float(p[1]), 4)])
            out.append(pts)
        if out:
            clean[key] = out
    return clean


class LaneRegionStore:
    def __init__(self, path: str) -> None:
        self.path = Path(path)
        self.data: dict[str, dict] = {}
        if self.path.is_file():
            try:
                self.data = json.loads(self.path.read_text(encoding="utf-8"))
            except (ValueError, OSError):
                self.data = {}

    def get(self, iid: str) -> dict:
        entry = self.data.get(iid) or {}
        return {"version": int(entry.get("version", 0)), "regions": entry.get("regions", {})}

    def save(self, iid: str, regions: dict) -> dict:
        clean = validate(regions)
        entry = {"version": self.get(iid)["version"] + 1, "regions": clean}
        self.data[iid] = entry
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, indent=1), encoding="utf-8")
        return entry
