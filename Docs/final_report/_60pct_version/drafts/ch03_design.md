# Chapter 3: Design and Architecture

This chapter describes the conceptual architecture, the component responsibilities, the architecture pattern, the design models and the data design of Signal-IQ. The comparison with the architecture in the Software Requirements Specification (SRS) and further models are in Appendix B and Appendix C. The design is the system as built for the 60% milestone: the edge controller, safety layer, three decision policies, central server and dashboard are (Implemented); the Arduino signal controller and its LEDs are (Planned (FYP-II)), because the firmware and PC-side driver are written but tested only against a simulated serial port.

## 3.1 System Architecture Overview

Signal-IQ controls one four-way signalised junction. A computer at the junction, the **edge node**, measures traffic on four approaches (north, east, south, west), decides which approach receives green, makes that decision safe and drives the signal output. A separate **central server** receives a status report from the edge node once per second and passes it to a browser **dashboard**; operator commands travel back the same way. The reinforcement learning (RL) policy is trained offline in the Simulation of Urban MObility (SUMO) simulator and loaded from a model file.

In @fig:arch the edge node is the large central box with four blocks in fixed order: Perception, Policy, PhaseExecutor and SignalOutput. Cameras or recorded clips, the SUMO world and the model file are on the left; the central server, dashboard and operator are on the right. The Arduino Uno and its 12 LEDs are (Planned (FYP-II)); the caption states this because the figure does not mark it.

Figure [id=arch] file=diagrams/fig_architecture_conceptual.png width=14: Conceptual architecture of Signal-IQ: edge node, central server, dashboard, offline training and the Arduino signal controller (Planned (FYP-II))

### 3.1.1 Purpose

Every second the edge node obtains vehicle and stopped-vehicle counts per approach, from a YOLO (You Only Look Once) detector on clips or cameras (shadow mode) or from a SUMO detection zone (closed-loop mode). Every fifth second it builds a `Snapshot` and the active policy returns an approach number. `PhaseExecutor` grants the green only within the timing rules (minimum green 10 s, maximum green 60 s, yellow 3 s, all-red 1 s), for policies and operator commands alike, and the lights go to `SimulatedOutput` (Implemented) or `ArduinoOutput` (Planned (FYP-II)). The edge node posts a report to the server by HTTP each second; operator requests are stored by the server and returned in the reply, so the server never connects to the edge node. If the server is unreachable the edge node keeps controlling and retries every five seconds.

## 3.2 Component Responsibilities and Communication

@tbl:tech_sec lists each component with its responsibility, technology, communication and security mechanism. All links run on one development computer for the milestone, but each uses the protocol a distributed deployment would need.

Table [id=tech_sec]: Components, technologies, communication and security mechanisms
| Component | Responsibility and classes | Technology | Communication | Security mechanism |
|---|---|---|---|---|
| Perception (Implemented) | `VideoPerception` (YOLOv8, two frames about 0.3 s apart, `count_stopped`); `SumoPerception` (detection zone, ground-truth wait) | OpenCV 4.13.0.92; Ultralytics 8.4.38; SUMO 1.27.1 | In-process; `libsumo` or TraCI | Frames in memory only; no personal data |
| Policies (Implemented) | `FixedTimePolicy`, `ActuatedPolicy` (rule-based), `RLPolicy` (PPO, falls back to `ActuatedPolicy`) | Stable-Baselines3 2.8.0; PyTorch 2.11.0 (CPU) | In-process, every five seconds | Model read from local file; no integrity check |
| Safety layer (Implemented) | `PhaseExecutor`: timing and exclusivity rules; shared with training | Python standard library | In-process | Applies to all requests; 20,000-step random test |
| Edge loop and client (Implemented) | `EdgeController`; `ServerClient` posts to `/edge/report` (0.5 s time-out) | Python 3.11; requests 2.33.1 | HTTP POST, JSON, once per second | No listening port; plain HTTP |
| Signal output | `SimulatedOutput` (Implemented); `ArduinoOutput` sends `L,GRRR`, reads `S,GRRR,N` (Planned (FYP-II): fake serial port only) | pyserial 3.5 | USB serial, 115200 baud | None on the PC side |
| Arduino firmware (Planned (FYP-II)) | Final check: one non-red approach, yellow, 1 s all-red, fixed-time fallback after 5 s; not yet run on a board | Arduino Uno; C++ | USB serial | Conflict monitor and watchdog (Planned (FYP-II)) |
| Central server (Implemented) | `AppState`, Pydantic schemas, REST and `/ws/live`; relays commands | FastAPI 0.136.0; Uvicorn 0.44.0; Pydantic 2.13.1 | HTTP; WebSocket each second | Pydantic validation; **no authentication, open CORS, no HTTPS** (Future work) |
| Dashboard (Implemented) | React app: state, frames, phases; override, all-red and resume | React 19.2.5; TypeScript 4.9.5; Axios 1.15.2 | HTTP; WebSocket | **No login**; fixed `localhost:8000` |
| Offline training (Implemented) | `TrafficSignalEnv`, `SumoSim`, `DemandProfile`, training and evaluation scripts | SUMO 1.27.1; Gymnasium 1.2.3 | In-process; ten parallel SUMO processes | Local files only |
| Legacy path (Implemented) | FYP-I detector, `LaneMapper`, `StateExtractor`, `SignalController`, `SignalPhaseManager` for `/analyze` and a standalone demonstration cycle | As above | In the server process | As the server |

### 3.2.1 Technologies and Services

The server's open design is acceptable only because the milestone runs on one computer; JSON Web Token authentication, roles, HTTPS and an audit log from the SRS are (Future work). Existing protections are Pydantic validation, no personal data (only vehicle detections, no faces or plates) and rule enforcement in `PhaseExecutor`; the edge node accepts no inbound connections, and every command passes through `PhaseExecutor`.

## 3.3 Architecture Style / Pattern

Signal-IQ uses a **layered client-server architecture with an edge node**, with the policy behind a **swappable-policy (strategy) interface**. In @fig:layers the presentation layer (React) sits above the API layer (FastAPI server); a network boundary crossed only by HTTP separates it from the decision layer (`EdgeController`, policies, `PhaseExecutor`), which uses the perception and actuation layers only through interfaces. The server never calls the edge, and policies see only a `Snapshot`.

Figure [id=layers] file=diagrams/fig_architecture_layers.png width=13: Layered client-server architecture with the edge node: presentation, API, decision, perception and actuation layers

### 3.3.1 Pattern Justification and Component Interaction

The pattern gives four properties. **Swappability:** the three policies share `select(Snapshot)` and `Perception` and `SignalOutput` are abstract bases, so a command-line flag changes the policy and the final demonstration swaps simulated lights for LEDs. **Safety separation:** policies only request an approach and `PhaseExecutor` decides when switching is safe, so neither a poor learned choice nor a mistaken click skips yellow or all-red. **Testability:** each layer runs alone (random requests for `PhaseExecutor`, a fake perception and serial port for the edge loop, `TestClient` for the server). **Edge independence:** all control logic is on the edge node, which only reports upwards. Offline training reuses `PhaseExecutor`, `Snapshot` and `SumoSim`, so training and deployment share dynamics. The layering is not perfectly strict: `ActuatedPolicy` reuses the first-term `SignalController` scoring, and the server imports first-term detection modules for `/analyze`; Appendix B (@tbl:layer_map) maps layers to modules.

## 3.4 Design Models

The models cover the core workflows only. Section 3.4.1 gives the object-oriented models and Section 3.4.2 the data flow diagrams.

### 3.4.1 Design Models for Object Oriented Development Approach

**Class diagram.** @fig:class_a shows the edge node. `EdgeController` holds one policy, one `SignalOutput`, one `PhaseExecutor`, an optional `ServerClient` and a `Perception` (detailed in Appendix C, @fig:class_b), and passes a `Snapshot` to the policy. The three policies implement the `Policy` protocol (`select`, `reset`), and `RLPolicy` owns an `ActuatedPolicy` as fallback. `SignalOutput` is implemented by `SimulatedOutput` and `ArduinoOutput`, and `PhaseExecutor` owns the `Phase` enumeration.

Figure [id=class_a] file=diagrams/fig_class_diagram_a.png width=15: Class diagram of the edge node: EdgeController, perception, policies, PhaseExecutor and signal output

**Sequence diagram: one decision cycle.** @fig:seq_decision shows one tick. The edge loop (`EdgeController.step`) observes counts, applies any pending operator command and, under automatic control only when the tick is a multiple of five, builds a `Snapshot`, calls `select` and `request(approach)`. Every tick it then calls `tick(1 s, queues)`, applies the lights to the output, advances perception and posts the report; a failed post never stops the loop. The server replies with a pending command or none and pushes the update to the dashboard. The override path is in Appendix C (@fig:seq_override).

Figure [id=seq_decision] file=diagrams/fig_sequence_decision_cycle.png width=16: Sequence diagram of one decision cycle from perception to dashboard

**State machine: PhaseExecutor.** @fig:state_phase shows the phase of one intersection. GREEN becomes YELLOW when a different approach is requested and the green has run at least 10 s, or on operator preemption (no minimum), or on an all-red hold, or at the 60 s maximum when another approach has a queue (the longest-waiting is chosen); otherwise the green continues. YELLOW becomes ALL_RED after 3 s, and ALL_RED becomes GREEN after 1 s for the target (else the longest-waiting approach with a queue, else the previous holder), staying in ALL_RED while a hold is active until `release()`. A green never ends without yellow and all-red.

Figure [id=state_phase] file=diagrams/fig_state_phase.png width=14: State machine of PhaseExecutor with its timing guards (minimum green 10 s, maximum green 60 s, yellow 3 s, all-red 1 s)

### 3.4.2 Design Models for Procedural Approach

Data flow diagrams (DFDs) show data moving between external entities and stores; Appendix C (@tbl:dfd_table) lists all elements.

**Level 0.** @fig:dfd0 shows one process and five external entities: cameras or footage, the SUMO simulator, the dashboard and operator, the Arduino controller (Planned (FYP-II)) and the developer, who starts training and receives the model and results.

Figure [id=dfd0] file=diagrams/fig_dfd_0.png width=13: Data flow diagram level 0: Signal-IQ as a single process with its external entities

**Level 1.** @fig:dfd1 has six processes: 1.0 perceive traffic, 2.0 choose approach, 3.0 enforce safe phase, 4.0 drive signal output, 5.0 report and relay state, 6.0 train and evaluate. Counts flow from 1.0 to 2.0 and 3.0, the requested approach from 2.0 to 3.0 and lights from 3.0 to 4.0; 5.0 stores status in D4 and returns commands to 3.0, and 6.0 reads D2 and writes D1 and D3.

Figure [id=dfd1] file=diagrams/fig_dfd_1.png width=15: Data flow diagram level 1: the six main processes and four data stores

**Level 2.** @fig:dfd2 expands 3.0 into 3.1 apply operator command, 3.2 register request, 3.3 advance phase clock and 3.4 produce lights and signal state; its flows are exactly the external flows of 3.0, so the levels balance.

Figure [id=dfd2] file=diagrams/fig_dfd_2.png width=14: Data flow diagram level 2: decomposition of process 3.0 Enforce safe phase

## 3.5 Data Design

The junction has four approaches (`lane_0` to `lane_3`); per approach the edge node holds the vehicle count, stopped count and green holder in Python lists and small classes, and sends them as JSON to the server. Signal-IQ uses **no database**: the server keeps only the latest report, command and frame per intersection in memory, and a restart loses them until the next edge report. History and logging (SRS module M-19) are (Future work), and operator interventions go only to the Python log. @fig:datamodel shows how the `Snapshot`, `Decision`, `EdgeReport` and `Command` relate, and @tbl:datastores lists the stores and structures.

Figure [id=datamodel] file=diagrams/fig_data_model.png width=14: Data model of the main structures exchanged between perception, policy, safety layer, edge report and command

Table [id=datastores]: Data stores and main data structures
| Item | Stored as or defined in | Content and fields | Notes |
|---|---|---|---|
| RL model | `models/rl_model.zip` | Trained PPO networks | Written by training; read by `RLPolicy` |
| Demand profiles | `data/demand_profiles.json`; `rl/demand.py` | `name`, `rates`, `hour_start`, `hour_end` | File absent now; four default synthetic profiles used |
| Results and SUMO files | `results/`; `sumo/network/`; temporary route files; YOLO weights | Evaluation tables, logs, network XML, pretrained COCO weights | Temporary files deleted by `SumoSim.summary()` |
| Server state | `AppState` dictionaries | Latest report, command, JPEG frame per approach | Memory only |
| `Snapshot` | `rl/observation.py` | `counts`, `queues`, `green_approach`, `in_clearance`, `green_elapsed`, `since_green`, `hour`; `build_observation()` gives 20 values | Created every five seconds |
| `PhaseExecutor` state and lights | `controller/phase_executor.py` | `holder`, `phase`, timers; lights `G`, `Y`, `R`; `signal` and `remaining` per lane | Edge memory |
| Decision | `EdgeController.decision` | `approach`, `lane`, `keep`, `at`, `counts`, `queues` | Carried in the report |
| `EdgeReport` | `api/models.py` | Required: `intersection_id`, `ts`, `signal_state`, `lanes` (`count`, `queue`, `avg_wait`, `passed`); optional `frames`; also `mode`, `control`, `phase`, `decision`, `hardware` | Posted each second; extra fields accepted |
| Command | `AppState.issue()` | `id`, `type` (`force`, `all_red`, `auto`), `lane`, `duration` (10 to 120 s), `expires`, `issued` | Returned in the report reply; each id applied once |
