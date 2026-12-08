# Chapter 1: Introduction and Problem Definition

This chapter introduces Signal-IQ, an adaptive traffic-signal controller that works from camera-measurable information and is evaluated in a traffic simulator. It gives the project overview, the vision statement, the problem and the proposed solution, and the objectives that the report later judges the work against. It then defines the scope and the limitations of the prototype, describes the nine modules and their features with the status of each, and lists the tools used. Related systems are analysed in Section 1.8. The chapter closes with the project contribution and the relevance of the project to the BS Artificial Intelligence (AI) course modules. The report covers the 60% milestone of the Final Year Project (FYP): the software edge controller, the trained agent and the dashboard are built, while the Arduino hardware demonstration is planned for the second term (FYP-II).

## 1.1 Overview of the Project

Signal-IQ is a prototype system for controlling the traffic signals of one four-way junction. Cameras on the four approaches (north, east, south and west) provide video. An object detector, YOLO (You Only Look Once), counts the vehicles it can see and estimates how many of them are stopped. A decision policy uses these measurements to choose which approach should receive the next green phase. A safety layer then decides whether and when that request can be carried out, so that the lights never show conflicting greens and always keep the required minimum green, yellow and all-red times.

The decision policy is replaceable. Three policies are implemented behind one interface: a fixed-time cycle, a rule-based controller that scores approaches by density and queue, and a reinforcement learning (RL) agent trained with Proximal Policy Optimisation (PPO). The agent is trained offline in the Simulation of Urban MObility (SUMO) traffic simulator. It is evaluated against the other two policies on identical simulated traffic.

The intended users are traffic operators who supervise a junction. They use a web dashboard to watch the camera views, the signal phases and the decisions taken, and they can force a phase, hold all signals red or hand control back to the AI. The prototype does not replace a traffic engineer. It shows that a controller built only from quantities a camera detector can measure, wrapped in a fixed safety layer, can be trained, tested and supervised on one computer. The system is in working order as software: it controls a simulated junction and runs the same decision pipeline on recorded video in a mode that does not influence the traffic ("shadow mode"). The physical signal output is the part still to be built.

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

A fixed-time signal gives each approach the same share of green in every cycle, whatever the traffic is doing. Demand at a junction is not constant. It rises on the commuting approaches in the morning and evening, falls in the middle of the day, and almost disappears at night. A plan tuned for one period wastes green time in another: vehicles queue on a busy approach while an empty approach holds the green, and drivers at night wait for a phase that serves nobody.

Retiming a fixed plan needs traffic counts, a site visit and an engineer's judgement, and the new plan is out of date as soon as demand changes. Detectors embedded in the road surface can make a signal responsive, but they need road works and maintenance at every junction. Many junctions already have cameras installed for surveillance. Using them as the sensor for signal control is attractive, but it raises three problems that this project addresses.

- A learning-based controller is usually trained on quantities that a simulator can read exactly, such as the waiting time of every vehicle. A camera detector cannot measure these. A controller trained on exact values may fail when it receives noisy counts from a detector.
- A learned policy can propose an unsafe action. Traffic signals cannot rely on a neural network to respect minimum green, clearance and conflict rules.
- Good footage of one junction across a whole day is hard to obtain, so a controller cannot be trained and judged on the real demand of a single site within the time of a final-year project.

The problem is therefore how to build an adaptive signal controller that uses only camera-measurable inputs, guarantees safe signal sequences regardless of the policy used, can be supervised and overridden by an operator, and can be evaluated honestly with the data available.

## 1.4 Problem Solution

Signal-IQ divides the problem into stages that can be built and tested separately.

1. **Camera-measured state.** A YOLOv8 detector finds vehicles in each approach's video. For every approach the system reports the number of vehicles and the number of stopped vehicles. Stopped vehicles are found by comparing two frames taken about 0.3 s apart, so no per-vehicle waiting time is needed.
2. **Observation limited to measurable quantities.** The agent sees 20 numbers: the counts and queues of the four approaches, which approach holds the green, how long it has been green, how long each approach has waited since its last green, and the time of day. In training, Gaussian noise is added to the counts to imitate detector error.
3. **Swappable policy.** A fixed-time, a rule-based and a PPO policy implement the same function, which takes a snapshot of the junction and returns the approach that should be served. The PPO policy is first warm-started by imitating the rule-based controller and is then fine-tuned in SUMO on four time-of-day demand profiles.
4. **Safety layer.** A single class, PhaseExecutor, carries out every request. It keeps the minimum green (10 s), forces a handover at the maximum green (60 s), inserts yellow (3 s) and all-red (1 s), and allows only one approach to be non-red at a time. The same class is used in training and on the edge computer.
5. **Edge controller and central server.** The edge computer runs the loop once per second and keeps working if the server cannot be reached. It reports its state to a FastAPI server, which relays operator commands back.
6. **Dashboard and signal output.** A React dashboard shows annotated camera frames, phases and decisions and offers the operator controls. A SignalOutput interface sends the lights to a simulated output now and to an Arduino Uno with LEDs in FYP-II.

The solution is judged in SUMO on identical demand and identical noisy observations for the three policies. Because the learned policy ends up level with a good rule, the project's value lies in the whole pipeline and its safety and measurability properties, which Section 1.10 explains.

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

Signal-IQ covers the sensing, decision, safety and presentation chain for one four-way signalised junction with northern, eastern, southern and western approaches. Its input is video, one feed per approach, taken from a camera index, a network stream address or a recorded file, or alternatively the SUMO model, which stands in for the cameras in closed-loop tests. Vehicles are detected with a pretrained YOLOv8 model in five classes: car, truck, bus, motorcycle and bicycle. For each approach the system reports, once per second, the number of vehicles and the number of stopped vehicles. The stopped count comes from matching detections in two frames taken about 0.3 s apart, so no tracker is used. These measurements form a 20-number observation that also holds the controller's own state and the time of day but never the exact waiting time of a vehicle. Three interchangeable policies decide which approach gets green: a fixed-time cycle, a rule-based controller and a PPO agent. The agent is trained offline in SUMO on synthetic demand for four periods of the day and is warm-started by imitating the rule-based controller. A policy only requests an approach; the PhaseExecutor safety layer decides when it is safe, with a minimum green of 10 s, a maximum green of 60 s, a yellow of 3 s and an all-red of 1 s. The edge computer runs this loop every second and reports to a central FastAPI server, which passes the data to a React dashboard through a WebSocket. On the dashboard an operator sees annotated frames, signal phases and decisions, and can force a phase, hold all-red or resume the AI. The edge computer keeps controlling when the server is unreachable. Lights go to a simulated output now, and to an Arduino Uno with twelve LEDs in FYP-II. The three controllers are compared in SUMO on fixed random seeds using average wait, 95th-percentile wait and throughput. Recorded footage is used in shadow mode, where the policy runs on video but cannot change what the cameras see. The prototype leaves out user accounts, a database, analytics, coordination of several junctions, emergency-vehicle detection and learning during operation, which Chapter 6 lists as future work.

The scope can be summarised in six points.

- **Inputs:** one video feed per approach (camera, stream or file) or the SUMO simulation; synthetic demand profiles for training.
- **Perception:** pretrained YOLOv8 vehicle detection, with a vehicle count and a two-frame stopped-vehicle count per approach.
- **Decision:** fixed-time, rule-based and PPO policies behind one interface, compared in SUMO.
- **Safety:** PhaseExecutor enforces minimum green, maximum green, yellow, all-red and a single non-red approach.
- **Interface:** edge controller, FastAPI server and React dashboard with force-green, all-red hold and resume; Arduino output (Planned (FYP-II)).
- **Exclusions:** login and roles, database, analytics and reports, multi-junction coordination, emergency-vehicle detection, weather adaptation and online learning.

### 1.6.1 Limitations/Constraints

- **LI-1:** Training uses synthetic demand profiles for the four periods of the day, because no footage of a single junction across a whole day was available. The profile values are plausible commuter patterns chosen by the team and are not measured.
- **LI-2:** The Safe City clips come from different intersections. They are used only for the shadow-mode demonstration and for speed tests, and the four approach clips in the demonstration are stand-ins, one per approach.
- **LI-3:** Shadow mode cannot show the benefit of the agent, because recorded vehicles do not obey the signals the agent chooses.
- **LI-4:** Evaluation is done only in SUMO. No result from a real junction exists.
- **LI-5:** The RL agent ties the rule-based controller, with differences of at most 2 % in average wait, so no advantage over a good rule is claimed. No statistical test has been run.
- **LI-6:** The installed PyTorch is the CPU-only build. YOLOv8n is therefore used for the real-time loop, because YOLOv8m does not fit the one-second control tick on the development computer.
- **LI-7:** The Arduino hardware is not built at this milestone. The sketch has not been compiled or run on a board.
- **LI-8:** There is no login, database or analytics, and only one intersection works end to end. The detector is the pretrained COCO model, which was not fine-tuned or measured on local footage.

## 1.7 Modules

Signal-IQ is divided into nine modules, M1 to M9. @tbl:modules lists them with the main code units and the member responsible. The work split follows the code structure and each member can explain every module; where both members contributed, the module is marked joint. Each module below lists its features (FE) with the implementation status at the 60% milestone.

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

The table shows that Habibullah Khan Tareen leads the decision, safety and edge modules (M2, M4, M5, M6), and Muhammad Laraib Afridi leads the vision, first-term controller and dashboard modules (M1, M3, M8). The server (M7) and the test and documentation module (M9) are shared, so that the integration tests cross the boundary between the two members' modules.

### 1.7.1 Module 1: Video Input and Vehicle Detection

**Responsible:** Muhammad Laraib Afridi, with Habibullah Khan Tareen for the queue estimator.

- FE-1: Accept a camera index, a network stream address or a video file as the source of frames, and play files in real time in a loop (FrameSource). (Partially implemented: network streams have not been tried on a real camera, and there is no automatic reconnection)
- FE-2: Detect cars, trucks, buses, motorcycles and bicycles in a frame with pretrained YOLOv8 at a confidence threshold of 0.40 (VehicleDetector). (Implemented)
- FE-3: Assign detections to lane regions by the centre of each box, with equal vertical strips by default and custom polygons (LaneMapper). (Partially implemented: used by the first-term pipeline and the analysis endpoint; the edge path treats each camera as one approach and there is no region editor)
- FE-4: Compute per-lane vehicle count, density and queue length (StateExtractor). (Implemented)
- FE-5: Adapt detection to weather and lighting conditions. (Future work)
- FE-6: Track vehicles across frames and estimate their speed. (Future work)

### 1.7.2 Module 2: Traffic State and Observation

**Responsible:** Habibullah Khan Tareen.

- FE-1: Estimate the number of stopped vehicles on an approach by matching detections in two frames about 0.3 s apart (count_stopped). (Implemented)
- FE-2: Produce the count and stopped count of each approach every second, together with an annotated frame for the dashboard (VideoPerception). (Implemented)
- FE-3: Build the 20-number observation from a snapshot of the junction, with square-root scaling of counts and queues and a sine and cosine encoding of the hour (build_observation). (Implemented)
- FE-4: Restrict the observation to quantities a camera can measure, and add noise to training inputs to imitate detector error. (Implemented)
- FE-5: Estimate the waiting time of each vehicle from video. (Future work)

### 1.7.3 Module 3: Rule-Based Controller and FYP-I Simulation

**Responsible:** Muhammad Laraib Afridi.

- FE-1: Compute a priority per lane from density, queue and count with weights 0.4, 0.4 and 0.2, and map it to a green time between 10 s and 60 s (SignalController). (Implemented)
- FE-2: Cycle lanes through green, yellow and all-red with per-lane green times (SignalPhaseManager). (Implemented)
- FE-3: Show the junction in a Pygame simulation driven by the controller. (Implemented)
- FE-4: Provide command-line entry points to analyse video, run the simulation or start the API (main script and run_simulation script). (Implemented)
- FE-5: Detect emergency vehicles and give them priority (EmergencyOverride). (Partially implemented: the confirmation logic exists, but the pretrained detector has no emergency class, so it cannot trigger on real detections)

### 1.7.4 Module 4: RL Environment, Training and Evaluation

**Responsible:** Habibullah Khan Tareen.

- FE-1: Generate a four-way SUMO network with two inbound lanes per approach and an 80 m detection zone that imitates the camera view (build_network and SumoSim). (Implemented)
- FE-2: Provide a Gymnasium environment in which the action is "request green for approach i" every 5 s, with a reward that penalises halted vehicles and rewards fairness (TrafficSignalEnv). (Implemented)
- FE-3: Sample traffic from four time-of-day synthetic demand profiles with random variation between episodes (DemandProfile). (Implemented)
- FE-4: Train the PPO agent from an imitation warm start and keep the checkpoint with the best validation score (train and imitation scripts). (Implemented)
- FE-5: Compare the fixed-time, rule-based and RL controllers on fixed seeds and write the result files (evaluate script). (Implemented)
- FE-6: Convert real footage into demand profiles (counts_to_profile tool). (Partially implemented: the tool is written but has not been run, because suitable footage is not available)
- FE-7: Continue learning while the system is operating. (Future work)

### 1.7.5 Module 5: Signal Safety Layer and Policies

**Responsible:** Habibullah Khan Tareen.

- FE-1: Enforce a minimum green of 10 s, a maximum green of 60 s, a yellow of 3 s and an all-red of 1 s between every pair of phases (PhaseExecutor). (Implemented)
- FE-2: Allow only one approach to be non-red at any time, whichever policy is active. (Implemented)
- FE-3: Preempt the current phase on request, skipping the minimum green but keeping yellow and all-red. (Implemented)
- FE-4: Hold all signals red and release them on operator command. (Implemented)
- FE-5: Provide the fixed-time policy (25 s per approach) and the rule-based actuated policy, which gaps out an empty approach (FixedTimePolicy and ActuatedPolicy). (Implemented)
- FE-6: Load the PPO model and fall back to the rule-based policy when the model file is missing (RLPolicy). (Partially implemented: the fall-back works only at start-up and not if the model fails while running)
- FE-7: Trigger preemption automatically when an emergency vehicle is detected. (Future work)

### 1.7.6 Module 6: Edge Controller and Signal Output

**Responsible:** Habibullah Khan Tareen.

- FE-1: Run the edge loop once per second: observe, apply any operator command, ask the policy every 5 s, execute the phase and report (EdgeController). (Implemented)
- FE-2: Provide video (shadow-mode) and SUMO perception back-ends that report the mode as shadow or simulation (VideoPerception and SumoPerception). (Implemented)
- FE-3: Send a status report to the central server every second, apply returned operator commands once each, and keep running with a 5 s retry if the server is down (ServerClient). (Implemented)
- FE-4: Offer a signal-output interface with a simulated output for the dashboard (SignalOutput and SimulatedOutput). (Implemented)
- FE-5: Write the Arduino driver (serial protocol, port detection, reconnection and read-back of the lights) and the Arduino Uno sketch with its conflict monitor and 5 s watchdog fall-back cycle (ArduinoOutput and firmware). (Partially implemented: the driver is tested only against a simulated serial port and the sketch has not been compiled or run on a board)
- FE-6: Drive twelve physical LEDs as the junction signals through the Arduino Uno. (Planned (FYP-II))

### 1.7.7 Module 7: Central Server API

**Responsible:** Joint. Muhammad Laraib Afridi wrote the first-term endpoints; Habibullah Khan Tareen wrote the edge relay.

- FE-1: Accept a frame for analysis and return detections, lane state and rule-based green times (analysis endpoint). (Implemented)
- FE-2: Report the current signal state, per-lane metrics, the list of intersections and the server health. (Implemented)
- FE-3: Stream the live state to the dashboard over a WebSocket every second. (Implemented)
- FE-4: Receive edge reports, return pending operator commands in the reply, and relay force-green, all-red and release requests and the latest annotated frames. (Implemented)
- FE-5: Validate every request body with Pydantic models. (Implemented)
- FE-6: Serve several intersections end to end. (Partially implemented: reports are stored per intersection, but the live stream and the signal and metrics endpoints are fixed to one intersection, int-001)
- FE-7: Provide authentication, roles, encrypted transport and stored data. (Future work)

### 1.7.8 Module 8: Web Dashboard

**Responsible:** Muhammad Laraib Afridi, with Habibullah Khan Tareen for the mode banner, the decision panel and the controls.

- FE-1: Show a home page with system-wide wait, throughput and uptime and a list of intersections. (Partially implemented: only int-001 is live and the other three entries are static demonstration entries)
- FE-2: Show four camera tiles per intersection with annotated frames, vehicle and stopped counts and waits. (Implemented)
- FE-3: Show the control state (AI, override or all-red), the policy name, the mode banner (shadow, simulation or live) and the latest decision. (Implemented)
- FE-4: Draw a canvas view of the junction with the signal states (AerialView). (Implemented)
- FE-5: Offer operator controls to force green on an approach, hold all-red and resume the AI. (Implemented)
- FE-6: Provide login, analytics, heat maps, reports, settings and incident management screens. (Future work)

### 1.7.9 Module 9: Testing and Documentation

**Responsible:** Joint. Habibullah Khan Tareen wrote the first automated tests; both members extended the suite and wrote the SRS and this report.

- FE-1: Test the safety layer, the Arduino driver, the stopped-vehicle matcher, the detection logic, the policies and the observation with pytest. (Implemented)
- FE-2: Test integration across modules: perception to policy to safety layer, dashboard command to server to edge to lights, and the edge running with the server unreachable. (Implemented)
- FE-3: Measure detector and decision latency and the other benchmarks reported in Chapter 4. (Implemented)
- FE-4: Provide automated tests for the dashboard. (Future work)
- FE-5: Evaluate the usability of the dashboard with users. (Future work)

## 1.9 Tools and Technologies

@tbl:tools lists the tools used, with the versions installed on the development computer. The development computer has an Intel Core i5-12400F processor and 15.8 GB of memory. An NVIDIA RTX 3060 graphics card is present, but the installed PyTorch is the CPU build, so the card is not used. This explains several choices in the table, such as the small YOLO model for the real-time loop.

Table [id=tools]: Tools and technologies used in Signal-IQ
| Layer | Tool / Technology | Purpose | Rationale |
|---|---|---|---|
| Language | Python 3.11.0 | Perception, learning, edge controller and server | One language for the whole back end; libraries for vision and RL |
| Perception | YOLOv8 (Ultralytics 8.4.38) | Vehicle detection | Pretrained, no training data needed; the n size runs in real time on the CPU |
| Perception | OpenCV 4.13.0.92 | Frame capture, resizing and drawing boxes | Reads cameras, streams and files with one interface |
| Learning | PyTorch 2.11.0 (CPU build) | Neural-network back end for YOLO and PPO | Required by Ultralytics and Stable-Baselines3 |
| Learning | Stable-Baselines3 2.8.0 | PPO training | Maintained PPO implementation that works with Gymnasium |
| Learning | Gymnasium 1.2.3 | Environment interface for the junction | Standard interface that separates the simulator from the agent |
| Simulation | SUMO 1.27.1 | Traffic simulation for training and evaluation | Open-source microscopic simulator with detectors and per-vehicle statistics |
| Simulation | Pygame 2.6.1 | First-term junction animation | Simple 2D drawing for the FYP-I demonstration |
| Server | FastAPI 0.136.0 | REST and WebSocket API | Typed endpoints and automatic API documentation |
| Server | Pydantic 2.13.1 | Validation of request and response bodies | Rejects malformed commands before they reach the edge |
| Server | Uvicorn 0.44.0 | Server that runs the FastAPI application | Standard server for FastAPI |
| Dashboard | React 19.2.5 | Operator interface | Component model suits live panels |
| Dashboard | TypeScript 4.9.5 | Typed dashboard code | Catches interface mismatches with the API before running |
| Dashboard | Axios 1.15.2 | HTTP requests from the dashboard | Simple handling of request errors |
| Dashboard | Node v25.8.1 | Runs the React development server | Required by the React toolchain |
| Hardware link | pyserial 3.5 | USB serial link to the Arduino | Lets the edge computer send commands and read back the lights |
| Hardware | Arduino Uno (Planned (FYP-II)) | Signal controller with twelve LEDs | Low-cost board that can enforce safety rules independently of the PC |
| Testing | pytest 9.0.3 | Unit and integration tests | Short tests and fixtures for simulated serial ports and servers |
| Platform | Windows 11 Home | Development and demonstration operating system | The machine used for development, training and demonstration |

The table shows that every layer of the pipeline uses open-source, widely supported tools. The learning layer is built on the Python scientific stack, and the dashboard on the React stack. The one hardware item, the Arduino Uno, is the only entry that is not yet in use. React 19.2.5 differs from the version assumed in the SRS (React 18), and Python 3.11.0 differs from the SRS (Python 3.10); the report uses the installed versions.

## 1.10 Project Contribution

Signal-IQ does not claim a new learning algorithm. Its contribution is the way a camera-based controller, a learned policy and a safety layer are combined so that each can be tested separately, and the honest evidence that was gathered about it. The main points are as follows.

- **A safety layer shared by training and deployment.** PhaseExecutor enforces minimum green, maximum green, yellow, all-red and a single non-red approach. Because the same class runs in the SUMO environment and on the edge computer, the agent learns with the same lost time that it meets in operation, and no policy can produce an unsafe light sequence.
- **An observation limited to what YOLO can measure.** The agent receives vehicle counts and stopped counts, its own phase state and the time of day, never the exact wait of each vehicle. Gaussian noise of 0.10 is added to the counts in training to imitate detector error.
- **Four time-of-day demand profiles on a camera-zone SUMO model.** The junction model reads vehicles only inside an 80 m detection zone on each inbound lane, as a camera would, and the demand follows morning, midday, evening and night profiles.
- **Imitation warm start with validation-based checkpoint choice.** The PPO agent starts from a behaviour-cloned copy of the rule-based controller, and the best checkpoint is chosen on separate validation seeds, not on the last training step.
- **Swappable policies and swappable signal output.** Fixed-time, rule-based and RL policies share one interface, and the simulated output and the Arduino output share another, so either can be changed without touching the rest.
- **An edge and server split.** The junction keeps running when the server is lost, while the server and dashboard provide supervision and operator commands.
- **An honest three-way comparison on fixed seeds.** The three controllers face identical demand and identical noisy observations, which keeps the comparison fair and repeatable.

**Contribution Impact:** In SUMO, the RL agent reduces the average wait per vehicle by 31 % to 87 % compared with the fixed-time controller across the four periods, so BO-1 is met. It does not beat the rule-based controller: the two are within 2 % of each other, so BO-2 is met but only because the agent copies a good rule. The value of the project is therefore in the pipeline. It shows that a controller using only camera-measurable inputs can reach the performance of a good rule, that safety can be guaranteed independently of the policy, and that a junction can be supervised and overridden without stopping its control loop. A replacement policy, or a real-junction demand profile, can be added later without changing the safety layer, the edge loop or the dashboard.

## 1.11 Relevance to Course Modules

The project applies knowledge from the following subjects of the BS Artificial Intelligence programme.

- **Artificial Intelligence:** Search for a good action under uncertainty, rule-based decision making and agents that act in an environment.
- **Machine Learning:** Reinforcement learning with PPO, behaviour cloning from an expert, validation-based model selection and the comparison of models on held-out seeds.
- **Computer Vision:** Object detection with YOLOv8, filtering of detections by class and confidence, and estimation of stopped vehicles from two frames.
- **Software Engineering:** Requirements in the SRS, layered design with clear interfaces, change control between the SRS and the build, and automated testing.
- **Web Technologies:** A React and TypeScript dashboard that talks to a FastAPI server through REST and WebSocket.
- **Data Structures and Algorithms:** The state machine of the signal phases, one-to-one matching of boxes between frames, and priority scoring of approaches.
- **Computer Networks:** HTTP reporting from the edge to the server, a WebSocket stream to the browser, retry after connection loss and a serial protocol to the board.
- **Embedded Systems:** An Arduino Uno firmware with a conflict monitor, enforced clearance times and a watchdog fall-back cycle (Planned (FYP-II)).
