"""Signal actuation: one interface, swappable implementations (simulated now, Arduino for the final demo)."""

from .signal_output import SignalOutput, SimulatedOutput

__all__ = ["SignalOutput", "SimulatedOutput"]
