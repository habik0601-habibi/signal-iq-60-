# Appendix B

## Conceptual Architecture Example

This appendix expands the architecture of Chapter 3 in three steps. It first describes each part of the implemented conceptual architecture in more detail. It then recalls the architecture that was proposed in the Software Requirements Specification (SRS) and compares it, component by component, with what was built. Finally, it maps the architecture layers to the real modules and classes. The overall conceptual picture is already given in @fig:arch, so it is not repeated here; @tbl:arch_detail describes the same parts in tabular form.

Table [id=arch_detail]: Detail of the implemented conceptual architecture
| Component | Description | Technology | Security and integration |
|---|---|---|---|
| Camera sources | Four camera indices, network stream addresses or video files, one per approach, read by `FrameSource`. RTSP has not been tried on a real camera (Partially implemented) | OpenCV 4.13.0.92 | Frames processed in memory and not stored; no faces or number plates are processed |
| Perception | `VideoPerception` runs YOLOv8 on two frames per approach about 0.3 s apart; `SumoPerception` reads a SUMO detection zone (Implemented) | Ultralytics 8.4.38, SUMO 1.27.1 | Local, in-process |
| Policy | `RLPolicy` (PPO), `ActuatedPolicy` (rule-based) or `FixedTimePolicy`, selected by a command-line flag (Implemented) | Stable-Baselines3 2.8.0, PyTorch 2.11.0 CPU | Model loaded from a local file; no integrity check on the file |
| Safety layer | `PhaseExecutor` enforces minimum green 10 s, maximum green 60 s, yellow 3 s and all-red 1 s (Implemented) | Python | Same class used in training and on the edge |
| Signal output | `SimulatedOutput` for the dashboard (Implemented); `ArduinoOutput` for LEDs (Planned (FYP-II)) | pyserial 3.5 | Arduino firmware checks conflicts and runs a watchdog fallback (Planned (FYP-II)) |
| Edge to server link | `ServerClient` posts a report once per second and reads the command from the reply (Implemented) | HTTP, JSON, `requests` 2.33.1 | Plain HTTP; no authentication (Future work) |
| Central server | Holds the latest state in memory, relays commands, serves REST and WebSocket (Implemented) | FastAPI 0.136.0, Pydantic 2.13.1 | Pydantic validation; open CORS; no HTTPS (Future work) |
| Dashboard | Shows state, frames, decisions and phases; sends operator requests (Implemented) | React 19.2.5, TypeScript 4.9.5, Axios 1.15.2 | No login (Future work) |
| Offline training | Builds the SUMO world, trains and evaluates the agent, writes the model and results (Implemented) | SUMO 1.27.1, Gymnasium 1.2.3, Stable-Baselines3 | Local files only |

@tbl:arch_detail shows that all run-time parts except the Arduino exist and communicate with the protocols that a distributed installation would use. The weaknesses are all in security, which is deferred, and in hardware, which is planned for the second part of the project.

The architecture written in the SRS, submitted in March 2026, described Signal-IQ as a software layer on top of existing camera infrastructure. Its context diagram is shown in @fig:srs_arch. In summary, the SRS proposed six functional layers holding 21 modules (M-01 to M-21): camera input, video preprocessing, region-of-interest detection, weather adaptation, detection and classification, tracking and counting, density estimation, an RL agent with a deep Q-network (DQN), online learning, emergency vehicle handling, manual override, a heatmap, data logging with PostgreSQL, rush-hour prediction with a long short-term memory (LSTM) network, and a React dashboard with charts. A FastAPI service sat between the AI modules and the database, a Redis cache held real-time state, and the signal controllers were to be simulated.

Figure [id=srs_arch] file=diagrams/srs_context.png width=14: Context diagram of Signal-IQ as submitted in the SRS (architecture at SRS stage)

The implemented system keeps the idea of cameras, a detector, an RL agent, a FastAPI service and a React dashboard, but it differs in several places. The most important changes are an edge and server split, a separate safety layer, a camera-measurable observation, and the removal of the database and cache. @tbl:arch_changes compares the two architectures one component at a time. Reasons marked with an asterisk are the authors' reading of the code and the project facts and are given for explanation only.

Table [id=arch_changes]: SRS-stage architecture compared with the implemented system
| SRS-stage component | Implemented realisation | Status | Reason |
|---|---|---|---|
| IP cameras over RTSP (M-01) | `FrameSource` accepts a camera index, an RTSP or HTTP address, or a video file played in real time | (Partially implemented: RTSP never tested on a real camera) | Footage available is recorded clips; no camera hardware at this milestone |
| Video preprocessing and ROI (M-02, M-03) | Frame sampling by the edge loop; resize inside YOLO; polygon lanes in `LaneMapper` for the first-term path only | (Partially implemented: no noise reduction, no stabilisation, no ROI editor) | The edge path treats each camera as one approach, so no lane split is needed* |
| Weather and lighting adaptation (M-04) | None | (Future work) | Outside the prototype scope |
| Vehicle detection and classification (M-05, M-06) | `VehicleDetector` with pretrained YOLOv8 (COCO); five vehicle classes; confidence 0.40 | (Implemented); classification of ambulance and fire brigade is (Future work) | No labelled traffic dataset exists in the project, so no fine-tuning was done |
| Tracking with DeepSORT (M-07) | `count_stopped` matches boxes in two frames; ByteTrack is used only in the offline `counts_to_profile` tool | (Implemented) in a changed form; DeepSORT itself is (Future work) | The queue estimate needs only whether a vehicle has moved between two frames* |
| Density estimation, Low/Medium/High (M-08) | Numeric density `min(count/20, 1)` for the rule-based controller; normalised count and queue for RL | (Partially implemented: no Low, Medium or High label) | The controllers use numbers, not labels* |
| RL state, action and reward (M-09 to M-11) | 20-value observation, `Discrete(4)` request-green action and a halting-vehicle reward in `TrafficSignalEnv` | (Implemented) in a changed form | Observation limited to what YOLO can measure, with injected noise |
| RL agent: DQN (M-12) | PPO from Stable-Baselines3 with a behaviour-cloning warm start | (Partially implemented: DQN not built) | A tested PPO implementation was available; DQN was not pursued* |
| Training in simulation (M-13) | SUMO 1.27.1 with four synthetic demand profiles | (Implemented) in a changed form | SUMO was chosen over CityFlow; demand tool for real footage written but not run |
| Online learning (M-14) | None; the saved policy is fixed during operation | (Future work) | Outside the prototype scope |
| Emergency detection and priority (M-15, M-16) | `EmergencyOverride` (first-term path, never fires with COCO weights) and `PhaseExecutor.preempt()` | (Partially implemented: no automatic trigger in the edge path) | No emergency-vehicle class in the detector |
| Manual override (M-17) | Force green, all-red and resume from the dashboard through the server to the edge | (Partially implemented: no login, no stored log) | Needed for the demonstration; accounts deferred |
| Signal controllers simulated in SUMO | `PhaseExecutor` plus `SignalOutput`; `SimulatedOutput` now, `ArduinoOutput` and firmware later | `SimulatedOutput` (Implemented); Arduino (Planned (FYP-II)) | A physical LED demonstration was added to make the output visible |
| FastAPI middleware | FastAPI service with new edge-relay endpoints (`/edge/report`, frames, all-red, release) | (Implemented) | Needed for the edge and server split |
| PostgreSQL logging (M-19) | None; `AppState` holds the latest state in memory | (Future work) | Control needs only present state; history deferred |
| Redis cache | None; a Python dictionary in `AppState` | (Out of scope) | The server is a single process, so no shared cache is needed* |
| Docker deployment | None; started by a batch file on one Windows computer | (Out of scope) | Single-computer prototype |
| React 18 dashboard with Chart.js (M-21) | React 19.2.5 with an HTML canvas view; no chart library | (Partially implemented: no analytics, heatmaps or reports) | Live monitoring and control were prioritised |
| Authentication and roles (FR-26) | None | (Future work) | Deferred; stated as a limitation |
| Heatmap and LSTM prediction (M-18, M-20) | None; time of day is an RL input instead | (Future work) | Outside the prototype scope |
| Edge node independent of the server | `EdgeController` runs without the server and retries every five seconds | (Implemented) | Not in the SRS; added so that the junction keeps running if the server fails |
| Safety layer | `PhaseExecutor` shared by training and deployment | (Implemented) | Not in the SRS; keeps unsafe switching out of every policy |

## Example of Architecture Pattern

The pattern used in Signal-IQ is a layered client-server architecture with an edge node and a swappable-policy interface (Section 3.3). @tbl:layer_map assigns each layer of @fig:layers to its modules and states which layers it may depend on. Offline training and the first-term analysis path sit outside the five run-time layers and are listed separately.

Table [id=layer_map]: Mapping of architecture layers to modules and allowed dependencies
| Layer | Modules and classes | Responsibility | May depend on |
|---|---|---|---|
| Presentation | `frontend/src/pages` (`Dashboard`, `IntersectionDetail`), `components/AerialView.tsx`, `api/client.ts` | Show state, frames and decisions; send operator requests | API layer only, over HTTP and WebSocket |
| API (central server) | `api/main.py` (FastAPI routes, `AppState`, WebSocket broadcast), `api/models.py` (Pydantic schemas) | Store latest edge state; validate and relay commands; serve REST, WebSocket and frames | Its own schemas and the first-term analysis modules; never the edge, `rl` or `outputs` packages |
| Decision (edge node) | `edge/edge_runner.py` (`EdgeController`, `Clock`), `edge/server_client.py` (`ServerClient`), `rl/baselines.py`, `rl/rl_controller.py`, `rl/observation.py`, `controller/phase_executor.py` | Run the loop; choose an approach; make the switch safe; report to the server | Perception and actuation layers through their interfaces; the server only through HTTP |
| Perception | `edge/perception.py` (`Perception`, `FrameSource`, `VideoPerception`, `SumoPerception`, `count_stopped`), `detection/detector.py`, `sumo/sumo_sim.py` | Produce counts, queues, annotated frames and, in SUMO, ground truth | Detector, SUMO and `rl/demand.py`; nothing above it |
| Actuation | `outputs/signal_output.py` (`SignalOutput`, `SimulatedOutput`), `outputs/arduino_output.py` (`ArduinoOutput`), `firmware/signal_controller/signal_controller.ino` (Planned (FYP-II)) | Show the lights; read back the hardware state | Serial library; nothing above it |
| Offline training (outside run-time layers) | `rl/traffic_env.py`, `rl/train.py`, `rl/imitation.py`, `rl/evaluate.py`, `rl/demand.py`, `sumo/build_network.py` | Train, validate and evaluate the agent; write model and results | `PhaseExecutor`, `Snapshot`, `build_observation`, `SumoSim`, baselines |
| First-term analysis path | `detection/lane_mapper.py`, `detection/state_extractor.py`, `controller/rule_based_controller.py`, `controller/signal_phase.py`, `controller/emergency_override.py` | Frame analysis for `/analyze`, rule-based priority scoring, demonstration phase cycle | Detector and configuration |

Three observations explain how the table should be read. First, the Python package names do not correspond one to one with the layers: the policies live in `rl/`, the safety layer in `controller/`, and `SumoPerception` in `edge/` imports from `rl/` and `sumo/`. Second, the layering is intentionally not strict at two points. `ActuatedPolicy` reuses the priority scoring of the first-term `SignalController`, and the server imports the first-term detection modules to serve `/analyze` and the standalone demonstration cycle. Neither link crosses the network boundary or touches the safety rules. Third, the rule that matters most is enforced by the code: the server has no import from the `edge`, `rl` or `outputs` packages, and on the edge node every request that changes a light, including operator commands, passes through `PhaseExecutor`. (The standalone demonstration cycle in the server uses the first-term `SignalPhaseManager` and drives no real signal.)
