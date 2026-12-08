# Appendix D

## General Coding Standards & Guidelines

The coding standards listed in the template were applied to the Python back end, the edge controller, the training code and the TypeScript dashboard. @tbl:standards states how each group of rules shows up in the code and records the places where the code falls short. The gaps are mostly in the first-generation scripts written before the final structure was settled.

Table [id=standards]: Application of the general coding standards in Signal-IQ
| Standard | How it is applied in the code | Known gaps |
|---|---|---|
| Consistent naming | Python: snake_case for functions and variables, PascalCase for classes (PhaseExecutor, TrafficSignalEnv), UPPER_CASE for constants in config.py. TypeScript: camelCase variables, PascalCase components (IntersectionDetail) | Lane identifiers appear both as lane_0 strings and as integer approach indices at the server boundary |
| Scope-revealing names, read-only values | Leading underscore marks private helpers (for example _maybe_start_clearance, _grant_green); every tunable value is a named constant in one module | Snapshot and DemandProfile are ordinary mutable dataclasses; immutability is by convention |
| Function names describe behaviour | request, preempt, hold_all_red, release, tick, select, observe, apply, read_back | A few legacy helpers (analyze_road) mix several steps |
| Useful comments | Each module starts with a short docstring stating its purpose; the first-generation modules also document parameters and return values; comments explain reasons (for example why only the camera-measurable features are observed) | Some newer modules have fewer docstrings than the earlier ones |
| Indentation and structure | Four-space indentation, small methods, early returns; two-space indentation in TypeScript | None recorded |
| File and folder naming | Lower-case snake_case files grouped by concern: detection, controller, rl, sumo, edge, outputs, api, tools, tests, firmware, frontend | Legacy scripts (run_simulation.py, intersection_pipeline.py) sit at the package root |
| Class structure and one entity per file | Classes are grouped by responsibility; the safety layer, the environment, the policies and the outputs each have their own module | perception.py holds several related classes (Perception, FrameSource, VideoPerception, SumoPerception) |
| Minimum scope and access | Helpers are module-private; abstract base classes (Perception, SignalOutput) expose only what callers need | The legacy path imports the package in two different ways (sys.path edits in scripts) |
| Cohesion and coupling | Strategy interfaces keep the edge controller independent of the policy, the perception source and the output device; the server only sees the report message | The server module also contains the first-generation analysis endpoint |
| DRY | One function builds the observation for both training and deployment; constants live in config.py; the safety layer is shared by the environment and the edge | The video-analysis helper analyze_road is duplicated in two legacy scripts; some config constants are unused |
| Short methods and single responsibility | The safety layer, the observation builder and the policies are short and tested individually | api/main.py (about 530 lines) and the edge runner's main function are long and combine several concerns |
| Easy to extend without modification | A new policy needs only a select method; a new output needs only apply and read_back; a new perception source needs only observe | None recorded |
| Exception handling | Network and serial failures are caught where they occur (ServerClient, ArduinoOutput) and turned into state such as server offline or Arduino disconnected; invalid API input is rejected by schema validation | A few broad exception handlers exist in clean-up code |
| Consistent logging | The standard logging module is used with one format defined in config.py; significant events (overrides, connection changes, model loading) are logged | Training scripts print progress to the console instead of logging |

The checks that keep these standards honest are the 41 automated tests described in Chapter 5 and the type check of the dashboard (`tsc --noEmit`) run before the dashboard was demonstrated. The dashboard still contains four empty placeholder component files and an unchanged starter test, which are listed as maintenance items.
