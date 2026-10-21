# Appendix B

## Conceptual Architecture Example

The SRS (March 2026) proposed six layers and 21 modules (M-01 to M-21) around a FastAPI service, a PostgreSQL database and a Redis cache (@fig:srs_arch); the implemented architecture is in @fig:arch and @tbl:tech_sec of Chapter 3. @tbl:arch_changes compares the two. Reasons marked * are the authors' reading of the code.

Figure [id=srs_arch] file=diagrams/srs_context.png width=14: Context diagram of Signal-IQ as submitted in the SRS (architecture at SRS stage)

Table [id=arch_changes]: SRS-stage architecture compared with the implemented system
| SRS-stage component | Implemented realisation | Status | Reason |
|---|---|---|---|
| IP cameras over RTSP (M-01); preprocessing and ROI (M-02, M-03) | `FrameSource` (camera index, RTSP or HTTP address, video file); no noise reduction or ROI editor | (Partially implemented: RTSP never tested on a real camera) | Only recorded clips available* |
| Weather adaptation, online learning, heatmap, LSTM (M-04, M-14, M-18, M-20) | None | (Future work) | Outside the prototype scope |
| Detection, classification, tracking (M-05 to M-07) | Pretrained YOLOv8 (COCO), confidence 0.40; `count_stopped` two-frame matching | (Implemented) in a changed form; ambulance classes and DeepSORT (Future work) | No labelled traffic dataset* |
| Density and RL state, action, reward (M-08 to M-11) | Numeric density; 20-value observation, `Discrete(4)` action, halting-vehicle reward | (Implemented) in a changed form; no Low/Medium/High label | Observation limited to what YOLO measures |
| DQN agent and training (M-12, M-13) | PPO with behaviour-cloning warm start, trained in SUMO on four synthetic profiles | (Partially implemented: DQN not built) | Tested PPO available* |
| Emergency handling (M-15, M-16) | `PhaseExecutor.preempt()`; `EmergencyOverride` never fires with COCO weights | (Partially implemented: no automatic trigger) | No emergency class in detector |
| Manual override, authentication (M-17, FR-26) | Force green, all-red, resume via server to edge; no login | (Partially implemented: no login, no stored log) | Needed for demonstration |
| Simulated signal controllers | `PhaseExecutor`, `SimulatedOutput`; `ArduinoOutput` and firmware | `SimulatedOutput` (Implemented); Arduino (Planned (FYP-II)) | LED demonstration added |
| PostgreSQL (M-19), Redis, Docker | None; in-memory `AppState`; batch file | Logging (Future work); Redis and Docker (Out of scope) | Control needs only present state* |
| React dashboard with charts (M-21); edge independence and safety layer | React 19.2.5, no charts; edge runs without server; shared `PhaseExecutor` | (Partially implemented: no analytics); new items (Implemented) | Not in the SRS |

## Example of Architecture Pattern

@tbl:layer_map assigns the layers of @fig:layers to modules (Section 3.3). Layering is not strict at two points: `ActuatedPolicy` reuses the first-term `SignalController` scoring and the server imports first-term detection modules; neither crosses the network boundary.

Table [id=layer_map]: Mapping of architecture layers to modules and allowed dependencies
| Layer | Modules and classes | May depend on |
|---|---|---|
| Presentation | `frontend/src/pages`, `components/AerialView.tsx`, `api/client.ts` | API layer only |
| API (central server) | `api/main.py`, `api/models.py` | Own schemas, first-term modules; never `edge`, `rl`, `outputs` |
| Decision (edge node) | `edge/edge_runner.py`, `edge/server_client.py`, `rl/baselines.py`, `rl/rl_controller.py`, `rl/observation.py`, `controller/phase_executor.py` | Perception and actuation via interfaces; server via HTTP |
| Perception | `edge/perception.py`, `detection/detector.py`, `sumo/sumo_sim.py` | Detector, SUMO, `rl/demand.py` |
| Actuation | `outputs/signal_output.py`, `outputs/arduino_output.py`, `signal_controller.ino` (Planned (FYP-II)) | Serial library |
| Outside layers | Offline training (`rl/traffic_env.py`, `train.py`, `evaluate.py`); first-term path (`lane_mapper.py`, `state_extractor.py`, `rule_based_controller.py`) | `PhaseExecutor`, `SumoSim`; detector |
