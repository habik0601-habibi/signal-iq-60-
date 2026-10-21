# Chapter 3: Design and Architecture

This chapter explains how Signal-IQ is put together. It starts with the conceptual architecture, which shows the major parts of the system, what each part does and how the parts talk to each other. It then names the architecture pattern used inside the software and justifies the choice. The design models follow: an activity diagram, a class diagram, a sequence diagram and a state machine for the object-oriented view, and three levels of data flow diagram for the procedural view. The chapter ends with the data design, including the data stores and the message formats exchanged between the edge computer and the central server. Additional models and the comparison with the architecture written in the Software Requirements Specification (SRS) are given in Appendix B and Appendix C.

The design describes the system as built for the 60% milestone. The edge controller, the safety layer, the three decision policies, the central server and the dashboard are (Implemented). The Arduino signal controller and its LEDs are (Planned (FYP-II)): the firmware and the PC-side driver are written, but they have only been tested against a simulated serial port.

## 3.1 System Architecture Overview

Signal-IQ controls one four-way signalised junction. A computer placed at the junction, called the **edge node**, measures the traffic on four approaches (north, east, south and west), decides which approach should receive green, makes that decision safe, and shows the result on the signal output. A separate **central server** receives a status report from the edge node once per second and passes it to a browser **dashboard**. The operator can send commands back through the same path. The reinforcement learning (RL) policy that the edge node uses is trained offline in the Simulation of Urban MObility (SUMO) traffic simulator and is loaded from a model file.

@fig:arch gives the conceptual view. The edge node is the large box in the centre. Its four internal blocks run in a fixed order: Perception, Policy, PhaseExecutor and SignalOutput. The sources on the left are the four cameras or recorded clips, the SUMO world (used instead of cameras for closed-loop tests) and the model file `rl_model.zip` that offline training saves. On the right are the central server, the React dashboard and the traffic operator. The dashed arrow from the server to the Policy area is the operator command that travels back in the reply to each status report. The Arduino Uno and its 12 LEDs below the edge node are connected by USB serial; they are (Planned (FYP-II)) and the figure does not mark this visually, so the caption does.

Figure [id=arch] file=diagrams/fig_architecture_conceptual.png width=14: Conceptual architecture of Signal-IQ: edge node, central server, dashboard, offline training and the Arduino signal controller (Planned (FYP-II))

### 3.1.1 Purpose

The purpose of the conceptual view is to show, at one glance, where each function lives, which technology it uses and how data and control move between the parts. The end-to-end flow in the implemented system is as follows.

1. **Perception.** Every second the edge node obtains, for each approach, the number of vehicles and the number of stopped vehicles. In shadow mode this comes from a YOLO (You Only Look Once) object detector run on recorded clips or camera streams (`VideoPerception`). In closed-loop mode it comes from the SUMO simulator, whose detection zone imitates a camera view (`SumoPerception`).
2. **Policy.** Every fifth second the edge node builds a `Snapshot` of what the policy is allowed to know and asks the active policy (`RLPolicy`, `ActuatedPolicy` or `FixedTimePolicy`) which approach should have green. The policy returns only an approach number.
3. **Safety layer.** `PhaseExecutor` receives that number as a request. It grants the green only when the timing rules allow it: minimum green 10 s, maximum green 60 s, yellow 3 s and all-red 1 s. Policies and operator commands both go through this one class.
4. **Signal output.** The resulting lights (`G`, `Y` or `R` per approach) are given to a `SignalOutput`. `SimulatedOutput` keeps the lights for the dashboard (Implemented). `ArduinoOutput` sends them over USB serial to the Arduino, which drives the LEDs (Planned (FYP-II)).
5. **Report.** The edge node posts a status report to the central server over HTTP once per second. The server keeps the latest report in memory and pushes the live state to every connected dashboard over a WebSocket.
6. **Operator commands.** When the operator forces a green, holds all-red or resumes automatic control, the dashboard sends the request to the server. The server stores it and returns it in the reply to the next edge report, so the server never has to open a connection to the edge node. The edge node applies the command through the same `PhaseExecutor`.
7. **Offline training.** The policy is trained and evaluated in SUMO by separate scripts. They save the model file and the results files. They do not run while the junction is being controlled.

The edge node does not depend on the server. If the server cannot be reached, the edge node keeps perceiving, deciding and driving the output, and retries the server every five seconds.

## 3.2 Component Responsibilities and Communication

Each component below is listed with its responsibility, the real class or module that implements it and the way it communicates.

- **Perception (`Perception`, `VideoPerception`, `SumoPerception`).** Produces per-approach `counts` and `queues`. `VideoPerception` reads four `FrameSource` objects, runs `VehicleDetector` (YOLOv8) and uses `count_stopped` to match boxes between two frames about 0.3 s apart. `SumoPerception` reads the detection zone from `SumoSim`. It also supplies annotated frames and, in SUMO, ground-truth waiting time for the dashboard. Communication: in-process calls from `EdgeController`; SUMO is reached through the `libsumo` library (in-process) or through the Traffic Control Interface (TraCI) when the graphical SUMO view is used. (Implemented)
- **Policies (`FixedTimePolicy`, `ActuatedPolicy`, `RLPolicy`).** Each offers `select(Snapshot)` and returns the approach to serve. `ActuatedPolicy` is the rule-based controller; `RLPolicy` runs the trained Proximal Policy Optimisation (PPO) network and falls back to `ActuatedPolicy` if the model file is missing or cannot be loaded at start-up. Communication: in-process call every five seconds. (Implemented)
- **Safety layer (`PhaseExecutor`).** A time-stepped state machine that accepts requests (`request`, `preempt`, `hold_all_red`, `release`), advances with `tick` and returns the lights. It never shows two non-red approaches. The training environment uses the same class, so training and deployment share identical lost time. Communication: in-process. (Implemented)
- **Edge orchestrator (`EdgeController`, `Clock`).** Runs the one-second loop, applies operator commands once each, builds the `Snapshot` and the status report. Communication: in-process calls to the components above; HTTP to the server through `ServerClient`. (Implemented)
- **Server client (`ServerClient`).** Posts the report to `/edge/report` with a 0.5 s time-out and returns the command found in the reply. After a failure it waits five seconds before trying again. Communication: HTTP and JavaScript Object Notation (JSON). (Implemented)
- **Signal output (`SignalOutput`, `SimulatedOutput`, `ArduinoOutput`).** One interface with two implementations. `ArduinoOutput` writes `L,GRRR` lines and parses `S,GRRR,N` status lines, finds the port automatically and reconnects every three seconds. Communication: in-process for `SimulatedOutput`; USB serial at 115200 baud for `ArduinoOutput`. `SimulatedOutput` is (Implemented); the `ArduinoOutput` driver is (Planned (FYP-II)) because it has only been tested against a fake serial port.
- **Arduino firmware (`signal_controller.ino`).** Final safety check on the board: at most one approach non-red, yellow after every green, one second of all-red before a new green, and a fixed-time cycle if no command arrives for five seconds. Communication: USB serial. (Planned (FYP-II): written but not compiled or run on a board)
- **Central server (FastAPI application, `AppState`, Pydantic schemas).** Stores the latest report, command and frame per intersection in memory, exposes the REST (Representational State Transfer) endpoints and the `/ws/live` WebSocket, and relays operator commands. Communication: HTTP and WebSocket. (Implemented)
- **Dashboard (React application: `Dashboard`, `IntersectionDetail`, `AerialView`, `api/client.ts`).** Shows state, decisions, frames and signal phases, and sends override, all-red and resume requests. Communication: HTTP through Axios, a three-second poll on the home page, and the WebSocket on the intersection page. (Implemented)
- **Offline training (`TrafficSignalEnv`, `SumoSim`, `DemandProfile`, training and evaluation scripts).** Builds the SUMO world, trains and validates the agent and writes the model and results. Communication: in-process calls to SUMO; ten parallel SUMO processes during training. (Implemented)
- **Legacy analysis path (`VehicleDetector`, `LaneMapper`, `StateExtractor`, `SignalController`, `SignalPhaseManager`).** The first-term (FYP-I) pipeline remains for `/analyze` and for a standalone demonstration cycle that the server runs when no edge node is online. (Implemented)

@tbl:links summarises the communication links. All links are inside one development computer for the milestone demonstration, but each link already uses the protocol that a distributed deployment would need.

Table [id=links]: Communication links in Signal-IQ
| Link | Protocol and rate | Content | Direction |
|---|---|---|---|
| EdgeController to its components | In-process method calls, every second | counts, queues, request, lights | Edge only |
| Edge to central server | HTTP POST `/edge/report`, once per second, 0.5 s time-out | Status report in JSON | Edge to server |
| Central server to edge | Reply body of the same POST | Pending operator command or none | Server to edge |
| Server to dashboard | WebSocket `/ws/live`, once per second | Signal state, lane metrics, edge status | Server to browser |
| Dashboard to server | HTTP (Axios): `/override`, `/override/all-red`, `/override/release`, `/metrics`, `/intersections` | Operator requests; status | Browser to server |
| Server to dashboard (frames) | HTTP GET `/edge/{id}/frame/{lane}` | Latest annotated JPEG per approach | Server to browser |
| Edge to Arduino (Planned (FYP-II)) | USB serial, 115200 baud, line `L,GRRR` once per second | Desired light per approach | PC to board |
| Arduino to edge (Planned (FYP-II)) | USB serial, line `S,GRRR,N` on every command and every 500 ms | Lights shown and a flag N, F or X | Board to PC |
| Edge to SUMO | `libsumo` (in-process) or TraCI | Lights in; counts, stopped vehicles out | Both |

### 3.2.1 Technologies and Services

@tbl:tech_sec lists the technology and the security mechanism of each component. The security column is stated as it is: the server has no authentication yet, uses plain HTTP and allows requests from any origin. The protections that do exist are input validation with Pydantic, the absence of personal data and the rule enforcement inside `PhaseExecutor`. The conflict monitor in the Arduino firmware is a further safety mechanism but it is (Planned (FYP-II)) until it has been run on a board.

Table [id=tech_sec]: Technologies, components and security mechanisms
| Component | Description | Technology | Security mechanism |
|---|---|---|---|
| Edge controller | Perception, policy call, safety layer, output and reporting loop (Implemented) | Python 3.11, OpenCV 4.13.0.92, Ultralytics 8.4.38 (YOLOv8), Stable-Baselines3 2.8.0 (PyTorch 2.11.0, CPU) | No listening port (it only makes outbound HTTP calls); video frames are processed in memory and not stored; no personal data stored |
| Safety layer | `PhaseExecutor` timing and exclusivity rules (Implemented) | Python standard library | Minimum green, maximum green, yellow and all-red enforced for every request, including operator commands; checked by a 20,000-step random test |
| Central server | REST and WebSocket service holding the latest state (Implemented) | FastAPI 0.136.0, Uvicorn 0.44.0, Pydantic 2.13.1, WebSockets 16.0 | Pydantic validation of every POST body (lane identifier pattern, duration 10 to 120 s, edge report schema); **no authentication or roles; open CORS (any origin); plain HTTP, no HTTPS** (Future work) |
| Dashboard | Operator interface in the browser (Implemented) | React 19.2.5, TypeScript 4.9.5, Axios 1.15.2, HTML canvas | **No login**; server address fixed to `localhost:8000` in the client; no personal data displayed |
| Signal output | Simulated lights, or lights on LEDs through the Arduino (simulated: Implemented; Arduino: Planned (FYP-II)) | pyserial 3.5; Arduino Uno firmware in C++ | Firmware conflict monitor, enforced yellow and all-red, and watchdog fallback timer (Planned (FYP-II), not yet run on a board) |
| Simulation and training | Traffic world for training, evaluation and closed-loop demonstration (Implemented) | Eclipse SUMO 1.27.1 with libsumo and TraCI, Gymnasium 1.2.3 | Local files only; SUMO route and trip files are temporary files in the system temporary folder |
| Data storage | Model, results and in-memory server state (Implemented) | Files on disk; Python dictionaries in server memory | No database; no personal data; latest annotated frame per approach kept in memory only |

Three points are worth stating about this table. First, the server's open design is acceptable only because the milestone runs on one computer; the Software Requirements Specification asked for JSON Web Token authentication, role-based access, HTTPS and an audit log, and all of them are (Future work). Second, the edge node is not reachable from the network, so an attacker would have to compromise the server or the dashboard to inject a command, and any command still passes through `PhaseExecutor`. Third, the system processes only vehicle detections; it does not detect faces or number plates. Appendix B compares this architecture with the one proposed in the SRS.

## 3.3 Architecture Style / Pattern

Signal-IQ uses a **layered client-server architecture with an edge node**, and the decision policy is behind a **swappable-policy (strategy) interface**. The system has two kinds of client. The edge node is a client of the central server: it pushes its status and receives commands. The dashboard is also a client of the central server: it reads the live state and sends requests. The server never opens a connection to either client.

Inside the edge node the software is arranged in layers, as shown in @fig:layers. The presentation layer (React) sits on top. Below it is the API layer (the FastAPI central server). A network boundary, crossed only by HTTP, separates it from the decision layer on the edge node. The decision layer holds `EdgeController`, the policies and `PhaseExecutor`. It uses two lower layers only through interfaces: the perception layer (`Perception`) and the actuation layer (`SignalOutput`). A note in the figure repeats the two rules that matter most: the server never calls the edge, and policies see only a `Snapshot`, never YOLO or SUMO objects.

Figure [id=layers] file=diagrams/fig_architecture_layers.png width=13: Layered client-server architecture with the edge node: presentation, API, decision, perception and actuation layers

### 3.3.1 Pattern Justification and Component Interaction

The pattern was chosen because the project had to satisfy four properties at the same time.

1. **Swappable policies and outputs.** The project compares three controllers (fixed-time, rule-based, RL) on identical conditions, and the final demonstration replaces the simulated lights with real LEDs. Because `FixedTimePolicy`, `ActuatedPolicy` and `RLPolicy` all offer `select(Snapshot)`, the edge loop does not change when the policy changes; the policy is chosen by a command-line flag. In the same way `SimulatedOutput` and `ArduinoOutput` both implement `SignalOutput`, and `VideoPerception` and `SumoPerception` both implement `Perception`. The policy interface is a convention shared by three classes; `Perception` and `SignalOutput` are abstract base classes.
2. **Safety separation.** A learned policy can make poor choices, so no policy may switch a light. Policies only request an approach, and `PhaseExecutor` decides when the switch is safe. Operator commands use the same path, so a mistaken click cannot skip yellow or all-red. This keeps the safety rules in one small class that can be tested exhaustively, instead of spreading them across the policies, the server and the output.
3. **Testability.** Each layer can be run without the layers above and below it. `PhaseExecutor` is tested with random requests and no I/O. The edge loop is tested with a fake perception and a fake serial port. The server is tested in process with FastAPI's `TestClient`. SUMO can replace the camera, so the whole decision chain can be run and evaluated without cameras.
4. **Independence of the edge from the server.** A junction must keep working if the network or the server fails. The edge node therefore holds all the control logic and only reports upwards. A failed report is dropped and retried after five seconds; control continues. The dashboard and the server are monitoring and command channels, not part of the control loop.

The allowed dependency direction follows the layers. The presentation layer depends only on the API layer, through HTTP and WebSocket. The edge node depends on the server only through the `/edge/report` call made by `ServerClient`; the server contains no import from the `edge`, `rl` or `outputs` packages. The decision layer depends on `Perception` and `SignalOutput` as interfaces, and on the policy classes and `PhaseExecutor`. The perception and actuation layers depend on nothing above them. Offline training reuses `PhaseExecutor`, `Snapshot`, `build_observation` and `SumoSim`, which is why training and deployment see the same dynamics. Appendix B (@tbl:layer_map) maps every layer to its modules. The layering is not perfectly strict in the code: for example, `ActuatedPolicy` reuses the scoring function of the first-term `SignalController`, and the server still imports the first-term detection modules for `/analyze`. These cross-links are noted in Appendix B.

## 3.4 Design Models

The models below describe the core workflows only: the edge decision loop, the object structure, the decision cycle across components, and the signal state machine. Trivial operations such as reading a status page are not modelled. The system is object-oriented, so Section 3.4.1 gives the object-oriented models. Section 3.4.2 adds data flow diagrams as the procedural view, because the system is also a pipeline in which data is transformed step by step. Further models are in Appendix C.

### 3.4.1 Design Models for Object Oriented Development Approach

**Activity diagram: edge decision loop.** The activity diagram in @fig:act_decision shows what the edge node does in one tick of the one-second loop (`EdgeController.step` and `EdgeController.run`). Its purpose is to make the order of operations and the two main decisions visible. The loop starts by observing counts and queues, then applies any pending operator command. A first decision checks the control state: under operator override the loop keeps requesting the override approach; under automatic control it checks whether the tick number is a multiple of five, and only then builds a `Snapshot`, calls the policy and records the decision. The loop then advances `PhaseExecutor` by one second, applies the lights to the output, advances perception (SUMO takes one step; video does nothing), builds the report and posts it to the server. The loop ends the tick by waiting until the next second. A failed post does not stop the loop. To read the diagram, follow the control flow from the initial node and treat each diamond as one of the checks above.

Figure [id=act_decision] file=diagrams/fig_activity_decision.png width=12: Activity diagram of the edge decision loop, one tick per second

**Class diagram.** The class diagram in @fig:class_a shows the core of the edge node. Its purpose is to show the main classes, the interface the policies share and the ownership between the classes. `EdgeController` is the central class: it holds one policy, one `SignalOutput` and one `PhaseExecutor`, an optional `ServerClient` (multiplicity 0..1) and a `Perception`, which is drawn as a placeholder box because its classes are in Appendix C. It uses `Snapshot` to pass information to the policy. `Policy` is drawn as a protocol with `select(s)` and `reset()`; `FixedTimePolicy`, `ActuatedPolicy` and `RLPolicy` implement it, and `RLPolicy` owns an `ActuatedPolicy` that it falls back to. `SignalOutput` is abstract and is implemented by `SimulatedOutput` and `ArduinoOutput`. `PhaseExecutor` owns the `Phase` enumeration (GREEN, YELLOW, ALL_RED) and lists its safe timing values as attributes. In the legend, a filled diamond means owns, a dashed arrow means uses and a hollow triangle means implements. To read the diagram, start at `EdgeController` and follow the lines outwards. The perception classes with the training environment, and the server with the first-term classes, are drawn in Appendix C (@fig:class_b and @fig:class_c) to keep this diagram readable.

Figure [id=class_a] file=diagrams/fig_class_diagram_a.png width=15: Class diagram of the edge node: EdgeController, perception, policies, PhaseExecutor and signal output

**Sequence diagram: one decision cycle.** @fig:seq_decision shows the messages exchanged during one tick. The lifelines are `EdgeController`, `Perception`, `Policy`, `PhaseExecutor` and `SignalOutput`, grouped in the edge node, and `Server` and `Dashboard`, grouped as the central side. The controller calls `observe()` and receives counts and queues, then applies any pending operator command. The optional block, guarded by "control = ai and t mod 5 = 0", contains the snapshot, `select`, the returned approach and `request(approach)`. Outside the block, every tick calls `tick(1 s, queues)`, reads `lights()`, calls `apply(lights)` on the output and `advance(lights)` on perception. The controller then posts the report to the server, which answers with a pending command or none, and the server pushes the update to the dashboard over the WebSocket. The diagram shows the automatic path; the override path is in Appendix C (@fig:seq_override).

Figure [id=seq_decision] file=diagrams/fig_sequence_decision_cycle.png width=16: Sequence diagram of one decision cycle from perception to dashboard

**State machine: PhaseExecutor.** The state diagram in @fig:state_phase describes the phase of one intersection, because the safe switching rules are the most important behaviour of the system. It has three states, GREEN, YELLOW and ALL_RED. GREEN becomes YELLOW only when a switch is both requested and allowed: the requested approach differs from the holder and the green has run at least the minimum of 10 s; or an operator preemption was made (which skips the minimum); or an all-red hold was asked for; or the green has reached the maximum of 60 s and another approach has a queue. If nobody is waiting at the maximum, the green simply continues. YELLOW becomes ALL_RED after 3 s. ALL_RED becomes GREEN for the target approach after 1 s, unless an all-red hold is active, in which case it stays in ALL_RED until `release()` is called. A green never ends without passing through yellow and all-red. Appendix C (@tbl:transitions) lists every transition with its guard.

Figure [id=state_phase] file=diagrams/fig_state_phase.png width=14: State machine of PhaseExecutor with its timing guards (minimum green 10 s, maximum green 60 s, yellow 3 s, all-red 1 s)

### 3.4.2 Design Models for Procedural Approach

Data flow diagrams (DFDs) show how data is transformed from the external entities to the data stores without regard to classes. Three levels are given. The numbering and names are the same as in the full process table in Appendix C (@tbl:dfd_table); @tbl:dfd_elements lists the elements in short form.

Table [id=dfd_elements]: Elements of the data flow diagrams (short form)
| Type | Id and name | Role |
|---|---|---|
| External entity | Cameras or recorded footage | Video frames for N, E, S, W |
| External entity | SUMO traffic simulator | Supplies counts and stopped vehicles; receives light states |
| External entity | Dashboard and operator | Receives live state and frames; sends override, all-red and resume requests |
| External entity | Arduino signal controller (Planned (FYP-II)) | Receives light commands; returns status read-back |
| External entity | Developer or trainer | Starts training and evaluation; receives model and results |
| Process | 1.0 Perceive traffic | Counts and stopped vehicles per approach |
| Process | 2.0 Choose approach | Policy returns the requested approach |
| Process | 3.0 Enforce safe phase | Applies operator commands, enforces timing, outputs lights |
| Process | 4.0 Drive signal output | Applies lights to the simulated output or the Arduino |
| Process | 5.0 Report and relay state | Edge report, server storage, dashboard feed, command relay |
| Process | 6.0 Train and evaluate | Offline training, validation and evaluation in SUMO |
| Data store | D1 RL model file | `models/rl_model.zip` |
| Data store | D2 Demand profiles JSON | `data/demand_profiles.json` (optional; defaults used when absent) |
| Data store | D3 Results files | Evaluation and training logs in `results/` |
| Data store | D4 Server state (in memory) | Latest report, command and frames per intersection |

**Level 0.** @fig:dfd0 shows the system as one process with the five external entities of @tbl:dfd_elements. Video frames and SUMO counts flow in; light commands flow to the Arduino and light states to SUMO; live state and frames flow to the dashboard and override commands come back; the developer sends train and evaluate commands and receives the model file and results.

Figure [id=dfd0] file=diagrams/fig_dfd_0.png width=13: Data flow diagram level 0: Signal-IQ as a single process with its external entities

**Level 1.** @fig:dfd1 splits the system into the six processes above. Counts and queues flow from 1.0 to 2.0 and 3.0; the model file D1 feeds 2.0; the requested approach flows from 2.0 to 3.0; lights flow from 3.0 to 4.0 and, for SUMO, back to 1.0; the status information of processes 1.0 to 4.0 flows to 5.0, which stores it in D4, serves it to the dashboard and returns operator commands to 3.0. Process 6.0 reads the demand profiles D2, drives SUMO, writes D1 and writes the results D3.

Figure [id=dfd1] file=diagrams/fig_dfd_1.png width=15: Data flow diagram level 1: the six main processes and four data stores

**Level 2.** @fig:dfd2 expands process 3.0, the safety process, into four steps: 3.1 apply operator command, 3.2 register request, 3.3 advance phase clock and 3.4 produce lights and signal state. The internal timers and the current holder live inside the `PhaseExecutor` object and are not shown as a data store because they are variables, not stored data.

Figure [id=dfd2] file=diagrams/fig_dfd_2.png width=14: Data flow diagram level 2: decomposition of process 3.0 Enforce safe phase

**Balancing.** The diagrams are balanced. The flows crossing the system boundary at level 0 are the same flows that cross the boundary of the six processes at level 1; D1 to D4 appear only inside the boundary. At level 2, the input flows of process 3.0 (requested approach, operator command, queues) and its output flows (lights, phase and signal state) are exactly the external flows of processes 3.1 to 3.4.

## 3.5 Data Design

The information domain of Signal-IQ is small and short-lived. The junction is described by four approaches, indexed 0 to 3 and named `lane_0` to `lane_3` for north, east, south and west. For each approach the edge node needs how many vehicles there are, how many are stopped, and who has the green. These facts are held as Python lists and small data classes, passed between components inside one process and sent as JSON to the server. Persistent information is limited to the trained model, the demand profiles and the results of experiments.

**No database.** Signal-IQ does not use a database. The server keeps only the latest report, command and frame for each intersection, in memory. There are two reasons. First, live control needs only the present state; nothing in the control loop reads history. Second, history, analytics and logging (SRS module M-19) were moved to (Future work) so that effort could go to the safety layer, the training and the edge and server split. A consequence is that a server restart loses the latest state, which is rebuilt within a second by the next edge report, and that the interventions of the operator are written only to the Python log. The experiment outputs are plain files. @tbl:datastores lists every storage item.

Table [id=datastores]: Data stores and storage items
| Item | Technology | Content | Notes |
|---|---|---|---|
| RL model | Stable-Baselines3 zip file `models/rl_model.zip` | Trained PPO policy and value networks | Written by training; read by `RLPolicy` at start-up; only the best checkpoint is kept |
| Demand profiles | JSON file `data/demand_profiles.json` | `name`, `rates`, `hour_start`, `hour_end` per profile | Optional. Not present at the moment, so the four default synthetic profiles in `rl/demand.py` are used; written by `tools/counts_to_profile.py` |
| Results | Markdown, JSON and text files in `results/` | Evaluation tables, per-period metrics, training log | Written by `evaluate` and `train`; read by people, not by the running system |
| SUMO network | XML files in `sumo/network/` | Nodes, edges, network and detector definitions | Generated by `build_network`; created again if missing |
| SUMO temporary files | XML files in the system temporary folder | Route file and trip information of one episode | Deleted by `SumoSim.summary()`; an episode closed without it leaves them in place |
| YOLO weights | `yolov8m.pt`, `yolov8n.pt` | Pretrained COCO weights, not modified | Read by `VehicleDetector` |
| Server state | Python dictionaries in `AppState` | Latest edge report, last seen time, command, latest JPEG frame per approach | In memory only; lost when the server stops |

@fig:datamodel shows how the main structures relate to each other: the `Snapshot` built from the perception output, the `Decision` it produces, the `EdgeReport` that carries the lanes, the signal state and the decision to the server, and the `Command` that returns in the reply. The structures are also summarised in @tbl:entities, with the field names used in the code.

Figure [id=datamodel] file=diagrams/fig_data_model.png width=14: Data model of the main structures exchanged between perception, policy, safety layer, edge report and command

The fields of each structure are listed in @tbl:entities. The edge report and the command are described field by field in @tbl:datadict.

Table [id=entities]: Main data structures and their fields
| Structure | Defined in | Key fields | Where held |
|---|---|---|---|
| `Snapshot` | `rl/observation.py` | `counts`, `queues`, `green_approach`, `in_clearance`, `green_elapsed`, `since_green`, `hour`, `extras` | Created in memory every five seconds, passed to the policy |
| Observation vector | `build_observation()` | 20 float32 values: counts and queues (square-root scaled), holder one-hot, green elapsed, clearance flag, time since green, sine and cosine of the hour | Created from a `Snapshot`; input to the PPO network |
| Detection | `VehicleDetector.detect()` | `bbox`, `confidence`, `class_name` | Per frame, in memory |
| `PhaseExecutor` state | `controller/phase_executor.py` | `holder`, `phase`, `phase_elapsed`, `green_elapsed`, `since_green` | Edge process memory |
| Lights | `PhaseExecutor.lights()` | Tuple of `G`, `Y` or `R` for N, E, S, W | Passed each second to `SignalOutput` |
| Signal state | `LaneSignalInfo` | `signal` (GREEN, YELLOW, RED), `remaining` (seconds) per `lane_i` | In the report and the live message |
| Decision | `EdgeController.decision` | `approach`, `lane`, `keep`, `at`, `counts`, `queues` | Last decision, in the report |
| `DemandProfile` | `rl/demand.py` | `name`, `rates` (vehicles per second for N, E, S, W), `hour_start`, `hour_end` | In code defaults, or the JSON file |
| `EdgeReport` | `api/models.py` | `intersection_id`, `ts`, `signal_state`, `lanes`, `frames`, plus extra fields | Posted by the edge; latest copy in `AppState.edge_reports` |
| `LiveUpdateMessage` | `api/models.py` | `timestamp`, `signal_state`, `lane_metrics`, `edge` | Built each second for the WebSocket |
| Command | `AppState.issue()` | `id`, `type`, `lane`, `duration`, `expires`, `issued` | Latest per intersection in `AppState.commands` |
| Hardware read-back | `ArduinoOutput.read_back()` | `lights`, `fallback`, `fault`, `connected`, `mismatch` | In the report field `hardware` |

@tbl:datadict is a compact data dictionary of the two messages that cross the edge and server boundary. The edge report is checked by the Pydantic model `EdgeReport`: `intersection_id`, `ts`, `signal_state` and `lanes` are required, `frames` is optional and any other field is accepted unchanged.

Table [id=datadict]: Data dictionary of the edge report and command messages
| Field | Type | Meaning |
|---|---|---|
| `intersection_id` | string | Identifier of the reporting junction, for example `int-001` |
| `ts` | float | Time of the report, Unix seconds |
| `mode` | string | `shadow` (video), `simulation` (SUMO) or `live` (Arduino output) |
| `perception`, `output`, `policy` | string | Names of the active perception source, signal output and policy |
| `control` | string | `ai`, `override` or `all_red` |
| `phase` | string | `GREEN`, `YELLOW` or `ALL_RED` |
| `green_lane` | string | Approach that holds or last held the green, for example `lane_2` |
| `signal_state` | object | For each `lane_i`: `signal` (string) and `remaining` (float, seconds) |
| `lanes` | object | For each `lane_i`: `count` (vehicles), `queue` (stopped vehicles), `avg_wait` (seconds), `passed` (integer or null) |
| `lanes.avg_wait` | float | Ground truth in SUMO; in video mode an estimate: time since the approach last had green while it has a queue |
| `decision` | object or null | Last policy decision: `approach`, `lane`, `keep`, `at`, `counts`, `queues` |
| `decisions` | integer | Number of policy decisions made since start |
| `hour` | float | Local time of day used by the policy, 0 to 24 |
| `hardware` | object or null | Output read-back: `lights`, `fallback`, `fault`, `connected`, `mismatch` |
| `frames` | object | For each `lane_i`, a base64 JPEG (480 px wide) annotated with detections; optional |
| `command.id` | integer | Sequence number assigned by the server; the edge applies each id once |
| `command.type` | string | `force`, `all_red` or `auto` |
| `command.lane` | integer | Approach index to force green (type `force` only) |
| `command.duration` | integer | Forced green duration in seconds, 10 to 120 (type `force` only) |
| `command.expires`, `command.issued` | float | Unix times set by the server; the server stops returning an expired `force` command |

The training experiments also produce structured results, namely per-period waiting time, 95th-percentile waiting time and throughput per controller. They are stored in the results files and discussed in Chapter 4.
