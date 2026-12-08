# Chapter 2: Requirement Analysis

This chapter states what Signal-IQ is required to do and under which conditions. The requirements describe the prototype as it exists at the 60 % milestone: a software edge controller, an agent trained in the SUMO simulator, a central server and a browser dashboard. They are not a copy of the Software Requirements Specification (SRS) version 1.0 of March 2026. Where the SRS and the code differ, the code is taken as the reference and the difference is recorded in Section 2.5.

Every requirement carries exactly one status tag: (Implemented), (Partially implemented: with the missing part named), (Planned (FYP-II)), (Future work) or (Out of scope). The Arduino signal controller is Planned (FYP-II): its firmware and the PC-side driver are written, but neither has run on a board. Identifier prefixes are OE (operating environment), CON (constraint), UC (use case), FR (functional requirement), BR (business rule), REL, USE, PER and SEC (non-functional requirements), and SI, HI and CI (software, hardware and communication interfaces).

## 2.1 User Classes and Characteristics

Signal-IQ has two human user classes, two external inputs and one automated actor. The code contains no login, no user accounts and no roles. Anyone who can open the dashboard in a browser on the host network can use every control, and anyone who can reach the server port can call every endpoint. @tbl:users lists the five classes, what each is responsible for and how each reaches the system. A fuller description of each class is given in Appendix A.

Table [id=users]: User classes, responsibilities and access
| Actor | Type | Responsibilities | Access and authentication |
|---|---|---|---|
| Traffic operator | Human | Watches the intersection; reads the mode, the decisions and the signal states; forces a green; holds all-red; returns control to the AI | Browser dashboard; no login, so every viewer has every right |
| Developer / trainer | Human | Starts the server, the dashboard and the edge runner; chooses perception, policy and output; trains and evaluates the agent; builds demand profiles | Command line on the host PC; reads result files; no dashboard role |
| Camera / video source | External input | Supplies frames for the north, east, south and west approaches as a camera index, an RTSP or HTTP URL, or a video file | Read-only input to the edge; live cameras and RTSP not yet tried |
| RL agent | Automated actor | Receives an observation every 5 s and returns the approach that should get green; cannot switch lights itself | Runs inside the edge process; reaches the lights only through the safety layer |
| Arduino signal controller | Hardware actor (Planned (FYP-II)) | Receives the desired lights every second, drives 12 LEDs, enforces its own safety rules and reports what it shows | USB serial link from the edge PC only |

The table shows that the operator's powers are broad and unprotected. This is acceptable for a laboratory prototype on one machine and is recorded as a security limitation in Section 2.7.4. The RL agent is listed as an actor because it is a separate decision-maker with a defined interface, even though it runs in the same process as the edge controller.

## 2.2 Operating Environment

The prototype runs on a single Windows PC. Every component (edge runner, server, dashboard, simulator) communicates over localhost. @tbl:oe gives the environment statements with the values measured on the development machine.

Table [id=oe]: Operating environment statements
| ID | Statement | Status |
|---|---|---|
| OE-1 | The system shall run on Windows 11 Home (build 10.0.26300). | (Implemented) |
| OE-2 | The system shall run on an Intel Core i5-12400F (6 cores, 12 threads) with 15.8 GB RAM and no GPU use; the NVIDIA RTX 3060 present in the PC is not used because the installed PyTorch 2.11.0 is the CPU build. | (Implemented) |
| OE-3 | The Python components shall run on Python 3.11.0 in a virtual environment; the dashboard shall be built and served with Node v25.8.1 and npm 11.11.1. | (Implemented) |
| OE-4 | The simulator shall be Eclipse SUMO 1.27.1, installed through the Python packages eclipse-sumo, libsumo, traci and sumolib at version 1.27.1. | (Implemented) |
| OE-5 | The dashboard shall be viewed in a Chromium-based browser; no other browser has been tried. | (Partially implemented: only a Chromium-based browser tested) |
| OE-6 | The server shall listen on port 8000 and the dashboard on port 3000 of the same machine; network latency between separate machines has not been measured. | (Partially implemented: single-machine operation only) |
| OE-7 | The edge shall accept recorded video at 1920x1080 and 30 frames per second; cameras and RTSP streams shall be accepted through the same interface. | (Partially implemented: recorded clips only; camera and RTSP not tested) |
| OE-8 | The signal controller hardware shall be an Arduino Uno connected by USB serial at 115200 baud to the edge PC. | (Planned (FYP-II)) |

The SRS assumed an Ubuntu server with 32 GB RAM and an 8 GB GPU. The Windows PC above replaces it, and all measured performance figures in Section 2.7.3 apply to this machine only.

## 2.3 Design and Implementation Constraints

Several choices were fixed before or during development, either by the course scope or by what the available machine could run. @tbl:constraints states each constraint as it holds in the project and sets it against the corresponding constraint of the SRS. The last column gives the reason or consequence of each change.

Table [id=constraints]: Constraints as built compared with SRS v1.0
| ID | Constraint as built | SRS v1.0 constraint | Reason or consequence |
|---|---|---|---|
| CON-1 | The back end shall be written in Python 3.11.0, the dashboard in TypeScript, and the board firmware in the Arduino C++ dialect. (Implemented) | Python 3.10 only | Three languages are needed because the project has a browser and a microcontroller component |
| CON-2 | Vehicle detection shall use Ultralytics YOLOv8 with the pretrained COCO weights and no fine-tuning. (Implemented) | YOLOv8 (Ultralytics) | Kept; no labelled local dataset exists, so detection accuracy on local footage is not measured |
| CON-3 | The learning agent shall be PPO from Stable-Baselines3 2.8.0 on PyTorch 2.11.0 (CPU), warm-started by behaviour cloning of the rule-based controller. (Implemented) | PyTorch 2.x with DQN or PPO | DQN was never built; PPO from a tested library was trained and deployed |
| CON-4 | An Arduino Uno with 12 LEDs shall emulate the intersection's signal controller. (Planned (FYP-II)) | No new physical hardware | Changed: a physical demonstration needs a controller; the SRS interface HI-04 already anticipated a serial controller |
| CON-5 | The web stack shall be React 19.2.5 for the dashboard and FastAPI 0.136.0 for the server. (Implemented) | React 18 and FastAPI | React moved one major version; the dashboard uses only basic hooks |
| CON-6 | System state shall be held in memory; no database and no cache server shall be used. (Implemented) | PostgreSQL 14 and Redis | Not used; logging, history and reports are therefore Future work |
| CON-7 | Only vehicles shall be detected; no faces, plates or biometric data shall be processed and no video shall be stored. (Implemented) | No face recognition or biometrics | Kept |
| CON-8 | The controller shall be evaluated in SUMO simulation and shown on recorded footage in shadow mode; no live junction trial is possible. (Implemented) | Validate on recorded video and simulation | Kept; recorded footage cannot react to the agent's decisions, so SUMO is the only performance evidence |
| CON-9 | The system shall run natively on one Windows PC without containers and in real time on a CPU. (Implemented) | Docker and Docker Compose | Not used; YOLOv8n is needed for the 1 s tick on this CPU (Section 2.7.3) |
| CON-10 | Source code shall be kept under version control in a hosted repository. (Partially implemented: the project folder is not a Git repository) | Git and a private GitHub repository | [PENDING: repository link and history] |

The table shows that CON-4 and CON-6 change the substance of the SRS: hardware is now added and the database is dropped. CON-1, CON-3, CON-5 and CON-9 replace tools or versions. CON-2, CON-7 and CON-8 are kept. The loss of the database has the largest effect on the requirements, because it puts the SRS requirements for history, analytics and reports out of reach in this milestone.

## 2.4 Use case Diagram

@fig:usecase shows the ten use cases of Signal-IQ and the five actors of @tbl:users. The operator uses four use cases on the dashboard side. The developer uses five use cases, all of them through the command line. The camera source feeds the profile builder and shadow mode, the RL agent takes part in shadow mode and in the SUMO demonstration, and the Arduino controller takes part only in the hardware use case. Force green, hold all-red and resume AI extend Monitor intersection, because they are available only while the operator is looking at an intersection. Drive LED signal extends both shadow mode and the SUMO demonstration, and Build demand profile extends Train RL agent.

Figure [id=usecase] file=diagrams/fig_use_case.png width=13: Use case diagram of Signal-IQ

@tbl:uc_summary lists the use cases with their identifiers and status. Appendix A specifies UC-01, UC-02 and UC-10 in detail, because they carry the safety-relevant behaviour.

Table [id=uc_summary]: Use case summary
| ID | Use case | Actors | Description | Status |
|---|---|---|---|---|
| UC-01 | Monitor intersection | Traffic operator | Open an intersection and read mode, control state, approach figures, decisions and signal states | (Implemented) |
| UC-02 | Force green on an approach | Traffic operator | Give one approach green for a fixed time, with yellow and all-red clearance kept | (Implemented) |
| UC-03 | Hold all-red | Traffic operator | Bring all signals to red and keep them there until released | (Implemented) |
| UC-04 | Resume AI control | Traffic operator | Cancel an override or hold so that the policy decides again | (Implemented) |
| UC-05 | Evaluate controllers | Developer / trainer | Compare fixed-time, rule-based and RL controllers on fixed simulation seeds | (Implemented) |
| UC-06 | Train RL agent | Developer / trainer | Warm-start by imitation, train with PPO, keep the best validated checkpoint | (Implemented) |
| UC-07 | Build demand profile from footage | Developer / trainer, camera source | Convert vehicle counts in a clip into a demand profile | (Partially implemented: the tool is written but has not been run) |
| UC-08 | Run shadow mode on footage | Developer / trainer, camera source, RL agent | Run detection and the policy on four clips; decisions are shown, not applied | (Implemented) |
| UC-09 | Drive LED signal via Arduino | Arduino controller | Show the safe lights on four sets of LEDs | (Planned (FYP-II)) |
| UC-10 | Run closed-loop SUMO demo | Developer / trainer, RL agent | Apply the agent's lights to simulated traffic and watch the effect | (Implemented) |

## 2.5 Requirement Identifying Technique

Two techniques were used. Mockup-based requirement analysis covers everything the operator sees on the dashboard. The event-response table technique covers the behaviour of the edge controller, the safety layer and the server, which has almost no user interface. This split follows the template, which recommends event-response tables for systems such as traffic signal control that run mostly in the background.

For the mockup-based part, the dashboard screens were given identifiers: M1 Dashboard Home, M2 Intersection Detail (live monitoring) and M3 Signal Preemption Controls. The dashboard was implemented before this chapter was written, so the screens analysed are screenshots of the implemented pages and not wireframes drawn beforehand. For each screen, every visible element and control was listed, a requirement was derived from it, and the result was checked against the source of the page (Dashboard.tsx and IntersectionDetail.tsx). Requirements derived from M1, M2 and M3 are numbered FR1.x, FR2.x and FR3.x. The element-level tables and the screenshots are in Appendix A; Section 2.6 states the same requirements at feature level.

For the event-response part, the events were identified by following one second of the edge loop and the operator's commands through the system. The result is the requirement groups FR4.x (perception and decision), FR5.x (safety layer), FR6.x (edge-server communication) and FR7.x (training and evaluation tooling), together with @tbl:event_response.

**Change control.** The SRS v1.0 of March 2026 was written before the design settled. During development the scope was reduced to a prototype that can be demonstrated on one PC, and several technology choices changed. This chapter replaces the SRS where they differ. @tbl:changes summarises the main changes. The detailed requirement-by-requirement status of the SRS is given in @tbl:trace, which maps each of the 33 SRS functional requirements to the requirement of this chapter that now covers it, or to Future work (Chapter 6).

Table [id=changes]: Main changes between SRS v1.0 and the system as built
| Aspect | SRS v1.0 (March 2026) | As built | Note |
|---|---|---|---|
| Dashboard framework | React 18 | React 19.2.5 | Only basic hooks are used |
| Learning algorithm | DQN in PyTorch | PPO from Stable-Baselines3 2.8.0 with a behaviour-cloning warm start | DQN was never implemented |
| Simulator | CityFlow | SUMO 1.27.1 | Controlled through libsumo and TraCI |
| Signal controller | Simulated only | Software output now; Arduino Uno and LEDs (Planned (FYP-II)) | HI-04 anticipated a serial controller |
| Persistence and access | PostgreSQL, Redis, JWT login, roles | None; state in memory, no login | Open CORS, no authentication |
| Architecture | One back end | Edge runner and central server, one HTTP report per second | The edge keeps running without the server |
| Tracking | DeepSORT | Two-frame matching for stopped vehicles | DeepSORT is not used anywhere |
| YOLO confidence threshold | 0.50 | 0.40 | Effect on accuracy not measured |
| Signal timing | Minimum green 15 s, maximum green 90 s, all-red 3 s | Minimum green 10 s, maximum green 60 s, yellow 3 s, all-red 1 s | Values set in the configuration file |
| Operator modes | Auto, rule-based, fixed, manual, flash, emergency | Control state ai, override or all-red; the policy is chosen when the edge starts | No flashing-yellow or emergency mode |

The table shows that the largest changes are the architecture and the loss of persistence. The timing values are shorter than the SRS values, and the all-red interval is shorter than the SRS interval; the yellow interval is unchanged.

@tbl:trace lists the SRS functional requirements with their status in the code. Of the 33 requirements, 6 are Implemented (some in a changed form), 12 are Partially implemented and 15 are Future work.

Table [id=trace]: SRS-to-report traceability of the 33 SRS functional requirements
| SRS id | SRS title | Status | New FR id | Note |
|---|---|---|---|---|
| FR-01 | Camera stream connection | Partially implemented | FR4.1 | No auto-reconnect or start-up time guarantee |
| FR-02 | Live and recorded input | Partially implemented | FR4.1 | Cameras untested; no playback-speed control for video |
| FR-03 | Frame extraction and preprocessing | Partially implemented | FR4.2 | Sampling and resize inside YOLO; no blur |
| FR-04 | ROI definition | Partially implemented | FR6.8 | Polygon lanes in the legacy analysis path only |
| FR-05 | Weather and lighting adaptation | Future work | Future work | |
| FR-06 | Real-time vehicle detection | Partially implemented | FR4.2 | Accuracy not measured |
| FR-07 | Vehicle classification | Partially implemented | FR4.2 | Five COCO vehicle classes |
| FR-08 | Multi-object tracking (DeepSORT) | Future work | Future work | Two-frame matching used instead (FR4.3) |
| FR-09 | Lane-wise counting | Implemented | FR4.2 | Changed: per approach, once per second |
| FR-10 | Traffic density estimation | Partially implemented | FR4.4 | Numeric only; no Low, Medium, High labels |
| FR-11 | Vehicle speed estimation | Future work | Future work | |
| FR-12 | RL state representation | Implemented | FR4.4, FR7.1 | Changed: 20 features |
| FR-13 | RL action space | Implemented | FR4.5, FR5.1 | Changed: request green for one approach |
| FR-14 | RL reward function | Implemented | FR7.1 | Changed: halted vehicles weighted by waiting |
| FR-15 | RL agent and policy network | Partially implemented | FR7.4 | PPO only; no DQN |
| FR-16 | RL training in SUMO | Implemented | FR7.4 | About 6,270 episodes |
| FR-17 | Online learning | Future work | Future work | |
| FR-18 | Emergency vehicle detection | Future work | Future work (FR5.8) | |
| FR-19 | Emergency priority override | Partially implemented | FR5.4 | Preempt exists; no automatic trigger |
| FR-20 | Manual override by administrator | Implemented | FR3.2, FR3.3, FR3.4 | Changed: no confirmation, expiry or role check |
| FR-21 | Post-emergency RL resumption | Partially implemented | FR3.4 | Resume on release or on expiry |
| FR-22 | Traffic data logging | Future work | Future work | No database |
| FR-23 | Congestion heatmaps | Future work | Future work | |
| FR-24 | Rush hour prediction | Future work | Future work | Time of day is an RL input instead |
| FR-25 | Incident detection and alerts | Future work | Future work | |
| FR-26 | Authentication and RBAC | Future work | Future work (FR3.6) | |
| FR-27 | Real-time monitoring dashboard | Partially implemented | FR2.1 to FR2.4 | No congestion label or trend |
| FR-28 | Analytics and visualisation screen | Future work | Future work | |
| FR-29 | Incident and alert management screen | Future work | Future work | |
| FR-30 | Traffic signal optimisation screen | Partially implemented | FR2.4, FR3.1 to FR3.4 | No before-and-after chart |
| FR-31 | Reports and decision support | Future work | Future work | |
| FR-32 | System settings screen | Future work | Future work | Settings are command-line options |
| FR-33 | Night-time free-pass mode | Future work | Future work | No dedicated mode |

The table shows that the operator-facing control requirements and the learning requirements survived, mostly in a changed form, while every requirement that depends on a database, on accounts or on extra sensing (weather, speed, emergency vehicles) is deferred.

## 2.6 Functional Requirements

This section lists the functional requirements of Signal-IQ at feature level. Requirements FR1.x to FR3.x are derived from the three dashboard screens of Appendix A. Requirements FR4.x to FR7.x describe the work that happens without a screen and come from the event-response analysis. Each requirement has an identifier, a testable statement with its status, and, where a rule governs it, a business rule. The business rules are defined once in @tbl:br and referred to by number.

Table [id=br]: Business rules
| ID | Business rule |
|---|---|
| BR-01 | A green phase lasts at least 10 s before a normal switch to another approach |
| BR-02 | A green phase lasts at most 60 s; after that the green passes to the approach with a queue that has waited longest, and stays where it is if no approach has a queue |
| BR-03 | Every green ends with a yellow of 3 s |
| BR-04 | A new green starts only after an all-red interval of 1 s |
| BR-05 | At most one approach shows a non-red light at any time |
| BR-06 | An operator override skips the minimum green only; the yellow and all-red intervals are kept |
| BR-07 | An all-red hold lasts until the operator releases it; a forced green lasts 10 to 120 s (the dashboard sends 30 s) and then ends by itself |
| BR-08 | The edge keeps controlling when the server is unreachable and retries every 5 s; the server treats an edge as offline after 5 s without a report |
| BR-09 | The agent observes only what the camera can measure (vehicle count and stopped vehicles per approach), its own controller state and the time of day; per-vehicle waiting time is not an input |
| BR-10 | The policy decides once every 5 s |
| BR-11 | An operator command is applied once per command identifier |
| BR-12 | In shadow mode the decisions are shown but not applied to a real signal, because recorded footage cannot respond to them |
| BR-13 | Detection uses a confidence threshold of 0.40 and the classes car, truck, bus, motorcycle and bicycle |
| BR-14 | No video is stored; the server keeps only the latest annotated frame per approach in memory; no face or plate is processed |
| BR-15 | If the RL model file is missing or cannot be loaded at start-up, the rule-based policy decides instead |
| BR-16 | Training and deployment use the same safety layer, so lost time is identical in both |
| BR-17 | The Arduino firmware refuses conflicting commands, inserts its own yellow and all-red intervals, and runs a fixed cycle after 5 s without a command |
| BR-18 | The three controllers are compared on identical demand and identical noisy observations, with seeds disjoint from the validation seeds |

The rules are the numeric and safety policies that the requirements below refer to. BR-01 to BR-07 define the signal-timing behaviour and are the rules tested in the safety-layer tests of Chapter 5.

### 2.6.1 Recommended Format

The template prescribes a three-column table of feature, requirement and business rule. @tbl:fr_format shows the format with two of our own requirements.

Table [id=fr_format]: Format of the functional requirement tables, with two examples
| Feature (derived from UI) | Functional Requirement (FR-ID: Statement) | Business Rule |
|---|---|---|
| Status badge (M1) | FR1.3: The system shall show for each listed intersection whether it is Autonomous, under Manual Override or offline. (Implemented) | BR-08 |
| Prioritize button (M3) | FR3.2: The system shall let the operator give green to one approach for a fixed time. (Implemented) | BR-06, BR-07 |

In each table the first column names the feature and the mockup it comes from, the second carries the identifier, the statement and the status tag, and the third carries the business rules that apply.

@tbl:fr_m1 lists the requirements derived from the Dashboard Home screen (M1).

Table [id=fr_m1]: Functional requirements derived from M1 Dashboard Home
| Feature (derived from UI) | Functional Requirement (FR-ID: Statement) | Business Rule |
|---|---|---|
| Summary cards (M1) | FR1.1: The system shall show the system-wide average waiting time, the network throughput and the server uptime, and refresh them every 3 s. (Implemented) | The cards appear only while the server answers. With an edge online, wait is the mean over the four approaches and throughput is vehicles passed since the edge came online, scaled to one hour over at least 60 s. In shadow mode no throughput is measured and 0 is shown |
| Intersection list (M1) | FR1.2: The system shall list the monitored intersections with name, location, number of roads and number of cameras, and open the detail screen when one is selected. (Partially implemented: only the first intersection, int-001, has live data; the other three are static entries) | The list is a fixed table in the front-end code, not read from the server |
| Status badge (M1) | FR1.3: The system shall show for each intersection one of Autonomous, Manual Override or System Offline. (Implemented) | BR-08. For int-001: offline without a recent report, Autonomous when the control state is ai, otherwise Manual Override (an all-red hold also shows as Manual Override) |
| Server unreachable (M1) | FR1.4: The system shall keep showing the intersection list when the server is unreachable, with int-001 marked offline. (Implemented) | Summary cards are hidden in that case |
| Other screens (M1) | FR1.5: The system shall provide analytics, incident, report and settings screens from the home screen. (Future work) | Corresponds to SRS FR-28, FR-29, FR-31 and FR-32 |

@tbl:fr_m2 lists the requirements derived from the Intersection Detail screen (M2).

Table [id=fr_m2]: Functional requirements derived from M2 Intersection Detail
| Feature (derived from UI) | Functional Requirement (FR-ID: Statement) | Business Rule |
|---|---|---|
| Header and control badge (M2) | FR2.1: The system shall show the intersection name and location, a Back button, and a badge giving the control state: Autonomous with the policy name, Manual override, All-red hold or Edge controller offline. (Implemented) | Policy names shown: RL agent (PPO), Rule-based, Rule-based (no RL model found), Fixed-time. BR-15 |
| Mode banner (M2) | FR2.2: The system shall show a banner naming the mode (shadow, closed-loop SUMO simulation or live control), a one-sentence explanation, the input source, the output and the local time. (Implemented) | BR-12. Live control is reported only when the Arduino output is in use (Planned (FYP-II)) |
| Approach tiles (M2) | FR2.3: The system shall show one tile per approach (north, east, south, west) with the YOLO-annotated frame in shadow mode, detection-zone bars in simulation, or the recorded clip when no edge reports, and for each the number of vehicles, the number stopped and the wait. (Implemented) | Wait is measured by SUMO in simulation; on video it is the time since that approach last had green while it has a queue, an estimate. Road names are labels in a static list and do not describe the simulated network or the clips |
| Edge Decision panel (M2) | FR2.4: The system shall show the active controller, the latest decision (Hold or Switch to an approach) with its age, and the number of decisions made. (Implemented) | BR-10 |
| Hardware read-back line (M2) | FR2.5: The system shall show, when the Arduino output is used, whether the board is connected, which lights it shows, and any fallback, conflict-fault or state-mismatch flag. (Planned (FYP-II)) | BR-17. The line is written in the page but has not been seen with a real board |
| Digital twin (M2) | FR2.6: The system shall draw a top-down view of the junction with a stop bar per approach coloured by the reported signal state. (Partially implemented: the vehicle markers are an animation, not the measured counts) | The bar colours follow the signal state; the moving dots are generated randomly and must not be read as detections |
| Live update (M2) | FR2.7: The system shall refresh the screen every second over a WebSocket connection and, when no edge controller reports, show how to start one. (Implemented) | The stream carries the state of int-001 only |

@tbl:fr_m3 lists the requirements derived from the signal controls (M3).

Table [id=fr_m3]: Functional requirements derived from M3 Signal Preemption Controls
| Feature (derived from UI) | Functional Requirement (FR-ID: Statement) | Business Rule |
|---|---|---|
| Current Signal Phases (M3) | FR3.1: The system shall list the four approaches with a coloured dot for the current light and the remaining seconds. (Implemented) | While an edge is online the remaining time of a green is shown as an upper bound (for example 59 s), because an early switch is possible |
| Prioritize buttons (M3) | FR3.2: The system shall let the operator give green to one approach for 30 s with one click on the matching Prioritize button. (Implemented) | BR-06, BR-07, BR-11. The server accepts 10 to 120 s; the dashboard always sends 30 s |
| Engage All-Red (M3) | FR3.3: The system shall let the operator hold all signals at red. The button is enabled only while an edge is online. (Implemented) | BR-05, BR-07. The label contains the word Emergency, but the function is a manual hold, not an emergency-vehicle response |
| Resume AI Control (M3) | FR3.4: The system shall let the operator return control to the policy; the button is enabled only while an edge is online and an override or hold is active. (Implemented) | BR-07 |
| Command notice (M3) | FR3.5: The system shall show for 3.5 s a green or red notice with the result of each command, using the server's message on failure. When no edge is online, the Prioritize buttons act on the standalone demonstration cycle and all-red and resume are refused with a message. (Implemented) | The refusal is HTTP status 409 with the text Edge controller is offline |
| Operator authentication (M3) | FR3.6: The system shall let only authenticated, authorised operators use the controls. (Future work) | Corresponds to SRS FR-26 |

@tbl:fr_backend lists the perception and decision requirements of the edge controller.

Table [id=fr_backend]: Functional requirements of edge perception and decision
| Feature (derived from event) | Functional Requirement (FR-ID: Statement) | Business Rule |
|---|---|---|
| Frame sources | FR4.1: The edge shall take one source per approach (north, east, south, west) from a camera index, an RTSP or HTTP URL, or a video file played in real time and looped. (Partially implemented: cameras and RTSP are untested; no automatic reconnect) | The edge does not start if a source cannot be opened |
| Sampling and detection | FR4.2: The edge shall, once per second and per approach, take two frames about 0.3 s apart, detect vehicles with YOLOv8 and report the vehicle count. (Implemented) | BR-13. The weights are pretrained; accuracy on local footage is not measured |
| Stopped-vehicle estimate | FR4.3: The edge shall count as stopped each vehicle in the second frame that matches, one to one, a box in the first frame and moved less than a quarter of its box height. (Implemented) | The count is the camera-measurable queue proxy |
| Observation | FR4.4: The edge shall build a 20-number observation from the counts, the stopped counts, the light holder, a clearance flag, the green time so far, the time since each approach had green, and the time of day. (Implemented) | BR-09. The clock is the system time or a chosen start hour |
| Decision | FR4.5: The edge shall ask the selected policy (RL, rule-based or fixed-time, chosen at start) for the approach that should be green and pass it to the safety layer as a request. (Implemented) | BR-10; applies only in the ai control state |
| Model fallback | FR4.6: The RL policy shall use the rule-based policy if the model file is missing or cannot be loaded. (Partially implemented: the check is made at start-up only; there is no runtime fallback) | BR-15 |
| Simulated perception | FR4.7: The edge shall alternatively read counts and stopped vehicles from SUMO detection zones and step SUMO with the lights it shows. (Implemented) | Zone is the last 80 m of each inbound lane |

@tbl:fr_safety lists the requirements of the safety layer, which sits between every policy or operator command and the lights.

Table [id=fr_safety]: Functional requirements of the signal safety layer
| Feature (derived from event) | Functional Requirement (FR-ID: Statement) | Business Rule |
|---|---|---|
| Minimum green | FR5.1: The safety layer shall keep a green for at least 10 s before a normal switch. (Implemented) | BR-01 |
| Maximum green | FR5.2: The safety layer shall end a green after 60 s and give it to the waiting approach that has waited longest, or keep it if no approach has a queue. (Implemented) | BR-02 |
| Clearance | FR5.3: The safety layer shall show yellow for 3 s after every green, then all-red for 1 s, and shall never show two non-red lights. (Implemented) | BR-03, BR-04, BR-05 |
| Operator preemption | FR5.4: The safety layer shall let an operator request skip the minimum green and still keep the clearance. (Implemented) | BR-06 |
| All-red hold | FR5.5: The safety layer shall bring the junction to all-red through yellow and keep it there until released. (Implemented) | BR-07 |
| Shared safety layer | FR5.6: The training environment and the edge controller shall use the same safety layer. (Implemented) | BR-16 |
| Board-side safety | FR5.7: The Arduino firmware shall refuse a command with more than one non-red light, enforce yellow and all-red itself, and run a fixed cycle after 5 s without a command. (Planned (FYP-II)) | BR-17. Written, not compiled or run on a board |
| Emergency vehicle priority | FR5.8: The system shall detect emergency vehicles and request a preemption automatically. (Future work) | The preempt function exists; the detector cannot output an emergency class |

@tbl:fr_link lists the requirements of the edge-server link and the server.

Table [id=fr_link]: Functional requirements of edge-server communication
| Feature (derived from event) | Functional Requirement (FR-ID: Statement) | Business Rule |
|---|---|---|
| Status report | FR6.1: The edge shall send its state to the server once per second. (Implemented) | Fields are listed in @tbl:edge_msg |
| Command in reply | FR6.2: The server shall return the pending operator command in the reply to the report, and the edge shall apply each command once. (Implemented) | BR-11 |
| Autonomous operation | FR6.3: The edge shall keep perceiving, deciding and showing lights when the server is unreachable, retry every 5 s and resume reporting when the server returns. (Implemented) | BR-08 |
| Offline detection | FR6.4: The server shall treat an edge as offline after 5 s without a report. (Implemented) | BR-08 |
| Annotated frames | FR6.5: The server shall keep the latest annotated frame of each approach in memory and serve it as a JPEG image. (Implemented) | BR-14 |
| Live stream | FR6.6: The server shall send the signal state, lane metrics and edge status to connected dashboards every second. (Partially implemented: the stream is bound to int-001) | One intersection works end to end |
| Command relay and validation | FR6.7: The server shall validate every request body and relay force, all-red and release commands to the edge; all-red and release shall be refused when no edge is online. (Implemented) | Approach id must match lane_ followed by a number; duration 10 to 120 s |
| Auxiliary endpoints | FR6.8: The server shall provide a one-frame analysis endpoint with lane split and rule-based green times, signal state, metrics and health endpoints. (Implemented) | The analysis endpoint belongs to the earlier FYP-I pipeline |

@tbl:fr_tools lists the requirements of the offline training and evaluation tools.

Table [id=fr_tools]: Functional requirements of training and evaluation tooling
| Feature (derived from event) | Functional Requirement (FR-ID: Statement) | Business Rule |
|---|---|---|
| Simulation environment | FR7.1: The tools shall provide a SUMO four-way junction and a Gymnasium environment with a 20-number observation, four actions (request green for one approach), a 5 s decision interval and a reward that penalises halted vehicles, more for approaches that have waited long. (Implemented) | BR-09, BR-16. Observation counts carry multiplicative noise of 0.10 standard deviation to imitate detection error |
| Demand profiles | FR7.2: The tools shall provide four time-of-day demand profiles (morning rush, midday, evening rush, night) and load measured profiles from a file when present. (Implemented) | The default profiles are synthetic, not measured |
| Profiles from footage | FR7.3: The tools shall turn a video clip into a demand profile by counting unique vehicles. (Partially implemented: written but not run) | Needs clips of at least 60 s per approach |
| Training | FR7.4: The tools shall warm-start a PPO agent by imitating the rule-based controller, train it, score checkpoints on validation episodes and keep the best. (Implemented) | Checkpoint score is the mean ratio of RL wait to rule-based wait |
| Evaluation | FR7.5: The tools shall compare fixed-time, rule-based and RL control per period and write result files. (Implemented) | BR-18; 20 episodes per period |
| Automated tests | FR7.6: The project shall include automated tests for the safety layer, the stopped-vehicle matcher, the Arduino driver, the edge and server link, and the SUMO environment. (Implemented) | 21 tests pass |

The seven tables define 47 requirements: 36 are Implemented, 6 are Partially implemented, 2 are Planned (FYP-II) and 3 are Future work. The business rules in @tbl:br are shared across them.

@tbl:event_response gives the event-response view of the edge controller, the safety layer and the server. Each row combines an event, the state in which it occurs and the response. Durations are those of BR-01 to BR-08.

Table [id=event_response]: Event-response table of the edge controller, safety layer and server
| Event | System state | Response |
|---|---|---|
| One-second tick of the edge loop | Video perception; control state ai | 1. Read a frame per approach and a second frame about 0.3 s later. 2. Detect vehicles and count those stopped. 3. Apply any new operator command. 4. Advance the safety layer by 1 s. 5. Send the lights to the output. 6. Send the report to the server |
| One-second tick of the edge loop | SUMO perception | 1. Read counts and stopped vehicles from the detection zones. 2. Advance the safety layer. 3. Step SUMO by 1 s with the lights shown. 4. Send the report |
| Decision interval reached (every 5th tick) | Control state ai | 1. Build the observation. 2. Ask the policy for an approach. 3. Pass the request to the safety layer. 4. Store the decision and add one to the decision count |
| Policy requests the approach that already has green | Green phase | Clear the pending request; the green continues |
| Policy requests another approach | Green held for less than 10 s | Keep the request pending; start the yellow only when 10 s of green are reached and the request still stands |
| Policy requests another approach | Green held for 10 s or more | 1. Yellow for 3 s. 2. All-red for 1 s. 3. Green to the requested approach |
| Green reaches 60 s | Another approach has a queue | 1. Yellow for 3 s. 2. All-red for 1 s. 3. Green to the queued approach that has waited longest |
| Green reaches 60 s | No other approach has a queue | Keep the green (remaining time shown as 0); switch when a queue appears or the policy requests another approach |
| Operator forces green (command force) | Edge online; any control state | 1. Set control state to override. 2. Skip the minimum green. 3. Yellow, all-red, then green to the chosen approach. 4. Repeat the request every second until expiry |
| Forced duration expires | Control state override | 1. Return to the ai state. 2. Clear the preemption. 3. The forced approach keeps its green until the next decision or the maximum green. 4. The server drops the expired command |
| Operator holds all-red (command all_red) | Edge online | 1. Set control state to all_red. 2. Current green goes to yellow for 3 s. 3. Hold all-red. 4. Make no policy decisions while held |
| Operator releases control (command auto) | Override or all-red hold | 1. Return to the ai state. 2. After the 1 s all-red, give green to the queued approach that has waited longest, or to the previous holder if none waits. 3. Resume decisions every 5 s |
| Operator presses all-red or resume | Edge offline at the server | Reject all-red and release with HTTP 409; the dashboard shows the message in a red notice |
| Report fails or times out (0.5 s) | Server unreachable | 1. Log one warning. 2. Keep perceiving, deciding and showing lights. 3. Retry every 5 s. 4. The dashboard shows the edge offline after 5 s |
| First successful report after a failure | Server reachable again | 1. Log that the server is reachable. 2. Report every second. 3. Apply the command in the reply if it has a new identifier |
| RL model file missing or unloadable | Edge start-up | 1. Log a warning. 2. Use the rule-based policy. 3. The dashboard shows Rule-based (no RL model found) |
| A feed returns no frame | Video perception | Count that approach as empty for that tick; no reconnect is attempted (automatic reconnect is Future work) |
| A video source cannot be opened | Edge start-up | Stop with an error before any control starts |
| Board status differs from the command, or reports F or X | Arduino output in use | 1. Mark mismatch, fallback or conflict fault in the read-back. 2. Show the flag on the dashboard. 3. Keep sending commands; the firmware stays the safety authority. (Planned (FYP-II)) |

The table shows that every normal and abnormal path ends in a state where at most one approach is non-red and the clearance times are respected. The rows on the server and the board show that the edge never waits for either of them.

## 2.7 Non-Functional Requirements

This section states the quality requirements of the prototype in measurable terms. Where a measurement exists, it comes from the benchmark run of 18 October 2026 on the development PC (CPU only, one run, no repeated trials) or from the test suite. Where an SRS target has not been measured, the table says so and does not claim it.

### 2.7.1 Reliability

@tbl:nfr_rel lists the reliability requirements.

Table [id=nfr_rel]: Reliability requirements
| ID | Requirement | Evidence | Status |
|---|---|---|---|
| REL-1 | The signal state shall never show two non-red lights and a green shall always end through yellow. | A 20,000-step random test of the safety layer; 21 tests pass | (Implemented) |
| REL-2 | The edge shall keep controlling the junction when the server is unreachable. | Checked manually by running the edge without the server; by design in the client | (Implemented) |
| REL-3 | The system shall run the rule-based policy when the RL model cannot be loaded. | Checked at start-up only | (Partially implemented: no fallback if the policy fails while running) |
| REL-4 | The Arduino board shall fall back to a fixed cycle after 5 s without a command. | Written in the firmware; not run on a board | (Planned (FYP-II)) |
| REL-5 | A camera feed that is lost shall be reconnected automatically. | None | (Future work) |
| REL-6 | Availability of 99.5 % and a mean time between failures above 720 h (SRS targets). | No run-time record exists, so neither is claimed | (Future work) |

The table shows that reliability rests on the safety layer and on the edge's independence from the server. The consequence of a server failure is limited to losing the dashboard and the operator commands; the junction continues to run. By the code, a held all-red also stays in force if the server is lost, because only a release command ends it; this case has not been tested.

### 2.7.2 Usability

@tbl:nfr_use lists the usability requirements.

Table [id=nfr_use]: Usability requirements
| ID | Requirement | Evidence | Status |
|---|---|---|---|
| USE-1 | An operator shall reach any control within three clicks of the home screen. | Home, then an intersection card, then the button: two clicks | (Implemented) |
| USE-2 | The control state and the mode shall always be visible at the top of the detail screen. | Badge and banner are at the top | (Implemented) |
| USE-3 | Every status colour shall be accompanied by a text label or a number. | Badges carry text; signal rows carry the approach name and seconds. No formal accessibility audit has been done | (Implemented) |
| USE-4 | The result of every command shall be shown within the same screen for 3.5 s in plain language. | Notice component | (Implemented) |
| USE-5 | Controls that cannot act in the current state shall be disabled. | All-red and resume are disabled when no edge is online; resume also when control is ai | (Implemented) |
| USE-6 | The layout shall work from 1366x768 up to 1920x1080. | Home grids lose columns at 1024 px and 640 px; the detail screen keeps two columns; 1366x768 not tested | (Partially implemented: detail screen not adapted to narrow widths) |
| USE-7 | A new operator shall learn the controls within 10 minutes (SRS target). | [PENDING: usability study] | (Future work) |

### 2.7.3 Performance

@tbl:nfr_per lists the performance requirements with the measured values. All figures are for the development PC with PyTorch on the CPU. The latency tests used the placeholder clips, so detection counts and therefore post-processing cost apply to that footage only.

Table [id=nfr_per]: Performance requirements and measured values
| ID | Requirement | Measured value | Status |
|---|---|---|---|
| PER-1 | The detector used on the edge shall process at least 10 frames per second on the CPU. | YOLOv8n through the project wrapper: median 33.1 ms, 95th percentile 54.5 ms, 30.2 frames per second (100 frames). YOLOv8m: median 142.0 ms, 7.0 frames per second | (Partially implemented: met with the YOLOv8n weights; the default weights in the configuration file are YOLOv8m, which miss the target) |
| PER-2 | One edge tick with four 1080p feeds shall finish within the 1 s control period. | YOLOv8n: median 0.331 s, 95th percentile 0.532 s, maximum 0.707 s, no tick over 1 s in 30 ticks | (Implemented) |
| PER-3 | One RL decision shall take at most 200 ms. | Median 0.197 ms, 95th percentile 0.306 ms over 2,000 calls | (Implemented) |
| PER-4 | The server shall answer the endpoints used by the dashboard within 500 ms at the 95th percentile. | Health, signal and metrics: 95th percentile 1.39, 1.28 and 1.35 ms; edge report with frames: median 1.73 ms, 95th percentile 2.05 ms (200 sequential requests each, localhost, one client) | (Implemented) |
| PER-5 | The safety layer shall add negligible time to a tick. | One tick: median 0.8 microseconds over 100,000 calls | (Implemented) |
| PER-6 | The edge shall sample each of the four feeds once per second; the SRS target of 8 frames per second per stream is not met by design. | Two frames per feed per second | (Implemented) |
| PER-7 | The dashboard shall load within 5 s. | [PENDING: benchmark] | (Future work) |

The table shows that the YOLOv8n model fits the one-second tick with about three times headroom at the median, while YOLOv8m does not (eight inferences of 145 ms would need over a second). The server-side numbers measure handling cost only; they say nothing about network latency or concurrent users, which were not tested. No detection-accuracy figure exists, because no labelled local footage is available.

### 2.7.4 Security

Signal-IQ has few security features. @tbl:nfr_sec states what exists and what is Future work. The server has no authentication and its cross-origin policy accepts every origin, so any client that can reach port 8000 can read the state and issue override commands. This is a known limitation of the prototype. Login, HTTPS, rate limiting and an audit log are Future work.

Table [id=nfr_sec]: Security requirements
| ID | Requirement | Evidence | Status |
|---|---|---|---|
| SEC-1 | The server shall validate every request body and reject malformed input. | Pydantic models; approach id pattern; duration 10 to 120 s | (Implemented) |
| SEC-2 | The system shall store no personal data and no video. | Frames processed in memory; only the latest annotated JPEG per approach kept in server memory; no faces or plates processed | (Implemented) |
| SEC-3 | Only authenticated users shall issue commands, with roles and a lockout after repeated failures. | None; all endpoints are open | (Future work) |
| SEC-4 | Communication shall be encrypted in transit. | Plain HTTP and WebSocket on localhost | (Future work) |
| SEC-5 | The server shall accept requests only from the dashboard origin. | Cross-origin policy allows all origins | (Future work) |
| SEC-6 | The server shall limit the rate of requests and keep an audit log of interventions. | None; interventions appear in the text log only | (Future work) |
| SEC-7 | The board shall not accept a command that would show conflicting greens. | Firmware rule; not run on a board | (Planned (FYP-II)) |
| SEC-8 | Database encryption and secret storage. | No database; no secrets in the code | (Out of scope) |

## 2.8 External Interface Requirements

Signal-IQ talks to people through a browser, to its own components through HTTP, WebSocket and serial links, and to a few external libraries and tools. This section lists those interfaces.

### 2.8.1 User Interfaces Requirements

The dashboard is a single-page React application with two screens: the home screen and the intersection detail screen. @tbl:ui_rules lists the interface rules that are implemented, followed by what is absent. The screens themselves are shown in Appendix A.

Table [id=ui_rules]: User interface rules implemented in the dashboard
| Item | Rule implemented | Status |
|---|---|---|
| Theme | Dark theme: page background #0F172A, cards #1E293B, primary text #F8FAFC, secondary text #94A3B8 | (Implemented) |
| Fonts | Fira Sans for text and Fira Code for numbers and the banner detail line; the fonts are fetched from Google Fonts, so a system font is used offline | (Implemented) |
| Status colours | Green #22C55E for a green light and Autonomous; amber #F59E0B for a yellow light and Manual Override; red #EF4444 for a red light, all-red hold and offline; blue #38BDF8 as accent | (Implemented) |
| Status banner | A banner at the top of the detail screen names the mode and states whether decisions are applied or only shown | (Implemented) |
| Controls | Prioritize buttons with a green outline, a red all-red button and a neutral Resume AI button; unavailable buttons are dimmed and disabled | (Implemented) |
| Messages | A coloured notice for 3.5 s with the result of each command; plain-language server messages | (Implemented) |
| Layout | Cards in two columns on the home screen, one column below 1024 px; the detail screen uses two columns at all widths | (Partially implemented: the detail screen is not responsive) |
| Navigation | A Back button on the detail screen; no menu bar, no active-page indicator | (Implemented) |
| Absent | Login screen, role-based views, tooltips, skeleton loading screens, charts, tables with sorting, keyboard shortcuts, a mobile layout, localisation | (Future work) |

The SRS colour theme of dark blue and white with orange for manual mode was not followed. The dark theme was chosen for a control-room style display and the status colours follow the usual signal colours.

### 2.8.2 Software interfaces

@tbl:sw_if lists the software components that Signal-IQ uses, with the versions installed on the development PC. The identifiers can be cited from other chapters.

Table [id=sw_if]: Software interfaces and installed versions
| ID | Component | Version | Used for | Status |
|---|---|---|---|---|
| SI-1 | Ultralytics (YOLOv8) | 8.4.38 | Vehicle detection with pretrained COCO weights (yolov8n.pt, yolov8m.pt) | (Implemented) |
| SI-2 | OpenCV (opencv-python) | 4.13.0.92 | Video capture, frame decoding, annotation and JPEG encoding | (Implemented) |
| SI-3 | PyTorch and torchvision | 2.11.0 (CPU) and 0.26.0 | Backend of YOLO and of the PPO agent | (Implemented) |
| SI-4 | Stable-Baselines3 | 2.8.0 | PPO training and deployment | (Implemented) |
| SI-5 | Gymnasium | 1.2.3 | Environment interface for training | (Implemented) |
| SI-6 | Eclipse SUMO with libsumo, traci and sumolib | 1.27.1 | Traffic simulation; libsumo for training, traci for the GUI | (Implemented) |
| SI-7 | NumPy | 2.4.4 | Numerical arrays | (Implemented) |
| SI-8 | FastAPI, Starlette, Pydantic | 0.136.0, 1.0.0, 2.13.1 | Server, WebSocket and request validation | (Implemented) |
| SI-9 | Uvicorn and websockets | 0.44.0 and 16.0 | Server process and WebSocket transport | (Implemented) |
| SI-10 | Requests | 2.33.1 | Edge client posting reports to the server | (Implemented) |
| SI-11 | pyserial | 3.5 | USB serial link to the Arduino | (Planned (FYP-II)) |
| SI-12 | Pygame | 2.6.1 | Legacy FYP-I intersection simulation | (Implemented) |
| SI-13 | pytest and httpx | 9.0.3 and 0.28.1 | Automated tests and the in-process test client | (Implemented) |
| SI-14 | React and react-dom | 19.2.5 | Dashboard | (Implemented) |
| SI-15 | TypeScript, react-scripts | 4.9.5 and 5.0.1 | Dashboard build chain | (Implemented) |
| SI-16 | Axios and lucide-react | 1.15.2 and 1.14.0 | REST calls and icons in the dashboard | (Implemented) |
| SI-17 | Node.js and npm | v25.8.1 and 11.11.1 | Dashboard build and development server | (Implemented) |
| SI-18 | Chromium-based browser | Not recorded | Viewing the dashboard | (Implemented) |
| SI-19 | Google Fonts service | Online service | Fira fonts for the dashboard; optional | (Implemented) |
| SI-20 | Arduino toolchain | Not installed | Compiling the sketch for the Uno | (Planned (FYP-II)) |

Several packages are declared but not used by the code: Tailwind CSS 4.2.4 and Recharts in the dashboard, and psycopg2-binary, redis, loguru and python-dotenv in the Python requirements. They are not interfaces and are not counted. The SRS interfaces to DeepSORT, PostgreSQL, Redis and Chart.js do not exist in the code.

### 2.8.3 Hardware interfaces

The hardware interface is the signal controller board and the cameras. Both are connected to the edge PC. The board is Planned (FYP-II): the firmware sketch and the driver exist, the driver has been tested against a fake serial port, and the sketch has not been compiled or run on a board.

The board is an Arduino Uno with 12 LEDs, one red, one yellow and one green per approach, each in series with a 220 to 330 ohm resistor to ground. For approach i, counted 0 to 3 for north, east, south and west, the pins are red 2+3i, yellow 3+3i and green 4+3i. @tbl:hw_if gives the resulting assignment.

Table [id=hw_if]: Arduino pin assignment and interface characteristics
| Item | Value | Status |
|---|---|---|
| North (i = 0) | Red pin 2, yellow pin 3, green pin 4 | (Planned (FYP-II)) |
| East (i = 1) | Red pin 5, yellow pin 6, green pin 7 | (Planned (FYP-II)) |
| South (i = 2) | Red pin 8, yellow pin 9, green pin 10 | (Planned (FYP-II)) |
| West (i = 3) | Red pin 11, yellow pin 12, green pin 13 | (Planned (FYP-II)) |
| Link to the PC | USB serial, 115200 baud; the PC finds the port from its description (Arduino, CH340 or USB serial) and reconnects every 3 s | (Planned (FYP-II)) |
| Camera inputs | One source per approach: camera index, RTSP or HTTP URL, or video file; recorded 1920x1080 clips at 30 frames per second tested; RTSP not tried | (Partially implemented: cameras and RTSP untested) |

The table shows that pins 2 to 13 are all used, while pins 0 and 1 stay with the USB serial link. The PC waits 2 s after opening the port because opening it resets the Uno.

### 2.8.4 Communications interfaces

Signal-IQ uses four communication paths: a serial line between the edge and the board, an HTTP report from the edge to the server, REST and WebSocket between the server and the dashboard, and TraCI between the edge and SUMO. TraCI is handled by the SUMO library and is not specified further here.

The serial protocol consists of two ASCII lines, terminated by a line feed. @tbl:serial defines them. The PC sends its command every second, which also acts as a heartbeat. The board answers on every command and every 500 ms.

Table [id=serial]: Serial protocol between the edge PC and the Arduino
| Item | Format | Meaning |
|---|---|---|
| Command (PC to board) | L,GRRR | Desired light per approach in the order north, east, south, west; each letter is G, Y or R; sent every second |
| Status (board to PC) | S,GRRR,N | Lights actually shown, in the same order, followed by a flag |
| Flag N | S,GRRR,N | Normal operation |
| Flag F | S,GRRR,F | Fallback: no valid command for 5 s, fixed cycle running (15 s green, 3 s yellow, 1 s all-red per approach) |
| Flag X | S,GRRR,X | Fault: the last command had more than one non-red light; all lights were set to red |
| Invalid line | Any other text | Ignored by the board; it does not count as a heartbeat |
| Link settings | 115200 baud, line feed terminator | Fixed in the configuration file and the firmware |

The table shows that the board reports what it actually shows, so the PC can detect a difference between command and reality. The board is in the fallback state from power-up until it receives its first valid command. All entries are (Planned (FYP-II)); the PC side is tested only with a fake port.

The edge sends one report per second to the server by HTTP POST. @tbl:edge_msg lists its fields as they are written by the edge. The server requires only intersection_id, ts, signal_state and lanes; the other fields are optional.

Table [id=edge_msg]: Fields of the edge report (POST /edge/report)
| Field | Content | Notes |
|---|---|---|
| intersection_id | Identifier, for example int-001 | Required |
| ts | Time stamp in seconds | Required |
| mode | shadow, simulation or live | live only with the Arduino output |
| perception, output, policy | Source label, output name, policy name | For example recorded video, simulated, rl_ppo |
| control | ai, override or all_red | Operator state |
| phase, green_lane | GREEN, YELLOW or ALL_RED; lane_0 to lane_3 | Current safety-layer phase and holder |
| signal_state | lane_i with signal and remaining seconds | Required |
| lanes | lane_i with count, queue, avg_wait, passed | Required; passed is empty on video |
| decision | approach, lane, keep, at, counts, queues | Latest policy decision |
| decisions, hour | Decision count; local hour of day | |
| hardware | lights, fallback, fault, connected, mismatch | Read-back from the output |
| frames | lane_i with a base64 JPEG, 480 px wide | Optional |

The report lists the state that the dashboard needs and nothing else. In the reply the server returns an object with one field, command, which is empty or one of the commands in @tbl:commands.

Table [id=commands]: Operator commands returned to the edge
| Command type | Fields | Edge behaviour |
|---|---|---|
| force | id, lane (0 to 3), duration, expires, issued | Preempt to the lane; resume the AI when the duration has passed |
| all_red | id, issued | Hold all-red until released |
| auto | id, issued | Release holds and resume the policy |

The server offers the REST endpoints in @tbl:rest and one WebSocket. The approach id has the form lane_0 to lane_3 and the optional query parameter intersection_id defaults to int-001. Errors use the HTTP status 400 for invalid input, 404 for a missing frame, 409 when no edge is online and 503 when a component is not initialised.

Table [id=rest]: REST and WebSocket endpoints of the server
| Method and path | Request | Response | Purpose |
|---|---|---|---|
| POST /analyze | image_b64, num_lanes (1 to 8) | lanes (count, density, queue_length), total_vehicles, frame_width, frame_height | One-frame analysis (earlier pipeline) |
| GET /signal | none | lanes (signal, remaining), current_green_lane, cycle_count | Current signal state |
| POST /override | lane_id, duration (10 to 120, default 30) | success, lane_id, duration, message | Force green; relayed to the edge if online |
| POST /override/all-red | none | success, command | Hold all-red; 409 if no edge |
| POST /override/release | none | success, command | Return control to the AI; 409 if no edge |
| POST /edge/report | Edge report (@tbl:edge_msg) | command | Edge state in, pending command out |
| GET /edge/{id}/frame/{lane} | none | JPEG image | Latest annotated frame; 404 if none |
| GET /intersections | none | Status object per reporting intersection | Online state, mode, policy, control |
| GET /metrics | none | lanes, global_avg_wait, global_throughput, uptime_seconds | Performance figures |
| GET /health | none | status, uptime_seconds, version | Health check |
| WS /ws/live | none | LiveUpdateMessage once per second | Live dashboard stream |

The WebSocket message has the fields timestamp, signal_state, lane_metrics and edge. The edge object carries online, mode, perception, output, policy, control, phase, green_lane, decision, decisions, hour, hardware and the list of lanes that have a frame; when no edge is online it carries only online (false) and last_seen. All interfaces use JSON over plain HTTP on localhost. TLS is Future work (SEC-4).
