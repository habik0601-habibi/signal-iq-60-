"""
signal_iq/rl/traffic_env.py
-----------------------------
Gymnasium environment for training the signal-control agent in SUMO.

Action
    ``Discrete(4)`` - the approach that should have green next.  The request goes
    through :class:`PhaseExecutor`, so min green, yellow, all-red and max green are
    enforced exactly as on the real controller.
Observation
    The 20-feature vector from :mod:`signal_iq.rl.observation`: vehicles and
    stopped vehicles in each approach's detection zone (what YOLO measures),
    signal state, and time of day, with detection noise applied.
Reward
    Negative halting vehicles on every approach (ground truth from SUMO),
    weighted up for approaches that have been red a long time, and divided by
    the period's demand level so quiet night-time episodes teach the agent as
    much as rush hour.  The reward may use ground truth; only the observation
    is restricted to what the camera can see.
Episodes
    Each episode draws a demand profile (morning rush, midday, evening rush,
    night, ...) and a clock time inside that profile's window.
"""

from __future__ import annotations

from typing import Optional

import gymnasium as gym
import numpy as np
from gymnasium import spaces

from signal_iq.config import (
    RL_DECISION_INTERVAL,
    RL_EPISODE_SECONDS,
    RL_NUM_LANES,
    RL_OBS_NOISE,
)
from signal_iq.controller.phase_executor import PhaseExecutor
from signal_iq.rl.demand import DemandProfile, load_profiles
from signal_iq.rl.observation import OBS_DIM, Snapshot, build_observation
from signal_iq.sumo.sumo_sim import SumoSim

STARVATION_NORM = 120.0
STARVATION_WEIGHT = 0.25


class TrafficSignalEnv(gym.Env):
    metadata = {"render_modes": []}

    def __init__(
        self,
        profiles: Optional[dict[str, DemandProfile]] = None,
        episode_seconds: int = RL_EPISODE_SECONDS,
        decision_interval: int = RL_DECISION_INTERVAL,
        obs_noise: float = RL_OBS_NOISE,
        gui: bool = False,
        collect_metrics: bool = True,
    ) -> None:
        super().__init__()
        self.profiles = profiles or load_profiles()
        self.episode_seconds = episode_seconds
        self.decision_interval = decision_interval
        self.obs_noise = obs_noise
        self.gui = gui
        self.collect_metrics = collect_metrics
        self.observation_space = spaces.Box(-1.0, 1.0, shape=(OBS_DIM,), dtype=np.float32)
        self.action_space = spaces.Discrete(RL_NUM_LANES)
        self.executor = PhaseExecutor()
        self.sim: Optional[SumoSim] = None
        self.profile: Optional[DemandProfile] = None
        self.hour = 12.0
        self.last_snapshot: Optional[Snapshot] = None
        self._elapsed = 0
        self._demand_norm = 1.0

    # ------------------------------------------------------------------

    def _noisy(self, values: list[float]) -> list[float]:
        if self.obs_noise <= 0:
            return values
        factor = self.np_random.normal(1.0, self.obs_noise, len(values))
        return np.maximum(np.round(np.asarray(values) * factor), 0.0).tolist()

    def _snapshot(self) -> Snapshot:
        assert self.sim is not None
        counts = self._noisy(self.sim.counts())
        queues = [min(q, c) for q, c in zip(self._noisy(self.sim.queues()), counts)]
        ex = self.executor
        return Snapshot(
            counts=counts,
            queues=queues,
            green_approach=ex.holder,
            in_clearance=ex.in_clearance,
            green_elapsed=ex.green_elapsed,
            since_green=list(ex.since_green),
            hour=(self.hour + self.sim.t / 3600.0) % 24.0,
        )

    # ------------------------------------------------------------------

    def reset(self, *, seed: Optional[int] = None, options: Optional[dict] = None):
        super().reset(seed=seed)
        if self.sim is not None:
            self.sim.close()
        options = options or {}
        name = options.get("profile") or str(self.np_random.choice(sorted(self.profiles)))
        self.profile = self.profiles[name]
        self.hour = self.profile.sample_hour(self.np_random)
        # Roughly "vehicles arriving per minute"; keeps reward magnitude comparable across periods.
        self._demand_norm = 1.0 + 60.0 * sum(self.profile.rates)

        self.sim = SumoSim(
            self.profile, self.np_random, self.episode_seconds,
            gui=self.gui, collect_metrics=self.collect_metrics,
        )
        self.sim.start()
        self.executor.reset(int(self.np_random.integers(0, RL_NUM_LANES)))
        self.sim.warmup(self.executor)
        self._elapsed = 0
        self.last_snapshot = self._snapshot()
        return build_observation(self.last_snapshot), {"profile": name}

    def step(self, action: int):
        assert self.sim is not None
        ex = self.executor
        ex.request(int(action))

        cost = 0.0
        for _ in range(self.decision_interval):
            ex.tick(1.0, self.sim.queues())
            self.sim.step(ex.lights())
            self._elapsed += 1
            halted = self.sim.reward_queues()
            cost += sum(
                halted[i] * (1.0 + STARVATION_WEIGHT * min(ex.since_green[i], STARVATION_NORM) / STARVATION_NORM)
                for i in range(RL_NUM_LANES)
            )
        reward = -cost / self.decision_interval / self._demand_norm

        self.last_snapshot = self._snapshot()
        truncated = self._elapsed >= self.episode_seconds
        info: dict = {}
        if truncated:
            info["summary"] = self.sim.summary()
        return build_observation(self.last_snapshot), float(reward), False, truncated, info

    def close(self) -> None:
        if self.sim is not None:
            self.sim.close()
