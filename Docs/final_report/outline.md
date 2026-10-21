# Signal-IQ report: outline for approval (Phase 2)

Template: COMSATS Final Report Template FA-25 (15-10-2025). Numbering follows the template's own cached table of contents. Status tags used throughout: Implemented / Partially implemented / Planned (FYP-II) / Future work / Out of scope.

## 0. Decisions already taken (from your answers) and assumptions I am making

| # | Decision | Source |
|---|---|---|
| D1 | No co-supervisor. Certificate and Acknowledgement name only Dr. Mariam Akbar. | you |
| D2 | Roll numbers written `CIIT/SP23-BAI-055/ISB` and `CIIT/SP23-BAI-034/ISB`. | assumed (matches IntelliGate and the SRS) |
| D3 | All "Future work" SRS items move to 6.2. Timing values stay 10 / 60 / 3 / 1 s. | you |
| D4 | The report covers the **60% milestone**: software edge controller, SUMO-trained agent, dashboard. Arduino hardware is **Planned (FYP-II)**; the firmware and PC driver are described as written, tested only against a simulated serial port. | you (no hardware for 60%) |
| D5 | Training used **synthetic** traffic profiles. The footage is real Islamabad Safe City footage from several different intersections, so it cannot give one junction's demand. It is used only for the shadow-mode demonstration and latency tests. The four "approach" clips are stand-ins, one per approach. | you |
| D6 | Instruction-only headings renamed, numbers kept: 3.2 "Component Responsibilities and Communication", 3.3.1 "Pattern Justification and Component Interaction", 4.1.3 "Implementation Notes". | you |
| D7 | Results are stated honestly: RL beats fixed-time by 31-87 % and ties the rule-based controller (within 2 %). The contribution is the safe, camera-measurable, swappable pipeline, not a proven RL advantage over a good rule. | code and logs |
| D8 | Objectives BO-1..BO-6 with targets taken from what the saved results support (Section 3, 1.5). Please confirm or change. | proposed |

## 1. Work split (proposal for your review)

I do not know who actually wrote what, so this is a **proposal built from the code structure**. It must match reality: your supervisor or examiner may ask either of you about any module in the viva.

| Module in the report | Lead | Support | What it covers in the code |
|---|---|---|---|
| M1 Video Input and Vehicle Detection | **Laraib** | Habib (queue estimator) | `detection/detector.py`, `lane_mapper.py`, `state_extractor.py`, `FrameSource` |
| M2 Traffic State and Observation | **Habib** | | `rl/observation.py`, `count_stopped`, `VideoPerception` |
| M3 Rule-Based Controller and FYP-I Simulation | **Laraib** | | `rule_based_controller.py`, `signal_phase.py`, `pygame_sim.py`, `run_simulation.py`, `main.py` |
| M4 RL Environment, Training and Evaluation | **Habib** | | SUMO network and `SumoSim`, `TrafficSignalEnv`, demand profiles, PPO and imitation training, evaluation, `counts_to_profile` |
| M5 Signal Safety Layer and Policies | **Habib** | | `PhaseExecutor`, `FixedTimePolicy`, `ActuatedPolicy`, `RLPolicy` |
| M6 Edge Controller and Signal Output | **Habib** | | `EdgeController`, `SumoPerception`, `ServerClient`, `SignalOutput`, `ArduinoOutput`, firmware (Planned) |
| M7 Central Server API | **Joint** | | Laraib: FYP-I endpoints (`/analyze`, `/signal`, `/metrics`, `/ws/live`); Habib: edge relay (`/edge/report`, override, all-red, release, frames) |
| M8 Web Dashboard | **Laraib** | Habib (mode banner, decision panel, controls) | `frontend/src/pages`, `AerialView.tsx`, `api/client.ts` |
| M9 Testing and Documentation | **Joint** | | 21 pytest tests (Habib), SRS and report (joint) |

That gives Habib the lead on M2, M4, M5, M6 and shared M7, and Laraib the lead on M1, M3, M8 and shared M7. The integration tests in Chapter 5 are chosen so each crosses a Habib-Laraib boundary (for example M1 -> M5 and M8 -> M7 -> M6).

## 2. Front matter (template pages i-viii)

- Cover, title page, Declaration, Certificate of Approval: Signal-IQ title, names, roll numbers, BS (AI) 2023-2027, supervisor, no co-supervisor.
- Executive Summary (2-3 short paragraphs): problem, what was built, honest status.
- Abstract: one paragraph, template formula exactly (1 rationale + 2 existing systems + 2 challenges + 1 gap + 3 objectives + 1 significance = 10 sentences).
- Acknowledgement (supervisor only), Abbreviations table (about 25 rows), Table of Contents, List of Figures (template has no list of tables, so none added).

## 3. Chapters (about 70 pages with appendices)

### Chapter 1: Introduction and Problem Definition (about 9 pages)
- 1.1 Overview: signalised junctions, camera + AI adaptive control, what the prototype is and its status.
- 1.2 Vision statement in the template keyword form.
- 1.3 Problem statement: fixed-time signals waste time as demand changes by hour; manual retiming; Islamabad context only where a source is verified.
- 1.4 Problem solution: camera-measured state -> swappable decision policy -> safety layer -> signals and dashboard.
- 1.5 Objectives BO-1..BO-6 (proposed targets): BO-1 cut average wait vs fixed-time by >= 30 % in each of four periods (SUMO); BO-2 stay within 5 % of the rule-based controller; BO-3 use only camera-measurable inputs and run the same policy on video in shadow mode; BO-4 never show conflicting signals and always enforce min green / yellow / all-red; BO-5 let an operator override or hold all-red from the dashboard and resume the AI; BO-6 keep controlling if the server is lost. BO-7 (Planned FYP-II): drive real LEDs through an Arduino.
- 1.6 Scope paragraph (14-18 sentences) and 1.6.1 Limitations LI-1..LI-8: synthetic demand; no single-junction footage; shadow mode cannot show benefit; SUMO is the only performance evidence; RL ties rule-based; CPU-only; no hardware yet; no login, database or analytics; single intersection end to end.
- 1.7 Modules M1-M9 with FE-n, status tag and responsible member.
- 1.8 Literature review (ends with the gap) and 1.8.1/1.8.2 related systems table: fixed-time, SCATS, SCOOT, Surtrac, two RL research systems (max 4 sentences each; verified sources only).
- 1.9 Tools and technologies table; 1.10 Project contribution (7 points, below); 1.11 Relevance to course modules.
- Contribution points: (1) safety layer shared by training and deployment; (2) observation limited to what YOLO can measure, with injected detection noise; (3) four time-of-day demand profiles on a camera-zone SUMO model; (4) imitation warm start with validation-based checkpoint choice; (5) swappable policies and swappable signal output; (6) edge/server split where the junction keeps running without the server; (7) honest three-way comparison on fixed seeds.

### Chapter 2: Requirement Analysis (about 14 pages)
- 2.1 User classes (operator, developer/trainer, camera source, RL agent; table). 2.2 Operating environment OE-1..OE-6 (real: Windows 11, i5-12400F, 15.8 GB, Python 3.11, SUMO 1.27.1, Chromium). 2.3 Constraints CON-1..CON-8 with the changes from the SRS explained.
- 2.4 Use case diagram + summary table. 2.5 Requirement technique: mockup-based analysis of our real dashboard screens (M1-M3) plus event-response tables, with a **change-control** paragraph (SRS v1.0 vs what was built).
- 2.6 Functional requirements: Table 2.x with Feature | FRx.y | Business Rule, each tagged by status, plus a traceability table from SRS FR-01..FR-33 to the new FR ids. 2.6.1 Recommended format table (our own rows).
- 2.7 NFRs (reliability, usability, performance, security) with measured values where we have them and "not evaluated" otherwise.
- 2.8 Interfaces: user interface rules; software interfaces (real versions); hardware interface (Arduino pinout and board rules, Planned); communication interfaces (serial protocol table, edge-server message table, WebSocket message, REST list).

### Chapter 3: Design and Architecture (about 12 pages)
- 3.1 / 3.1.1 Conceptual architecture figure: edge node, Arduino (Planned, dashed), central server, dashboard, offline SUMO training. 3.2 Component Responsibilities and Communication, 3.2.1 Technologies table with security mechanisms (honestly: none for the server yet).
- 3.3 Architecture pattern: layered client-server with an edge node; 3.3.1 justification (swappability, safety separation, testability, independence).
- 3.4 Design models: activity (decision loop), class (real names), sequence (decision cycle), state machine (phases), DFD levels 0-2 (3.4.2). 3.5 Data design: in-memory entities, files, model and results; no database (stated).

### Chapter 4: Implementation (about 14 pages)
- 4.1.1 Methodology (What/How/Why per stage): data and demand; preprocessing; feature extraction; model training (imitation + PPO); computer vision; deployment (edge, server, dashboard).
- 4.1.2 Algorithms (pseudocode only): (1) SafePhaseTransition (min green, yellow, all-red, max green handover); (2) RLDecisionCycle (build observation -> policy -> request); (3) StoppedVehicleEstimate (two-frame matching for queue). The rule-based priority formula and the Arduino watchdog go in the methodology text, not as algorithms. 4.1.3 Implementation Notes: how Appendix D standards are applied.
- 4.2 Training Results and Model Evaluation (mandatory): dataset (synthetic profiles, table), SUMO setup, hyperparameters, hardware (i5-12400F, CPU-only PyTorch), reward curve, validation curve, three-way comparison tables (wait, p95, throughput), honest reading, YOLO section (pretrained; vendor COCO mAP labelled "not measured on our footage"; measured CPU latency), benchmark table.
- 4.3 Security techniques: what exists (Pydantic validation, no PII stored) and what does not (no login, open CORS) stated plainly. 4.4 External APIs/SDKs table with exact versions. 4.5 User interface screenshots (6-8 real screens). 4.6 Deployment: how to run on one Windows PC, start order, ports.

### Chapter 5: Testing and Evaluation (about 7 pages)
- 5.1 Unit tests (executor, perception matcher, Arduino driver) with real pytest results. 5.2 Functional tests (dashboard and API scenarios run now). 5.3 Business-rule testing: decision table for the safety layer (Appendix E). 5.4 Integration tests, at least three across members: perception -> policy -> executor on a clip; dashboard -> server -> edge override; server down while edge runs.
- **Proposal (needs your OK):** add about 12 small pytest unit tests for the untested core logic: `StateExtractor`, `LaneMapper`, the rule-based priority formula, `FixedTimePolicy`, `ActuatedPolicy`, `build_observation`, `DemandProfile.sample_hour`. This takes under an hour and makes 5.1 stronger.

### Chapter 6: Conclusion and Future Work (about 2 pages)
- 6.1 Conclusion against BO-1..BO-6, with limits. 6.2 Future work: everything tagged Future work, the Arduino demonstration, real-junction footage and retraining, multi-intersection coordination, database and login, DeepSORT-style tracking, emergency vehicles, analytics.

### Chapter 7 References; Chapter 8 Plagiarism Report
- References in template format (Book / Journal / Conference / WWW), only verified entries. Chapter 8: heading kept, one line, Turnitin report page [PENDING: you supply the PDF/screenshot].

### Appendices (about 14 pages)
- **A:** context diagram; user classes table; use case specifications for 3 main use cases; mockup-based analysis M1 Dashboard Home, M2 Intersection Detail (live monitoring), M3 Signal Controls (with FR tables); event-response tables.
- **B:** conceptual architecture detail; SRS-stage architecture (from our SRS) vs implemented, with a component-by-component change table; layer-to-module mapping.
- **C:** extra design models: second class diagram, override sequence, Arduino state machine, transition tables, class responsibilities, DFD process table.
- **D:** coding standards with a paragraph on how the code applies them and the known gaps (e.g. legacy scripts, empty placeholder components).
- **E:** decision table for the safety layer, reduced rules, derived test cases mapped to pytest tests.

## 4. Figures and tables (numbered per template style)

**Figures (about 30):** 2.1 use case; 3.1 conceptual architecture; 3.2 layered pattern; 3.3 decision-loop activity; 3.4 class diagram; 3.5 decision-cycle sequence; 3.6 phase state machine; 3.7-3.9 DFD levels 0-2; 3.10 data model; 4.1 reward curve; 4.2 validation curve; 4.3 average wait by period; 4.4 p95 wait and throughput; 4.5-4.11 dashboard screens (home, SUMO view, shadow view, override, all-red, edge offline, API docs); A-1 context; A-2 use-case spec flow if needed; A-3..A-5 mockups M1-M3; B-1 SRS-stage architecture; B-2 detailed conceptual architecture; C-1 second class diagram; C-2 override sequence; C-3 Arduino state machine.

**Tables (about 32):** 1.1 related systems; 1.2 tools and technologies; 2.1 user classes; 2.2 constraints and changes; 2.3 functional requirements (mockup-based); 2.4 event-response; 2.5 SRS-to-report traceability; 2.6 NFR status; 2.7 software interfaces; 2.8 serial protocol; 2.9 edge-server messages; 3.1 technologies and security mechanisms; 3.2 data stores; 4.1 algorithms (pseudocode); 4.2 external APIs and versions; 4.3 demand profiles; 4.4 PPO and imitation hyperparameters; 4.5 wait comparison; 4.6 p95 and throughput; 4.7 YOLO model facts and measured latency; 4.8 other benchmarks; 5.1-5.6 test tables (unit, functional, business rule, integration x3); A-x user classes, use case specs, mockup FRs; B-1 SRS vs implemented components; B-2 layer mapping; C-1 class responsibilities; C-2 phase transitions; D-1 standards applied; E-1 reduced decision table; E-2 test cases.

## 5. Placeholders that will go to PENDING.md
Turnitin report (Chapter 8); YOLO accuracy on our own footage; same-junction demand profiles and retrained results; Arduino hardware demonstration evidence; usability study; hosted repository link; any number you ask me to state that is not in the results files.

## 6. Open questions that do not block starting
1. OK to add the ~12 extra unit tests (Section 3, Chapter 5)?
2. Confirm the BO targets in 1.5.
3. Confirm the work split in Section 1 (change anything that is wrong).
4. Okay to keep "60% milestone report" as the framing on the cover/Executive Summary, or should the title page say "Final Report" with 60% inside the text only?
