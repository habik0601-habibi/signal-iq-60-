# Signal-IQ: project facts (verified against the code)

Prepared for the final report. Every statement below was checked against a file in the repository, a log, or a command run on 2026-10-18/19. The evidence column or inline path says where. Where the brief you gave me differs from the code, the difference is listed in Section 1 and the code wins.

Paths are relative to `signal_iq/` unless stated. Python 3.11.0, Windows 11 Home 10.0.26300.

---

## 1. Corrections to the brief (code wins)

| # | Brief / SRS says | Code actually has | Evidence |
|---|---|---|---|
| 1 | React 18 + TypeScript | **React 19.2.5**, react-dom 19.2.5, TypeScript 4.9.5, react-scripts 5.0.1, Tailwind 4.2.4 (installed, not used in components), Axios 1.15.2, lucide-react 1.14.0 | `frontend/package.json`, `node_modules/*/package.json` |
| 2 | Launcher is `START_DEMO.bat` | The launcher is **`start_all.BAT`** (rewritten this year for the SUMO/edge demo). `START_DEMO.bat` does not exist. | `ls` |
| 3 | DeepSORT tracking enables waiting-time estimation | **DeepSORT is not installed or used anywhere.** Tracking exists in two places only: (a) `edge/perception.py::count_stopped` matches boxes between two frames ~0.3 s apart to count *stopped* vehicles; (b) `tools/counts_to_profile.py` uses Ultralytics **ByteTrack** to count unique vehicles in a clip. No per-vehicle waiting-time estimation from video exists. | grep for `deep_sort`, `bytetrack` |
| 4 | "Confirm what RL algorithm was trained" | **PPO (Stable-Baselines3 2.8.0)** with a behaviour-cloning warm start from the rule-based controller. DQN was never implemented. | `rl/train.py`, `rl/imitation.py`, `results/train_log.txt` |
| 5 | SRS: DQN primary in plain PyTorch | No hand-written PyTorch RL code. PyTorch 2.11.0 (CPU build) is used underneath SB3/Ultralytics. | `pip list` |
| 6 | Min/max green 15 s/90 s; all-red 3 s; YOLO confidence 0.50 | **10 s / 60 s; all-red 1 s; yellow 3 s; confidence 0.40** | `config.py` |
| 7 | Python 3.10 | **Python 3.11.0** (venv) | `python --version` |
| 8 | Charts via Chart.js | **No chart library is used.** The dashboard draws a Canvas "digital twin" (`components/AerialView.tsx`). `recharts` is in `package.json` but not imported anywhere in `src/`. | grep |
| 9 | PostgreSQL, Redis, JWT, bcrypt, Docker | **None exist in code.** `psycopg2-binary`, `redis`, `loguru`, `python-dotenv` are listed in `requirements.txt` but nothing imports them. All state is in memory (`AppState` in `api/main.py`). No login, no roles, no audit log. | grep; `api/main.py` |
| 10 | Dashboard modes AUTO / RULE-BASED / FIXED / MANUAL / FLASH / EMERGENCY, roles, audit log | Dashboard shows control state **`ai` / `override` / `all_red`** (badge) plus the active policy name. Policy (`rl`/`rule`/`fixed`) is chosen by an **edge command-line flag**, not from the dashboard. **No flashing-yellow mode, no EMERGENCY mode, no roles, no audit log.** | `edge/edge_runner.py`, `pages/IntersectionDetail.tsx` |
| 11 | Fallback chain RL -> rule-based -> Arduino fixed timer -> flashing yellow | Implemented pieces: (a) `RLPolicy` falls back to rule-based **only if the model file is missing or fails to load at startup**; (b) Arduino firmware runs a fixed-timer cycle after 5 s without commands. Not implemented: runtime RL-failure fallback, flashing yellow. | `rl/rl_controller.py`, `firmware/.../signal_controller.ino` |
| 12 | Edge <-> server protocol: MQTT or HTTP | **HTTP.** The edge POSTs status to `/edge/report` once per second; operator commands come back in the response body. | `edge/server_client.py`, `api/main.py` |
| 13 | 1-3 independent intersection nodes | Edge runner is per-intersection and the server stores reports per intersection id, but the WebSocket broadcast, `/signal` and `/metrics` are hard-wired to `INTERSECTION_ID = "int-001"`. **One intersection works end to end.** The dashboard lists 4 intersections; 3 are static demo entries. | `api/main.py`, `data/intersections.ts` |
| 14 | "Rule-based and RL share the same interface" | True for the **current policy interface** `select(Snapshot) -> approach`, implemented by `FixedTimePolicy`, `ActuatedPolicy` (rule-based) and `RLPolicy`. The FYP-I interface `SignalController.decide(state) -> green times` still exists for the legacy path (`/analyze`, `main.py`, `run_simulation.py`). | `rl/baselines.py`, `rl/rl_controller.py`, `controller/rule_based_controller.py` |
| 15 | Demand profiles come from YOLO counts on recorded footage | The tool exists (`tools/counts_to_profile.py`) but **has not been run**. `data/` is empty. Training used **synthetic default profiles** in `rl/demand.py`. | `data/` empty |
| 16 | Footage: Islamabad Safe City CCTV clips | The four `videos/road_*.mp4` are 1920x1080, 30 fps, 14-15 s clips. `sample vids_before dataset/` holds two Islamabad Police Safe City YouTube captures (720p) and the same four road clips. You told me these are dummy data. | file metadata via OpenCV |
| 17 | Hardware: "Arduino Uno + LEDs built" | Firmware sketch and PC-side driver are written. The PC side is tested only against a fake serial port. **The sketch has not been compiled or run on a board** (no `arduino-cli` on this machine). | `tests/test_arduino_output.py` |

Other code facts worth knowing:

- `start_all.BAT video` runs the edge **without** `--yolo`, so it uses `config.YOLO_MODEL_PATH = "yolov8m.pt"`. On the CPU-only PyTorch build, four feeds with YOLOv8m will not keep up with the 1-second tick. The shadow-mode tests I ran used `yolov8n.pt` (`--yolo signal_iq/yolov8n.pt`).
- `ARDUINO_WATCHDOG_S` in `config.py` is not read by anything; the firmware has its own `WATCHDOG_MS = 5000`.
- `frontend/src/App.test.tsx` is the unchanged Create-React-App stub ("renders learn react link"); it would fail. There are no real frontend tests.
- `frontend/src/components/{CameraFeed,IntersectionCard,MetricsPanel,SignalControl}.tsx` are empty placeholder files (10 bytes each).
- The project folder is not a Git repository (environment check). SRS CON-9 says a private GitHub repo.
- `essentials/signal_iq/` and `signal_iq.zip` (708 MB) are older snapshots (May 2026); not used.

---

## 2. System overview

### 2.1 Two generations in one code base

**FYP-I (legacy path, still present).** Video file -> `VehicleDetector` (YOLOv8m) -> `LaneMapper` -> `StateExtractor` -> rule-based `SignalController.decide()` -> `SignalPhaseManager` -> Pygame simulation / FastAPI `/analyze` + `/override` / React dashboard.
Entry points: `main.py` (modes: video, sim, api), `run_simulation.py` (analyses the four `videos/road_*.mp4` once, posts decisions to `/override`, runs a Pygame intersection), `intersection_pipeline.py`.

**FYP-II (current demo path).**

```
Perception (YOLO on 4 feeds | SUMO)  ->  Policy (RL | rule-based | fixed)  ->  PhaseExecutor (safety)
        -> SignalOutput (Simulated | Arduino)        ->  report once per second  ->  central server  ->  dashboard
                                                          <- operator command in the response <-
```

Entry point: `python -m signal_iq.edge.edge_runner` (see `edge/edge_runner.py` docstring). Central server: `uvicorn signal_iq.api.main:app`. Dashboard: `npm start` in `frontend/`.

### 2.2 Module map (current files)

| Package / file | Lines | Role |
|---|---|---|
| `config.py` | 122 | All constants (Section 6) |
| `detection/detector.py` | 142 | `VehicleDetector`: Ultralytics YOLO wrapper, returns `{bbox, confidence, class_name}` filtered to vehicle classes |
| `detection/lane_mapper.py` | 185 | `LaneMapper`: assigns detections to lane polygons (default: equal vertical strips), point-in-polygon on box centre |
| `detection/state_extractor.py` | 143 | `StateExtractor`: per lane `count`, `density = min(count/20, 1)`, `queue_length` (boxes whose bottom edge is below 85 % of frame height) |
| `controller/rule_based_controller.py` | 201 | `SignalController`: weighted priority (0.4 density + 0.4 queue + 0.2 count) mapped linearly to green times in [10, 60] s |
| `controller/signal_phase.py` | 222 | `SignalPhaseManager` (FYP-I): cycles lanes GREEN -> YELLOW -> ALL_RED with per-lane green times |
| `controller/phase_executor.py` | 199 | `PhaseExecutor` (FYP-II): the **safety layer** between any policy and the lights |
| `controller/emergency_override.py` | 205 | `EmergencyOverride`: fires when a detection has class `"emergency"` for 3 consecutive frames at confidence >= 0.85. Used in `main.py` only. COCO weights never emit that class, so it cannot trigger on real detections. |
| `rl/observation.py` | 65 | `Snapshot` and `build_observation()`: the single definition of what the agent sees |
| `rl/demand.py` | 67 | `DemandProfile`, default profiles, JSON load/save |
| `rl/traffic_env.py` | 151 | `TrafficSignalEnv` (Gymnasium) over SUMO |
| `rl/baselines.py` | 71 | `FixedTimePolicy`, `ActuatedPolicy` |
| `rl/rl_controller.py` | 54 | `RLPolicy`: loads the PPO model, falls back to `ActuatedPolicy` |
| `rl/imitation.py` | 80 | Behaviour-cloning warm start |
| `rl/train.py` | 162 | PPO training, validation, best-checkpoint saving |
| `rl/evaluate.py` | 116 | Per-period comparison and results files |
| `sumo/build_network.py` | 97 | Generates the 4-way network with `netconvert` and lane-area detectors |
| `sumo/sumo_sim.py` | 237 | `SumoSim`: routes, stepping, detector read-out, tripinfo summary |
| `edge/perception.py` | 220 | `Perception` ABC, `FrameSource`, `count_stopped`, `VideoPerception`, `SumoPerception` |
| `edge/edge_runner.py` | 248 | `EdgeController` loop and CLI |
| `edge/server_client.py` | 49 | `ServerClient` with 5 s retry back-off |
| `outputs/signal_output.py` | 47 | `SignalOutput` ABC, `SimulatedOutput` |
| `outputs/arduino_output.py` | 130 | `ArduinoOutput`, `parse_status`, port auto-detect |
| `firmware/signal_controller/signal_controller.ino` | ~160 | Arduino Uno sketch |
| `api/main.py`, `api/models.py` | 532 / 156 | FastAPI central server and Pydantic schemas |
| `tools/counts_to_profile.py` | 74 | Real footage -> demand profile (YOLO + ByteTrack). Not yet run. |
| `simulation/pygame_sim.py` | 597 | Legacy Pygame intersection |
| `utils/visualizer.py` | 322 | OpenCV overlay helpers (legacy path) |
| `frontend/src/**` | ~700 | Dashboard (Section 9) |
| `tests/*.py` | 5 files | 21 pytest tests (Section 10) |

---

## 3. Perception

- **Detector:** Ultralytics YOLOv8, **pretrained COCO weights, no fine-tuning, no custom dataset** anywhere in the repo. Default `config.YOLO_MODEL_PATH = "yolov8m.pt"` (52 MB at repo root); `yolov8n.pt` (6.5 MB) is also present and was used for the CPU real-time shadow-mode runs.
- Confidence threshold 0.40, NMS IoU 0.45, device `"cpu"` (PyTorch installed is the CPU build `2.11.0+cpu`, so the RTX 3060 is **not used** by YOLO or RL).
- Vehicle classes kept (`config.VEHICLE_CLASSES`): car, truck, bus, motorcycle, bicycle.
- **Edge shadow-mode measurement per approach** (`VideoPerception.observe`): detect on a frame, detect again ~0.3 s later (`PAIR_GAP_S`), `count` = vehicles in the second frame, `queue` = vehicles in the second frame matched one-to-one to a box in the first frame whose centre moved less than 25 % of the box height. That is the YOLO-measurable "stopped vehicles" proxy.
- Frame sources: camera index, RTSP/HTTP URL (any string containing `://`), or video file played in real time and looped (`FrameSource`). RTSP has not been exercised against a real camera.
- The edge sends an annotated 480-px-wide JPEG per approach to the server each second for the dashboard.
- Offline demand estimate: `tools/counts_to_profile.py` (YOLO + ByteTrack unique-ID count / clip length). Requires clips of at least 60 s per approach.

---

## 4. Controllers and the safety layer

### 4.1 PhaseExecutor (`controller/phase_executor.py`)
Policies only **request** an approach to get green. The executor decides when it is safe.

| Rule | Value | Source |
|---|---|---|
| Minimum green before a normal switch | 10 s | `MIN_GREEN_TIME` |
| Maximum green; then hand over to the longest-waiting approach that has a queue (stay green if nobody waits) | 60 s | `MAX_GREEN_TIME` |
| Yellow | 3 s | `YELLOW_DURATION` |
| All-red between phases | 1 s | `ALL_RED_DURATION` |
| `preempt(approach)` | skips min green, keeps yellow + all-red | operator / future emergency |
| `hold_all_red()` / `release()` | operator all-red hold and resume | |

Phases: `GREEN -> YELLOW -> ALL_RED -> GREEN(target)`. One approach is non-red at any time. The same class runs in the training environment and on the edge, so lost time is identical in training and deployment.

### 4.2 Policies (`select(Snapshot) -> approach`, decision every 5 s)
- `FixedTimePolicy(green=25 s)`: cycles N -> E -> S -> W.
- `ActuatedPolicy` (rule-based): scores approaches with the FYP-I priority formula; holds green during min green; **gaps out** an empty approach if another has a queue; otherwise switches only if the best score exceeds 1.25 x the current score.
- `RLPolicy`: PPO `predict(build_observation(snapshot), deterministic=True)`. Falls back to `ActuatedPolicy` if the model file is missing.

### 4.3 Legacy
`SignalController.decide(state)` (weights 0.4/0.4/0.2 from `config.py`) and `SignalPhaseManager` (green times per lane, `force_green`) remain for the FYP-I pipeline and the server's standalone demo cycle.

---

## 5. Reinforcement learning

### 5.1 Environment (`rl/traffic_env.py`, `sumo/`)
- **Simulator:** Eclipse SUMO 1.27.1 (`eclipse-sumo`, `libsumo` for training, `traci` for the GUI). Network generated by `sumo/build_network.py`: one signalised junction, four approaches N/E/S/W, **2 inbound + 2 outbound lanes each, 300 m arms, 13.89 m/s (50 km/h)**.
- **Camera model:** a lane-area detector covers the last **80 m** of every inbound lane (`DETECTION_ZONE_M`). `count` = vehicles in the zone, `queue` = halting vehicles in the zone.
- **Demand:** Poisson flows per approach, 60 % straight / 20 % left / 20 % right. Vehicle mix: car 65 % (4.5 m), motorcycle 22 % (2.2 m, max 16 m/s), truck 8 % (9 m), bus 5 % (11 m). Rates are re-drawn every 300 s with a log-normal random walk (sigma 0.12, clipped 0.6-1.6) and each episode scales every approach by U(0.8, 1.2).
- **Default (synthetic) demand profiles, veh/s for N, E, S, W** (`rl/demand.py`):

| Profile | N | E | S | W | Hours sampled |
|---|---|---|---|---|---|
| morning_rush | 0.30 | 0.08 | 0.10 | 0.11 | 07:00-10:00 |
| midday | 0.12 | 0.11 | 0.12 | 0.11 | 11:00-15:00 |
| evening_rush | 0.11 | 0.09 | 0.28 | 0.16 | 16:00-19:30 |
| night | 0.010 | 0.035 | 0.008 | 0.015 | 22:00-05:00 |

  These are plausible commuter patterns I chose; they are **not measured**. Measured profiles override them if `data/demand_profiles.json` exists.
- **Episode:** 1200 s of recorded time (240 decisions) after a 90 s unrecorded warm-up.
- **Observation (20 numbers, `rl/observation.py`):** per approach sqrt-scaled `count/20` and `queue/20` (8); one-hot of the approach holding green (4); green elapsed / 60 (1); in-clearance flag (1); seconds since each approach last had green / 120 (4); sin and cos of the hour of day (2). Count/queue come from the detection zone with **multiplicative Gaussian noise (sigma 0.10)** to imitate YOLO error. The last two groups come from the controller's own state and the clock, not from the camera. Exact per-vehicle waiting time is deliberately **not** observable.
- **Action:** `Discrete(4)`, "request green for approach i", executed through `PhaseExecutor`. Decision interval 5 s.
- **Reward (ground truth allowed):** `-mean over the 5 s step of  sum_i halted_i * (1 + 0.25 * min(since_green_i,120)/120)  /  (1 + 60 * sum of the profile's rates)`. Halting counts are read from SUMO for the whole approach edge.
- **Metrics (evaluation):** per-vehicle `waitingTime` from SUMO `tripinfo` for vehicles that departed after the warm-up (unfinished trips included), mean and 95th percentile; throughput = vehicles that reached their destination in the 1200 s window, scaled to vehicles/hour; max halting queue.

### 5.2 Training (`rl/train.py`, `rl/imitation.py`)
Final model produced by `python -m signal_iq.rl.train --timesteps 1500000` (all other arguments default):

| Item | Value |
|---|---|
| Algorithm | PPO, `MlpPolicy`, net_arch [128, 128] (SB3 2.8.0, PyTorch 2.11.0 CPU) |
| Warm start | 240 episodes (57,600 samples) of the rule-based controller; weighted cross-entropy (switch decisions x5) + value regression; **98.1 % action match (96.3 % on switch decisions)** |
| PPO settings (warm-start branch) | lr 3e-5, n_steps 1024, batch 2048, epochs 4, gamma 0.99, GAE 0.95, clip 0.1, entropy 0.001, seed 0 |
| Parallelism | 10 SUMO processes (`SubprocVecEnv`) |
| Steps | 1,505,280 timesteps (about 6,270 episodes of 240 steps) |
| Wall time | PPO phase 1,097 s (about 18 min) per the SB3 log; plus imitation data collection and validation runs |
| Checkpoint rule | Every 100,000 steps, score the policy on 6 validation episodes per profile (seeds 20,000+); keep only the best (score = mean of RL wait / rule-based wait). |
| Result of selection | Best score **0.989** at **500,000 steps** (1.0 = rule-based). Model saved at `models/rl_model.zip` (501 KB). |
| Reward trace | `ep_rew_mean` from -120 (10k steps) to about -145 (1.28M steps); 147 logged PPO iterations in `results/train_log.txt` |
| Hardware | Intel Core i5-12400F (6 cores/12 threads), 15.8 GB RAM, Windows 11. RTX 3060 (12 GB) present but unused (CPU PyTorch). |

Honest reading: the PPO fine-tuning after the warm start moved validation waiting time by about 1 % at best (0.989); the learned policy is essentially the behaviour-cloned rule-based policy plus small improvements. A **from-scratch** PPO run (no warm start) was trained earlier in this project and scored worse than the rule-based controller, notably at night; that run's log and results files were overwritten and I have no saved numbers for it, so I will not quote them.

### 5.3 Evaluation (`results/evaluation_latest.md`, `evaluation_20261006_040431.json`)
20 episodes per period, seeds 10,000-10,019 (disjoint from validation seeds), identical demand realisations and identical noisy observations for all three controllers. Average wait per vehicle (s):

| Period | Fixed-time (25 s) | Rule-based | RL (PPO) | RL vs fixed | RL vs rule-based |
|---|---|---|---|---|---|
| Morning rush | 99.4 | 38.0 | 38.3 | +62 % | -1 % |
| Midday | 37.4 | 21.0 | 20.5 | +45 % | +2 % |
| Evening rush | 98.4 | 67.0 | 67.4 | +31 % | -1 % |
| Night | 33.9 | 4.5 | 4.4 | +87 % | +2 % |

| Period | Fixed p95 | Rule p95 | RL p95 | Fixed veh/h | Rule veh/h | RL veh/h |
|---|---|---|---|---|---|---|
| Morning rush | 284 | 99 | 98 | 1728 | 2028 | 2019 |
| Midday | 86 | 55 | 56 | 1651 | 1680 | 1684 |
| Evening rush | 282 | 156 | 159 | 1939 | 2083 | 2079 |
| Night | 83 | 20 | 19 | 242 | 251 | 252 |

No statistical test or confidence intervals have been computed; differences between RL and rule-based are within noise.

---

## 6. Key configuration values (`config.py`)

| Constant | Value |
|---|---|
| `YOLO_MODEL_PATH` | `yolov8m.pt` |
| `YOLO_CONFIDENCE_THRESHOLD` / `YOLO_IOU_THRESHOLD` / `YOLO_DEVICE` | 0.40 / 0.45 / cpu |
| `DEFAULT_NUM_LANES`, `RL_NUM_LANES` | 4, 4 |
| `STOP_LINE_RATIO`, `MAX_VEHICLES_PER_LANE` | 0.85, 20 |
| `MIN_GREEN_TIME`, `MAX_GREEN_TIME`, `YELLOW_DURATION`, `ALL_RED_DURATION` | 10, 60, 3, 1 s |
| `WEIGHT_DENSITY`, `WEIGHT_QUEUE`, `WEIGHT_COUNT` | 0.4, 0.4, 0.2 |
| `EMERGENCY_*` | class `"emergency"`, conf 0.85, 3 frames, 30 s green |
| `RL_DECISION_INTERVAL`, `RL_EPISODE_SECONDS`, `RL_OBS_NOISE` | 5 s, 1200 s, 0.10 |
| `MAX_COUNT_NORM`, `DETECTION_ZONE_M`, `SUMO_WARMUP_S` | 20, 80 m, 90 s |
| `INTERSECTION_ID`, `SERVER_URL`, `EDGE_OFFLINE_AFTER` | `int-001`, `http://localhost:8000`, 5 s |
| `ARDUINO_BAUD` | 115200 |
| `API_HOST`, `API_PORT`, `API_WS_INTERVAL` | 0.0.0.0, 8000, 1.0 s |

---

## 7. Signal output and the Arduino

- Interface: `SignalOutput.apply(lights)`, `.read_back()`, `.close()`; `lights` is a tuple of `'G'`/`'Y'`/`'R'` for N, E, S, W. `SimulatedOutput` (dashboard only) and `ArduinoOutput` (USB serial) implement it. Chosen on the edge with `--output sim|arduino --port COMx`.
- **Serial protocol (ASCII lines, 115200 baud):**
  - PC -> board, every second (doubles as heartbeat): `L,GRRR\n` (desired light for N,E,S,W).
  - Board -> PC, on every command and every 500 ms: `S,GRRR,N\n` (lights actually shown; last field `N` normal, `F` fallback timer, `X` conflict fault).
- **Board-side safety (`signal_controller.ino`):** at most one approach non-red (conflicting command -> all red + flag `X`); green always ends with 3 s yellow; a new green only after every other approach has been red >= 1 s; no valid command for 5 s -> autonomous fixed cycle (15 s green + 3 s yellow + 1 s all-red per approach, flag `F`); resumes on the next valid command.
- **Wiring:** approach `i` uses pins `R = 2+3i`, `Y = 3+3i`, `G = 4+3i` (pins 2-13), 12 LEDs through 220-330 ohm resistors.
- **PC side:** auto-detects the port from the OS description (Arduino/CH340/USB serial), reconnects every 3 s, waits 2 s after opening (Uno resets), reports `connected`, `lights`, `fallback`, `fault`, `mismatch` (read-back differs from command).
- Verified: `parse_status` and `ArduinoOutput` against a fake serial port (4 tests). **Not verified:** compilation of the sketch, behaviour on a real Uno, timing on hardware.

---

## 8. Edge controller and central server

### 8.1 Edge loop (`EdgeController.step`, once per second)
1. `perception.observe()` -> counts, queues.
2. Apply the operator command from the previous server reply (each command id applied once).
3. If under operator `override`, keep requesting that approach; else if `ai` and `t mod 5 == 0`, build a `Snapshot` (counts, queues, holder, clearance flag, green elapsed, since-green, hour) and ask the policy.
4. `executor.tick(1 s, queues)`; `output.apply(lights)`; `perception.advance(lights)` (SUMO steps; video does nothing).
5. Build the report and POST it; if the server is down, keep running and retry every 5 s.

Operator commands: `force` (approach + duration, 10-120 s; auto-resume), `all_red` (hold until released), `auto` (release). Perception back-ends: `VideoPerception` (mode label `shadow`), `SumoPerception` (`simulation`, optional `sumo-gui`). Mode becomes `live` when the Arduino output is used. Clock: system time, or `--hour` to start at a chosen hour.

### 8.2 Report payload (edge -> server)
`intersection_id, ts, mode, perception, output, policy, control, phase, green_lane, signal_state{lane_i:{signal,remaining}}, lanes{lane_i:{count,queue,avg_wait,passed}}, decision{approach,keep,at,counts,queues}, decisions, hour, hardware, frames{lane_i: base64 JPEG}`.
`avg_wait` and `passed` are ground truth only in SUMO; for video, `avg_wait` is the time since that approach last had green while it has a queue (an estimate).

### 8.3 Server endpoints (`api/main.py`, FastAPI 0.136.0)

| Method + path | Purpose |
|---|---|
| `POST /analyze` | FYP-I: base64 frame -> detection, lane state, rule-based green times |
| `GET /signal` | Current signal state (edge state if an edge is online, else demo phase manager) |
| `POST /override` | Force a lane green (10-120 s); relayed to the edge if online |
| `POST /override/all-red` | Hold all-red (409 if no edge) |
| `POST /override/release` | Return control to the AI (409 if no edge) |
| `POST /edge/report` | Edge status in, pending command out |
| `GET /edge/{id}/frame/{lane}` | Latest annotated frame (JPEG, in memory) |
| `GET /intersections` | Online/mode/policy/control per reporting intersection |
| `GET /metrics` | Per-lane wait/throughput/queue; edge-based when online |
| `WS /ws/live` | `{timestamp, signal_state, lane_metrics, edge{...}}` every 1 s |
| `GET /health` | Status, uptime, version |

Edge counts as offline after 5 s without a report. CORS allows all origins; there is no authentication.

---

## 9. Dashboard (`frontend/`)

- Stack: React 19.2.5, TypeScript 4.9.5, create-react-app (react-scripts 5.0.1), Axios 1.15.2, lucide-react icons, custom CSS (`index.css`: dark theme, Fira fonts). Served at `http://localhost:3000`, talks to `http://localhost:8000` (hard-coded in `api/client.ts`).
- **Home (`pages/Dashboard.tsx`):** system-wide average wait, throughput, uptime cards; list of four intersections with live status for `int-001` (Autonomous / Manual Override / System Offline) and static entries for the other three.
- **Intersection detail (`pages/IntersectionDetail.tsx`):** control-state badge with policy name; mode banner (shadow / simulation / live) with input, output and local time; four camera tiles per approach (YOLO-annotated frames, SUMO detection-zone bars, or recorded video) with vehicles / stopped / wait; "Edge Decision" panel (controller, latest decision, decisions made, Arduino read-back); canvas digital twin (`components/AerialView.tsx`); signal phases per approach; preemption controls (force green 30 s per approach, all-red hold, resume AI).
- Not present: login, roles, analytics/heatmap/reports/settings screens, incident management, charts.
- Screenshots: none saved in the repo. I captured the pages in the in-app browser during development; fresh screenshots will be taken for Chapter 4.5.

---

## 10. Tests (run 2026-10-19: **41 passed in 5.1 s**; raw list in `benchmarks/pytest_full_verbose.txt`)

Added during report preparation (after approval): `test_detection_logic.py`, `test_policies_and_observation.py`, `test_integration.py` (16 + 4 tests). Earlier suite: 21 tests.

| File | Tests | What they check |
|---|---|---|
| `tests/test_phase_executor.py` | 7 | 20,000-step random fuzz (no conflicting lights, green only ends via yellow, no green straight after another's yellow), min green, clearance timing (3 s yellow, 1 s all-red), max-green handover and hold, preempt, all-red hold/release |
| `tests/test_arduino_output.py` | 4 | status parsing, command/read-back, fallback and mismatch flags, unplug handling (fake serial port) |
| `tests/test_perception.py` | 4 | stopped-vehicle matching: queue counted, flowing platoon not counted, one-to-one matching, new arrivals |
| `tests/test_detection_logic.py` | 5 | `LaneMapper` strips/centre rule/custom polygons; `StateExtractor` count, density cap, queue past the stop line |
| `tests/test_policies_and_observation.py` | 11 | rule-based formula (longest green to busiest lane, equal lanes, bad weights rejected); `FixedTimePolicy` cycling; `ActuatedPolicy` holds in min green, gaps out empty approach, keeps green if still busiest; observation shape/range/one-hot/sqrt scaling/time-of-day circle; demand-profile hour sampling (incl. across midnight) and JSON round trip |
| `tests/test_edge_and_api.py` | 4 | edge report shape; operator commands applied once (force, all-red, release); server relays override and streams edge state; all-red rejected when edge offline |
| `tests/test_integration.py` | 4 | detections -> lane map -> state -> policy -> PhaseExecutor (M1->M2->M5); **real YOLOv8n on a recorded clip frame** -> state; dashboard override -> server -> edge -> lights -> release (M7->M6->M5); edge keeps cycling with the server unreachable (M6 independent of M7) |
| `tests/test_sumo_env.py` | 2 | a 150 s SUMO episode runs and reports metrics; detection zone never reports more stopped than present |

Legacy scripts (`test_controller.py`, `test_pipeline.py`, `test_yolo.py`, `test_img/test_detection.py`) are ad-hoc scripts that print or save images, not assertions. Still untested: `RLPolicy` (needs the model file), `SumoPerception`, the frontend (`App.test.tsx` is the unchanged Create-React-App stub and would fail), any YOLO accuracy.

---

## 11. Dependencies actually installed (project venv unless noted)

Python 3.11.0; ultralytics 8.4.38; torch 2.11.0 (CPU), torchvision 0.26.0; stable-baselines3 2.8.0; gymnasium 1.2.3; numpy 2.4.4; opencv-python 4.13.0.92; fastapi 0.136.0; starlette 1.0.0; pydantic 2.13.1; uvicorn 0.44.0; websockets 16.0; requests 2.33.1; pyserial 3.5; pygame 2.6.1; eclipse-sumo / libsumo / traci / sumolib 1.27.1; pytest 9.0.3; httpx 0.28.1. Node v25.8.1, npm 11.11.1.
`requirements.txt` additionally lists `psycopg2-binary`, `redis`, `loguru`, `python-dotenv`, `tqdm`, `python-multipart`, `pytest-asyncio`; none are imported by project code.

Hardware used for development and training: Intel Core i5-12400F, 15.8 GB RAM, NVIDIA RTX 3060 12 GB (driver 610.88; unused by the CPU PyTorch build), Windows 11 Home.

---

## 12. Data and footage inventory

| Item | Location | Notes |
|---|---|---|
| 4 approach clips (N, E, S, W) | `videos/`, `frontend/public/videos/` | 1920x1080, 30 fps, 14-15 s each; used for the dashboard tiles and shadow-mode demo; **dummy per owner** |
| 2 Safe City YouTube captures + same 4 clips | `../sample vids_before dataset/` | 720p captures from the Islamabad Police channel (file names) |
| 6 still test images + outputs | `test_img/`, `test*_output.jpg` | FYP-I YOLO checks |
| Demand profiles | `data/` | **empty**; synthetic defaults used |
| Model | `models/rl_model.zip` | PPO, 501 KB |
| Results | `results/` | `evaluation_latest.md`, one timestamped `.md` + `.json`, `train_log.txt` (140 KB) |
| YOLO weights | repo root and `signal_iq/` | `yolov8m.pt`, `yolov8n.pt` (pretrained, unmodified) |

No labelled traffic dataset, no fine-tuning, no YOLO mAP/precision/recall result exists in the project.

---

## 13. Things that exist in the SRS but not in the code
See `srs_status_matrix.md`. Short list: PostgreSQL/Redis/Docker, login/JWT/roles/audit log, DeepSORT, speed estimation, Low/Medium/High density labels, weather/lighting adaptation, siren-light flicker and emergency-vehicle classes, LSTM rush-hour prediction, heatmaps, incident detection, analytics/reports/settings screens, PDF/CSV export, online learning, night free-pass mode, camera auto-reconnect, DQN.

## 14. Numbers I have not measured yet (candidates for Phase 3 benchmarks, if you agree)
YOLOv8n/YOLOv8m inference latency and FPS on this CPU; edge tick time with four feeds; RL decision latency; API response times; pytest coverage. YOLO mAP can only be reported as the vendor's published COCO figure unless you provide labelled footage.
