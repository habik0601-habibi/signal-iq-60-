"""
signal_iq/controller/phase_executor.py
----------------------------------------
Safety layer between any decision-maker (RL / rule-based / human override)
and the physical lights.

Decision-makers only *request* that an approach gets green.  The executor
decides when that is safe: it enforces minimum green, the yellow and all-red
clearance, a maximum green with starvation protection, and never shows two
conflicting greens.  The training environment and the edge deployment use this
same class, so the agent sees identical lost-time dynamics in both.
"""

from __future__ import annotations

from enum import Enum
from typing import Optional, Sequence

from signal_iq.config import (
    ALL_RED_DURATION,
    MAX_GREEN_TIME,
    MIN_GREEN_TIME,
    RL_NUM_LANES,
    YELLOW_DURATION,
)


class Phase(Enum):
    GREEN = "GREEN"
    YELLOW = "YELLOW"
    ALL_RED = "ALL_RED"


class PhaseExecutor:
    """Time-stepped signal state machine for one intersection."""

    def __init__(
        self,
        num_approaches: int = RL_NUM_LANES,
        min_green: float = MIN_GREEN_TIME,
        max_green: float = MAX_GREEN_TIME,
        yellow: float = YELLOW_DURATION,
        all_red: float = ALL_RED_DURATION,
        start_approach: int = 0,
    ) -> None:
        self.n = num_approaches
        self.min_green = float(min_green)
        self.max_green = float(max_green)
        self.yellow = float(yellow)
        self.all_red = float(all_red)
        self.reset(start_approach)

    def reset(self, start_approach: int = 0) -> None:
        self.holder: int = start_approach            # approach that owns / last owned the green
        self.phase: Phase = Phase.GREEN
        self.phase_elapsed: float = 0.0              # seconds in current phase
        self.green_elapsed: float = 0.0              # seconds the holder has been green
        self.since_green: list[float] = [0.0] * self.n   # seconds since each approach last had green
        self._target: Optional[int] = None           # approach to serve next
        self._preempt: bool = False                  # target ignores min green
        self._hold_red: bool = False                 # operator all-red hold

    # ------------------------------------------------------------------
    # Requests
    # ------------------------------------------------------------------

    def request(self, approach: int) -> None:
        """Ask for green on *approach*; granted when it is safe to switch."""
        if approach == self.holder and self.phase == Phase.GREEN:
            self._target = None
            return
        self._target = approach

    def preempt(self, approach: int) -> None:
        """Operator / emergency request: skip min green (clearance still enforced)."""
        self._target = approach
        self._preempt = True
        self._hold_red = False

    def hold_all_red(self) -> None:
        """Bring the intersection to all-red and keep it there."""
        self._hold_red = True
        self._target = None
        self._preempt = False

    def release(self) -> None:
        """Clear holds and preemptions; the controller resumes normal requests."""
        self._hold_red = False
        self._preempt = False
        self._target = None

    # ------------------------------------------------------------------
    # Clock
    # ------------------------------------------------------------------

    def tick(self, dt: float = 1.0, queues: Optional[Sequence[float]] = None) -> None:
        """Advance the clock by *dt* seconds."""
        for i in range(self.n):
            if not (i == self.holder and self.phase == Phase.GREEN):
                self.since_green[i] += dt
            else:
                self.since_green[i] = 0.0
        self.phase_elapsed += dt

        if self.phase == Phase.GREEN:
            self.green_elapsed += dt
            self._maybe_start_clearance(queues)
        elif self.phase == Phase.YELLOW:
            if self.phase_elapsed >= self.yellow:
                self._enter(Phase.ALL_RED)
        else:  # ALL_RED
            if self._hold_red:
                return
            if self.phase_elapsed >= self.all_red:
                self._grant_green(queues)

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _enter(self, phase: Phase) -> None:
        self.phase = phase
        self.phase_elapsed = 0.0

    def _maybe_start_clearance(self, queues: Optional[Sequence[float]]) -> None:
        if self._hold_red:
            self._enter(Phase.YELLOW)
            return

        target = self._target
        if self.green_elapsed >= self.max_green and (target is None or target == self.holder):
            target = self._starved_approach(queues)

        if target is None or target == self.holder:
            return
        if self._preempt or self.green_elapsed >= self.min_green:
            self._target = target
            self._enter(Phase.YELLOW)

    def _starved_approach(self, queues: Optional[Sequence[float]]) -> Optional[int]:
        """Pick who gets green after a max-green expiry; None if nobody is waiting."""
        candidates = [i for i in range(self.n) if i != self.holder]
        if queues is not None:
            candidates = [i for i in candidates if queues[i] > 0]
        if not candidates:
            return None
        return max(candidates, key=lambda i: self.since_green[i])

    def _grant_green(self, queues: Optional[Sequence[float]]) -> None:
        target = self._target
        if target is None:
            target = self._starved_approach(queues)
        if target is None:
            target = self.holder
        self.holder = target
        self._target = None
        self._preempt = False
        self.green_elapsed = 0.0
        self._enter(Phase.GREEN)

    # ------------------------------------------------------------------
    # Read-out
    # ------------------------------------------------------------------

    @property
    def in_clearance(self) -> bool:
        return self.phase != Phase.GREEN

    @property
    def held_all_red(self) -> bool:
        return self._hold_red and self.phase == Phase.ALL_RED

    def remaining(self) -> float:
        if self.phase == Phase.GREEN:
            return max(0.0, self.max_green - self.green_elapsed)
        limit = self.yellow if self.phase == Phase.YELLOW else self.all_red
        return max(0.0, limit - self.phase_elapsed)

    def lights(self) -> tuple[str, ...]:
        """Per-approach light colour: 'G', 'Y' or 'R'."""
        out = ["R"] * self.n
        if self.phase == Phase.GREEN:
            out[self.holder] = "G"
        elif self.phase == Phase.YELLOW:
            out[self.holder] = "Y"
        return tuple(out)

    def signal_state(self) -> dict[str, dict]:
        """Dashboard-compatible state: ``{"lane_i": {"signal", "remaining"}}``."""
        names = {"G": "GREEN", "Y": "YELLOW", "R": "RED"}
        rem = self.remaining()
        state = {}
        for i, colour in enumerate(self.lights()):
            state[f"lane_{i}"] = {
                "signal": names[colour],
                "remaining": round(rem, 1) if colour != "R" else 0.0,
            }
        return state
