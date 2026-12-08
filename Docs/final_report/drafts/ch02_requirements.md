# Chapter 2: Requirement Analysis

This chapter states what Signal-IQ must do at the end of the project: a software edge controller, agents trained in the SUMO simulator, a central server with a traffic log, and a browser dashboard with sign-in. Where the Software Requirements Specification (SRS) v1.0 of March 2026 and the code differ, the code is the reference (Section 2.5).

Every requirement carries exactly one status tag: (Implemented), (Partially implemented: with the missing part named), (Future work) or (Out of scope). The Arduino signal controller planned at the 60 % milestone is (Out of scope): the team chose a software-only system in the final phase. Identifier prefixes are OE (operating environment), CON (constraint), UC (use case), FR (functional requirement), BR (business rule), REL, USE, PER and SEC (non-functional requirements) and SI (software interface).

## 2.1 User Classes and Characteristics

Signal-IQ has three signed-in human roles, a developer, one external input and an automated actor. @tbl:users lists them; Appendix A describes them further.

Table [id=users]: User classes, responsibilities and access
| Actor | Type | Responsibilities | Access |
|---|---|---|---|
| Viewer | Human | Watches junctions, camera feeds, analytics and events | Dashboard; read-only |
| Traffic operator | Human | Everything a viewer does; forces a green, holds all-red, requests emergency priority, resumes the AI, sends a simulated ambulance, draws lane regions | Dashboard; operator role |
| Administrator | Human | Everything an operator does; manages accounts and alert thresholds | Dashboard; admin role |
| Developer / trainer | Human | Starts the processes; trains, fine-tunes and evaluates models | Command line on the host PC |
| Camera / video source | External input | Supplies frames for four approaches (camera index, RTSP or HTTP URL, or video file) | Read-only |
| RL agent | Automated actor | Receives an observation every 5 s and returns the approach to get green | In the edge process; reaches the lights only through the safety layer |

## 2.2 Operating Environment

The prototype runs on one Windows PC and every component communicates over the loopback network (@tbl:oe).

Table [id=oe]: Operating environment statements
| ID | Statement and status |
|---|---|
| OE-1 | The system shall run on Windows 11 Home (build 10.0.26300). (Implemented) |
| OE-2 | The system shall run on an Intel Core i5-12400F with 15.8 GB RAM and an NVIDIA RTX 3060 (12 GB) used by YOLO through PyTorch 2.11.0 with CUDA 12.8; without a GPU the detector falls back to the processor. (Implemented) |
| OE-3 | The system shall use Python 3.11.0 in a virtual environment, Node v25.8.1 with npm 11.11.1 for the dashboard, and Eclipse SUMO 1.27.1. (Implemented) |
| OE-4 | The dashboard shall be viewed in a Chromium-based browser. (Partially implemented: only a Chromium-based browser tested) |
| OE-5 | The server shall listen on port 8000 and the dashboard on port 3000, and the edge shall accept 1920x1080 video from clips, cameras or RTSP. (Partially implemented: one machine and recorded clips only) |

The SRS assumed an Ubuntu server with 32 GB RAM and an 8 GB GPU; performance figures in Section 2.7.3 apply to this PC only.

## 2.3 Design and Implementation Constraints

@tbl:constraints states each constraint as built against the SRS.

Table [id=constraints]: Constraints as built compared with SRS v1.0
| ID | Constraint as built | SRS v1.0 constraint and consequence |
|---|---|---|
| CON-1 | Python 3.11.0 back end with FastAPI 0.136.0; TypeScript dashboard with React 19.2.5. (Implemented) | Python 3.10, React 18 and FastAPI |
| CON-2 | Detection by YOLOv8n fine-tuned on BMD-45 with ByteTrack; agents PPO and DQN from Stable-Baselines3 2.8.0, warm-started by imitating the rule-based controller. (Implemented) | YOLOv8 and DeepSORT; DQN or PPO. ByteTrack replaced DeepSORT because it is built into Ultralytics |
| CON-3 | Software only; no signal hardware is driven. (Implemented) | No new hardware in the SRS; the Arduino board added at the 60 % milestone was dropped (Out of scope) |
| CON-4 | One SQLite file for traffic samples and events; no cache server. (Implemented) | PostgreSQL 14 and Redis replaced; a single PC needs no database server |
| CON-5 | Only vehicles detected; no faces, plates or biometrics; no stored video. (Implemented) | Same as the SRS |
| CON-6 | Evaluation in SUMO plus shadow mode on recorded footage; no live junction trial. (Implemented) | Same as the SRS; footage cannot react to the agent, so SUMO is the only performance evidence |
| CON-7 | Native on one Windows PC, no containers. (Implemented) | Docker dropped (Out of scope) |
| CON-8 | Version control with Git, hosted on GitHub. (Implemented) | Same as the SRS |

## 2.4 Use case Diagram

@fig:usecase shows the use cases and actors. The viewer, operator and administrator share Monitor intersection; the operator's controls extend it, and the administrator adds account and threshold management.

Figure [id=usecase] file=diagrams/fig_use_case.png width=7.5: Use case diagram of Signal-IQ

@tbl:uc_summary lists the use cases. Appendix A specifies UC-02, which carries the safety-relevant operator behaviour.

Table [id=uc_summary]: Use case summary
| ID | Use case and status | Actors |
|---|---|---|
| UC-01 | Monitor intersection (mode, control state, approach figures, decisions, signals, events) (Implemented) | Viewer, operator, administrator |
| UC-02 | Force green on an approach, keeping the clearance (Implemented) | Operator |
| UC-03 | Hold all-red until released (Implemented) | Operator |
| UC-04 | Resume AI control after an override, hold or emergency (Implemented) | Operator |
| UC-05 | Evaluate the controllers on fixed seeds (Implemented) | Developer |
| UC-06 | Train an RL agent (imitation warm start, PPO or DQN, best checkpoint) (Implemented) | Developer |
| UC-07 | Run shadow mode on four camera feeds (decisions shown, not applied) (Implemented) | Developer, camera source, RL agent |
| UC-08 | Run closed-loop SUMO demo and send a simulated ambulance (Implemented) | Operator, developer, RL agent |
| UC-09 | Sign in; manage accounts and alert thresholds (Implemented) | All roles; administrator |
| UC-10 | View analytics and heatmap; export CSV and PDF (Implemented) | Viewer, operator, administrator |
| UC-11 | Draw lane regions on a camera (Implemented) | Operator |
| UC-12 | Fine-tune and measure the detector (Implemented) | Developer |

## 2.5 Requirement Identifying Technique

Mockup-based requirement analysis covers what the users see on the dashboard; the event-response technique covers the edge controller, safety layer and server, which have almost no interface. The screens were named M1 Dashboard Home, M2 Intersection Detail and M3 Live Junction. They are screenshots of the implemented pages, not earlier wireframes: each visible element was listed, a requirement derived from it and checked against the page source. The element-level tables are in Appendix A; Section 2.6 states them as FR1.x to FR3.x. Events for the second part were found by following one second of the edge loop and the operator's commands, giving FR4.x to FR7.x and @tbl:event_response.

**Change control.** The SRS was written before the design settled. @tbl:changes lists the changes not already in @tbl:constraints. Two SRS modules were dropped as design decisions rather than left unfinished. Weather and lighting adaptation (M-04) is not needed because the Safe City cameras adjust exposure themselves. Video preprocessing (M-02), such as blurring or stabilising frames, is not needed because the cameras are fixed, YOLO resizes frames itself, and the BMD-45 measurement in Chapter 4 shows good accuracy on raw frames.

Table [id=changes]: Further changes between SRS v1.0 and the system as built
| Aspect | SRS v1.0 (March 2026) | As built |
|---|---|---|
| Simulator | CityFlow | SUMO 1.27.1, left-hand traffic |
| Architecture | One back end | Edge runner plus central server, one report per second; the edge runs without the server |
| Access | JWT login, roles | Signed tokens (HMAC-SHA256), three roles; CORS still open |
| Tracking | DeepSORT | ByteTrack |
| YOLO threshold; timing | 0.50; minimum green 15 s, maximum 90 s, all-red 3 s | 0.40; minimum green 10 s, maximum 60 s, yellow 3 s, all-red 1 s (configuration values) |
| Operator modes | Auto, rule-based, fixed, manual, flash, emergency | Control state ai, override, all-red or emergency; no flashing-yellow mode |
| Heatmap | Accident hotspots | Congestion hotspots by approach and hour; no accident data exists |

@tbl:trace maps the 33 SRS functional requirements to this chapter: 22 Implemented (some changed), 6 Partially implemented, 4 Future work and 1 Out of scope.

Table [id=trace]: SRS-to-report traceability of the 33 SRS functional requirements
| SRS requirement | Status | Covered by; note |
|---|---|---|
| FR-01 Camera stream connection | Partially implemented | FR4.1; reconnect every 5 s; live cameras untested |
| FR-02 Live and recorded input | Partially implemented | FR4.1; cameras and RTSP untested |
| FR-03 Frame extraction | Implemented | FR4.2; no preprocessing by design |
| FR-04 ROI definition | Implemented | FR2.8, FR4.3; lane regions |
| FR-05 Weather adaptation | Out of scope | Design decision (Section 2.5) |
| FR-06 Vehicle detection | Implemented | FR4.2; accuracy measured on BMD-45 |
| FR-07 Vehicle classification | Implemented | FR4.2; six classes |
| FR-08 Tracking | Implemented | FR4.2; ByteTrack |
| FR-09 Lane-wise counting | Implemented | FR4.2, FR4.3 |
| FR-10 Density estimation | Implemented | FR2.2; Low, Medium, High |
| FR-11 Speed estimation | Future work | None |
| FR-12 RL state | Implemented | FR4.4, FR7.1; 20 features |
| FR-13 RL action space | Implemented | FR4.4; request one approach |
| FR-14 RL reward | Implemented | FR7.1; waiting-weighted halts |
| FR-15 RL agent | Implemented | FR7.3; PPO and DQN |
| FR-16 RL training in SUMO | Implemented | FR7.3 |
| FR-17 Online learning | Future work | Needs real-junction data |
| FR-18 Emergency detection | Partially implemented | FR5.4; simulation only |
| FR-19 Emergency override | Implemented | FR3.4, FR5.4 |
| FR-20 Manual override | Implemented | FR3.2, FR3.3; operator role |
| FR-21 Resume after emergency | Implemented | FR5.4 |
| FR-22 Traffic data logging | Implemented | FR6.6; SQLite |
| FR-23 Congestion heatmaps | Implemented | FR3.5 |
| FR-24 Rush hour prediction | Future work | Needs real-junction data |
| FR-25 Incident alerts | Partially implemented | FR6.7; congestion and offline only |
| FR-26 Authentication, RBAC | Implemented | FR1.3, FR6.5 |
| FR-27 Monitoring dashboard | Implemented | FR2.1 to FR2.4 |
| FR-28 Analytics screen | Implemented | FR3.5 |
| FR-29 Incident screen | Partially implemented | FR2.4; alerts and events, no incident workflow |
| FR-30 Optimisation screen | Partially implemented | FR2.3, FR3.1; no before-after chart |
| FR-31 Reports | Implemented | FR3.5; CSV and PDF |
| FR-32 Settings screen | Implemented | FR3.6 |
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
| BR-06 | An operator override or emergency priority skips the minimum green only; yellow and all-red are kept |
| BR-07 | An all-red hold lasts until released; a forced green lasts 10 to 120 s (the dashboard sends 30 s) |
| BR-08 | The edge keeps controlling when the server is unreachable and retries every 5 s; the server treats an edge as offline after 5 s without a report |
| BR-09 | The agent observes only what the camera can measure (vehicles and stopped vehicles per approach), its controller state and the time of day |
| BR-10 | The policy decides once every 5 s |
| BR-11 | An operator command is applied once per command identifier |
| BR-12 | In shadow mode decisions are shown, not applied, because footage cannot respond |
| BR-13 | Detection uses confidence 0.40; a vehicle counts as stopped if it moved less than a quarter of its box height in about 0.3 s |
| BR-14 | No video is stored; the server keeps the latest annotated frame per approach in memory and one numeric sample per approach every 5 s on disk |
| BR-15 | If the RL model is missing or unloadable at start-up, the rule-based policy decides |
| BR-16 | Training and deployment use the same safety layer |
| BR-17 | An emergency vehicle seen on one approach for 3 consecutive seconds gets priority green for at least 10 s; priority ends 3 s after it leaves the view. Priority order: all-red hold, emergency, operator force, AI |
| BR-18 | The controllers are compared on identical demand and noisy observations, with seeds disjoint from validation |
| BR-19 | Viewers may only read; operators may issue commands and draw lanes; only administrators manage accounts and thresholds; signal timing cannot be changed from the dashboard |
| BR-20 | An approach with at least 12 stopped vehicles for 30 s raises a congestion alert (administrator-set thresholds) |
| BR-21 | When lane regions are drawn for a camera, only vehicles whose ground point lies inside a lane are counted |

### 2.6.1 Recommended Format

@tbl:fr gives the functional requirements in the template's format.

Table [id=fr]: Functional requirements of Signal-IQ
| Feature (derived from UI or event) | Functional Requirement (FR-ID: Statement) | Business Rule and notes |
|---|---|---|
| Summary cards (M1) | FR1.1: The system shall show network-wide average wait and throughput and the number of live junctions, refreshed every 3 s. (Implemented) | Throughput is vehicles passed per hour; 0 where not measured |
| Intersection list (M1) | FR1.2: The system shall list the junctions with their live status (Autonomous, Manual Override or System Offline) and open the detail screen on selection. (Implemented) | BR-08. Junctions without an edge are static demonstration entries |
| Sign-in | FR1.3: The system shall require a user name and password and show only the actions the user's role allows. (Implemented) | BR-19. Tokens expire after 12 h |
| Header, badge, banner (M2) | FR2.1: The system shall show the junction name, a control badge and a banner with mode, input, output and local time. (Implemented) | BR-12, BR-15 |
| Approach tiles (M2) | FR2.2: The system shall show per approach the annotated frame or detection-zone bars, vehicles, stopped vehicles, wait, a density label and a trend arrow. (Implemented) | Trend: last 30 s against the 90 s before |
| Decision panel (M2) | FR2.3: The system shall show the active controller, the latest decision with its age and the decision count, refreshed each second. (Implemented) | BR-10 |
| Alerts and events (M2) | FR2.4: The system shall show active congestion and offline alerts and the recent event log. (Implemented) | BR-20 |
| Digital twin (M2) | FR2.5: The system shall draw a top-down sketch of the junction with the light of each approach. (Partially implemented: its vehicle markers are an animation, not counts) | Replaced for demonstrations by FR2.6 |
| Simulated junction view (M3) | FR2.6: The system shall draw the simulated junction from above with every vehicle near it, the signal heads with countdowns and the camera zones. (Implemented) | Vehicles from the SUMO scene in each report |
| Send ambulance (M3) | FR2.7: The system shall let an operator send an ambulance into the simulation from a chosen approach and show its priority. (Implemented) | BR-17 |
| Camera view, lane editor (M3) | FR2.8: The system shall show the four annotated camera feeds and let an operator draw up to four lane regions per camera. (Implemented) | BR-21 |
| Signal phases | FR3.1: The system shall list four approaches with a coloured light and remaining seconds. (Implemented) | Remaining time of a green is an upper bound |
| Prioritize | FR3.2: The system shall let an operator give green to one approach for 30 s with one click. (Implemented) | BR-06, BR-07, BR-11 |
| All-red, resume | FR3.3: The system shall let an operator hold all signals at red and return control to the policy, and show each command's result. (Implemented) | BR-05, BR-07. HTTP 409 with no edge online |
| Emergency request | FR3.4: The system shall let an operator request and clear emergency priority for an approach. (Implemented) | BR-17 |
| Analytics, reports | FR3.5: The system shall chart logged waits, queues and throughput over a chosen period, show a congestion heatmap by approach and hour, and export CSV files and a PDF report. (Implemented) | Data from the SQLite log |
| Settings | FR3.6: The system shall let an administrator set alert thresholds and density labels and add or remove accounts. (Implemented) | BR-19 |
| Frame sources | FR4.1: The edge shall take one source per approach from a camera index, RTSP or HTTP URL, or a looped video file, and reopen a lost source every 5 s. (Partially implemented: cameras and RTSP untested) | The edge keeps running while a source is missing |
| Detection, tracking | FR4.2: The edge shall, each second and approach, take two frames about 0.3 s apart, detect and track vehicles, and count the stopped ones; or read counts from SUMO detection zones (last 80 m of each inbound lane). (Implemented) | BR-13 |
| Lane regions | FR4.3: The edge shall receive lane regions in the server's reply and count per lane. (Implemented) | BR-21 |
| Observation, decision | FR4.4: The edge shall build a 20-number observation, ask the policy for the approach to serve and pass it to the safety layer. (Implemented) | BR-09, BR-10 |
| Model fallback | FR4.5: The RL policy shall give way to the rule-based policy if the model is missing or unloadable. (Partially implemented: start-up check only) | BR-15 |
| Green limits | FR5.1: The safety layer shall keep a green at least 10 s before a normal switch and end it after 60 s in favour of the longest-waiting queued approach. (Implemented) | BR-01, BR-02 |
| Clearance, exclusivity | FR5.2: The safety layer shall show yellow 3 s after every green, then all-red 1 s, never two non-red lights, identically in training and on the edge. (Implemented) | BR-03 to BR-05, BR-16 |
| Preemption, hold | FR5.3: The safety layer shall let an operator request skip the minimum green but keep the clearance, and bring the junction to all-red until released. (Implemented) | BR-06, BR-07 |
| Emergency priority | FR5.4: The edge shall give priority green to a confirmed emergency vehicle and return to normal control after it has passed. (Partially implemented: detection only in SUMO) | BR-17 |
| Report, command | FR6.1: The edge shall report once per second; the server shall return the pending command in the reply and the edge shall apply it once. (Implemented) | BR-11. Fields in @tbl:edge_msg |
| Autonomous operation | FR6.2: The edge shall keep controlling when the server is unreachable and resume reporting. (Implemented) | BR-08 |
| Live stream | FR6.3: The server shall serve the latest frames and send each junction's state to dashboards every second. (Implemented) | Per-junction WebSocket |
| Validation, relay | FR6.4: The server shall validate every request body and relay operator commands to the right edge. (Implemented) | Duration 10 to 120 s |
| Authentication | FR6.5: The server shall check a signed token and the role on every protected endpoint. (Implemented) | BR-19 |
| Logging, analytics | FR6.6: The server shall store a sample per approach every 5 s and every event, and answer analytics, heatmap and export requests. (Implemented) | BR-14 |
| Alerts | FR6.7: The server shall raise congestion and edge-offline alerts. (Implemented) | BR-08, BR-20 |
| Simulation environment | FR7.1: The tools shall provide a SUMO junction and a Gymnasium environment with a 20-number observation, four actions, a 5 s decision interval and a reward penalising halted vehicles. (Implemented) | BR-09, BR-16 |
| Demand profiles | FR7.2: The tools shall provide four synthetic time-of-day profiles and load estimated or measured profiles from a file. (Implemented) | Three Islamabad-style profiles estimated from footage |
| Training, evaluation | FR7.3: The tools shall warm-start PPO or DQN, train, keep the best checkpoint and the last three, and compare all controllers per period. (Implemented) | BR-18 |
| Detector tools | FR7.4: The tools shall measure detector accuracy on labelled images and fine-tune the detector. (Implemented) | BMD-45 |
| Hardware output | FR7.5: The edge shall drive physical signal lamps through an Arduino board. (Out of scope) | Driver and sketch kept; not run on a board |

@tbl:event_response gives the event-response view of the edge, safety layer and server.

Table [id=event_response]: Event-response table of the edge controller, safety layer and server
| Event | System state | Response |
|---|---|---|
| One-second tick (every 5th also decides) | Control state ai | 1. Perceive (video: two frames, detect, track; SUMO: read the zones). 2. Apply any new command. 3. Advance the safety layer. 4. Output the lights. 5. Report. Every 5th tick: build the observation, ask the policy, pass its request to the safety layer |
| Policy requests an approach | Green phase | Green under 10 s: keep pending. Otherwise yellow 3 s, all-red 1 s, green to the requested approach |
| Green reaches 60 s | Any | Queue elsewhere: hand over to the longest-waiting queued approach. No queue: keep the green |
| Operator forces green | Edge online | Control override; skip the minimum green; clearance, then green to the chosen approach until expiry |
| Operator holds all-red | Edge online | Control all_red; yellow, then all-red until released; no decisions while held |
| Emergency vehicle seen 3 s on one approach | ai or override | Control emergency; preempt to that approach; hold at least 10 s; end 3 s after it leaves the view; log start and end |
| Operator releases | Override, hold or emergency | Return to ai; next green to the longest-waiting queued approach |
| Report fails, later succeeds | Server unreachable, then reachable | Keep controlling; retry every 5 s; dashboard shows the edge offline after 5 s |
| Camera returns no frame | Video | Count the approach as empty; reopen the source every 5 s |
| RL model unloadable | Start-up | Warn and use the rule-based policy |

Every path ends with at most one non-red approach and the clearance respected; the edge never waits for the server.

## 2.7 Non-Functional Requirements

Measured values come from the benchmark and stability runs of 7 and 8 December 2026 on the development PC (one run each) or from the test suite; an unmeasured SRS target is marked and not claimed.

### 2.7.1 Reliability

Table [id=nfr_rel]: Reliability requirements
| ID | Requirement and status | Evidence |
|---|---|---|
| REL-1 | The signal state shall never show two non-red lights and a green shall end through yellow. (Implemented) | 20,000-step random test of the safety layer |
| REL-2 | The edge shall keep controlling when the server is unreachable. (Implemented) | Integration test with no server |
| REL-3 | The RL policy shall fall back to the rule-based policy if the model cannot be loaded. (Partially implemented: no fallback while running) | Start-up check only |
| REL-4 | A lost camera feed shall be reconnected within 30 s. (Implemented) | Retry every 5 s; automated test with a failing feed |
| REL-5 | The system shall run unattended; SRS target 99.5 % availability. (Partially implemented: 60 minutes measured) | Two junctions online at all 300 polls of a 60.2-minute run; 11 single missed reports, each recovered the next second |

### 2.7.2 Usability

Table [id=nfr_use]: Usability requirements
| ID | Requirement and status | Evidence |
|---|---|---|
| USE-1 | Any control shall be reachable within three clicks of the home screen. (Implemented) | Two clicks |
| USE-2 | Control state and mode shall always be visible; each command result shall be shown. (Implemented) | Badge, banner, notice |
| USE-3 | Every status colour shall come with a text label or number, and controls that cannot act shall be disabled. (Implemented) | No formal accessibility audit |
| USE-4 | The layout shall work from 1366x768 to 1920x1080. (Partially implemented: checked at 1440x1000 only) | The live junction and analytics pages collapse to one column below 1100 px |
| USE-5 | A new operator shall learn the controls within 10 minutes (SRS target). (Future work) | No usability study was carried out |

### 2.7.3 Performance

All figures are for the development PC and the four sample clips.

Table [id=nfr_per]: Performance requirements and measured values
| ID | Requirement and status | Measured value |
|---|---|---|
| PER-1 | The detector shall process at least 10 frames per second. (Implemented) | Fine-tuned YOLOv8n on the GPU: mean 8.2 ms (122 frames per second); with tracking 11.1 ms. On the processor: 27.6 ms |
| PER-2 | One edge tick with four 1080p feeds shall finish within 1 s. (Implemented) | Mean 300.7 ms, 95th percentile 435.9 ms (four feeds, two frames each, tracking) |
| PER-3 | One RL decision shall take at most 200 ms. (Implemented) | Mean 0.2 ms, 95th percentile 0.3 ms (500 decisions) |
| PER-4 | The server shall answer within 500 ms at the 95th percentile. (Implemented) | Edge report 2.4 ms, junction list 2.3 ms, one-hour analytics 4.4 ms, CSV export 3.9 ms (95th percentile, in-process) |
| PER-5 | The edge shall sample each of four feeds once per second; the SRS target of 8 frames per second per stream is not met by design. (Implemented) | Two frames per feed per second |
| PER-6 | The dashboard shall load within 5 s. (Future work) | Not measured |

The detector and the decision take a small part of the one-second tick; most of the 300 ms edge cycle is reading and decoding eight 1080p frames. Server figures are handling cost only, not network latency or concurrent users.

### 2.7.4 Security

Table [id=nfr_sec]: Security requirements
| ID | Requirement and status | Evidence |
|---|---|---|
| SEC-1 | The server shall validate every request body. (Implemented) | Pydantic models; lane id pattern; duration 10 to 120 s; lane polygons checked |
| SEC-2 | The system shall store no personal data and no video. (Implemented) | Only numbers and the latest frame in memory |
| SEC-3 | Only authenticated users shall issue commands, with roles and an audit log. (Implemented) | PBKDF2-SHA256 hashes (200,000 iterations), HMAC-signed tokens, three roles; every command logged with the user |
| SEC-6 | Read-only live state and the edge report shall require authentication. (Future work) | The live-state endpoints, frames, WebSocket and edge report are open to any client on the network |
| SEC-4 | Traffic shall be encrypted and requests accepted only from the dashboard origin. (Future work) | Plain HTTP; CORS allows every origin |
| SEC-5 | Repeated failed sign-ins shall lock the account. (Future work) | No lockout or rate limit |

## 2.8 External Interface Requirements

### 2.8.1 User Interfaces Requirements

The dashboard is a single-page React application with a navigation bar and five screens (Appendix A). @tbl:ui_rules lists the rules implemented.

Table [id=ui_rules]: User interface rules implemented in the dashboard
| Item | Rule implemented and status |
|---|---|
| Theme, fonts | Dark theme: page #0F172A, cards #1E293B, primary text #F8FAFC, secondary text #94A3B8; Fira Sans for text, Fira Code for numbers (Implemented) |
| Status colours | Green #22C55E for a green light and Autonomous; amber #F59E0B for yellow and Manual Override; red #EF4444 for red, all-red, emergency and offline; blue #38BDF8 as accent (Implemented) |
| Navigation | Top bar with Intersections, Live junction, Analytics and reports, Settings, the user and role, and Sign out (Implemented) |
| Feedback | A banner names the mode and whether decisions are applied; every command shows its result; unavailable buttons are dimmed and disabled (Implemented) |
| Absent | Mobile layout, keyboard shortcuts, localisation (Future work) |

### 2.8.2 Software interfaces

@tbl:sw_if lists the software components with the versions installed on the development PC.

Table [id=sw_if]: Software interfaces and installed versions
| ID | Component | Version | Used for and status |
|---|---|---|---|
| SI-1 | Ultralytics (YOLOv8, ByteTrack) | 8.4.38 | Detection, tracking, fine-tuning (Implemented) |
| SI-2 | OpenCV (opencv-python) | 4.13.0.92 | Video capture, annotation, lane polygons (Implemented) |
| SI-3 | PyTorch, NumPy | 2.11.0 (CUDA 12.8), 2.4.4 | YOLO and agent back end; arrays (Implemented) |
| SI-4 | Stable-Baselines3, Gymnasium | 2.8.0, 1.2.3 | PPO and DQN; environment (Implemented) |
| SI-5 | SUMO with libsumo, traci, sumolib | 1.27.1 | Simulation (Implemented) |
| SI-6 | FastAPI, Pydantic, Uvicorn, Requests | 0.136.0, 2.13.1, 0.44.0, 2.33.1 | Server, validation, edge client (Implemented) |
| SI-7 | SQLite (sqlite3), Matplotlib | Python standard library; installed with Ultralytics | Traffic log; charts and PDF report (Implemented) |
| SI-8 | React, TypeScript, Axios, lucide-react | 19.2.5, 4.9.5, 1.15.2, 1.14.0 | Dashboard, REST calls, icons (Implemented) |
| SI-9 | pytest, httpx | 9.0.3, 0.28.1 | Tests (Implemented) |

### 2.8.3 Hardware interfaces

The only hardware interfaces are the cameras and, for detection, the graphics card of the edge PC. Cameras are (Partially implemented: cameras and RTSP untested): one source per approach (camera index, RTSP or HTTP URL, video file); recorded 1920x1080 clips at 30 frames per second were tested. The Arduino Uno with twelve LEDs that the 60 % report planned is (Out of scope); its sketch and serial driver remain in the repository with their simulated-port tests.

### 2.8.4 Communications interfaces

Three paths exist: the HTTP report (edge to server), REST and WebSocket (server to dashboard) and TraCI or libsumo (edge to SUMO). The edge sends one report per second by HTTP POST. @tbl:edge_msg lists its fields.

Table [id=edge_msg]: Fields of the edge report (POST /edge/report)
| Field | Content | Notes |
|---|---|---|
| intersection_id, ts | Identifier (for example int-001); time stamp | Required |
| mode; perception, policy | shadow or simulation; source and policy names | For example recorded video + ByteTrack, rl_ppo |
| control, phase, green_lane | ai, override, all_red or emergency; GREEN, YELLOW or ALL_RED; lane_0 to lane_3 | Operator state and safety-layer phase |
| signal_state, lanes | lane_i with signal and remaining seconds; lane_i with count, queue, avg_wait, passed and per-lane counts | Required |
| decision, emergency, events | Latest decision; active emergency; new events | For the dashboard and the log |
| scene, frames, lane_regions_version | Vehicle positions (simulation); base64 JPEG per approach; version of the lane regions in use | Optional |

The reply carries a command (force, all_red, emergency, emergency_clear, spawn_emergency or auto, each with an identifier) and, when the operator has saved new lane regions, the regions and their version.

@tbl:rest groups the REST endpoints. Protected endpoints need a bearer token; the role shown is the minimum, and "open" means no token is checked. Errors use HTTP 401 without a valid token, 403 for a role that is too low, 409 when no edge is online and 422 for invalid input.

Table [id=rest]: REST and WebSocket endpoints of the server
| Group | Endpoints | Role |
|---|---|---|
| Sign-in and accounts | POST /auth/login; GET /auth/me; GET, POST /auth/users; DELETE /auth/users/{name} | None; any; admin |
| Settings | GET, PUT /settings | Any; admin |
| Operator commands | POST /override, /override/all-red, /override/release, /emergency, /emergency/clear, /simulation/emergency | Operator |
| Lane regions | GET, PUT /lanes | Viewer; operator |
| Edge | POST /edge/report; GET /edge/{id}/frame/{lane} | Open |
| State and metrics | GET /intersections, /signal, /metrics, /health; WS /ws/live | Open |
| History | GET /events, /analytics; GET /export/samples.csv, /export/events.csv, /export/report.pdf | Viewer |
| Earlier pipeline | POST /analyze | Open |

All interfaces use JSON over plain HTTP on one machine; TLS is Future work (SEC-4).
