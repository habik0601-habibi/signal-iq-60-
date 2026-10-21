# SRS status matrix (SRS v1.0, March 2026 vs the code on 2026-10-19)

Status vocabulary (used the same way in the report):

- **Implemented**: works as the SRS intends, or works in a changed form (marked "changed").
- **Partial**: some of the statement exists; the gap is named.
- **Planned (FYP-II)**: not done yet but intended before the final presentation (needs your confirmation).
- **Future work**: not built, belongs in Chapter 6.2.
- **Out of scope**: dropped for this prototype (real deployment, hardware, privacy, etc.).

Evidence paths are relative to `signal_iq/`. "Brief" means the project-facts section of your prompt.

---

## 1. Modules M-01 to M-21 (SRS 1.3)

| Module | Status | What exists / what does not | Evidence |
|---|---|---|---|
| M-01 Camera Input | **Partial** | FE-1 live or recorded streams: yes (camera index, RTSP/HTTP URL, video file; four feeds in shadow mode). RTSP never tried on a real camera. FE-2 any resolution/fps without dropping frames: no guarantee; the edge samples about once per second per feed. FE-3 secure transmission: not applicable (in-process). | `edge/perception.py::FrameSource, VideoPerception` |
| M-02 Video Preprocessing | **Partial** | Frame sampling: yes. Resize: only inside YOLO (640). No noise reduction, no stabilisation. | `run_simulation.py` (`SAMPLE_EVERY`), `edge/perception.py` |
| M-03 ROI Detection | **Partial** | `LaneMapper` supports polygon lane regions (default: equal vertical strips); used by the FYP-I pipeline and `/analyze`. Edge path treats each camera as one approach (whole frame, no ROI). No ROI editor, no auto-update. | `detection/lane_mapper.py` |
| M-04 Weather & Lighting Adaptation | **Future work** | No histogram equalisation, brightness normalisation, rain/fog handling anywhere. | grep (none) |
| M-05 Vehicle Detection | **Implemented** | YOLOv8 (pretrained COCO), boxes drawn on dashboard frames, count per frame. Confidence 0.40 (SRS 0.50). | `detection/detector.py`, `edge/perception.py::_annotate` |
| M-06 Vehicle Classification | **Partial** | COCO classes car, motorcycle, bicycle, bus, truck with confidence. No ambulance / fire-brigade class; no model update. | `config.VEHICLE_CLASSES` |
| M-07 Lane-wise Counting | **Implemented (changed)** | One camera per approach; count and stopped count per approach each second. Single-camera lane split via `LaneMapper` in the legacy path. Tracking by DeepSORT: not used. | `edge/perception.py`, `detection/state_extractor.py` |
| M-08 Traffic Density Estimation | **Partial** | Numeric density `min(count/20, 1)` fed to the rule-based controller; RL uses normalised count and queue. No Low/Medium/High label. | `detection/state_extractor.py` |
| M-09 RL State Representation | **Implemented (changed)** | 20 features: counts, queues, signal state, time since green, sin/cos of hour. No emergency flag. Normalised. Updated every 5 s decision. | `rl/observation.py` |
| M-10 RL Action Space | **Implemented (changed)** | `Discrete(4)` "request green for approach i" replaces extend/reduce/switch/hold. Feasible phases enforced by `PhaseExecutor`. Emergency action: only as an operator preempt. | `rl/traffic_env.py`, `controller/phase_executor.py` |
| M-11 RL Reward Function | **Implemented (changed)** | Penalises halted vehicles, weighted up for approaches that have waited long; no explicit emergency reward, no "+1 per 10 s saved" form. | `rl/traffic_env.py` |
| M-12 RL Agent & Policy Network | **Partial** | PPO (SB3) trained and deployed. DQN absent. Policy is saved, not updated during operation. | `rl/train.py`, `rl/rl_controller.py` |
| M-13 RL Training & Simulation | **Implemented (changed)** | SUMO (not CityFlow), synthetic demand profiles, validation vs rule-based. Historical-data parameterisation: tool written, not run. | `rl/`, `sumo/`, `tools/counts_to_profile.py` |
| M-14 Online Learning & Adaptation | **Future work** | No live learning, no drift detection. | none |
| M-15 Emergency Vehicle Detection | **Partial** | `EmergencyOverride` (3-frame confirmation, conf >= 0.85) exists and is used in `main.py`; the detector cannot output an "emergency" class, so it never fires. No siren-light analysis, no event log. | `controller/emergency_override.py`, `main.py` |
| M-16 Emergency Vehicle Priority | **Partial** | `PhaseExecutor.preempt()` provides a safe immediate green (yellow + all-red kept). Not triggered automatically in the edge path. | `controller/phase_executor.py` |
| M-17 Manual Override / Admin Control | **Partial** | Force green, all-red hold, resume AI from the dashboard through the server to the edge (tested). Interventions go to the Python log only: no stored log, no conflict alert. No login. | `api/main.py`, `edge/edge_runner.py`, `tests/test_edge_and_api.py` |
| M-18 Accident Hotspot / Heatmap | **Future work** | none | none |
| M-19 Traffic Data Logging | **Future work** | No database. Only the latest state is held in server memory; text logs via Python `logging`. | `api/main.py::AppState` |
| M-20 Rush Hour Prediction (LSTM) | **Future work** | None. Time of day is an RL input feature instead. | `rl/observation.py` |
| M-21 Dashboard & Visualization | **Partial** | Live view, signal states, counts, decisions, overrides: yes. Heatmaps, analytics, EV events, PDF/CSV reports: no. | `frontend/src/pages/` |

Tally of the 21 modules: 6 Implemented (M-05, M-07, M-09, M-10, M-11, M-13), 10 Partial, 5 Future work (M-04, M-14, M-18, M-19, M-20). Tally of the 33 functional requirements: 6 Implemented (FR-09, 12, 13, 14, 16, 20), 12 Partial, 15 Future work.

---

## 2. Functional requirements FR-01 to FR-33 (SRS 4)

| FR | Title | Status | Notes / evidence |
|---|---|---|---|
| FR-01 | Camera stream connection | Partial | URL/index/file supported; 4 feeds supported; no 5 s startup guarantee, no 30 s auto-reconnect (`FrameSource` has none). |
| FR-02 | Live and recorded input | Partial | Live (camera/RTSP, untested) and MP4 file: yes. 1x-8x playback speed for video: no (SUMO has `--speed`). AVI/MKV not tested. |
| FR-03 | Frame extraction and preprocessing | Partial | Sampling yes; resize to 640 by YOLO; no Gaussian blur; no GPU-utilisation-based skipping. |
| FR-04 | ROI definition | Partial | Polygon lanes in `LaneMapper`; no configuration interface, not stored. |
| FR-05 | Weather and lighting adaptation | Future work | not present |
| FR-06 | Real-time vehicle detection | Partial | Detection yes; no mAP measured (target 0.75 untestable without labelled data); conf 0.40; latency target 100 ms per frame on GPU not met (CPU build) and not measured. |
| FR-07 | Vehicle classification | Partial | 5 COCO vehicle classes; no emergency classes; no fine-tuning on Pakistani traffic. |
| FR-08 | Multi-object tracking (DeepSORT) | Future work | Not implemented; two-frame matching and ByteTrack-in-a-tool exist instead. |
| FR-09 | Lane-wise counting | Implemented (changed) | Per approach every second; no Redis; centroid-in-polygon rule only in `LaneMapper`. |
| FR-10 | Traffic density estimation | Partial | Numeric density; no Low/Medium/High thresholds (10/25), no occupancy percentage. |
| FR-11 | Vehicle speed estimation | Future work | not present |
| FR-12 | RL state representation | Implemented (changed) | See M-09. |
| FR-13 | RL action space | Implemented (changed) | See M-10. Min/max green 10/60 s (SRS 15/90). |
| FR-14 | RL reward function | Implemented (changed) | See M-11. BR-39..42 numeric values not used. |
| FR-15 | RL agent and policy network | Partial | PPO only; DQN, replay buffer 10,000, epsilon schedule (BR-43..45) not used. |
| FR-16 | RL training in SUMO | Implemented | >= 1,000 episodes satisfied (about 6,270 episodes). Logged every 100k steps rather than every 100 episodes. |
| FR-17 | Online learning | Future work | not present |
| FR-18 | Emergency vehicle detection (multi-modal fusion) | Future work | Class-based 3-frame check only; no fusion, no flicker detection. |
| FR-19 | Emergency priority override | Partial | Preempt primitive exists; no automatic trigger; no 3 s response measured; no event log. |
| FR-20 | Manual override by administrator | Implemented (changed) | Force green (10-120 s), all-red, resume; no two-step confirmation dialog, no orange theme, no 4-hour expiry, no role check. |
| FR-21 | Post-emergency RL resumption | Partial | Resume on release or after the forced duration; no "post-emergency" state flag. |
| FR-22 | Traffic data logging (PostgreSQL) | Future work | no database |
| FR-23 | Congestion heatmaps | Future work | none |
| FR-24 | Rush hour prediction (LSTM) | Future work | none |
| FR-25 | Incident detection and alerts | Future work | none |
| FR-26 | Authentication and RBAC | Future work | none; CORS open; no tokens |
| FR-27 | Real-time monitoring dashboard | Partial | Annotated feed, counts (all vehicles + stopped, not per type), signal panel, mode: yes; congestion label, trend indicators: no. |
| FR-28 | Analytics and visualisation screen | Future work | none |
| FR-29 | Incident and alert management screen | Future work | none |
| FR-30 | Traffic signal optimisation screen | Partial | Phases, controller and latest decision, overrides shown; no before/after chart, no "Apply Optimization" (the agent applies decisions itself). |
| FR-31 | Reports and decision support | Future work | none |
| FR-32 | System settings screen | Future work | Settings are config file / CLI flags. |
| FR-33 | Night-time free-pass mode | Future work | No dedicated mode. In SUMO night traffic the learned policy waits 4.4 s on average vs 33.9 s fixed-time, because it switches to an approach as soon as a vehicle waits. Do not present as the SRS feature. |

---

## 3. Non-functional requirements

### 3.1 Reliability
| ID | Status | Notes |
|---|---|---|
| RLB-01 uptime 99.5 % | Not measured | prototype only; no run-time record |
| RLB-02 camera reconnect | Future work | none |
| RLB-03 default to last safe timing on backend failure | Partial | The edge keeps running when the server is down (tested manually and by design); the Arduino fixed-timer fallback is written, not run on hardware. |
| RLB-04 3 model checkpoints, rollback | Partial | Only the best checkpoint is kept (`models/rl_model.zip`). |
| RLB-05 DB backups | Out of scope | no database |
| RLB-06 GPU->CPU fallback | Out of scope | runs on CPU by default |
| RLB-07 MTBF > 720 h | Not measured | |
| RLB-08 ACID writes | Out of scope | no database |

### 3.2 Usability
| ID | Status | Notes |
|---|---|---|
| USB-01 10-minute learnability | Not evaluated | no usability study |
| USB-02 WCAG 2.1 AA | Not evaluated | colour plus text labels are used on signal states, no formal audit |
| USB-03 critical action <= 3 clicks | Implemented | home -> intersection -> override button (2-3 clicks) |
| USB-04 tooltips | Future work | |
| USB-05 plain-language errors | Partial | server detail messages shown inline |
| USB-06 1920x1080 / 1366x768 layouts | Partial | grid layout; not tested at 1366x768 |
| USB-07 persistent left navigation | Future work | page-level Back button only |
| USB-08 toast notifications | Partial | inline notice for command results, 3.5 s |

### 3.3 Performance
| ID | Target | Status |
|---|---|---|
| PER-01 | YOLO >= 10 FPS on RTX 3060 | Not met in the current setup (CPU PyTorch). Benchmark possible. |
| PER-02 | RL cycle <= 200 ms | Not measured; benchmark possible |
| PER-03, 04 | Emergency 3 s | Not applicable (no emergency detection) |
| PER-05 | API p95 < 500 ms | Not measured; benchmark possible |
| PER-06 | Dashboard load < 5 s | Not measured |
| PER-07 | Report in 30 s | Not applicable |
| PER-08 | 4 streams >= 8 FPS each | Not met by design: each feed is sampled once per second (two frames) |
| PER-09 | Redis < 5 ms | Not applicable |
| PER-10 | LSTM forecast | Not applicable |

### 3.4 Security
| ID | Status | Notes |
|---|---|---|
| SEC-01 HTTPS | Future work | plain HTTP on localhost |
| SEC-02 JWT | Future work | |
| SEC-03 bcrypt | Future work | no user accounts |
| SEC-04 lockout | Future work | |
| SEC-05 role-checked admin endpoints | Future work | all endpoints open; CORS `*` |
| SEC-06 no PII, video not stored | Implemented | frames processed in memory; annotated JPEGs kept in server memory only (latest per approach); no faces or plates processed; SUMO route/trip files are temporary |
| SEC-07 DB SSL, secrets | Out of scope | no database; no secrets in code |
| SEC-08 immutable audit log | Future work | |
| SEC-09 rate limiting | Future work | |
| SEC-10 input validation (Pydantic) | Implemented | all POST bodies use Pydantic models (`api/models.py`); lane ids pattern-checked, duration 10-120 |

---

## 4. UI requirements (SRS 6.1.1)
| ID | Status | Notes |
|---|---|---|
| UI-REQ-01 colour theme #1F4E79 / #2E75B6 / white, orange for manual | Not followed | dark theme with neon-blue/green accents; badge turns yellow in manual override |
| UI-REQ-02 active-nav indicator | Not applicable | no nav menu |
| UI-REQ-03 sortable, paginated tables | Not applicable | no tables |
| UI-REQ-04 Chart.js with tooltips | Not followed | no charts |
| UI-REQ-05 session expiry countdown | Not applicable | no sessions |
| UI-REQ-06 skeleton loading screens | Not implemented | |
| UI-REQ-07 mobile single-column | Not implemented | |

## 5. Interfaces
### Software (SRS 6.2)
| ID | Component | Status | Actual |
|---|---|---|---|
| SI-01 | OpenCV 4.x | Implemented | opencv-python 4.13.0.92 |
| SI-02 | YOLOv8 (Ultralytics) | Implemented | ultralytics 8.4.38 |
| SI-03 | DeepSORT | Not used | ByteTrack (Ultralytics) in `tools/counts_to_profile.py` only |
| SI-04 | PyTorch 2.x | Implemented (indirectly) | torch 2.11.0 CPU, via SB3 and Ultralytics |
| SI-05 | SUMO via TraCI | Implemented | SUMO 1.27.1; `libsumo` for training, `traci` for GUI |
| SI-06 | FastAPI | Implemented | 0.136.0 |
| SI-07 | PostgreSQL 14 | Not used | |
| SI-08 | Redis | Not used | `redis` package installed, never imported |
| SI-09 | React 18 | Implemented (changed) | React 19.2.5, Axios, WebSocket |
| SI-10 | Chart.js | Not used | |
| new | Stable-Baselines3 2.8.0, Gymnasium 1.2.3, pyserial 3.5 | Implemented | not in SRS |

### Hardware (SRS 6.3)
| ID | Status | Notes |
|---|---|---|
| HI-01 IP cameras (RTSP, 720p/15 fps) | Partial | code path exists; no camera tested |
| HI-02 NVIDIA GPU, 8 GB | Not used | RTX 3060 12 GB present, CPU PyTorch installed |
| HI-03 Linux server 32 GB RAM | Changed | development PC: Windows 11, i5-12400F, 15.8 GB RAM |
| HI-04 signal controller (simulated) | Implemented (changed) | SUMO for training/evaluation; **Arduino Uno over USB serial** for the physical demo (sketch written, hardware pending) |
| HI-05 client workstation | Implemented | Chromium browser (in-app) on the same PC |
| new | Arduino Uno + 12 LEDs | Planned (FYP-II) | firmware and driver written; board not yet tested |

### Communication (SRS 6.4)
| ID | Status | Notes |
|---|---|---|
| CI-01 RTSP | Partial | via `cv2.VideoCapture`; untested on a stream |
| CI-02 HTTP(S) REST | Implemented | HTTP only |
| CI-03 WebSocket | Implemented | `/ws/live`, 1 s interval |
| CI-04 JSON | Implemented | |
| CI-05 TCP/IP | Implemented | localhost |
| CI-06 TraCI | Implemented | |
| CI-07 PostgreSQL protocol | Not used | |
| CI-08 Redis protocol | Not used | |
| new | USB serial protocol (`L,....` / `S,....,.`) | Implemented (PC side tested with fake port) | |
| new | Edge -> server `POST /edge/report` once per second | Implemented | |

## 6. Constraints and operating environment
| ID | SRS | Reality |
|---|---|---|
| CON-1 | Python 3.10 only | Python 3.11.0, plus TypeScript (dashboard) and C++ (Arduino sketch). Needs a rewritten statement. |
| CON-2 | YOLOv8 (Ultralytics) | Kept |
| CON-3 | PyTorch 2.x, DQN/PPO | PPO via Stable-Baselines3; PyTorch 2.11.0 |
| CON-4 | No new physical hardware | **Changed**: Arduino Uno + LEDs emulate the intersection's signal controller (SRS HI-04 anticipated a serial controller) |
| CON-5 | React 18, FastAPI | React 19.2.5, FastAPI 0.136.0 |
| CON-6 | PostgreSQL 14 + Redis | Not used |
| CON-7 | No face recognition / biometrics | Kept; only vehicles detected |
| CON-8 | Validate on recorded video + simulation | Kept; SUMO is the evaluation environment |
| CON-9 | Git, private GitHub repo | Folder is not a Git repository; confirm |
| CON-10 | Docker / Compose | Not used |
| OE-1 | Ubuntu 22.04, 6-core, 32 GB, 8 GB GPU | Windows 11, i5-12400F (6C/12T), 15.8 GB, RTX 3060 unused |
| OE-2 | 720p/15 fps min, up to 1080p/30 | recorded clips are 1080p/30; not otherwise verified |
| OE-3 | Chrome/Chromium | tested in a Chromium-based in-app browser |
| OE-4 | LAN latency <= 100 ms | not measured |
| OE-5 | PostgreSQL 14 | Not used |
| OE-6 | Python 3.10 | 3.11.0 |
| OE-7 | Docker | Not used |
| OE-8 | SUMO | SUMO 1.27.1 |

## 7. Use cases (SRS 3.1) and event-response table (SRS 3.2.1)
| Item | Status | Notes |
|---|---|---|
| UC-01 Login | Future work | no accounts |
| UC-02 Monitor live camera feed | Partial | annotated feed, counts, signal status; no multi-camera grid selector (4 tiles shown instead) |
| UC-03 Apply AI-recommended optimisation | Implemented (changed) | the agent applies decisions itself; the operator can override or resume; no approval screen |
| UC-04 Emergency vehicle detection and override | Partial | override path exists; detection does not |
| UC-05..UC-12 (analytics, reports, settings, train agent, incident log, export, EV alert view, density view) | Future work, except "Train RL agent" = Implemented as command-line scripts and "View signal status/density" = Implemented on the detail page |
| ER row 1 congestion > 30 veh/lane | Partial | observation saturates at 20 vehicles per approach |
| ER row 2 emergency vehicle | Partial | see M-15/M-16 |
| ER row 3 night free-pass | Future work | see FR-33 |
| ER row 4 phase switch: min green, yellow 3 s, all-red | Implemented (changed) | min green 10 s, yellow 3 s, all-red 1 s |
| ER row 5 camera loss | Future work | |
| ER row 6 reward-drop rollback | Future work | |
| ER rows 7-8 manual override on/off | Implemented | |
| ER row 9 starvation > 120 s | Partial | since-green feature capped at 120 s; max green 60 s forces handover; reward weights waiting approaches |
| ER row 10 predicted peak hour | Future work | |

## 8. In the code but not in the SRS (new contributions to describe)
1. `PhaseExecutor` safety layer shared by training and deployment.
2. Observation restricted to YOLO-measurable quantities, with injected detection noise.
3. SUMO training environment with a camera-zone model, five-second decisions, and four time-of-day demand profiles.
4. Behaviour-cloning warm start, validation-based checkpoint selection, and a three-way comparison protocol on fixed seeds.
5. Two-frame stopped-vehicle estimator for the queue feature.
6. Edge/server split with one-second reporting, operator commands returned in the reply, and edge independence from the server.
7. `SignalOutput` interface with simulated and Arduino back-ends; Arduino firmware with conflict monitor, enforced clearance and watchdog fallback.
8. Dashboard showing mode (shadow / simulation / live), decisions, YOLO frames, and operator controls.
9. `tools/counts_to_profile.py` to turn real footage into demand profiles.
10. 21 automated tests.
