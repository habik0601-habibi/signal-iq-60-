"""
signal_iq/rl/demand.py
------------------------
Traffic demand profiles - one per period of the day.

A profile gives the mean arrival rate (vehicles/second) on each approach
(N, E, S, W order, matching ``lane_0..lane_3``) and the clock window it covers.
The defaults are plausible commuter patterns for a junction with two-lane
approaches, with rush hours close to capacity; replace them with measured
values by running ``python -m signal_iq.tools.counts_to_profile`` on footage
of the target junction, which writes ``data/demand_profiles.json``.
"""

from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Optional

from signal_iq.config import DEMAND_PROFILES_PATH

logger = logging.getLogger(__name__)


@dataclass
class DemandProfile:
    name: str
    rates: list[float]          # veh/s for approaches N, E, S, W
    hour_start: float           # window start, 0-24
    hour_end: float             # window end; < start means it wraps past midnight
    # Optional vehicle shares, e.g. {"car": 0.6, "moto": 0.3, "bus": 0.02, "truck": 0.08}.
    # None keeps the simulator's default mix (the one the agent was trained on).
    vehicle_mix: Optional[dict[str, float]] = None

    def sample_hour(self, rng) -> float:
        span = (self.hour_end - self.hour_start) % 24.0
        return (self.hour_start + rng.uniform(0.0, span)) % 24.0


DEFAULT_PROFILES: dict[str, DemandProfile] = {
    # Heavy inbound flow from the north towards the city
    "morning_rush": DemandProfile("morning_rush", [0.30, 0.08, 0.10, 0.11], 7.0, 10.0),
    "midday":       DemandProfile("midday",       [0.12, 0.11, 0.12, 0.11], 11.0, 15.0),
    # Reverse commute: heavy from the south, secondary from the west
    "evening_rush": DemandProfile("evening_rush", [0.11, 0.09, 0.28, 0.16], 16.0, 19.5),
    # Sparse, mostly one direction
    "night":        DemandProfile("night",        [0.010, 0.035, 0.008, 0.015], 22.0, 5.0),
}


def load_profiles(path: str = DEMAND_PROFILES_PATH) -> dict[str, DemandProfile]:
    """Profiles from ``path`` if it exists (default ``data/demand_profiles.json``), else defaults."""
    p = Path(path)
    if p.is_file():
        try:
            raw = json.loads(p.read_text())
            # Keys starting with "_" hold notes (e.g. where the numbers came from).
            profiles = {k: DemandProfile(**v) for k, v in raw.items() if not k.startswith("_")}
            logger.info("Loaded %d demand profiles from %s", len(profiles), p)
            return profiles
        except Exception as exc:
            logger.error("Could not read %s (%s); using default profiles.", p, exc)
    return dict(DEFAULT_PROFILES)


def save_profiles(profiles: dict[str, DemandProfile], path: str = DEMAND_PROFILES_PATH) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({k: asdict(v) for k, v in profiles.items()}, indent=2))
