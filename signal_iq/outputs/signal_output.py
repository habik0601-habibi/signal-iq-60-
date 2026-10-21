"""
signal_iq/outputs/signal_output.py
------------------------------------
The one seam between "decide" and "act".

The edge runner computes the lights every second and hands them to a
:class:`SignalOutput`.  The 60 % demo uses :class:`SimulatedOutput` (lights
exist only on the dashboard); the final demo swaps in
:class:`~signal_iq.outputs.arduino_output.ArduinoOutput` (LEDs driven by the
Arduino).  Nothing upstream changes.

``lights`` is a tuple of ``'G'``, ``'Y'`` or ``'R'`` per approach, N, E, S, W.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional


class SignalOutput(ABC):
    name: str = "output"

    @abstractmethod
    def apply(self, lights: tuple[str, ...]) -> None:
        """Show these lights."""

    def read_back(self) -> Optional[dict]:
        """The hardware's own report of what it is showing, if it can report."""
        return None

    def close(self) -> None:
        pass


class SimulatedOutput(SignalOutput):
    name = "simulated"

    def __init__(self) -> None:
        self.lights: tuple[str, ...] = ()

    def apply(self, lights: tuple[str, ...]) -> None:
        self.lights = lights

    def read_back(self) -> Optional[dict]:
        return {"lights": "".join(self.lights), "fallback": False, "fault": False, "connected": True}
