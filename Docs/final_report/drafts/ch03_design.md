# Chapter 3: Design and Architecture

This chapter describes the conceptual architecture, the component responsibilities, the architecture pattern, the design models and the data design of Signal-IQ. The comparison with the architecture in the Software Requirements Specification (SRS) and further models are in Appendix B and Appendix C. The design is the system as built at the end of the project. The edge controller, safety layer, policies, central server with its traffic log and the dashboard are (Implemented). The Arduino signal controller that the 60 % milestone planned is (Out of scope), because the final system is software-only.

## 3.1 System Architecture Overview

Signal-IQ controls four-way signalised junctions. A computer at each junction, the **edge node**, measures traffic on four approaches (north, east, south, west), decides which approach receives green, makes that decision safe and sets the lights. A separate **central server** receives a status report from every edge node once per second, stores a summary of it, and passes it to a browser **dashboard**; operator commands travel back the same way. The reinforcement learning (RL) policy is trained offline in the Simulation of Urban MObility (SUMO) simulator and loaded from a model file.

In @fig:arch the edge node is the large central box with four blocks in fixed order: Perception, Policy, PhaseExecutor and SignalOutput. Cameras or recorded clips, the SUMO world and the model file are on the left; the central server, dashboard and operator are on the right.

Figure [id=arch] file=diagrams/fig_architecture_conceptual.png width=12: Conceptual architecture of Signal-IQ: edge node, central server with traffic log, dashboard and offline training

### 3.1.1 Purpose

Every second the edge node obtains vehicle and stopped-vehicle counts per approach, from a YOLO (You Only Look Once) detector with tracking on clips or cameras (shadow mode) or from a SUMO detection zone (closed-loop mode). Every fifth second it builds a `Snapshot` and the active policy returns an approach number. `PhaseExecutor` grants the green only within the timing rules (minimum green 10 s, maximum green 60 s, yellow 3 s, all-red 1 s), for policies, operator commands and emergency priority alike, and the lights go to `SimulatedOutput`, which the dashboard and SUMO read. The edge node posts a report to the server by HTTP each second; operator requests and new lane regions are stored by the server and returned in the reply, so the server never connects to the edge node. If the server is unreachable the edge node keeps controlling and retries every five seconds.

## 3.2 Component Responsibilities and Communication

@tbl:tech_sec lists each component with its responsibility, technology, communication and security mechanism. All links run on one development computer, but each uses the protocol a distributed deployment would need.

Table [id=tech_sec]: Components, technologies, communication and security mechanisms
| Component | Responsibility and classes | Technology | Communication | Security mechanism |
|---|---|---|---|---|
| Perception (Implemented) | `VideoPerception` (fine-tuned YOLOv8n, ByteTrack, `split_stopped`, lane regions); `SumoPerception` (detection zone, scene, ambulance insertion) | OpenCV 4.13.0.92; Ultralytics 8.4.38; SUMO 1.27.1 | In-process; `libsumo` or TraCI | Frames in memory only; no personal data |
| Policies (Implemented) | `FixedTimePolicy`, `ActuatedPolicy` (rule-based), `RLPolicy` (PPO or DQN, falls back to `ActuatedPolicy`) | Stable-Baselines3 2.8.0; PyTorch 2.11.0 | In-process, every five seconds | Model read from a local file |
| Safety layer (Implemented) | `PhaseExecutor`: timing and exclusivity rules; shared with training | Python standard library | In-process | Applies to every request; 20,000-step random test |
| Edge loop and client (Implemented) | `EdgeController` (control states, emergency priority, events); `ServerClient` posts to `/edge/report` (0.5 s time-out) | Python 3.11; requests 2.33.1 | HTTP POST, JSON, once per second | No listening port; plain HTTP |
| Central server (Implemented) | `AppState`, Pydantic schemas, REST and per-junction `/ws/live`; `UserStore`; `TrafficLog`; `RuntimeSettings`; `LaneRegionStore`; alerts; PDF report | FastAPI 0.136.0; Uvicorn 0.44.0; SQLite; Matplotlib | HTTP; WebSocket each second | Signed tokens and roles on commands and history; validation; CORS open; no HTTPS |
| Dashboard (Implemented) | React app: sign-in, home, intersection detail, live junction, analytics, settings | React 19.2.5; TypeScript 4.9.5; Axios 1.15.2 | HTTP; WebSocket | Token kept in browser local storage; controls hidden by role |
| Offline training (Implemented) | `TrafficSignalEnv`, `SumoSim`, `DemandProfile`, training, evaluation, model registry, detector fine-tuning | SUMO 1.27.1; Gymnasium 1.2.3; Ultralytics | In-process; parallel SUMO processes | Local files only |
| Legacy path (Implemented) | FYP-I detector, `LaneMapper`, `StateExtractor`, `SignalController` for `/analyze` and a standalone demonstration cycle | As above | In the server process | As the server |

### 3.2.1 Technologies and Services

Passwords are stored as salted PBKDF2-SHA256 hashes and a sign-in returns a token signed with HMAC-SHA256 that expires after 12 hours. Operator commands, history, lane regions, settings and accounts check the token and the role; the live-state endpoints, frames and the edge report are still open, which is acceptable only because the system runs on one computer (Section 2.7.4). No personal data is processed (only vehicle detections, no faces or plates), the edge node accepts no inbound connections, and every command passes through `PhaseExecutor`.

## 3.3 Architecture Style / Pattern

Signal-IQ uses a **layered client-server architecture with an edge node**, with the policy behind a **swappable-policy (strategy) interface**. In @fig:layers the presentation layer (React) sits above the API layer (FastAPI server); a network boundary crossed only by HTTP separates it from the decision layer (`EdgeController`, policies, `PhaseExecutor`), which uses the perception and actuation layers only through interfaces. The server never calls the edge, and policies see only a `Snapshot`.

Figure [id=layers] file=diagrams/fig_architecture_layers.png width=11: Layered client-server architecture with the edge node: presentation, API, decision, perception and actuation layers

### 3.3.1 Pattern Justification and Component Interaction

The pattern gives four properties. **Swappability:** the policies share `select(Snapshot)` and `Perception` and `SignalOutput` are abstract bases, so a command-line flag changes the policy (PPO, DQN, rule-based or fixed-time) or the perception (video or SUMO). **Safety separation:** policies only request an approach and `PhaseExecutor` decides when switching is safe, so neither a poor learned choice, a mistaken click nor an emergency request skips yellow or all-red. **Testability:** each layer runs alone (random requests for `PhaseExecutor`, a scripted perception for the edge loop, `TestClient` for the server). **Edge independence:** all control logic is on the edge node, which only reports upwards; the server adds storage and the user interface but is never needed for safe operation. Offline training reuses `PhaseExecutor`, `Snapshot` and `SumoSim`, so training and deployment share dynamics. The layering is not perfectly strict: `ActuatedPolicy` reuses the first-term `SignalController` scoring, and the server imports first-term detection modules for `/analyze`; Appendix B (@tbl:layer_map) maps layers to modules.

## 3.4 Design Models

The models cover the core workflows only. Section 3.4.1 gives the object-oriented models and Section 3.4.2 the data flow diagrams.

### 3.4.1 Design Models for Object Oriented Development Approach

**Class diagram.** @fig:class_a shows the edge node. `EdgeController` holds one policy, one `SignalOutput`, one `PhaseExecutor`, an optional `ServerClient` and a `Perception` (detailed in Appendix C, @fig:class_b), and passes a `Snapshot` to the policy. The policies implement the `Policy` protocol (`select`, `reset`), and `RLPolicy` owns an `ActuatedPolicy` as fallback. `PhaseExecutor` owns the `Phase` enumeration. The diagram also shows `ArduinoOutput`, which remains in the code but is not used (Out of scope).

Figure [id=class_a] file=diagrams/fig_class_diagram_a.png width=11.5: Class diagram of the edge node: EdgeController, perception, policies, PhaseExecutor and signal output

**Sequence diagram: one decision cycle.** @fig:seq_decision shows one tick. The edge loop (`EdgeController.step`) observes counts, applies any pending operator command and, under automatic control only when the tick is a multiple of five, builds a `Snapshot`, calls `select` and `request(approach)`. Every tick it then calls `tick(1 s, queues)`, applies the lights to the output, advances perception and posts the report; a failed post never stops the loop. The server replies with a pending command or none, stores a sample every 5 s and pushes the update to the dashboard. The override path is in Appendix C (@fig:seq_override).

Figure [id=seq_decision] file=diagrams/fig_sequence_decision_cycle.png width=12: Sequence diagram of one decision cycle from perception to dashboard

**State machine: PhaseExecutor.** @fig:state_phase shows the phase of one intersection. GREEN becomes YELLOW when a different approach is requested and the green has run at least 10 s, or on preemption by an operator or an emergency vehicle (no minimum), or on an all-red hold, or at the 60 s maximum when another approach has a queue (the longest-waiting is chosen); otherwise the green continues. YELLOW becomes ALL_RED after 3 s, and ALL_RED becomes GREEN after 1 s for the target (else the longest-waiting approach with a queue, else the previous holder), staying in ALL_RED while a hold is active until `release()`. A green never ends without yellow and all-red.

Figure [id=state_phase] file=diagrams/fig_state_phase.png width=11: State machine of PhaseExecutor with its timing guards (minimum green 10 s, maximum green 60 s, yellow 3 s, all-red 1 s)

### 3.4.2 Design Models for Procedural Approach

Data flow diagrams (DFDs) show data moving between external entities and stores; Appendix C (@tbl:dfd_table) lists all elements.

**Level 0.** @fig:dfd0 shows one process and its external entities: cameras or footage, the SUMO simulator, the dashboard users and the developer, who starts training and receives the model and results.

Figure [id=dfd0] file=diagrams/fig_dfd_0.png width=11: Data flow diagram level 0: Signal-IQ as a single process with its external entities

**Level 1.** @fig:dfd1 has six processes: 1.0 perceive traffic, 2.0 choose approach, 3.0 enforce safe phase, 4.0 drive signal output, 5.0 report and relay state, 6.0 train and evaluate. Counts flow from 1.0 to 2.0 and 3.0, the requested approach from 2.0 to 3.0 and lights from 3.0 to 4.0; 5.0 stores status in D4 and returns commands to 3.0, and 6.0 reads D2 and writes D1 and D3.

Figure [id=dfd1] file=diagrams/fig_dfd_1.png width=11: Data flow diagram level 1: the six main processes and four data stores

**Level 2.** @fig:dfd2 expands 3.0 into 3.1 apply operator command, 3.2 register request, 3.3 advance phase clock and 3.4 produce lights and signal state; its flows are exactly the external flows of 3.0, so the levels balance.

Figure [id=dfd2] file=diagrams/fig_dfd_2.png width=11.5: Data flow diagram level 2: decomposition of process 3.0 Enforce safe phase

## 3.5 Data Design

The junction has four approaches (`lane_0` to `lane_3`); per approach the edge node holds the vehicle count, stopped count, per-lane counts and green holder in Python lists and small classes, and sends them as JSON to the server. The server keeps the latest report, command and frames per junction in memory and writes history to one **SQLite** database with three tables (@tbl:db_tables): a sample per approach every 5 s, every policy decision, and every event (operator commands with the user, emergencies, alerts, edges going online or offline). Small JSON files hold the accounts, the administrator's settings and the lane regions. @fig:datamodel shows how the `Snapshot`, `Decision`, `EdgeReport` and `Command` relate, and @tbl:datastores lists the other stores and structures.

Figure [id=datamodel] file=diagrams/fig_data_model.png width=11.5: Data model of the main structures exchanged between perception, policy, safety layer, edge report, command and traffic log

Table [id=db_tables]: Tables of the SQLite traffic log
| Table | Columns | Written |
|---|---|---|
| samples | ts, intersection_id, lane, count, queue, avg_wait, signal, density, control, policy | Every 5 s per approach |
| decisions | ts, intersection_id, approach, keep, policy | Every policy decision |
| events | id, ts, intersection_id, kind, lane, detail, user | Each command, emergency, alert and status change |

The samples feed the analytics charts, the trend arrows, the congestion heatmap (mean stopped vehicles by approach and hour of day) and the exports; indexes on junction and time keep these queries in the millisecond range (Section 2.7.3).

Table [id=datastores]: Other data stores and main data structures
| Item | Stored as or defined in | Content and fields | Notes |
|---|---|---|---|
| Models | `models/rl_model.zip`, `rl_dqn.zip`, `yolov8n_bmd45.pt`; `models/checkpoints/` | PPO and DQN networks; fine-tuned detector; last three agent checkpoints | Registry allows rollback |
| Accounts, settings, lanes | `data/users.json`, `settings.json`, `lane_regions.json` | Hashed passwords and roles; alert thresholds; lane polygons per camera with a version | Not in Git |
| Demand profiles | `rl/demand.py`; `data/islamabad_profiles.json` | `name`, `rates`, `hour_start`, `hour_end`, optional vehicle mix | Four synthetic, three Islamabad-style |
| `Snapshot` | `rl/observation.py` | `counts`, `queues`, `green_approach`, `in_clearance`, `green_elapsed`, `since_green`, `hour`; 20 values | Created every five seconds |
| `EdgeReport` | `api/models.py` | `intersection_id`, `ts`, `signal_state`, `lanes`; optional frames, scene, decision, emergency, events | Posted each second |
| Command | `AppState.issue()` | `id`, `type`, `lane`, `duration`, `expires`, `issued` | Returned in the report reply; each id applied once |
