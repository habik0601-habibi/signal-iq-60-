"""
signal_iq/rl/rl_controller.py
-------------------------------
Deployed RL policy.  Loads a trained PPO or DQN model and maps an observation
snapshot to the approach that should get green.  If no model file exists it
falls back to the rule-based policy so the rest of the system keeps working.
"""

from __future__ import annotations

import logging
import os
from typing import Optional

from signal_iq.config import RL_MODEL_PATH
from signal_iq.rl.baselines import ActuatedPolicy
from signal_iq.rl.observation import Snapshot, build_observation

logger = logging.getLogger(__name__)


class RLPolicy:
    def __init__(self, model_path: str = RL_MODEL_PATH, algo: str = "ppo") -> None:
        self.model_path = model_path
        self.algo = algo                      # "ppo" or "dqn"
        self._model = None
        self._fallback = ActuatedPolicy()
        self.name = "rule_based_fallback"
        self._load()

    def _load(self) -> None:
        if not os.path.isfile(self.model_path):
            logger.warning("No RL model at '%s' - using rule-based fallback.", self.model_path)
            return
        try:
            from stable_baselines3 import DQN, PPO

            self._model = (DQN if self.algo == "dqn" else PPO).load(self.model_path, device="cpu")
            self.name = f"rl_{self.algo}"
            logger.info("RL model loaded from '%s'.", self.model_path)
        except Exception as exc:
            logger.error("Could not load RL model (%s) - using rule-based fallback.", exc)

    @property
    def using_rl(self) -> bool:
        return self._model is not None

    def info(self) -> Optional[dict]:
        """Fingerprint of the loaded model, reported to the dashboard (None on the fallback)."""
        if self._model is None:
            return None
        from signal_iq.rl.model_registry import fingerprint

        return fingerprint(self.model_path)

    def reset(self) -> None:
        self._fallback.reset()

    def select(self, s: Snapshot) -> int:
        if self._model is None:
            return self._fallback.select(s)
        action, _ = self._model.predict(build_observation(s), deterministic=True)
        return int(action)
