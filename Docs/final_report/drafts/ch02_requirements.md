# Chapter 2: Requirement Analysis

This chapter states what Signal-IQ must do, for the prototype at the 60 % milestone: a software edge controller, an agent trained in the SUMO simulator, a central server and a browser dashboard. Where the Software Requirements Specification (SRS) v1.0 of March 2026 and the code differ, the code is the reference (Section 2.5).

Every requirement carries exactly one status tag: (Implemented), (Partially implemented: with the missing part named), (Planned (FYP-II)), (Future work) or (Out of scope). The Arduino controller is Planned (FYP-II): its firmware and PC driver are written, but neither has run on a board. Identifier prefixes are OE (operating environment), CON (constraint), UC (use case), FR (functional requirement), BR (business rule), REL, USE, PER and SEC (non-functional requirements) and SI (software interface).

## 2.1 User Classes and Characteristics

Signal-IQ has two human classes, one external input and two automated actors. The code has no login, accounts or roles: anyone who can open the dashboard can use every control (a limitation recorded in Section 2.7.4). @tbl:users lists the classes; Appendix A describes them further.

Table [id=users]: User classes, responsibilities and access
| Actor | Type | Responsibilities | Access |
|---|---|---|---|
| Traffic operator | Human | Reads mode, decisions and signals; forces a green; holds all-red; returns control to the AI | Dashboard; no login |
| Developer / trainer | Human | Starts server, dashboard and edge runner; chooses perception, policy and output; trains and evaluates the agent; builds demand profiles | Command line on the host PC |
| Camera / video source | External input | Supplies frames for four approaches (camera index, RTSP or HTTP URL, or video file) | Read-only; cameras and RTSP not yet tried |
| RL agent | Automated actor | Receives an observation every 5 s and returns the approach to get green | In the edge process; reaches the lights only through the safety layer |
| Arduino signal controller | Hardware actor (Planned (FYP-II)) | Receives desired lights every second, drives 12 LEDs, enforces its own safety rules, reports what it shows | USB serial from the edge PC |

## 2.2 Operating Environment

The prototype runs on one Windows PC and every component communicates over localhost (@tbl:oe).

Table [id=oe]: Operating environment statements
| ID | Statement and status |
|---|---|
| OE-1 | The system shall run on Windows 11 Home (build 10.0.26300). (Implemented) |
| OE-2 | The system shall run on an Intel Core i5-12400F (6 cores, 12 threads) with 15.8 GB RAM, without GPU: the RTX 3060 in the PC is unused because the installed PyTorch 2.11.0 is the CPU build. (Implemented) |
| OE-3 | The system shall use Python 3.11.0 in a virtual environment, Node v25.8.1 with npm 11.11.1 for the dashboard, and Eclipse SUMO 1.27.1 (eclipse-sumo, libsumo, traci, sumolib). (Implemented) |
| OE-4 | The dashboard shall be viewed in a Chromium-based browser; no other browser has been tried. (Partially implemented: only a Chromium-based browser tested) |
| OE-5 | The server shall listen on port 8000 and the dashboard on port 3000 of the same machine, and the edge shall accept 1920x1080 video at 30 frames per second from clips, cameras or RTSP. (Partially implemented: one machine and recorded clips only) |
| OE-6 | The signal controller shall be an Arduino Uno on USB serial at 115200 baud. (Planned (FYP-II)) |

The SRS assumed an Ubuntu server with 32 GB RAM and an 8 GB GPU; performance figures in Section 2.7.3 apply to this PC only.

## 2.3 Design and Implementation Constraints

@tbl:constraints states each constraint as built against the SRS.

Table [id=constraints]: Constraints as built compared with SRS v1.0
| ID | Constraint as built | SRS v1.0 constraint and consequence |
|---|---|---|
| CON-1 | Python 3.11.0 back end with FastAPI 0.136.0; TypeScript dashboard with React 19.2.5; Arduino C++ firmware. (Implemented) | Python 3.10, React 18 and FastAPI; more languages are needed for the browser and the board |
| CON-2 | Detection by Ultralytics YOLOv8 with pretrained COCO weights, no fine-tuning; agent PPO from Stable-Baselines3 2.8.0 on PyTorch 2.11.0 (CPU), warm-started by behaviour cloning of the rule-based controller. (Implemented) | YOLOv8 kept; accuracy on local footage unmeasured (no labelled data). DQN or PPO was specified; DQN never built |
| CON-3 | An Arduino Uno with 12 LEDs emulates the signal controller. (Planned (FYP-II)) | No new hardware; added because a physical demonstration needs a controller (SRS interface HI-04 anticipated one) |
| CON-4 | State in memory; no database or cache server. (Implemented) | PostgreSQL 14 and Redis dropped, so logging, history and reports are Future work |
| CON-5 | Only vehicles detected; no faces, plates or biometrics; no stored video. (Implemented) | Same as the SRS |
| CON-6 | Evaluation in SUMO plus shadow mode on recorded footage; no live junction trial. (Implemented) | Same as the SRS; footage cannot react to the agent, so SUMO is the only performance evidence |
| CON-7 | Native on one Windows PC, no containers, real time on a CPU. (Implemented) | Docker dropped; YOLOv8n is needed for the 1 s tick (Section 2.7.3) |
| CON-8 | Hosted version-controlled repository. (Partially implemented: the project folder is not a Git repository) | Git and private GitHub repository; the authors confirm the repository location separately |

Dropping the database (CON-4) has the largest effect: it puts history, analytics and reports out of reach at this milestone.

## 2.4 Use case Diagram

@fig:usecase shows the ten use cases and the five actors of @tbl:users. The operator uses four use cases and the developer five. Force green, hold all-red and resume AI extend Monitor intersection; Drive LED signal extends shadow mode and the SUMO demonstration; Build demand profile extends Train RL agent.

Figure [id=usecase] file=diagrams/fig_use_case.png width=7.5: Use case diagram of Signal-IQ

@tbl:uc_summary lists the use cases. Appendix A specifies UC-02, which carries the safety-relevant operator behaviour.

Table [id=uc_summary]: Use case summary
| ID | Use case and status | Actors |
|---|---|---|
| UC-01 | Monitor intersection (mode, control state, approach figures, decisions, signals) (Implemented) | Operator |
| UC-02 | Force green on an approach, keeping the clearance (Implemented) | Operator |
| UC-03 | Hold all-red until released (Implemented) | Operator |
| UC-04 | Resume AI control after an override or hold (Implemented) | Operator |
| UC-05 | Evaluate fixed-time, rule-based and RL control on fixed seeds (Implemented) | Developer |
| UC-06 | Train RL agent (imitation warm start, PPO, best checkpoint) (Implemented) | Developer |
| UC-07 | Build demand profile from footage (Partially implemented: written but not run) | Developer, camera source |
| UC-08 | Run shadow mode on four clips (decisions shown, not applied) (Implemented) | Developer, camera source, RL agent |
| UC-09 | Drive LED signal via Arduino (Planned (FYP-II)) | Arduino controller |
| UC-10 | Run closed-loop SUMO demo (agent's lights applied to simulated traffic) (Implemented) | Developer, RL agent |

## 2.5 Requirement Identifying Technique

Mockup-based requirement analysis covers what the operator sees on the dashboard; the event-response technique covers the edge controller, safety layer and server, which have almost no interface. The screens were named M1 Dashboard Home, M2 Intersection Detail and M3 Signal Preemption Controls. They are screenshots of the implemented pages, not earlier wireframes: each visible element was listed, a requirement derived from it and checked against the page source (Dashboard.tsx, IntersectionDetail.tsx). The screenshots and element-level tables (FRM1.x to FRM3.x) are in Appendix A; Section 2.6 states them as FR1.x to FR3.x. Events for the second part were found by following one second of the edge loop and the operator's commands, giving FR4.x to FR7.x and @tbl:event_response.

**Change control.** The SRS was written before the design settled and the scope was later reduced to a one-PC prototype. @tbl:changes lists the changes not already in @tbl:constraints.

Table [id=changes]: Further changes between SRS v1.0 and the system as built
| Aspect | SRS v1.0 (March 2026) | As built |
|---|---|---|
| Simulator | CityFlow | SUMO 1.27.1 through libsumo and TraCI |
| Architecture | One back end | Edge runner plus central server, one report per second; the edge runs without the server |
| Access | JWT login, roles | None; open CORS |
| Tracking | DeepSORT | Two-frame matching for stopped vehicles |
| YOLO threshold; timing | 0.50; minimum green 15 s, maximum 90 s, all-red 3 s | 0.40; minimum green 10 s, maximum 60 s, yellow 3 s, all-red 1 s (configuration values) |
| Operator modes | Auto, rule-based, fixed, manual, flash, emergency | Control state ai, override or all-red; no flashing-yellow or emergency mode |

@tbl:trace maps the 33 SRS functional requirements to this chapter: 6 Implemented (some changed), 12 Partially implemented and 15 Future work (Chapter 6). Everything that needs a database, accounts or extra sensing is deferred.

Table [id=trace]: SRS-to-report traceability of the 33 SRS functional requirements
| SRS requirement | Status | Covered by; note |
|---|---|---|
| FR-01 Camera stream connection | Partially implemented | FR4.1; no auto-reconnect |
| FR-02 Live and recorded input | Partially implemented | FR4.1; cameras untested |
| FR-03 Frame extraction | Partially implemented | FR4.2; no blur step |
| FR-04 ROI definition | Partially implemented | FR6.4; legacy path only |
| FR-05 Weather adaptation | Future work | None |
| FR-06 Vehicle detection | Partially implemented | FR4.2; accuracy not measured |
| FR-07 Vehicle classification | Partially implemented | FR4.2; five COCO classes |
| FR-08 Tracking (DeepSORT) | Future work | FR4.2 matching instead |
| FR-09 Lane-wise counting | Implemented | FR4.2; per approach |
| FR-10 Density estimation | Partially implemented | FR4.3; numeric, no labels |
| FR-11 Speed estimation | Future work | None |
| FR-12 RL state | Implemented | FR4.3, FR7.1; 20 features |
| FR-13 RL action space | Implemented | FR4.3, FR5.1; request one approach |
| FR-14 RL reward | Implemented | FR7.1; waiting-weighted halts |
| FR-15 RL agent, policy network | Partially implemented | FR7.3; PPO only |
| FR-16 RL training in SUMO | Implemented | FR7.3; about 6,270 episodes |
| FR-17 Online learning | Future work | None |
| FR-18 Emergency detection | Future work | FR5.5 |
| FR-19 Emergency override | Partially implemented | FR5.3; no automatic trigger |
| FR-20 Manual override | Implemented | FR3.2, FR3.3; no role check |
| FR-21 Resume after emergency | Partially implemented | FR3.3; on release or expiry |
| FR-22 Traffic data logging | Future work | No database |
| FR-23 Congestion heatmaps | Future work | None |
| FR-24 Rush hour prediction | Future work | Time of day is an RL input |
| FR-25 Incident alerts | Future work | None |
| FR-26 Authentication, RBAC | Future work | FR3.4 |
| FR-27 Monitoring dashboard | Partially implemented | FR2.1 to FR2.4; no trend |
| FR-28 Analytics screen | Future work | FR3.4 |
| FR-29 Incident screen | Future work | FR3.4 |
| FR-30 Optimisation screen | Partially implemented | FR2.3, FR3.1 to FR3.3; no before-after chart |
| FR-31 Reports | Future work | FR3.4 |
| FR-32 Settings screen | Future work | FR3.4; command-line options |
| FR-33 Night free-pass mode | Future work | No dedicated mode |

## 2.6 Functional Requirements

FR1.x to FR3.x derive from the dashboard screens of Appendix A; FR4.x to FR7.x describe work without a screen. Business rules are defined once in @tbl:br; BR-01 to BR-07 are the signal-timing rules tested in Chapter 5.

Table [id=br]: Business rules
| ID | Business rule |
|---|---|
| BR-01 | A green lasts at least 10 s before a normal switch |
| BR-02 | A green lasts at most 60 s; it then passes to the approach with a queue that has waited longest, or stays if none queues |
| BR-03 | Every green ends with a yellow of 3 s |
| BR-04 | A new green starts only after an all-red of 1 s |
| BR-05 | At most one approach shows a non-red light |
| BR-06 | An operator override skips the minimum green only; yellow and all-red are kept |
| BR-07 | An all-red hold lasts until released; a forced green lasts 10 to 120 s (the dashboard sends 30 s) |
| BR-08 | The edge keeps controlling when the server is unreachable and retries every 5 s; the server treats an edge as offline after 5 s without a report |
| BR-09 | The agent observes only what the camera can measure (vehicles and stopped vehicles per approach), its controller state and the time of day |
| BR-10 | The policy decides once every 5 s |
| BR-11 | An operator command is applied once per command identifier |
| BR-12 | In shadow mode decisions are shown, not applied, because footage cannot respond |
| BR-13 | Detection uses confidence 0.40 and the classes car, truck, bus, motorcycle, bicycle |
| BR-14 | No video is stored; the server keeps only the latest annotated frame per approach in memory |
| BR-15 | If the RL model is missing or unloadable at start-up, the rule-based policy decides |
| BR-16 | Training and deployment use the same safety layer |
| BR-17 | The Arduino firmware refuses conflicting commands, adds its own yellow and all-red, and runs a fixed cycle after 5 s without a command |
| BR-18 | The three controllers are compared on identical demand and noisy observations, with seeds disjoint from validation |

### 2.6.1 Recommended Format

@tbl:fr gives the 28 requirements (18 Implemented, 6 Partially implemented, 2 Planned (FYP-II), 2 Future work) in the template's format. FR1.x to FR3.x group the element-level requirements FRM1.x to FRM3.x of Appendix A.

Table [id=fr]: Functional requirements of Signal-IQ
| Feature (derived from UI or event) | Functional Requirement (FR-ID: Statement) | Business Rule and notes |
|---|---|---|
| Summary cards (M1) | FR1.1: The system shall show average wait, throughput and server uptime, refreshed every 3 s. (Implemented) | Only while the server answers. Throughput is vehicles passed since the edge came online, scaled to one hour over at least 60 s; 0 in shadow mode |
| Intersection list, status (M1) | FR1.2: The system shall list the intersections (name, location, roads, cameras), open the detail screen on selection, show Autonomous, Manual Override or System Offline, and keep the list when the server is unreachable. (Partially implemented: only int-001 is live; three entries are fixed) | BR-08. int-001 is offline without a recent report, Autonomous when control is ai, else Manual Override (an all-red hold also shows so) |
| Header, badge, banner (M2) | FR2.1: The system shall show name, location, a Back button, a control badge (Autonomous with policy name, Manual override, All-red hold, Edge controller offline) and a banner with mode (shadow, closed-loop SUMO simulation, live control), input, output and local time. (Implemented) | BR-12, BR-15. Live control only with the Arduino (Planned (FYP-II)) |
| Approach tiles (M2) | FR2.2: The system shall show per approach the YOLO-annotated frame (shadow), detection-zone bars (simulation) or the recorded clip (no edge), with vehicles, stopped vehicles and wait. (Implemented) | Wait is SUMO-measured in simulation; on video an estimate (time since last green while queued) |
| Decision panel, refresh (M2) | FR2.3: The system shall show the active controller, the latest decision (Hold or Switch) with age and the decision count, refreshed each second over WebSocket; with no edge, it shall show how to start one. (Implemented) | BR-10. The stream carries int-001 only |
| Digital twin (M2) | FR2.4: The system shall draw a top-down junction with a stop bar per approach coloured by signal state. (Partially implemented: vehicle markers are an animation, not counts) | The moving dots are random, not detections |
| Hardware read-back (M2) | FR2.5: The system shall show, with the Arduino output, the board's connection, lights and any fallback, fault or mismatch flag. (Planned (FYP-II)) | BR-17. Never seen with a board |
| Signal phases (M3) | FR3.1: The system shall list four approaches with a coloured dot and remaining seconds. (Implemented) | Remaining time of a green is an upper bound (for example 59 s) |
| Prioritize (M3) | FR3.2: The system shall let the operator give green to one approach for 30 s with one click. (Implemented) | BR-06, BR-07, BR-11. The server accepts 10 to 120 s |
| All-red, resume, notice (M3) | FR3.3: The system shall let the operator hold all signals at red and return control to the policy (enabled only while an edge is online; resume only during an override or hold), and show each command's result for 3.5 s. (Implemented) | BR-05, BR-07. The All-Red label says Emergency but it is a manual hold. With no edge, Prioritize acts on the standalone cycle; the others get HTTP 409 |
| Other screens, authentication | FR3.4: The system shall provide analytics, incident, report and settings screens and restrict controls to authenticated operators. (Future work) | SRS FR-26, FR-28, FR-29, FR-31, FR-32 |
| Frame sources | FR4.1: The edge shall take one source per approach from a camera index, RTSP or HTTP URL, or a looped video file. (Partially implemented: cameras and RTSP untested; no reconnect) | The edge does not start if a source cannot be opened |
| Detection, stopped vehicles | FR4.2: The edge shall, each second and approach, take two frames about 0.3 s apart, detect vehicles with YOLOv8 and count as stopped each one matching a first-frame box that moved less than a quarter of its box height; or read counts from SUMO detection zones (last 80 m of each inbound lane). (Implemented) | BR-13. Weights pretrained; accuracy not measured. Stopped count is the queue proxy |
| Observation, decision | FR4.3: The edge shall build a 20-number observation (counts, stopped counts, light holder, clearance flag, green time, time since each approach had green, time of day), ask the policy (RL, rule-based or fixed-time) for the approach to serve and pass it to the safety layer. (Implemented) | BR-09, BR-10; ai control state only |
| Model fallback | FR4.4: The RL policy shall give way to the rule-based policy if the model is missing or unloadable. (Partially implemented: start-up check only) | BR-15 |
| Green limits | FR5.1: The safety layer shall keep a green at least 10 s before a normal switch and end it after 60 s in favour of the longest-waiting queued approach, or keep it if none queues. (Implemented) | BR-01, BR-02 |
| Clearance, exclusivity | FR5.2: The safety layer shall show yellow 3 s after every green, then all-red 1 s, never two non-red lights, identically in training and on the edge. (Implemented) | BR-03, BR-04, BR-05, BR-16 |
| Preemption, hold | FR5.3: The safety layer shall let an operator request skip the minimum green but keep the clearance, and bring the junction to all-red through yellow until released. (Implemented) | BR-06, BR-07 |
| Board-side safety | FR5.4: The firmware shall refuse a command with more than one non-red light, enforce yellow and all-red and run a fixed cycle after 5 s without a command. (Planned (FYP-II)) | BR-17. Not compiled or run |
| Emergency priority | FR5.5: The system shall detect emergency vehicles and request a preemption automatically. (Future work) | The preempt function exists; the detector has no emergency class |
| Report, command | FR6.1: The edge shall report its state once per second; the server shall return the pending operator command in the reply and the edge shall apply it once. (Implemented) | BR-11. Fields in @tbl:edge_msg |
| Autonomous operation | FR6.2: The edge shall keep perceiving, deciding and showing lights when the server is unreachable and resume reporting; the server shall treat an edge as offline after 5 s without a report. (Implemented) | BR-08 |
| Frames, live stream | FR6.3: The server shall keep the latest annotated frame per approach in memory, serve it as a JPEG, and send signal state, lane metrics and edge status to dashboards every second. (Partially implemented: the stream is bound to int-001) | BR-14 |
| Validation, relay, auxiliary | FR6.4: The server shall validate every request body, relay force, all-red and release commands (the latter two refused when no edge is online), and offer a one-frame analysis endpoint plus signal, metrics and health endpoints. (Implemented) | Duration 10 to 120 s. The analysis endpoint belongs to the FYP-I pipeline |
| Simulation environment | FR7.1: The tools shall provide a SUMO four-way junction and a Gymnasium environment with a 20-number observation, four actions, a 5 s decision interval and a reward penalising halted vehicles, more for long-waiting approaches. (Implemented) | BR-09, BR-16. Counts carry multiplicative noise (standard deviation 0.10) |
| Demand profiles | FR7.2: The tools shall provide four time-of-day profiles (morning rush, midday, evening rush, night), load measured profiles from a file, and build a profile from a clip by counting unique vehicles. (Partially implemented: the clip tool is written but not run) | Default profiles are synthetic. Clips of at least 60 s per approach needed |
| Training, evaluation | FR7.3: The tools shall warm-start PPO by imitating the rule-based controller, train, keep the best checkpoint on validation episodes, and compare fixed-time, rule-based and RL control per period. (Implemented) | BR-18. Checkpoint score is the mean ratio of RL to rule-based wait; 20 episodes per period |
| Automated tests | FR7.4: The project shall include automated tests for the safety layer, stopped-vehicle matcher, Arduino driver, edge-server link and SUMO environment. (Implemented) | 21 tests pass |

@tbl:event_response gives the event-response view of the edge, safety layer and server.

Table [id=event_response]: Event-response table of the edge controller, safety layer and server
| Event | System state | Response |
|---|---|---|
| One-second tick (every 5th also decides) | Control state ai | 1. Video: read two frames 0.3 s apart, detect, count stopped; SUMO: read the zones. 2. Apply any new operator command. 3. Advance the safety layer. 4. Send lights to the output (SUMO: step 1 s). 5. Report. Every 5th tick: build the observation, ask the policy, pass its request to the safety layer, store the decision |
| Policy requests an approach | Green phase | The holder: clear the request. Another, green under 10 s: keep pending, start yellow at 10 s. Green 10 s or more: yellow 3 s, all-red 1 s, green to the requested approach |
| Green reaches 60 s | Any | Queue elsewhere: yellow, all-red, green to the longest-waiting queued approach. No queue: keep the green (remaining time shown as 0) |
| Operator forces green (force) | Edge online | Control state override; skip the minimum green; yellow, all-red, green to the chosen approach; repeat each second until expiry, then return to ai |
| Operator holds all-red (all_red) | Edge online | Control state all_red; green to yellow 3 s; hold all-red; no decisions while held |
| Operator releases (auto) | Override or hold | Return to ai; after the 1 s all-red, green to the longest-waiting queued approach, or the previous holder if none waits |
| All-red or resume pressed | Edge offline at server | Reject with HTTP 409; red notice on the dashboard |
| Report fails (0.5 s timeout), later succeeds | Server unreachable, then reachable | Warn once; keep perceiving, deciding and showing lights; retry every 5 s; dashboard shows the edge offline after 5 s. On success apply the reply command if its identifier is new |
| RL model unloadable; source cannot open; feed returns no frame | Start-up; video | Model: warn, use the rule-based policy, show Rule-based (no RL model found). Source: stop with an error. No frame: count the approach as empty for the tick, no reconnect (Future work) |
| Board status differs from the command, or reports F or X | Arduino output in use | Show mismatch, fallback or fault; keep sending commands; the firmware stays the safety authority. (Planned (FYP-II)) |

Every path ends with at most one non-red approach and the clearance respected; the edge never waits for the server or the board.

## 2.7 Non-Functional Requirements

Measured values come from the benchmark run of 18 October 2026 on the development PC (CPU only, one run) or from the test suite; an unmeasured SRS target is marked and not claimed.

### 2.7.1 Reliability

Table [id=nfr_rel]: Reliability requirements
| ID | Requirement and status | Evidence |
|---|---|---|
| REL-1 | The signal state shall never show two non-red lights and a green shall end through yellow. (Implemented) | 20,000-step random test of the safety layer; 21 tests pass |
| REL-2 | The edge shall keep controlling when the server is unreachable. (Implemented) | Checked manually without the server |
| REL-3 | The RL policy shall fall back to the rule-based policy if the model cannot be loaded. (Partially implemented: no fallback while running) | Start-up check only |
| REL-4 | The Arduino shall run a fixed cycle after 5 s without a command. (Planned (FYP-II)) | In the firmware; not run on a board |
| REL-5 | A lost camera feed shall be reconnected; availability 99.5 % and mean time between failures above 720 h (SRS targets). (Future work) | No reconnect code or run-time record |

A server failure costs the dashboard and commands, not the junction. By the code an all-red hold persists if the server is lost, since only a release ends it; this is untested.

### 2.7.2 Usability

Table [id=nfr_use]: Usability requirements
| ID | Requirement and status | Evidence |
|---|---|---|
| USE-1 | Any control shall be reachable within three clicks of the home screen. (Implemented) | Two clicks |
| USE-2 | Control state and mode shall always be visible at the top of the detail screen; each command result shall show for 3.5 s. (Implemented) | Badge, banner, notice |
| USE-3 | Every status colour shall come with a text label or number, and controls that cannot act shall be disabled. (Implemented) | Badges carry text; all-red and resume disabled with no edge; no formal accessibility audit |
| USE-4 | The layout shall work from 1366x768 to 1920x1080. (Partially implemented: detail screen not adapted to narrow widths) | Home grids lose columns at 1024 px and 640 px; detail screen keeps two columns; 1366x768 not tested |
| USE-5 | A new operator shall learn the controls within 10 minutes (SRS target). (Future work) | Not evaluated: no usability study was carried out |

### 2.7.3 Performance

All figures are for the development PC (PyTorch on the CPU) and the four sample clips.

Table [id=nfr_per]: Performance requirements and measured values
| ID | Requirement and status | Measured value |
|---|---|---|
| PER-1 | The detector shall process at least 10 frames per second on the CPU. (Partially implemented: met with YOLOv8n; the configuration default is YOLOv8m, which misses it) | YOLOv8n: median 33.1 ms, 95th percentile 54.5 ms, 30.2 frames per second (100 frames). YOLOv8m: median 142.0 ms, 7.0 frames per second |
| PER-2 | One edge tick with four 1080p feeds shall finish within 1 s. (Implemented) | YOLOv8n: median 0.331 s, 95th percentile 0.532 s, maximum 0.707 s; no tick over 1 s in 30 |
| PER-3 | One RL decision shall take at most 200 ms; the safety layer shall add negligible time. (Implemented) | Decision: median 0.197 ms, 95th percentile 0.306 ms (2,000 calls). Safety-layer tick: median 0.8 microseconds (100,000 calls) |
| PER-4 | The server shall answer dashboard endpoints within 500 ms at the 95th percentile. (Implemented) | Health, signal, metrics: 1.39, 1.28, 1.35 ms; edge report with frames: median 1.73 ms, 95th percentile 2.05 ms (200 local sequential requests each) |
| PER-5 | The edge shall sample each of four feeds once per second; the SRS target of 8 frames per second per stream is not met by design. (Implemented) | Two frames per feed per second |
| PER-6 | The dashboard shall load within 5 s. (Future work) | Not evaluated: the dashboard load time was not measured |

YOLOv8n fits the one-second tick with about three times headroom at the median; YOLOv8m does not. Server figures are handling cost only, not network latency or concurrent users. No detection-accuracy figure exists, because no labelled local footage is available.

### 2.7.4 Security

The server has no authentication and accepts every origin, so any client that can reach port 8000 can issue override commands (@tbl:nfr_sec).

Table [id=nfr_sec]: Security requirements
| ID | Requirement and status | Evidence |
|---|---|---|
| SEC-1 | The server shall validate every request body. (Implemented) | Pydantic models; approach id pattern; duration 10 to 120 s |
| SEC-2 | The system shall store no personal data and no video. (Implemented) | Frames processed in memory; latest annotated JPEG per approach only |
| SEC-3 | Only authenticated users shall issue commands, with roles, lockout, rate limiting and an audit log. (Future work) | None; interventions in the text log only |
| SEC-4 | Traffic shall be encrypted and requests accepted only from the dashboard origin. (Future work) | Plain HTTP and WebSocket; all origins allowed |
| SEC-5 | The board shall not accept a command showing conflicting greens. (Planned (FYP-II)) | Firmware rule; not run on a board |
| SEC-6 | Database encryption and secret storage. (Out of scope) | No database; no secrets in the code |

## 2.8 External Interface Requirements

### 2.8.1 User Interfaces Requirements

The dashboard is a single-page React application with two screens (Appendix A). @tbl:ui_rules lists the rules implemented.

Table [id=ui_rules]: User interface rules implemented in the dashboard
| Item | Rule implemented and status |
|---|---|
| Theme, fonts | Dark theme: page #0F172A, cards #1E293B, primary text #F8FAFC, secondary text #94A3B8. Fira Sans for text and Fira Code for numbers, from Google Fonts (system font offline) (Implemented) |
| Status colours | Green #22C55E for a green light and Autonomous; amber #F59E0B for yellow and Manual Override; red #EF4444 for red, all-red hold and offline; blue #38BDF8 as accent (Implemented) |
| Banner, messages, controls | A banner names the mode and whether decisions are applied; a notice shows each command result for 3.5 s; Prioritize buttons green-outlined, all-red red, Resume AI neutral; unavailable buttons dimmed and disabled (Implemented) |
| Layout, navigation | Home cards in two columns, one below 1024 px; detail screen two columns at all widths; a Back button, no menu bar (Partially implemented: the detail screen is not responsive) |
| Absent | Login, role views, tooltips, charts, sortable tables, keyboard shortcuts, mobile layout, localisation (Future work) |

The SRS colour theme (dark blue and white, orange for manual mode) was not followed.

### 2.8.2 Software interfaces

@tbl:sw_if lists the software components with the versions installed on the development PC.

Table [id=sw_if]: Software interfaces and installed versions
| ID | Component | Version | Used for and status |
|---|---|---|---|
| SI-1 | Ultralytics (YOLOv8) | 8.4.38 | Detection, pretrained COCO weights (yolov8n.pt, yolov8m.pt) (Implemented) |
| SI-2 | OpenCV (opencv-python) | 4.13.0.92 | Video capture, annotation, JPEG encoding (Implemented) |
| SI-3 | PyTorch, torchvision, NumPy | 2.11.0 (CPU), 0.26.0, 2.4.4 | YOLO and PPO backend; arrays (Implemented) |
| SI-4 | Stable-Baselines3, Gymnasium | 2.8.0, 1.2.3 | PPO training and deployment; environment (Implemented) |
| SI-5 | SUMO with libsumo, traci, sumolib | 1.27.1 | Simulation (libsumo for training, traci for the GUI) (Implemented) |
| SI-6 | FastAPI, Starlette, Pydantic; Uvicorn, websockets; Requests | 0.136.0, 1.0.0, 2.13.1; 0.44.0, 16.0; 2.33.1 | Server, WebSocket, validation; edge client reports (Implemented) |
| SI-7 | pyserial; Arduino toolchain | 3.5; not installed | USB serial link; compiling the sketch (Planned (FYP-II)) |
| SI-8 | Pygame; pytest, httpx | 2.6.1; 9.0.3, 0.28.1 | Legacy FYP-I simulation; tests (Implemented) |
| SI-9 | React, react-dom; TypeScript, react-scripts; Axios, lucide-react | 19.2.5; 4.9.5, 5.0.1; 1.15.2, 1.14.0 | Dashboard, build, REST calls, icons (Implemented) |
| SI-10 | Node.js, npm; Chromium-based browser; Google Fonts | v25.8.1, 11.11.1; not recorded; online | Build, serve, view; optional fonts (Implemented) |

Tailwind CSS, Recharts, psycopg2-binary, redis, loguru and python-dotenv are declared but unused and not counted; the SRS interfaces to DeepSORT, PostgreSQL, Redis and Chart.js do not exist.

### 2.8.3 Hardware interfaces

The hardware interfaces are the signal controller board and the cameras, both on the edge PC. The board is Planned (FYP-II): the firmware and driver exist, the driver has been tested against a fake serial port, and the sketch has not been compiled or run on a board. Cameras are (Partially implemented: cameras and RTSP untested): one source per approach (camera index, RTSP or HTTP URL, video file); recorded 1920x1080 clips at 30 frames per second were tested.

The board is an Arduino Uno with 12 LEDs (one red, yellow and green per approach), each with a 220 to 330 ohm resistor to ground. For approach i (0 to 3, north to west) the pins are red 2+3i, yellow 3+3i and green 4+3i: north 2, 3, 4; east 5, 6, 7; south 8, 9, 10; west 11, 12, 13 (Planned (FYP-II)). Pins 0 and 1 stay with the USB link, which runs at 115200 baud; the PC finds the port by its description (Arduino, CH340 or USB serial), reconnects every 3 s and waits 2 s after opening it because that resets the Uno.

### 2.8.4 Communications interfaces

Four paths exist: serial (edge to board), HTTP report (edge to server), REST and WebSocket (server to dashboard) and TraCI (edge to SUMO, handled by the SUMO library). The serial protocol has two ASCII lines ending in a line feed (@tbl:serial). The PC's command, sent every second, is also a heartbeat; the board answers every command and every 500 ms with the lights it actually shows, and is in fallback from power-up until its first valid command. All entries are (Planned (FYP-II)); the PC side is tested only with a fake port.

Table [id=serial]: Serial protocol between the edge PC and the Arduino
| Item | Format | Meaning |
|---|---|---|
| Command (PC to board) | L,GRRR | Desired light per approach (north, east, south, west), each G, Y or R |
| Status (board to PC) | S,GRRR,N / F / X | Lights shown, then a flag: N normal; F fallback (no valid command for 5 s; fixed cycle of 15 s green, 3 s yellow, 1 s all-red per approach); X fault (command had more than one non-red light; all set to red) |
| Invalid line | Any other text | Ignored; not a heartbeat. Link: 115200 baud, line feed |

The edge sends one report per second by HTTP POST. @tbl:edge_msg lists its fields; the server requires only intersection_id, ts, signal_state and lanes.

Table [id=edge_msg]: Fields of the edge report (POST /edge/report)
| Field | Content | Notes |
|---|---|---|
| intersection_id, ts | Identifier (for example int-001); time stamp in seconds | Required |
| mode; perception, output, policy | shadow, simulation or live; source, output and policy names | live only with the Arduino; for example recorded video, simulated, rl_ppo |
| control, phase, green_lane | ai, override or all_red; GREEN, YELLOW or ALL_RED; lane_0 to lane_3 | Operator state; safety-layer phase and holder |
| signal_state | lane_i with signal and remaining seconds | Required |
| lanes | lane_i with count, queue, avg_wait, passed | Required; passed empty on video |
| decision, decisions, hour | Latest decision (approach, lane, keep, at, counts, queues); count; local hour | |
| hardware, frames | lights, fallback, fault, connected, mismatch; lane_i with a base64 JPEG 480 px wide | Optional |

The reply carries one field, command, which is empty or one of three types: force (id, lane 0 to 3, duration, expires, issued), which preempts to the lane and resumes the AI after the duration; all_red (id, issued), which holds all-red until released; and auto (id, issued), which releases holds and resumes the policy.

@tbl:rest lists the REST endpoints and the WebSocket. The approach id is lane_0 to lane_3 and the optional parameter intersection_id defaults to int-001. Errors use HTTP 400 for invalid input, 404 for a missing frame, 409 when no edge is online and 503 when a component is not initialised.

Table [id=rest]: REST and WebSocket endpoints of the server
| Method and path | Request; response | Purpose |
|---|---|---|
| POST /analyze | image_b64, num_lanes (1 to 8); lanes, total_vehicles, frame size | One-frame analysis (earlier pipeline) |
| GET /signal | none; lanes (signal, remaining), current_green_lane, cycle_count | Current signal state |
| POST /override | lane_id, duration (10 to 120, default 30); success, message | Force green; relayed to the edge |
| POST /override/all-red; /override/release | none; success, command | Hold all-red; return to the AI; 409 if no edge |
| POST /edge/report; GET /edge/{id}/frame/{lane} | Edge report; command. None; JPEG | State in, command out; latest annotated frame (404 if none) |
| GET /intersections; /metrics; /health | none; status per intersection; lanes, global_avg_wait, global_throughput, uptime_seconds; status, version | State, performance, health |
| WS /ws/live | none; LiveUpdateMessage each second (timestamp, signal_state, lane_metrics, edge) | Live dashboard stream |

With no edge online the edge object of the WebSocket message carries only online (false) and last_seen; otherwise it carries the report fields. All interfaces use JSON over plain HTTP on localhost; TLS is Future work (SEC-4).
