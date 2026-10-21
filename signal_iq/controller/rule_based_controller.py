"""
signal_iq/controller/rule_based_controller.py
-----------------------------------------------
Priority-weighted rule-based traffic signal controller.

Computes a *priority score* per lane from density, queue length and vehicle
count, then maps scores to green durations linearly within the configured
``[MIN_GREEN_TIME, MAX_GREEN_TIME]`` range.
"""

from __future__ import annotations

import logging

from signal_iq.config import (
    MAX_GREEN_TIME,
    MIN_GREEN_TIME,
    WEIGHT_COUNT,
    WEIGHT_DENSITY,
    WEIGHT_QUEUE,
)

logger = logging.getLogger(__name__)


class SignalController:
    """
    Rule-based signal controller using a weighted priority formula.

    Priority formula (per lane)::

        priority = WEIGHT_DENSITY * density
                 + WEIGHT_QUEUE  * (queue_length / max_queue)
                 + WEIGHT_COUNT  * (count / max_count)

    All three components are normalised to ``[0, 1]`` before weighting.
    The lane with the highest priority receives ``MAX_GREEN_TIME``, the
    lowest receives ``MIN_GREEN_TIME``, and the rest are interpolated
    linearly.

    Parameters
    ----------
    weight_density : float
        Weight applied to the lane density metric.
    weight_queue : float
        Weight applied to the normalised queue length.
    weight_count : float
        Weight applied to the normalised vehicle count.
    """

    def __init__(
        self,
        weight_density: float = WEIGHT_DENSITY,
        weight_queue: float = WEIGHT_QUEUE,
        weight_count: float = WEIGHT_COUNT,
    ) -> None:
        if abs(weight_density + weight_queue + weight_count - 1.0) > 1e-6:
            raise ValueError(
                "Controller weights must sum to 1.0. "
                f"Got {weight_density + weight_queue + weight_count:.4f}."
            )
        self.weight_density = weight_density
        self.weight_queue = weight_queue
        self.weight_count = weight_count
        logger.info(
            "RuleBasedController — w_density=%.2f, w_queue=%.2f, w_count=%.2f",
            weight_density,
            weight_queue,
            weight_count,
        )

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _compute_priorities(self, state: dict) -> dict[str, float]:
        """
        Compute raw priority scores for every lane in *state*.

        Parameters
        ----------
        state : dict
            Per-lane state dict as produced by
            :class:`~signal_iq.detection.state_extractor.StateExtractor`.

        Returns
        -------
        dict[str, float]
            Mapping of lane key → raw priority score in ``[0, 1]``.
        """
        num_lanes = len(state)
        max_queue = max(
            (info["queue_length"] for info in state.values()), default=1
        )
        max_count = max(
            (info["count"] for info in state.values()), default=1
        )
        # Avoid division by zero
        max_queue = max(max_queue, 1)
        max_count = max(max_count, 1)

        priorities: dict[str, float] = {}
        for lane_key, info in state.items():
            density: float = float(info.get("density", 0.0))
            queue_norm: float = info.get("queue_length", 0) / max_queue
            count_norm: float = info.get("count", 0) / max_count

            score = (
                self.weight_density * density
                + self.weight_queue * queue_norm
                + self.weight_count * count_norm
            )
            priorities[lane_key] = round(score, 6)
            logger.debug(
                "%s — density=%.3f, queue_norm=%.3f, count_norm=%.3f → priority=%.4f",
                lane_key, density, queue_norm, count_norm, score,
            )

        return priorities

    @staticmethod
    def _priorities_to_green_times(priorities: dict[str, float]) -> dict[str, int]:
        """
        Map priority scores linearly to green-time allocations.

        The highest-priority lane receives ``MAX_GREEN_TIME``, the lowest
        receives ``MIN_GREEN_TIME``.  Intermediate lanes are interpolated.

        Parameters
        ----------
        priorities : dict[str, float]
            Raw priority scores per lane.

        Returns
        -------
        dict[str, int]
            Green time in seconds per lane.
        """
        if not priorities:
            return {}

        min_p = min(priorities.values())
        max_p = max(priorities.values())
        p_range = max_p - min_p

        green_times: dict[str, int] = {}
        for lane_key, score in priorities.items():
            if p_range < 1e-9:
                # All lanes have identical priority → give equal time
                green_time = (MIN_GREEN_TIME + MAX_GREEN_TIME) // 2
            else:
                normalised = (score - min_p) / p_range  # 0.0 … 1.0
                green_time = int(
                    MIN_GREEN_TIME + normalised * (MAX_GREEN_TIME - MIN_GREEN_TIME)
                )
            green_times[lane_key] = green_time

        logger.debug("Green times: %s", green_times)
        return green_times

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def decide(self, state: dict) -> dict[str, int]:
        """
        Decide green-time allocations based on current lane state.

        Parameters
        ----------
        state : dict
            Per-lane state dict::

                {
                    "lane_0": {"count": int, "density": float, "queue_length": int},
                    ...
                }

        Returns
        -------
        dict[str, int]
            Green time in seconds per lane::

                {"lane_0": 30, "lane_1": 15, "lane_2": 45, "lane_3": 20}
        """
        if not state:
            logger.warning("RuleBasedController.decide called with empty state.")
            return {}

        priorities = self._compute_priorities(state)
        green_times = self._priorities_to_green_times(priorities)
        logger.info("Controller decision: %s", green_times)
        return green_times

    def __repr__(self) -> str:  # noqa: D401
        """String representation of the controller."""
        return (
            f"SignalController(weights=[density={self.weight_density}, "
            f"queue={self.weight_queue}, count={self.weight_count}])"
        )
