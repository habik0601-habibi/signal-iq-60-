# Chapter 1: Introduction and Problem Definition

This chapter introduces Signal-IQ, an adaptive traffic-signal controller that works from camera-measurable information and is evaluated in a traffic simulator. It gives the problem, solution, objectives, scope, the nine modules with the status of each feature, the related systems (Section 1.8), the tools, the contribution and the relevance to the BS Artificial Intelligence (AI) course modules. The report covers the 60% milestone of the Final Year Project (FYP): the software edge controller, the trained agent and the dashboard are built, while the Arduino hardware demonstration is planned for the second term (FYP-II).

## 1.1 Overview of the Project

Signal-IQ is a prototype that controls the traffic signals of one four-way junction. Cameras on the four approaches provide video, and a YOLO (You Only Look Once) object detector counts the vehicles and estimates how many are stopped. A decision policy uses these measurements to choose the approach that receives the next green. A safety layer then decides whether and when the request can be carried out, so that the lights never show conflicting greens and always keep the minimum green, yellow and all-red times.

The decision policy is replaceable. Three policies share one interface: a fixed-time cycle, a rule-based controller that scores approaches by density and queue, and a reinforcement learning (RL) agent trained with Proximal Policy Optimisation (PPO) in the Simulation of Urban MObility (SUMO) simulator. Operators watch the junction on a web dashboard and can force a phase, hold all signals red or hand control back to the AI. The prototype controls a simulated junction and runs the same pipeline on recorded video in "shadow mode", where its decisions do not influence the traffic. The physical signal output is still to be built.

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

Retiming a plan needs traffic counts and an engineer's judgement, and the new plan is out of date once demand changes. Road-embedded detectors make a signal responsive but need road works at every junction. Surveillance cameras already exist at many junctions and are an attractive sensor, but using them raises three problems that this project addresses.

- A learning-based controller is usually trained on exact simulator quantities such as every vehicle's waiting time, which a camera cannot measure, and may fail on noisy detector counts.
- A learned policy can propose an unsafe action, and a signal cannot rely on a neural network to respect minimum green, clearance and conflict rules.
- Footage of one junction across a whole day is hard to obtain, so training and judging on a single site's real demand is not possible within a final-year project.

The problem is therefore how to build an adaptive signal controller that uses only camera-measurable inputs, guarantees safe signal sequences whatever the policy, can be overridden by an operator, and can be evaluated honestly with the data available.

## 1.4 Problem Solution

Signal-IQ divides the problem into stages that can be built and tested separately.

1. **Camera-measured state.** A YOLOv8 detector reports the vehicle count and the stopped-vehicle count of each approach, the latter found by comparing two frames about 0.3 s apart.
2. **Measurable observation.** The agent sees 20 numbers (counts, queues, the green holder and its timers, and the time of day), with Gaussian noise added in training to imitate detector error.
3. **Swappable policy.** Fixed-time, rule-based and PPO policies return the approach to serve. PPO is warm-started by imitating the rule-based controller and fine-tuned in SUMO on four time-of-day demand profiles.
4. **Safety layer.** One class, PhaseExecutor, carries out every request with fixed minimum green, maximum green, yellow and all-red times and one non-red approach at a time. Training and the edge computer use the same class.
5. **Edge controller and server.** The edge computer runs the loop once per second, keeps working if the server is lost, and reports to a FastAPI server that relays operator commands.
6. **Dashboard and output.** A React dashboard shows frames, phases and decisions with operator controls, and a SignalOutput interface drives a simulated output now and Arduino LEDs in FYP-II.

The policies are judged in SUMO on identical demand. Because the learned policy ends level with a good rule, the value of the project lies in the pipeline and its safety properties (Section 1.10).

## 1.5 Objectives of the Proposed System

The business objectives (BO) of the system, with measurable targets, are the following. Chapters 4 and 6 report how far each is achieved.

- **BO-1:** Reduce the average waiting time per vehicle by at least 30 % compared with the fixed-time controller in each of the four demand periods (morning rush, midday, evening rush and night) in SUMO.
- **BO-2:** Keep the average waiting time of the learned controller within 5 % of the rule-based controller in the same periods.
- **BO-3:** Use only inputs that a camera detector can measure, and run the same policy on recorded video in shadow mode.
- **BO-4:** Never show conflicting signals, and always enforce minimum green, yellow and all-red times, whatever policy is selected.
- **BO-5:** Let an operator force a phase, hold all signals red and resume the AI agent from the dashboard.
- **BO-6:** Keep controlling the junction if the central server is lost.
- **BO-7:** Drive real LEDs, standing in for a signal head, through an Arduino board from the edge computer. (Planned (FYP-II))

BO-7 is outside the 60% milestone because the hardware has not been built. Its firmware and computer-side driver exist, and the driver has been tested against a simulated serial port.

## 1.6 Scope

Signal-IQ covers the sensing, decision, safety and presentation chain for one four-way signalised junction. Its input is one video feed per approach (camera, stream or recorded file) or the SUMO model, which stands in for the cameras in closed-loop tests. A pretrained YOLOv8 model detects cars, trucks, buses, motorcycles and bicycles, and once per second the system reports the vehicle count and the stopped-vehicle count of each approach. These form a 20-number observation that never contains the exact waiting time of a vehicle. A fixed-time cycle, a rule-based controller or a PPO agent decides which approach receives green, and the agent is trained offline in SUMO on synthetic demand for four periods of the day. A policy only requests an approach; the PhaseExecutor safety layer decides when it is safe, with a minimum green of 10 s, a maximum green of 60 s, a yellow of 3 s and an all-red of 1 s. The edge computer runs this loop every second and reports to a central FastAPI server, which feeds a React dashboard through a WebSocket. An operator sees annotated frames, phases and decisions, and can force a phase, hold all-red or resume the AI, while the edge computer keeps controlling if the server is lost. Lights go to a simulated output now and to an Arduino Uno with twelve LEDs in FYP-II. The three controllers are compared in SUMO on fixed random seeds by average wait, 95th-percentile wait and throughput. Recorded footage is used only in shadow mode, where the policy runs on video but cannot change what the cameras see. The prototype leaves out user accounts, a database, analytics, multi-junction coordination, emergency-vehicle detection and learning during operation, which Chapter 6 lists as future work.

The scope can be summarised in six points.

- **Inputs:** one video feed per approach (camera, stream or file) or the SUMO simulation; synthetic demand profiles for training.
- **Perception:** pretrained YOLOv8 vehicle detection, with a vehicle count and a two-frame stopped-vehicle count per approach.
- **Decision:** fixed-time, rule-based and PPO policies behind one interface, compared in SUMO.
- **Safety:** PhaseExecutor enforces minimum green, maximum green, yellow, all-red and a single non-red approach.
- **Interface:** edge controller, FastAPI server and React dashboard with force-green, all-red hold and resume; Arduino output (Planned (FYP-II)).
- **Exclusions:** login and roles, database, analytics and reports, multi-junction coordination, emergency-vehicle detection, weather adaptation and online learning.

### 1.6.1 Limitations/Constraints

- **LI-1:** Training uses synthetic demand profiles for the four periods of the day, because no whole-day footage of a single junction was available. The values are plausible commuter patterns chosen by the team, not measurements.
- **LI-2:** The Safe City clips come from different intersections. They are used only for the shadow-mode demonstration and speed tests, and the four approach clips are stand-ins, one per approach.
- **LI-3:** Shadow mode cannot show the benefit of the agent, because recorded vehicles do not obey the signals the agent chooses.
- **LI-4:** Evaluation is done only in SUMO. No result from a real junction exists.
- **LI-5:** The RL agent ties the rule-based controller, with differences of at most 2 % in average wait, so no advantage over a good rule is claimed. No statistical test has been run.
- **LI-6:** The installed PyTorch is the CPU-only build, so YOLOv8n is used for the real-time loop because YOLOv8m does not fit the one-second control tick on the development computer.
- **LI-7:** The Arduino hardware is not built at this milestone. The sketch has not been compiled or run on a board.
- **LI-8:** There is no login, database or analytics, and only one intersection works end to end. The detector is the pretrained COCO model, which was not fine-tuned or measured on local footage.

## 1.7 Modules

Signal-IQ has nine modules, M1 to M9 (@tbl:modules). Each module below lists its features (FE) with the status at the 60% milestone.

Table [id=modules]: Modules of Signal-IQ, main code units and responsible members
| Module | Main code units | Responsible |
|---|---|---|
| M1 Video Input and Vehicle Detection | VehicleDetector, LaneMapper, StateExtractor, FrameSource | Muhammad Laraib Afridi (queue estimator: Habibullah Khan Tareen) |
| M2 Traffic State and Observation | build_observation, count_stopped, VideoPerception | Habibullah Khan Tareen |
| M3 Rule-Based Controller and FYP-I Simulation | SignalController, SignalPhaseManager, Pygame simulation | Muhammad Laraib Afridi |
| M4 RL Environment, Training and Evaluation | SumoSim, TrafficSignalEnv, DemandProfile, train, evaluate | Habibullah Khan Tareen |
| M5 Signal Safety Layer and Policies | PhaseExecutor, FixedTimePolicy, ActuatedPolicy, RLPolicy | Habibullah Khan Tareen |
| M6 Edge Controller and Signal Output | EdgeController, ServerClient, SignalOutput, ArduinoOutput | Habibullah Khan Tareen |
| M7 Central Server API | FastAPI application and Pydantic models | Joint |
| M8 Web Dashboard | React pages, AerialView, API client | Muhammad Laraib Afridi (mode banner, decision panel, controls: Habibullah Khan Tareen) |
| M9 Testing and Documentation | pytest suite, SRS, this report | Joint |

Habibullah Khan Tareen leads M2, M4, M5 and M6, and Muhammad Laraib Afridi leads M1, M3 and M8. M7 and M9 are shared, so the integration tests cross the boundary between the two members' modules.

### 1.7.1 Module 1: Video Input and Vehicle Detection

**Responsible:** Muhammad Laraib Afridi, with Habibullah Khan Tareen for the queue estimator.

- FE-1: Accept a camera index, a network stream address or a video file as the frame source, and loop files in real time (FrameSource). (Partially implemented: network streams have not been tried on a real camera, and there is no automatic reconnection)
- FE-2: Detect cars, trucks, buses, motorcycles and bicycles with pretrained YOLOv8 at a confidence of 0.40, and compute per-lane count, density and queue length (VehicleDetector and StateExtractor). (Implemented)
- FE-3: Assign detections to lane regions by box centre, with equal strips by default and custom polygons (LaneMapper). (Partially implemented: used by the first-term pipeline and the analysis endpoint; the edge path treats each camera as one approach and there is no region editor)
- FE-4: Adapt detection to weather and lighting, and track vehicles across frames to estimate speed. (Future work)

### 1.7.2 Module 2: Traffic State and Observation

**Responsible:** Habibullah Khan Tareen.

- FE-1: Estimate the stopped vehicles on an approach by matching detections in two frames about 0.3 s apart (count_stopped). (Implemented)
- FE-2: Produce the count and stopped count of each approach every second, with an annotated frame for the dashboard (VideoPerception). (Implemented)
- FE-3: Build the 20-number observation from a junction snapshot, using only camera-measurable quantities and adding noise to training inputs (build_observation). (Implemented)
- FE-4: Estimate the waiting time of each vehicle from video. (Future work)

### 1.7.3 Module 3: Rule-Based Controller and FYP-I Simulation

**Responsible:** Muhammad Laraib Afridi.

- FE-1: Compute a lane priority from density, queue and count with weights 0.4, 0.4 and 0.2, map it to a green time of 10 s to 60 s, and cycle lanes through green, yellow and all-red (SignalController and SignalPhaseManager). (Implemented)
- FE-2: Show the junction in a Pygame simulation and provide command-line entry points to analyse video, run the simulation or start the API. (Implemented)
- FE-3: Detect emergency vehicles and give them priority (EmergencyOverride). (Partially implemented: the confirmation logic exists, but the pretrained detector has no emergency class, so it cannot trigger on real detections)

### 1.7.4 Module 4: RL Environment, Training and Evaluation

**Responsible:** Habibullah Khan Tareen.

- FE-1: Generate a four-way SUMO network with an 80 m detection zone per approach, and provide a Gymnasium environment where the action is "request green for approach i" every 5 s with a reward that penalises halted vehicles and rewards fairness (SumoSim and TrafficSignalEnv). (Implemented)
- FE-2: Sample traffic from four time-of-day synthetic demand profiles with random variation between episodes (DemandProfile). (Implemented)
- FE-3: Train PPO from an imitation warm start keeping the best validation checkpoint, and compare the fixed-time, rule-based and RL controllers on fixed seeds (train and evaluate scripts). (Implemented)
- FE-4: Convert real footage into demand profiles (counts_to_profile tool). (Partially implemented: the tool is written but has not been run, because suitable footage is not available)
- FE-5: Continue learning while the system is operating. (Future work)

### 1.7.5 Module 5: Signal Safety Layer and Policies

**Responsible:** Habibullah Khan Tareen.

- FE-1: Enforce a 10 s minimum green, 60 s maximum green, 3 s yellow and 1 s all-red between every pair of phases, allow only one non-red approach, and preempt on request while keeping yellow and all-red (PhaseExecutor). (Implemented)
- FE-2: Hold all signals red and release them on operator command. (Implemented)
- FE-3: Provide the fixed-time policy (25 s per approach) and the rule-based actuated policy, which gaps out an empty approach (FixedTimePolicy and ActuatedPolicy). (Implemented)
- FE-4: Load the PPO model and fall back to the rule-based policy when the model file is missing (RLPolicy). (Partially implemented: the fall-back works only at start-up and not if the model fails while running)
- FE-5: Trigger preemption automatically when an emergency vehicle is detected. (Future work)

### 1.7.6 Module 6: Edge Controller and Signal Output

**Responsible:** Habibullah Khan Tareen.

- FE-1: Run the edge loop once per second (observe, apply any operator command, ask the policy every 5 s, execute the phase, report) with video (shadow) and SUMO perception back-ends (EdgeController, VideoPerception and SumoPerception). (Implemented)
- FE-2: Report to the server every second, apply returned operator commands once each, and keep running with a 5 s retry if the server is down (ServerClient), with a simulated signal output for the dashboard (SignalOutput). (Implemented)
- FE-3: Write the Arduino driver (serial protocol, port detection, reconnection, read-back) and the Arduino Uno sketch with its conflict monitor and 5 s watchdog fall-back cycle (ArduinoOutput and firmware). (Partially implemented: the driver is tested only against a simulated serial port and the sketch has not been compiled or run on a board)
- FE-4: Drive twelve physical LEDs as the junction signals through the Arduino Uno. (Planned (FYP-II))

### 1.7.7 Module 7: Central Server API

**Responsible:** Joint. Muhammad Laraib Afridi wrote the first-term endpoints; Habibullah Khan Tareen wrote the edge relay.

- FE-1: Accept a frame for analysis and return detections, lane state and rule-based green times; report signal state, per-lane metrics, the intersection list and server health. (Implemented)
- FE-2: Stream the live state to the dashboard over a WebSocket every second. (Implemented)
- FE-3: Receive edge reports, return pending operator commands in the reply, relay force-green, all-red and release requests and annotated frames, and validate every request body with Pydantic models. (Implemented)
- FE-4: Serve several intersections end to end. (Partially implemented: reports are stored per intersection, but the live stream and the signal and metrics endpoints are fixed to one intersection, int-001)
- FE-5: Provide authentication, roles, encrypted transport and stored data. (Future work)

### 1.7.8 Module 8: Web Dashboard

**Responsible:** Muhammad Laraib Afridi, with Habibullah Khan Tareen for the mode banner, the decision panel and the controls.

- FE-1: Show a home page with system-wide wait, throughput and uptime and a list of intersections. (Partially implemented: only int-001 is live and the other three entries are static demonstration entries)
- FE-2: Show four camera tiles per intersection with annotated frames, counts and waits, the control state, policy name, mode banner and latest decision, and a canvas view of the junction (AerialView). (Implemented)
- FE-3: Offer operator controls to force green on an approach, hold all-red and resume the AI. (Implemented)
- FE-4: Provide login, analytics, heat maps, reports, settings and incident management screens. (Future work)

### 1.7.9 Module 9: Testing and Documentation

**Responsible:** Joint. Habibullah Khan Tareen wrote the first automated tests; both members extended the suite and wrote the SRS and this report.

- FE-1: Test the safety layer, Arduino driver, stopped-vehicle matcher, detection logic, policies and observation with pytest, and test integration across modules, including the edge running with the server unreachable. (Implemented)
- FE-2: Measure detector and decision latency and the other benchmarks reported in Chapter 4. (Implemented)
- FE-3: Provide automated tests for the dashboard and evaluate its usability with users. (Future work)

## 1.8 Related System Analysis/Literature Review

### 1.8.1 Literature Review

Signal timing has long been treated as an optimisation problem. Webster derived a way to choose cycle length and green splits that minimises average delay under steady demand, and plans made this way remain the usual fixed-time baseline [1]. Such plans do not react to the traffic present, which led to adaptive systems. The Sydney Coordinated Adaptive Traffic (SCAT) system, later SCATS, adjusts timings from detector data, and an early trial reported shorter peak journey times than optimised fixed-time coordination [4]; Transport for NSW now lists it at more than 63,000 intersections [27]. The Split Cycle Offset Optimisation Technique (SCOOT) changes timings in small steps using an on-line traffic model, with about 12% less delay than up-to-date fixed-time plans in its first trials [5]. Both lean on road detectors [28], [30]. Surtrac reschedules each junction's green about once a second and was piloted at nine intersections [10].

Reinforcement learning (RL) [2] offers a learned alternative. Early work applied it to adaptive signal control [6], and later studies reached networks of junctions in Toronto [7] and large-scale multi-agent settings [8]. A deep RL agent for traffic signal control was reported in [16], IntelliLight [11] trained a deep network in SUMO on traffic reconstructed from camera data, and PressLight [12] used a reward based on max pressure to coordinate an arterial. Mannion et al. compared RL algorithms for signal control [3]. The authors of [11] and [12] themselves note simulated evaluation and the need for field studies.

The tools used here are standard. SUMO [13] simulates traffic, Gymnasium [18] defines the environment interface, and Stable-Baselines3 [9] provides the Proximal Policy Optimisation (PPO) algorithm [17]. Vehicles are detected with YOLO [14], a single-pass detector, using Ultralytics YOLOv8 [19] weights pretrained on the COCO dataset [15].

The field products depend on detection and communications equipment at each approach, and an independent evaluation of a camera-based product found benefits that varied with corridor conditions [31]. The research agents learn policies, but their authors report simulated evaluation and warn about learning on live roads. The sources reviewed here do not describe a small, inspectable pipeline that takes ordinary camera video as its only sensor, trains a policy offline and places a rule-based safety layer between the policy and the lights. Signal-IQ is a prototype aimed at that gap, with clear limits: it is evaluated only in SUMO on one junction with synthetic demand, its RL agent ties a rule-based controller rather than beating it, detection uses pretrained weights, and the hardware prototype is planned for FYP-II.

### 1.8.2 Related System Analysis

@tbl:related compares six existing approaches with the proposed system. The gains quoted are from the cited trials and pilots, and no comparison between Signal-IQ and these systems was run.

Table [id=related]: Related systems, their weaknesses and the Signal-IQ solution
| Application Name | Weakness | Proposed Project Solution |
|---|---|---|
| Fixed-time controllers (Webster-style plans) | Plans are set beforehand from average demand and cannot react to the traffic present; early SCAT and SCOOT trials measured delay gains from adapting [1], [4], [5]. | Signal-IQ chooses green from live per-approach counts. In SUMO on one junction with synthetic demand, its rule-based and PPO controllers waited less than a 25 s fixed-time baseline; no real road was tested. |
| SCATS | Detection relies mainly on in-pavement loops at each approach, and the system is organised around regional computers [27], [28]. | Counts come from camera video through pretrained YOLOv8 instead of loops, shown only in shadow mode without a measured detection accuracy. Signal-IQ controls a single junction with no network coordination. |
| SCOOT | Depends on detector data on its links, and the vendor added logic for failed loops and non-standard detector positions [5], [29], [30]. | Same camera-based sensing idea with the same limits: single junction, no corridor optimisation and no field evidence. |
| Surtrac | Needs detectors at several points on each approach and links between neighbouring intersections; the published evidence is one nine-intersection pilot [10]. | Signal-IQ runs its decision loop on an edge computer at the junction and reports to a FastAPI and React dashboard. It has no neighbour exchange and no field pilot. |
| IntelliLight and PressLight (RL research) | Evaluated in simulation; their authors call for field studies and warn that learning online on real roads can be dangerous and costly [11], [12]. | Signal-IQ trains PPO offline in SUMO and puts a rule-based safety layer between the policy and the lights. The agent only matches the rule-based controller in simulation, and the Arduino model has not yet been run on a board. |
| InSync (camera-based adaptive product) | Gains depended on corridor conditions, side-street delay generally rose, and the system needs well-maintained detection and communications [31]. | Signal-IQ is also camera-driven but is a student prototype with open software. It has no independent evaluation, and its override and safety layer are untested outside simulation. |

The table shows that the weaknesses of existing systems are mostly their dependence on installed detection and the lack of field evidence for learned controllers. Signal-IQ addresses the first through camera sensing and the second only partly, since its own evidence is also from simulation.

## 1.9 Tools and Technologies

@tbl:tools lists the main tools with the installed versions. The development computer has an Intel Core i5-12400F processor and 15.8 GB of memory; its NVIDIA RTX 3060 is not used because the installed PyTorch is the CPU build, which explains the small YOLO model.

Table [id=tools]: Main tools and technologies used in Signal-IQ
| Layer | Tool / Technology | Purpose | Rationale |
|---|---|---|---|
| Language | Python 3.11.0 | Perception, learning, edge controller and server | One language for the back end; libraries for vision and RL |
| Perception | YOLOv8 (Ultralytics 8.4.38) [19] | Vehicle detection | Pretrained; the n size runs in real time on the CPU |
| Perception | OpenCV 4.13.0.92 [22] | Frame capture and drawing boxes | Reads cameras, streams and files through one interface |
| Learning | PyTorch 2.11.0 (CPU build) | Neural-network back end for YOLO and PPO | Required by Ultralytics and Stable-Baselines3 |
| Learning | Stable-Baselines3 2.8.0 [9] | PPO training | Maintained PPO implementation that works with Gymnasium |
| Learning | Gymnasium 1.2.3 [18] | Environment interface for the junction | Separates the simulator from the agent |
| Simulation | SUMO 1.27.1 [13] | Traffic simulation for training and evaluation | Open-source microscopic simulator with detectors and per-vehicle statistics |
| Server | FastAPI 0.136.0 [23] | REST and WebSocket API | Typed endpoints and automatic API documentation |
| Server | Pydantic 2.13.1 | Validation of request and response bodies | Rejects malformed commands before they reach the edge |
| Dashboard | React 19.2.5 [24] | Operator interface | Component model suits live panels |
| Dashboard | TypeScript 4.9.5 | Typed dashboard code | Catches interface mismatches with the API before running |
| Hardware link | pyserial 3.5 [26] | USB serial link to the Arduino | Sends commands and reads back the lights |
| Hardware | Arduino Uno [25] (Planned (FYP-II)) | Signal controller with twelve LEDs | Low-cost board that can enforce safety rules independently of the PC |
| Testing | pytest 9.0.3 | Unit and integration tests | Fixtures for simulated serial ports and servers |

The Arduino Uno is the only entry not yet in use. React 19.2.5 and Python 3.11.0 differ from the SRS versions (React 18, Python 3.10), and the report uses the installed ones. Pygame 2.6.1, Uvicorn, Axios, Node and Windows 11 complete the environment.

## 1.10 Project Contribution

Signal-IQ does not claim a new learning algorithm. Its contribution is the way a camera-based controller, a learned policy and a safety layer are combined so that each can be tested separately.

- **A safety layer shared by training and deployment.** The same PhaseExecutor runs in SUMO and on the edge computer, so no policy can produce an unsafe light sequence.
- **An observation limited to what YOLO can measure.** The agent never sees exact vehicle waits, and Gaussian noise of 0.10 is added to the counts in training.
- **Four time-of-day demand profiles on a camera-zone SUMO model.** Vehicles are read only inside an 80 m detection zone per inbound lane.
- **Imitation warm start with validation-based checkpoint choice.** The best checkpoint is chosen on separate validation seeds.
- **Swappable policies and signal outputs.** Either can be changed without touching the rest.
- **An edge and server split.** The junction keeps running when the server is lost.
- **An honest three-way comparison on fixed seeds.** All controllers face identical demand and noisy observations.

**Contribution Impact:** In SUMO, the RL agent reduces the average wait per vehicle by 31 % to 87 % compared with the fixed-time controller across the four periods, so BO-1 is met. It does not beat the rule-based controller: the two are within 2 %, so BO-2 is met only because the agent copies a good rule. The value of the project is therefore the pipeline: a controller using camera-measurable inputs can match a good rule, safety is guaranteed independently of the policy, and a junction can be overridden without stopping its control loop.

## 1.11 Relevance to Course Modules

The project applies knowledge from the following subjects of the BS Artificial Intelligence programme.

- **Artificial Intelligence:** Rule-based decision making and agents that act in an environment.
- **Machine Learning:** Reinforcement learning with PPO, behaviour cloning and validation-based model selection.
- **Computer Vision:** Object detection with YOLOv8 and estimation of stopped vehicles from two frames.
- **Software Engineering:** Requirements in the SRS, layered design, change control and automated testing.
- **Web Technologies:** A React and TypeScript dashboard that talks to a FastAPI server through REST and WebSocket.
- **Data Structures and Algorithms:** The signal-phase state machine, one-to-one box matching between frames and priority scoring.
- **Computer Networks:** HTTP reporting, a WebSocket stream, retry after connection loss and a serial protocol.
- **Embedded Systems:** Arduino firmware with a conflict monitor and watchdog fall-back cycle (Planned (FYP-II)).
