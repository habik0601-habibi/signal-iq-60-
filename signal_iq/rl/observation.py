"""
signal_iq/rl/observation.py
-----------------------------
The single definition of what the agent can see.

Every feature here is something the edge computer can really obtain: vehicle
count and stopped-vehicle (queue) count per approach from YOLO, plus the
controller's own signal state and the wall clock.  Exact per-vehicle waiting
time is deliberately absent - the camera cannot measure it - so a policy
trained in simulation transfers to live YOLO input without a feature gap.

Both the training environment and the deployed controller build observations
through :func:`build_observation`, which keeps the two identical.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from signal_iq.config import MAX_COUNT_NORM, MAX_GREEN_TIME, RL_NUM_LANES

SINCE_GREEN_NORM: float = 120.0

OBS_DIM: int = RL_NUM_LANES * 2 + RL_NUM_LANES + 2 + RL_NUM_LANES + 2   # 20


@dataclass
class Snapshot:
    """Everything the policy is allowed to know at one decision instant."""

    counts: list[float]                 # vehicles in each approach's detection zone
    queues: list[float]                 # stopped vehicles at each stop line
    green_approach: int                 # approach holding (or just released) the right of way
    in_clearance: bool                  # yellow / all-red in progress
    green_elapsed: float                # seconds the current green has run
    since_green: list[float]            # seconds since each approach last had green
    hour: float = 12.0                  # local time of day, 0-24
    extras: dict = field(default_factory=dict)


def build_observation(s: Snapshot) -> np.ndarray:
    n = RL_NUM_LANES
    obs = np.zeros(OBS_DIM, dtype=np.float32)
    i = 0
    for k in range(n):
        # sqrt keeps a single vehicle (night traffic) clearly distinguishable from none.
        obs[i] = math.sqrt(min(max(s.counts[k], 0.0) / MAX_COUNT_NORM, 1.0))
        obs[i + 1] = math.sqrt(min(max(s.queues[k], 0.0) / MAX_COUNT_NORM, 1.0))
        i += 2
    obs[i + s.green_approach] = 1.0
    i += n
    obs[i] = min(s.green_elapsed / MAX_GREEN_TIME, 1.0)
    obs[i + 1] = 1.0 if s.in_clearance else 0.0
    i += 2
    for k in range(n):
        obs[i + k] = min(s.since_green[k] / SINCE_GREEN_NORM, 1.0)
    i += n
    angle = 2.0 * math.pi * (s.hour % 24.0) / 24.0
    obs[i] = math.sin(angle)
    obs[i + 1] = math.cos(angle)
    return obs
