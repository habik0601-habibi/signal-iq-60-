# Appendix B

## Conceptual Architecture Example

The SRS (March 2026) proposed six layers and 21 modules (M-01 to M-21) around a FastAPI service, a PostgreSQL database and a Redis cache (@fig:srs_arch); the implemented architecture is in @fig:arch and @tbl:tech_sec of Chapter 3. @tbl:arch_changes compares the two. Reasons marked * are the authors' reading of the code.

Figure [id=srs_arch] file=diagrams/srs_context.png width=11: Context diagram of Signal-IQ as submitted in the SRS (architecture at SRS stage)

Table [id=arch_changes]: SRS-stage architecture compared with the implemented system
| SRS-stage component | Implemented realisation | Status | Reason |
|---|---|---|---|
| IP cameras over RTSP (M-01) | `FrameSource` (camera index, RTSP or HTTP address, video file) | (Partially implemented: RTSP never tested on a real camera) | Only recorded clips available* |
| Preprocessing, weather adaptation (M-02, M-04) | None; frames go to YOLO unchanged | Dropped (design decision, Section 4.1.1) | Fine-tuned detector copes with the footage as it is |
| Region of interest (M-03) | Lane polygons drawn on each camera in the dashboard, sent to the edge | (Implemented) | Counts per lane, not per frame |
| Detection, classification, tracking (M-05 to M-07) | YOLOv8n fine-tuned on BMD-45; ByteTrack [32] for stopped vehicles | (Implemented) in a changed form; ambulance class (Future work) | COCO weights missed motorbikes |
| Density and RL state, action, reward (M-08 to M-11) | Density label; 20-value observation, `Discrete(4)` action, halting-vehicle reward | (Implemented) in a changed form | Observation limited to what YOLO measures |
| DQN agent and training (M-12, M-13) | DQN and PPO, both with a behaviour-cloning warm start, trained in SUMO | (Implemented); PPO deployed | PPO slightly better at night |
| Online learning, LSTM prediction (M-14, M-20) | None | (Future work) | Needs real junction data |
| Emergency handling (M-15, M-16) | `PhaseExecutor.preempt()`; ambulances detected in SUMO only | (Partially implemented: simulation only) | No ambulance class in the detector |
| Manual override, authentication (M-17, FR-26) | Force green, all-red, resume; sign-in with three roles; event log | (Implemented) | Needed for operators |
| Signal controllers | `PhaseExecutor`, `SimulatedOutput`; `ArduinoOutput` kept but not used | Simulated (Implemented); Arduino (Out of scope) | Final system is software-only |
| PostgreSQL (M-19), Redis, Docker | SQLite traffic log; JSON files for users, settings, lanes; start script | (Implemented) with SQLite; Redis and Docker (Out of scope) | One server, no install needed* |
| Dashboard, heatmap (M-18, M-21); edge independence, safety layer | React with analytics, heatmap, live junction page; edge runs without server | (Implemented) | Edge and safety items not in the SRS |

## Example of Architecture Pattern

@tbl:layer_map assigns the layers of @fig:layers to modules (Section 3.3). Layering is not strict at two points: `ActuatedPolicy` reuses the first-term `SignalController` scoring and the server imports first-term detection modules; neither crosses the network boundary.

Table [id=layer_map]: Mapping of architecture layers to modules and allowed dependencies
| Layer | Modules and classes | May depend on |
|---|---|---|
| Presentation | `frontend/src/pages` (dashboard, live junction, analytics, settings, sign-in), `components/`, `api/client.ts` | API layer only |
| API (central server) | `api/main.py`, `api/models.py`, `api/auth.py`, `api/settings.py`, `api/lane_regions.py`, `api/report_pdf.py`, `storage/traffic_log.py` | Own schemas, SQLite, first-term modules; never `edge`, `rl`, `outputs` |
| Decision (edge node) | `edge/edge_runner.py`, `edge/server_client.py`, `rl/baselines.py`, `rl/rl_controller.py`, `rl/observation.py`, `controller/phase_executor.py` | Perception and actuation via interfaces; server via HTTP |
| Perception | `edge/perception.py`, `detection/detector.py`, `sumo/sumo_sim.py` | Detector, tracker, SUMO, `rl/demand.py` |
| Actuation | `outputs/signal_output.py` (`SimulatedOutput`); `arduino_output.py` kept, not used (Out of scope) | None |
| Outside layers | Offline training (`rl/traffic_env.py`, `train.py`, `imitation.py`, `evaluate.py`, `model_registry.py`); first-term path (`lane_mapper.py`, `state_extractor.py`, `rule_based_controller.py`) | `PhaseExecutor`, `SumoSim`; detector |
