"""
signal_iq/controller/signal_phase.py
--------------------------------------
Manages the state machine for traffic signal phases.

Phases cycle through each lane in order.  For every lane the sequence is:
  GREEN (variable duration) → YELLOW (fixed 3 s) → ALL-RED (fixed 1 s) → next lane GREEN …

Timing constants are imported from ``signal_iq.config``.
"""

from __future__ import annotations

import logging
from enum import Enum, auto
from typing import Optional

from signal_iq.config import (
    ALL_RED_DURATION,
    DEFAULT_NUM_LANES,
    MAX_GREEN_TIME,
    MIN_GREEN_TIME,
    YELLOW_DURATION,
)

logger = logging.getLogger(__name__)


class PhaseState(Enum):
    """Traffic signal phase states."""

    GREEN = auto()
    YELLOW = auto()
    ALL_RED = auto()


class SignalPhaseManager:
    """
    State machine that tracks active signal phases across multiple lanes.

    Parameters
    ----------
    num_lanes : int
        Total number of lanes managed by this controller.
    initial_green_times : list[int] or None
        Optional initial green durations for each lane.  Defaults to
        ``MIN_GREEN_TIME`` (from config) for every lane.
    """

    def __init__(
        self,
        num_lanes: int = DEFAULT_NUM_LANES,
        initial_green_times: Optional[list[int]] = None,
    ) -> None:
        self.num_lanes = num_lanes
        self._green_times: list[int] = (
            initial_green_times if initial_green_times is not None
            else [MIN_GREEN_TIME] * num_lanes
        )
        self._current_lane: int = 0
        self._phase: PhaseState = PhaseState.GREEN
        self._elapsed: float = 0.0       # seconds elapsed in current phase
        self._cycle_count: int = 0       # how many full cycles completed
        logger.info("SignalPhaseManager initialised with %d lanes.", num_lanes)

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _phase_duration(self) -> float:
        """Return the duration (seconds) of the current phase."""
        if self._phase == PhaseState.GREEN:
            return float(self._green_times[self._current_lane])
        if self._phase == PhaseState.YELLOW:
            return float(YELLOW_DURATION)
        return float(ALL_RED_DURATION)  # ALL_RED

    def _advance_phase(self) -> None:
        """Transition to the next phase in the sequence."""
        if self._phase == PhaseState.GREEN:
            self._phase = PhaseState.YELLOW
            logger.debug("Lane %d → YELLOW", self._current_lane)

        elif self._phase == PhaseState.YELLOW:
            self._phase = PhaseState.ALL_RED
            logger.debug("ALL-RED transition")

        else:  # ALL_RED → GREEN on next lane
            self._current_lane = (self._current_lane + 1) % self.num_lanes
            if self._current_lane == 0:
                self._cycle_count += 1
                logger.info("Full signal cycle #%d completed.", self._cycle_count)
            self._phase = PhaseState.GREEN
            logger.debug("Lane %d → GREEN (%ds)", self._current_lane,
                         self._green_times[self._current_lane])

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def set_green_time(self, lane_idx: int, seconds: int) -> None:
        """
        Update the green-time allocation for a given lane.

        The value is clamped to ``[MIN_GREEN_TIME, MAX_GREEN_TIME]``.

        Parameters
        ----------
        lane_idx : int
            Zero-based lane index.
        seconds : int
            Desired green duration in seconds.
        """
        clamped = max(MIN_GREEN_TIME, min(MAX_GREEN_TIME, seconds))
        self._green_times[lane_idx] = clamped
        logger.debug("Lane %d green time set to %ds.", lane_idx, clamped)

    def set_green_times(self, times: dict[str, int]) -> None:
        """
        Bulk-update green times from a controller decision dict.

        Parameters
        ----------
        times : dict[str, int]
            Mapping ``{"lane_0": 30, "lane_1": 15, ...}`` as returned by
            the signal controllers.
        """
        for key, secs in times.items():
            idx = int(key.split("_")[1])
            self.set_green_time(idx, secs)

    def force_green(self, lane_idx: int, duration: int = MIN_GREEN_TIME) -> None:
        """
        Immediately switch to GREEN on *lane_idx* (emergency/override use).

        Parameters
        ----------
        lane_idx : int
            Lane to grant green immediately.
        duration : int
            Duration in seconds for the forced green.
        """
        self._current_lane = lane_idx
        self._phase = PhaseState.GREEN
        self._elapsed = 0.0
        self.set_green_time(lane_idx, duration)
        logger.warning("FORCED GREEN on lane %d for %ds.", lane_idx, duration)

    def tick(self, seconds: float) -> None:
        """
        Advance the phase clock by *seconds*.

        This should be called on every simulation/processing step with the
        time delta since the last call.

        Parameters
        ----------
        seconds : float
            Elapsed time since last ``tick`` call, in seconds.
        """
        self._elapsed += seconds
        if self._elapsed >= self._phase_duration():
            self._elapsed = 0.0
            self._advance_phase()

    def get_current_state(self) -> dict[str, dict]:
        """
        Return the current signal state for every lane.

        Returns
        -------
        dict[str, dict]
            Example::

                {
                    "lane_0": {"signal": "RED",   "remaining": 0},
                    "lane_1": {"signal": "GREEN",  "remaining": 22},
                    "lane_2": {"signal": "RED",   "remaining": 0},
                    "lane_3": {"signal": "RED",   "remaining": 0},
                }

            ``"remaining"`` is the seconds left in the current phase for the
            active lane; all other lanes report 0 remaining.
        """
        state: dict[str, dict] = {}
        remaining = max(0.0, self._phase_duration() - self._elapsed)

        for i in range(self.num_lanes):
            if i == self._current_lane:
                signal = self._phase.name  # "GREEN", "YELLOW", or "ALL_RED"
                rem = round(remaining, 1)
            else:
                signal = "RED"
                rem = 0.0
            state[f"lane_{i}"] = {"signal": signal, "remaining": rem}

        return state

    @property
    def current_lane(self) -> int:
        """Zero-based index of the lane currently active in this phase."""
        return self._current_lane

    @property
    def current_phase(self) -> PhaseState:
        """The :class:`PhaseState` currently active."""
        return self._phase

    @property
    def cycle_count(self) -> int:
        """Number of complete signal cycles that have elapsed."""
        return self._cycle_count

    def __repr__(self) -> str:  # noqa: D401
        """String representation of the phase manager."""
        return (
            f"SignalPhaseManager(lanes={self.num_lanes}, "
            f"current=lane_{self._current_lane}, "
            f"phase={self._phase.name}, "
            f"elapsed={self._elapsed:.1f}s)"
        )
