"""
Signal-IQ — AI-driven adaptive traffic signal control system.

Package structure::

    signal_iq/
    ├── detection/      VehicleDetector · LaneMapper · StateExtractor
    ├── controller/     PhaseExecutor (safety layer) · RuleBasedController · EmergencyOverride
    ├── rl/             TrafficSignalEnv (SUMO) · train · evaluate · RLPolicy · demand profiles
    ├── sumo/           Intersection network + SUMO wrapper
    ├── edge/           Edge controller: perception (YOLO / SUMO) -> policy -> output -> server
    ├── outputs/        SignalOutput: SimulatedOutput · ArduinoOutput
    ├── firmware/       Arduino Uno signal controller sketch
    ├── api/            FastAPI central server + dashboard feed
    ├── tools/          counts_to_profile (real footage -> demand profile)
    ├── simulation/     IntersectionSim (Pygame 2D, legacy demo)
    └── utils/          Visualizer (OpenCV)
"""

__version__ = "1.0.0"
__author__ = "Signal-IQ FYP Team"
