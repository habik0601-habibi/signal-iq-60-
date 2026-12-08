# Chapter 1: Introduction and Problem Definition

This chapter introduces Signal-IQ, an adaptive traffic-signal controller that works from camera-measurable information and is evaluated in a traffic simulator. It describes the system at the end of the Final Year Project (FYP). In the final phase the team kept the project software-only: the Arduino demonstration planned at the 60 % milestone was dropped, and the time went into measured detection accuracy, a fine-tuned detector, operator features and a new dashboard view of the junction.

## 1.1 Overview of the Project

Signal-IQ is a prototype that controls the traffic signals of a four-way junction. Cameras on the four approaches provide video, and a YOLO (You Only Look Once) object detector, fine-tuned on Safe City-style closed-circuit television (CCTV) images, finds the vehicles; a tracker follows them between frames so that the system knows how many are stopped. A decision policy uses these measurements to choose the approach that receives the next green. A safety layer then decides whether and when the request can be carried out, so that the lights never show conflicting greens and always keep the minimum green, yellow and all-red times.

The decision policy is replaceable. Four policies share one interface: a fixed-time cycle, a rule-based controller that scores approaches by density and queue, and two reinforcement learning (RL) agents trained in the Simulation of Urban MObility (SUMO) simulator, one with Proximal Policy Optimisation (PPO) and one with a Deep Q-Network (DQN). Operators sign in to a web dashboard, watch the junction from above or through its cameras, and can force a phase, hold all signals red, give priority to an emergency vehicle or hand control back to the AI. Traffic history is logged to a database and shown as analytics, a congestion heatmap and exportable reports. The prototype controls simulated junctions in closed loop and runs the same pipeline on recorded Safe City footage in "shadow mode", where its decisions are shown but cannot influence the traffic.

## 1.2 Vision Statement

The vision follows the keyword template of the course.

**For** traffic operators and city transport departments responsible for signalised junctions

**Who** need signal timing that follows the traffic that is actually present, without sensors buried in the road and without periodic manual retiming,

**The Signal-IQ**

**Is** a camera-based adaptive traffic-signal control system with an operator dashboard

**That** measures vehicles on each approach with a computer-vision detector, lets a swappable decision policy (fixed-time, rule-based or reinforcement learning) choose the next green, and passes every request through a safety layer that enforces minimum green, yellow and all-red times before any light changes.

**Unlike** a fixed-time signal plan that repeats the same split all day,

**Our product** gives the controller only what a camera can measure, keeps safety rules outside the learned policy so that no policy can switch the lights unsafely, and lets the junction keep operating if the central server is lost.

## 1.3 Problem Statement

A fixed-time signal gives each approach the same share of green in every cycle, whatever the traffic is doing. Demand is not constant: it rises on commuting approaches in the morning and evening, falls at midday and almost disappears at night. A plan tuned for one period wastes green time in another, so vehicles queue on a busy approach while an empty approach holds the green.

Retiming a plan needs traffic counts and an engineer's judgement, and the new plan is out of date once demand changes. Road-embedded detectors make a signal responsive but need road works at every junction. Surveillance cameras already exist at many junctions, including the Safe City cameras in Islamabad, and are an attractive sensor, but using them raises four problems that this project addresses.

- A learning-based controller is usually trained on exact simulator quantities such as every vehicle's waiting time, which a camera cannot measure, and may fail on noisy detector counts.
- A detector trained on general photographs may miss much of South Asian traffic as seen from a high CCTV pole, especially motorcycles and auto-rickshaws.
- A learned policy can propose an unsafe action, and a signal cannot rely on a neural network to respect minimum green, clearance and conflict rules.
- Footage of one junction across a whole day is hard to obtain, so training and judging on a single site's real demand is not possible within a final-year project.

The problem is therefore how to build an adaptive signal controller that uses only camera-measurable inputs, measures and improves its detector on local-style footage, guarantees safe signal sequences whatever the policy, can be overridden by an operator, and can be evaluated honestly with the data available.

## 1.4 Problem Solution

Signal-IQ divides the problem into stages that can be built and tested separately.

1. **Camera-measured state.** A YOLOv8 detector fine-tuned on the BMD-45 Safe City dataset [33] finds vehicles, and the ByteTrack tracker [32] follows each one, so the edge counts the vehicles and the stopped vehicles of each approach and how long each has been stopped. Operators can draw lane regions on each camera so that only the relevant lanes are counted.
2. **Measurable observation.** The agent sees 20 numbers (counts, queues, the green holder and its timers, and the time of day), with Gaussian noise added in training to imitate detector error.
3. **Swappable policy.** Fixed-time, rule-based, PPO and DQN policies return the approach to serve. Both agents are warm-started by imitating the rule-based controller and fine-tuned in SUMO on four time-of-day demand profiles.
4. **Safety layer.** One class, PhaseExecutor, carries out every request with fixed minimum green, maximum green, yellow and all-red times and one non-red approach at a time. Training and the edge computer use the same class.
5. **Edge controller and server.** The edge computer runs the loop once per second, gives priority to an emergency vehicle it has seen for 3 s, keeps working if the server is lost, and reports to a FastAPI server that logs the traffic, raises alerts and relays operator commands.
6. **Dashboard.** A React dashboard with sign-in and three roles shows the junctions, a bird's-eye view of the simulated traffic, the camera feeds, analytics and reports, and offers the operator controls.

The policies are judged in SUMO on identical demand. Because the learned policies end level with a good rule, the value of the project lies in the pipeline and its safety properties (Section 1.10).

## 1.5 Objectives of the Proposed System

The business objectives (BO) of the system, with measurable targets, are the following. Chapters 4 and 6 report how far each is achieved.

- **BO-1:** Reduce the average waiting time per vehicle by at least 30 % compared with the fixed-time controller in each of the four demand periods (morning rush, midday, evening rush and night) in SUMO.
- **BO-2:** Keep the average waiting time of the learned controller within 5 % of the rule-based controller in the same periods.
- **BO-3:** Use only inputs that a camera detector can measure, and run the same policy on recorded video in shadow mode.
- **BO-4:** Never show conflicting signals, and always enforce minimum green, yellow and all-red times, whatever policy is selected.
- **BO-5:** Let an authorised operator force a phase, hold all signals red and resume the AI agent from the dashboard.
- **BO-6:** Keep controlling the junction if the central server is lost.
- **BO-7:** Drive real LEDs, standing in for a signal head, through an Arduino board from the edge computer. (Out of scope)

BO-7 was set at the 60 % milestone. In the final phase the team decided to present a software-only system: the project belongs to a computer science department, and the evaluation focuses on the software. The firmware for an Arduino Uno [25] and the computer-side driver (pySerial [26]) written earlier remain in the code and are tested against a simulated serial port only.

## 1.6 Scope

Signal-IQ covers the sensing, decision, safety and presentation chain for one four-way signalised junction at a time, and it is evaluated in SUMO on fixed random seeds by average wait, 95th-percentile wait and throughput. Recorded footage is used only in shadow mode. The scope has six parts.

- **Inputs:** one video feed per approach (camera, stream or file) or the SUMO simulation; synthetic demand profiles for training; BMD-45 images for fine-tuning the detector.
- **Perception:** fine-tuned YOLOv8n with ByteTrack, vehicle and stopped-vehicle counts per approach, optional lane regions, automatic camera reconnection.
- **Decision:** fixed-time, rule-based, PPO and DQN policies behind one interface, compared in SUMO; emergency-vehicle priority.
- **Safety:** PhaseExecutor enforces minimum green, maximum green, yellow, all-red and a single non-red approach.
- **Interface:** edge controller, FastAPI server with SQLite logging, and a React dashboard with roles, live views, analytics, reports and settings.
- **Exclusions:** physical signal hardware (Out of scope); learning during operation, rush-hour prediction, weather adaptation and multi-junction coordination (Future work).

### 1.6.1 Limitations/Constraints

- **LI-1:** Training uses synthetic demand profiles for the four periods of the day, because no whole-day footage of a single junction was available. The values are plausible commuter patterns chosen by the team, not measurements.
- **LI-2:** The Safe City clips come from different places. They are used only for shadow mode, speed tests and an estimate of the Islamabad vehicle mix, and the four approach clips are stand-ins, one per approach.
- **LI-3:** Shadow mode cannot show the benefit of the agent, because recorded vehicles do not obey the signals the agent chooses.
- **LI-4:** Evaluation is done only in SUMO. No result from a real junction exists.
- **LI-5:** The RL agents tie the rule-based controller, with differences of about 2 % in average wait (DQN 5.2 % at night), so no advantage over a good rule is claimed. No statistical test has been run.
- **LI-6:** Detection accuracy was measured on BMD-45 images from Bengaluru, not on labelled Islamabad footage, and the BMD-45 training and test images may come from the same cameras.
- **LI-7:** Emergency vehicles are detected only in the simulation; the detector has no ambulance class for real footage.
- **LI-8:** No physical signal hardware is driven. All components run on one PC and talk over the local network.

## 1.7 Modules

Signal-IQ has nine modules, M1 to M9 (@tbl:modules). Each module below lists its features (FE) with their status at the end of the project.

Table [id=modules]: Modules of Signal-IQ, main code units and responsible members
| Module | Main code units | Responsible |
|---|---|---|
| M1 Video Input and Vehicle Detection | VehicleDetector, FrameSource, fine-tuning and evaluation tools, lane regions | Muhammad Laraib Afridi (queue estimator: Habibullah Khan Tareen) |
| M2 Traffic State and Observation | build_observation, split_stopped, VehicleTracks, VideoPerception | Habibullah Khan Tareen |
| M3 Rule-Based Controller and FYP-I Simulation | SignalController, SignalPhaseManager, Pygame simulation | Muhammad Laraib Afridi |
| M4 RL Environment, Training and Evaluation | SumoSim, TrafficSignalEnv, DemandProfile, train, evaluate, model registry | Habibullah Khan Tareen |
| M5 Signal Safety Layer and Policies | PhaseExecutor, FixedTimePolicy, ActuatedPolicy, RLPolicy | Habibullah Khan Tareen |
| M6 Edge Controller and Signal Output | EdgeController, ServerClient, SignalOutput, emergency priority | Habibullah Khan Tareen |
| M7 Central Server API | FastAPI application, authentication, traffic log, analytics and reports | Joint |
| M8 Web Dashboard | React pages: home, intersection detail, live junction, analytics, settings | Muhammad Laraib Afridi (live junction, decision panel, controls: Habibullah Khan Tareen) |
| M9 Testing and Documentation | pytest suite, benchmarks, SRS, this report | Joint |

Habibullah Khan Tareen leads M2, M4, M5 and M6, and Muhammad Laraib Afridi leads M1, M3 and M8. M7 and M9 are shared, so the integration tests cross the boundary between the two members' modules.

### 1.7.1 Module 1: Video Input and Vehicle Detection

**Responsible:** Muhammad Laraib Afridi, with Habibullah Khan Tareen for the queue estimator.

- FE-1: Accept a camera index, a network stream address or a video file as the frame source, loop files in real time, and reopen a source that stops delivering frames (FrameSource). (Implemented)
- FE-2: Detect cars, motorcycles, buses, trucks, auto-rickshaws and bicycles with YOLOv8n fine-tuned on BMD-45, on the graphics card when one is present (VehicleDetector). (Implemented)
- FE-3: Measure detector accuracy (mean average precision, recall, count error) on labelled CCTV images, and fine-tune the detector (evaluation and fine-tuning tools). (Implemented)
- FE-4: Let an operator draw up to four lane regions per camera and count only vehicles whose ground point lies inside a lane. (Implemented)
- FE-5: Adapt detection to weather and lighting, or preprocess frames before detection. (Out of scope: a design decision; the Safe City cameras handle exposure themselves and the detector works on raw frames, Section 2.5)

### 1.7.2 Module 2: Traffic State and Observation

**Responsible:** Habibullah Khan Tareen.

- FE-1: Track vehicles with ByteTrack and count as stopped each tracked vehicle that moved less than a quarter of its box height between two frames about 0.3 s apart (split_stopped). (Implemented)
- FE-2: Keep per-vehicle stopped time and count departures from tracks seen at least three times (VehicleTracks). (Implemented)
- FE-3: Build the 20-number observation from a junction snapshot, using only camera-measurable quantities and adding noise to training inputs (build_observation). (Implemented)

### 1.7.3 Module 3: Rule-Based Controller and FYP-I Simulation

**Responsible:** Muhammad Laraib Afridi.

- FE-1: Compute a lane priority from density, queue and count with weights 0.4, 0.4 and 0.2, map it to a green time of 10 s to 60 s, and cycle lanes through green, yellow and all-red (SignalController and SignalPhaseManager). (Implemented)
- FE-2: Show the junction in a Pygame simulation and provide command-line entry points to analyse video, run the simulation or start the API. (Implemented)

### 1.7.4 Module 4: RL Environment, Training and Evaluation

**Responsible:** Habibullah Khan Tareen.

- FE-1: Generate a four-way, left-hand-traffic SUMO network with an 80 m detection zone per approach, and provide a Gymnasium environment where the action is "request green for approach i" every 5 s (SumoSim and TrafficSignalEnv). (Implemented)
- FE-2: Sample traffic from four synthetic time-of-day profiles and from three Islamabad-style profiles estimated from Safe City footage (DemandProfile). (Implemented)
- FE-3: Train PPO and DQN from an imitation warm start, keep the best validation checkpoint and the last three checkpoints with rollback, and compare all controllers on fixed seeds. (Implemented)
- FE-4: Continue learning while the system is operating (SRS M-14). (Future work: needs data from a real junction)
- FE-5: Predict rush hours with a sequence model (SRS M-20). (Future work: needs data from a real junction)

### 1.7.5 Module 5: Signal Safety Layer and Policies

**Responsible:** Habibullah Khan Tareen.

- FE-1: Enforce a 10 s minimum green, 60 s maximum green, 3 s yellow and 1 s all-red between every pair of phases, allow only one non-red approach, and preempt on request while keeping yellow and all-red (PhaseExecutor). (Implemented)
- FE-2: Hold all signals red and release them on operator command. (Implemented)
- FE-3: Provide the fixed-time policy (25 s per approach) and the rule-based actuated policy, which gaps out an empty approach (FixedTimePolicy and ActuatedPolicy). (Implemented)
- FE-4: Load the PPO or DQN model and fall back to the rule-based policy when the model file is missing (RLPolicy). (Partially implemented: the fall-back works only at start-up)

### 1.7.6 Module 6: Edge Controller and Signal Output

**Responsible:** Habibullah Khan Tareen.

- FE-1: Run the edge loop once per second (observe, apply any operator command, ask the policy every 5 s, execute the phase, report) with video (shadow) and SUMO perception back-ends (EdgeController, VideoPerception and SumoPerception). (Implemented)
- FE-2: Report to the server every second, apply returned operator commands once each, take new lane regions from the reply, and keep running with a 5 s retry if the server is down (ServerClient). (Implemented)
- FE-3: Give priority green to an emergency vehicle seen on one approach for 3 consecutive seconds, hold it for at least 10 s and end it once the vehicle has been out of view for 3 s. (Partially implemented: works in SUMO, where ambulances are inserted on request; the detector has no ambulance class for real footage)
- FE-4: Drive twelve physical LEDs through an Arduino Uno (ArduinoOutput and firmware). (Out of scope: driver and sketch kept in the code; the driver is tested only against a simulated serial port)

### 1.7.7 Module 7: Central Server API

**Responsible:** Joint. Muhammad Laraib Afridi wrote the first-term endpoints; Habibullah Khan Tareen wrote the edge relay.

- FE-1: Receive edge reports from several junctions, return pending operator commands and lane regions in the reply, relay force, all-red, emergency and release requests, and stream each junction's state over a WebSocket every second. (Implemented)
- FE-2: Sign users in with salted password hashes and signed tokens, and restrict endpoints to the viewer, operator or administrator role. (Implemented)
- FE-3: Log one sample per approach every 5 s and every operator and system event to SQLite, and serve analytics, a congestion heatmap, CSV exports and a PDF report. (Implemented)
- FE-4: Raise congestion and edge-offline alerts and trend arrows from the logged data, with thresholds set by an administrator. (Implemented)
- FE-5: Encrypt traffic with HTTPS. (Future work)

### 1.7.8 Module 8: Web Dashboard

**Responsible:** Muhammad Laraib Afridi, with Habibullah Khan Tareen for the live junction page, the decision panel and the controls.

- FE-1: Sign in and show a home page with network-wide wait, throughput and the live state of each junction. (Implemented)
- FE-2: Show an intersection detail page with camera tiles, counts, density labels, trend arrows, the control state, the latest decision, alerts and the event log, with operator controls. (Implemented)
- FE-3: Show a live junction page with two views: simulated traffic drawn from above with signal heads and a "Send ambulance" control, and the real camera feeds with lane-region drawing. (Implemented)
- FE-4: Show analytics with charts, the congestion heatmap, CSV and PDF export, and a settings page for administrators. (Implemented)

### 1.7.9 Module 9: Testing and Documentation

**Responsible:** Joint. Habibullah Khan Tareen wrote the first automated tests; both members extended the suite and wrote the SRS and this report.

- FE-1: Test the safety layer, perception, policies, observation, server, authentication, logging, emergency priority, lane regions and integration across modules with pytest. (Implemented)
- FE-2: Measure detector accuracy and latency, decision latency, server response and a 60-minute stability run (Chapter 4). (Implemented)
- FE-3: Provide automated tests for the dashboard and evaluate its usability with users. (Future work)

## 1.8 Related System Analysis/Literature Review

### 1.8.1 Literature Review

Signal timing has long been treated as an optimisation problem. Webster derived a way to choose cycle length and green splits that minimises average delay under steady demand, and plans made this way remain the usual fixed-time baseline [1]. Such plans do not react to the traffic present, which led to adaptive systems. The Sydney Coordinated Adaptive Traffic (SCAT) system, later SCATS, adjusts timings from detector data, and an early trial reported shorter peak journey times than optimised fixed-time coordination [4]; Transport for NSW now lists it at more than 63,000 intersections [27]. The Split Cycle Offset Optimisation Technique (SCOOT) changes timings in small steps using an on-line traffic model, with about 12% less delay than up-to-date fixed-time plans in its first trials [5]. Both lean on road detectors [28], [30]. Surtrac reschedules each junction's green about once a second and was piloted at nine intersections [10].

Reinforcement learning (RL) [2] offers a learned alternative. Early work applied it to adaptive signal control [6], and later studies reached networks of junctions in Toronto [7] and large-scale multi-agent settings [8]. A deep RL agent for traffic signal control was reported in [16], IntelliLight [11] trained a deep network in SUMO on traffic reconstructed from camera data, and PressLight [12] used a reward based on max pressure to coordinate an arterial. Mannion et al. compared RL algorithms for signal control [3]. The authors of [11] and [12] themselves note simulated evaluation and the need for field studies. Value-based agents such as DQN [34] can also be started from demonstrations of an existing controller [35], which is the idea behind the warm start used here.

The tools used here are standard. SUMO [13] simulates traffic, Gymnasium [18] defines the environment interface, and Stable-Baselines3 [9] provides PPO [17] and DQN. Vehicles are detected with YOLO [14], a single-pass detector, using Ultralytics YOLOv8 [19] weights pretrained on the COCO dataset [15] and fine-tuned on BMD-45 [33], a large set of labelled Safe City CCTV images from Bengaluru with a South Asian vehicle mix. ByteTrack [32] links detections across frames.

The field products depend on detection and communications equipment at each approach, and an independent evaluation of a camera-based product found benefits that varied with corridor conditions [31]. The research agents learn policies, but their authors report simulated evaluation and warn about learning on live roads. The sources reviewed here do not describe a small, inspectable pipeline that takes ordinary camera video as its only sensor, trains a policy offline and places a rule-based safety layer between the policy and the lights. Signal-IQ is a prototype aimed at that gap, with clear limits: it is evaluated only in SUMO with synthetic demand, and its RL agents tie a rule-based controller rather than beating it.

### 1.8.2 Related System Analysis

@tbl:related compares six existing approaches with the proposed system. The gains quoted are from the cited trials and pilots, and no comparison between Signal-IQ and these systems was run.

Table [id=related]: Related systems, their weaknesses and the Signal-IQ solution
| Application Name | Weakness | Proposed Project Solution |
|---|---|---|
| Fixed-time controllers (Webster-style plans) | Plans are set beforehand from average demand and cannot react to the traffic present; early SCAT and SCOOT trials measured delay gains from adapting [1], [4], [5]. | Signal-IQ chooses green from live per-approach counts. In SUMO with synthetic demand, its rule-based and RL controllers waited less than a 25 s fixed-time baseline; no real road was tested. |
| SCATS | Detection relies mainly on in-pavement loops at each approach, and the system is organised around regional computers [27], [28]. | Counts come from existing camera video through a detector fine-tuned on Safe City-style CCTV. Signal-IQ controls single junctions with no network coordination. |
| SCOOT | Depends on detector data on its links, and the vendor added logic for failed loops and non-standard detector positions [5], [29], [30]. | Same camera-based sensing idea with the same limits: no corridor optimisation and no field evidence. |
| Surtrac | Needs detectors at several points on each approach and links between neighbouring intersections; the published evidence is one nine-intersection pilot [10]. | Signal-IQ runs its decision loop on an edge computer at the junction and reports to a central server and dashboard. It has no neighbour exchange and no field pilot. |
| IntelliLight and PressLight (RL research) | Evaluated in simulation; their authors call for field studies and warn that learning online on real roads can be dangerous and costly [11], [12]. | Signal-IQ trains offline in SUMO and puts a rule-based safety layer between the policy and the lights. The agents only match the rule-based controller in simulation. |
| InSync (camera-based adaptive product) | Gains depended on corridor conditions, side-street delay generally rose, and the system needs well-maintained detection and communications [31]. | Signal-IQ is also camera-driven but is a student prototype with open software. It has no independent evaluation outside simulation. |

The table shows that the weaknesses of existing systems are mostly their dependence on installed detection and the lack of field evidence for learned controllers. Signal-IQ addresses the first through camera sensing and the second only partly, since its own evidence is also from simulation.

## 1.9 Tools and Technologies

@tbl:tools lists the main tools with the installed versions. The development computer has an Intel Core i5-12400F processor, 15.8 GB of memory and an NVIDIA RTX 3060 graphics card with 12 GB, which YOLO uses for detection and fine-tuning; the RL agents train on the processor.

Table [id=tools]: Main tools and technologies used in Signal-IQ
| Layer | Tool / Technology | Purpose | Rationale |
|---|---|---|---|
| Language | Python 3.11.0 | Perception, learning, edge controller and server | One language for the back end; libraries for vision and RL |
| Perception | YOLOv8 and ByteTrack (Ultralytics 8.4.38) [19], [32] | Vehicle detection, fine-tuning and tracking | Small model runs in real time; tracker built in |
| Perception | OpenCV 4.13.0.92 [22] | Frame capture, drawing, lane polygons | Reads cameras, streams and files through one interface |
| Learning | PyTorch 2.11.0 with CUDA 12.8 | Neural-network back end for YOLO and the agents | Required by Ultralytics and Stable-Baselines3 |
| Learning | Stable-Baselines3 2.8.0 [9] | PPO and DQN training | Maintained implementations that work with Gymnasium |
| Learning | Gymnasium 1.2.3 [18] | Environment interface for the junction | Separates the simulator from the agent |
| Simulation | SUMO 1.27.1 [13] | Traffic simulation for training and evaluation | Open-source microscopic simulator with detectors |
| Server | FastAPI 0.136.0 [23]; Pydantic 2.13.1 | REST and WebSocket API; request validation | Typed endpoints and automatic API documentation |
| Storage | SQLite (Python standard library) | Traffic samples, events, analytics | No separate database server on one PC |
| Reports | Matplotlib | Charts and the PDF report | Already installed with Ultralytics |
| Dashboard | React 19.2.5 [24]; TypeScript 4.9.5 | Operator interface | Component model suits live panels |
| Testing | pytest 9.0.3 | Unit and integration tests | Fixtures for fake perception, servers and serial ports |

React 19.2.5 and Python 3.11.0 differ from the SRS versions (React 18, Python 3.10), and the report uses the installed ones. Pygame 2.6.1, Uvicorn, Axios, Node and Windows 11 complete the environment. The code is kept in a Git repository on GitHub.

## 1.10 Project Contribution

Signal-IQ does not claim a new learning algorithm. Its contribution is the way a camera-based controller, a learned policy and a safety layer are combined so that each can be tested separately.

- **A safety layer shared by training and deployment.** The same PhaseExecutor runs in SUMO and on the edge computer, so no policy can produce an unsafe light sequence, and emergency priority and operator commands pass through it too.
- **An observation limited to what YOLO can measure.** The agent never sees exact vehicle waits, and Gaussian noise of 0.10 is added to the counts in training.
- **A measured and improved detector for Safe City-style CCTV.** The COCO model found 22 % of labelled vehicles on BMD-45 test images; the fine-tuned model finds 76 % at the same speed.
- **Imitation warm start with validation-based checkpoint choice** for both PPO and DQN.
- **Swappable policies and perception back-ends** that can be changed without touching the rest.
- **An edge and server split** in which the junction keeps running when the server is lost, with role-based access, logging and analytics on the server.
- **An honest comparison on fixed seeds.** All controllers face identical demand and noisy observations.

**Contribution Impact:** In SUMO, the RL agents reduce the average wait per vehicle by 32 % to 87 % compared with the fixed-time controller, so BO-1 is met. They do not beat the rule-based controller: the difference is within about 2 % (5.2 % for DQN at night), so BO-2 is met by the deployed PPO agent, because the agents copy a good rule. The value of the project is therefore the pipeline: camera-measurable inputs, safety independent of the policy, a detector measured on CCTV of the kind it will see, and operator control without stopping the loop.

## 1.11 Relevance to Course Modules

The project applies knowledge from the following subjects of the BS Artificial Intelligence programme.

- **Artificial Intelligence:** Rule-based decision making and agents that act in an environment.
- **Machine Learning:** Reinforcement learning with PPO and DQN, behaviour cloning, validation-based model selection and fine-tuning a detector.
- **Computer Vision:** Object detection with YOLOv8, multi-object tracking and accuracy measurement with mean average precision.
- **Software Engineering:** Requirements in the SRS, layered design, change control and automated testing.
- **Web Technologies:** A React and TypeScript dashboard that talks to a FastAPI server through REST and WebSocket.
- **Database Systems:** The SQLite traffic log and the analytics queries over it.
- **Data Structures and Algorithms:** The signal-phase state machine, box matching between frames and priority scoring.
- **Computer Networks:** HTTP reporting, a WebSocket stream, retry after connection loss and token-based authentication.
