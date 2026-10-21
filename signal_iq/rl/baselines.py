"""
signal_iq/rl/baselines.py
---------------------------
Reference controllers the RL agent is evaluated against.  They implement the
same ``select(snapshot) -> approach`` interface as the RL policy and see the
same observations.
"""

from __future__ import annotations

from signal_iq.config import MAX_COUNT_NORM, MIN_GREEN_TIME, RL_NUM_LANES
from signal_iq.controller.rule_based_controller import SignalController as PriorityScorer
from signal_iq.rl.observation import Snapshot


class FixedTimePolicy:
    """Cycle N->E->S->W with an equal fixed green for every approach."""

    name = "fixed_time"

    def __init__(self, green: float = 25.0) -> None:
        self.green = green

    def reset(self) -> None:
        pass

    def select(self, s: Snapshot) -> int:
        if s.green_elapsed >= self.green:
            return (s.green_approach + 1) % RL_NUM_LANES
        return s.green_approach


class ActuatedPolicy:
    """
    Rule-based adaptive controller: scores approaches with the project's
    weighted density / queue / count formula, gaps out an empty green, and only
    switches when another approach clearly outranks the current one.
    """

    name = "rule_based"

    def __init__(self, switch_ratio: float = 1.25) -> None:
        self._scorer = PriorityScorer()
        self.switch_ratio = switch_ratio

    def reset(self) -> None:
        pass

    def select(self, s: Snapshot) -> int:
        cur = s.green_approach
        if s.green_elapsed < MIN_GREEN_TIME and not s.in_clearance:
            return cur
        state = {
            f"lane_{i}": {
                "count": s.counts[i],
                "density": min(s.counts[i] / MAX_COUNT_NORM, 1.0),
                "queue_length": s.queues[i],
            }
            for i in range(RL_NUM_LANES)
        }
        scores = self._scorer._compute_priorities(state)
        ranked = sorted(range(RL_NUM_LANES), key=lambda i: scores[f"lane_{i}"], reverse=True)
        best = ranked[0]
        if best == cur:
            return cur
        if s.queues[cur] <= 0 and s.queues[best] > 0:
            return best
        if scores[f"lane_{best}"] > self.switch_ratio * scores[f"lane_{cur}"] + 1e-9:
            return best
        return cur
