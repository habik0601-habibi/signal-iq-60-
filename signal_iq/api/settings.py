"""
signal_iq/api/settings.py
---------------------------
Operator-tunable server settings (the admin "System settings" screen, FR-32).

Only values that are safe to change while the system runs live here: alert
thresholds and dashboard labels.  Signal timing safety limits (minimum green,
yellow, all-red) are deliberately NOT editable from the dashboard; they live in
the edge's ``PhaseExecutor`` and the Arduino firmware.

Values are stored in ``data/settings.json``; anything missing falls back to the
defaults in ``config.py``.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from signal_iq.config import (
    CONGESTION_HOLD_S,
    CONGESTION_QUEUE,
    DENSITY_HIGH_AT,
    DENSITY_MEDIUM_AT,
    EDGE_OFFLINE_AFTER,
)

logger = logging.getLogger(__name__)

# key -> (default, min, max, type, label, unit)
SPEC: dict[str, tuple[Any, float, float, type, str, str]] = {
    "congestion_queue": (CONGESTION_QUEUE, 3, 100, int, "Congestion alert: stopped vehicles on one approach", "vehicles"),
    "congestion_hold_s": (CONGESTION_HOLD_S, 5, 600, float, "Congestion alert: how long the queue must last", "s"),
    "density_medium_at": (DENSITY_MEDIUM_AT, 1, 100, int, "Density label: Medium from", "vehicles"),
    "density_high_at": (DENSITY_HIGH_AT, 2, 200, int, "Density label: High from", "vehicles"),
    "edge_offline_after": (EDGE_OFFLINE_AFTER, 2, 120, float, "Edge counts as offline after no report for", "s"),
}


class RuntimeSettings:
    def __init__(self, path: str) -> None:
        self.path = Path(path)
        self.values: dict[str, Any] = {k: spec[0] for k, spec in SPEC.items()}
        if self.path.is_file():
            try:
                stored = json.loads(self.path.read_text())
                self.values.update(self._validate(stored, partial=True))
            except Exception as exc:
                logger.error("Ignoring unreadable settings file %s (%s)", self.path, exc)

    def __getitem__(self, key: str) -> Any:
        return self.values[key]

    @staticmethod
    def _validate(changes: dict[str, Any], partial: bool = True) -> dict[str, Any]:
        out = {}
        for key, value in changes.items():
            if key not in SPEC:
                raise ValueError(f"Unknown setting '{key}'")
            _, lo, hi, kind, label, _ = SPEC[key]
            try:
                v = kind(value)
            except (TypeError, ValueError):
                raise ValueError(f"{label}: not a number") from None
            if not lo <= v <= hi:
                raise ValueError(f"{label}: must be between {lo:g} and {hi:g}")
            out[key] = v
        return out

    def update(self, changes: dict[str, Any]) -> dict[str, Any]:
        """Validate and apply *changes*; raises ``ValueError`` and changes nothing if any value is bad."""
        new = {**self.values, **self._validate(changes)}
        if new["density_high_at"] <= new["density_medium_at"]:
            raise ValueError("Density label: High must start above Medium")
        self.values = new
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.values, indent=2))
        return dict(self.values)

    def describe(self) -> list[dict[str, Any]]:
        return [{"key": k, "value": self.values[k], "default": spec[0], "min": spec[1], "max": spec[2],
                 "label": spec[4], "unit": spec[5], "integer": spec[3] is int}
                for k, spec in SPEC.items()]
