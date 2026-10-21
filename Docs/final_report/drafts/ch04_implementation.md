# Chapter 4: Implementation

This chapter describes how Signal-IQ was implemented. No source code is reproduced; the core logic is given as pseudocode and tables, and the coding standards followed are in Appendix D. Because the system uses artificial intelligence (AI), the chapter also states the details the template requires. The **techniques** are a pretrained YOLOv8 (You Only Look Once, version 8) object detector for perception and a Proximal Policy Optimisation (PPO) reinforcement learning (RL) agent, started from a behaviour-cloning warm start, for the signal decision (both Implemented). The **dataset** for the agent is not a stored file: traffic is generated in the Simulation of Urban MObility (SUMO) from four synthetic demand profiles. YOLOv8 was not trained here; it uses pretrained Common Objects in Context (COCO) weights. The **training** is imitation of a rule-based controller followed by 1,505,280 PPO steps, with checkpoints chosen on validation seeds. The **metrics** are average wait per vehicle, 95th-percentile (p95) wait and throughput against two baselines, plus measured CPU latency; no detection accuracy was measured. The last part of Section 4.2 relates the results to the objectives.

## 4.1 Project Methodology & Algorithms

This section explains the step-by-step methodology and the three algorithms that carry the core logic. Login, form handling and simple data display are not described.

### 4.1.1 Project Methodology (Step-by-Step Approach)

**Stage 1: Demand and data collection**

- **What.** Four synthetic demand profiles (Implemented) and four short recorded clips used only for the shadow-mode demonstration and speed tests.
- **How.** Profiles are defined in code; a tool (counts_to_profile) for measured profiles exists but has not been run on real footage (Partially implemented).
- **Why.** The agent needs many varied episodes, which footage from different locations cannot give.

**Stage 2: Preprocessing**

- **What.** Clean per-approach counts from frames and simulator readings.
- **How.** One frame pair 0.3 s apart per approach per second; one-to-one matching avoids double counting; in training, Gaussian noise (standard deviation 0.10) is applied to counts and queues. No tabular data exist, so missing-value and duplicate handling do not apply.
- **Why.** The noise imitates detector error.

**Stage 3: Feature extraction and selection**

- **What.** A 20-number observation: vehicles and stopped vehicles per approach (8, square-root scaled from count/20), the approach holding green (4), green elapsed/60 and a clearance flag (2), seconds since each approach last had green/120 (4, for fairness), and sine and cosine of the hour (2).
- **How.** Chosen by availability and purpose, not by correlation filtering; one function builds it in training and deployment.
- **Why.** Exact waiting time is excluded because a camera cannot measure it; the reward may use SUMO ground truth because it is used only in training.

**Stage 4: Model training**

- **What.** A policy that picks the approach to receive green every 5 s.
- **How.** Behaviour cloning of the rule-based controller (240 episodes), PPO fine-tuning in SUMO, and keeping the best checkpoint on validation seeds. The rule-based controller scores approaches as 0.4 x density + 0.4 x normalised queue + 0.2 x normalised count and switches only when the best score exceeds 1.25 times the current one.
- **Why.** A from-scratch PPO run scored worse than the rule-based controller, so the warm start gives a safe start; the SRS named a Deep Q-Network, but PPO replaced it.

**Stage 5: Computer vision**

- **What.** Vehicle and stopped-vehicle counts per approach from video.
- **How.** Pretrained YOLOv8 (confidence 0.40, NMS 0.45, CPU) and a two-frame stopped test (Algorithm 3); tracking-based waiting time is (Future work). A looping-clip zero-reading defect was fixed and has a regression test.
- **Why.** No labelled local data exist for fine-tuning; the test is not identical to SUMO's halting definition, and the difference was not measured.

**Stage 6: Deployment**

- **What.** An edge controller, a central server and a browser dashboard on one PC (Implemented).
- **How.** The edge perceives every second, decides every fifth second, passes the request through the safety layer and reports to the server (Section 4.6); the Arduino controller is (Planned (FYP-II)).
- **Why.** The junction keeps running if the server is lost, and an operator can override from a browser.

### 4.1.2 Algorithm

@tbl:algorithms gives the three algorithms that carry the core logic: the safety rule that decides when a phase may change, the decision cycle of the learned policy, and the perception step that estimates stopped vehicles.

Table [id=algorithms]: Core algorithms of Signal-IQ

```pseudo name=SafePhaseTransition type=Business-rule
Input: queues (stopped vehicles per approach); executor state (holder, phase, timers, requested, preempt, hold_red); MIN_GREEN = 10 s, MAX_GREEN = 60 s, YELLOW = 3 s, ALL_RED = 1 s
Output: lights, G / Y / R per approach, with at most one approach not red
1: procedure SafePhaseTransition(queues)   // once per second
2:   update since_green for every approach; advance phase_elapsed
3:   if phase == GREEN then
4:     green_elapsed <- green_elapsed + 1
5:     target <- requested
6:     if green_elapsed >= MAX_GREEN and (target is none or target == holder) then
7:       target <- longest-waiting other approach with queue > 0 (none if no queue)
8:     if hold_red or (target is not none and target != holder and (preempt or green_elapsed >= MIN_GREEN)) then
9:       requested <- target; enter YELLOW
10:  else if phase == YELLOW and phase_elapsed >= YELLOW then enter ALL_RED
11:  else if phase == ALL_RED and not hold_red and phase_elapsed >= ALL_RED then
12:    target <- requested, else longest-waiting approach with a queue, else holder
13:    holder <- target; requested <- none; preempt <- false; green_elapsed <- 0; enter GREEN
14:  return lights: holder shows G or Y by phase, all others R
15: end procedure
```

```pseudo name=RLDecisionCycle type=AI
Input: counts and queues from Perception; executor state; clock hour; trained PPO policy (20 inputs, 4 actions); control mode (ai, override or all_red); tick counter t
Output: one approach requested from the executor; a decision record for the dashboard
1: procedure RLDecisionCycle(t)   // called every second by the edge controller
2:   (counts, queues) <- Perception.observe()
3:   apply any new operator command (force, all_red or auto)
4:   if control == override then Request(override_lane)
5:   else if control == ai and t mod 5 == 0 then
6:     snap <- Snapshot(counts, queues, holder, in_clearance, green_elapsed, since_green, hour)
7:     obs <- BuildObservation(snap)
8:     choice <- action with the highest probability under the policy for obs   // deterministic
9:     Request(choice)
10:    store decision (choice, keep = (choice == holder), counts, queues, time)
11:  SafePhaseTransition(queues)
12:  Output.apply(lights); Perception.advance(lights)
13:  post the status report to the server and keep the command in the reply
14: end procedure
15: procedure BuildObservation(snap)
16:   for each approach k append sqrt(min(count[k] / 20, 1)) and sqrt(min(queue[k] / 20, 1))
17:   append the one-hot vector of the approach holding green
18:   append min(green_elapsed / 60, 1) and in_clearance as 0 or 1
19:   for each approach k append min(since_green[k] / 120, 1)
20:   append sin(2 pi hour / 24) and cos(2 pi hour / 24)
21:   return the 20 values
22: end procedure
```

```pseudo name=StoppedVehicleEstimate type=Perception
Input: frames F1 and F2 of one approach taken about 0.3 s apart; YOLOv8 detector (confidence 0.40, NMS 0.45); still_fraction = 0.25
Output: count (vehicles in F2) and stopped (vehicles in F2 that did not move)
1: procedure StoppedVehicleEstimate(F1, F2)
2:   first <- vehicle boxes detected in F1   // car, truck, bus, motorcycle, bicycle
3:   second <- vehicle boxes detected in F2
4:   unmatched <- centres of the boxes in first
5:   stopped <- 0
6:   for each box b in second do
7:     c <- centre of b; limit <- still_fraction * height of b (at least 1 pixel)
8:     p <- the unmatched centre nearest to c, only if its distance is <= limit
9:     if p exists then
10:      remove p from unmatched; stopped <- stopped + 1
11:  return (number of boxes in second, stopped)
12: end procedure
```

In SafePhaseTransition a request is only a request: the green changes after the 10 s minimum, a 3 s yellow and a 1 s all-red. After 60 s of green, the right of way passes to the approach that has waited longest and has a queue, or stays if nobody waits. Operator preempt and all-red hold skip only the minimum green; yellow and all-red are always kept. After a hold is released, the next green goes to the longest-waiting other approach with a queue, or back to the previous holder. The training environment calls the same class, so lost time in training equals lost time on the edge. In shadow mode the footage cannot react to the lights, so StoppedVehicleEstimate only measures traffic. For recorded files the 0.3 s gap is counted in frames; for live streams it is not controlled and was not tested.

### 4.1.3 Implementation Notes

These three were chosen because each is a decision rule the rest of the system depends on: the safety rule protects every output, the decision cycle is the intelligent feature, and the stopped-vehicle estimate is the only link from video to the agent's queue input. The rule-based priority formula (0.4, 0.4, 0.2) is described in Stage 4 as the baseline and imitation teacher; the Arduino conflict monitor and watchdog are in Stage 6 and Section 4.6 (Planned (FYP-II)). The first-generation path (lane mapper, green-time mapping from 10 s to 60 s) remains in the code and serves the /analyze endpoint.

The Appendix D standards were applied as follows. Every tunable value is a named constant in one configuration module. One function builds the observation for training and deployment. Policies, perception sources and signal outputs are separate classes behind small interfaces (select, observe, apply), so a new one does not change the edge loop. Network and serial failures become visible states, not crashes. Known gaps are listed in Appendix D.

## 4.2 Training Results & Model Evaluation (Mandatory for AI/ML/Data Science Projects)

**Dataset.** The agent was trained on synthetic traffic. @tbl:profiles gives the four demand profiles: mean arrival rate per approach and the clock window from which an episode's time of day is drawn. The values were chosen by the team as plausible commuter patterns; they are not measured. No measured profile file exists.

Table [id=profiles]: Synthetic demand profiles (vehicles per second per approach)
| Profile | North | East | South | West | Clock window |
|---|---|---|---|---|---|
| Morning rush | 0.30 | 0.08 | 0.10 | 0.11 | 07:00-10:00 |
| Midday | 0.12 | 0.11 | 0.12 | 0.11 | 11:00-15:00 |
| Evening rush | 0.11 | 0.09 | 0.28 | 0.16 | 16:00-19:30 |
| Night | 0.010 | 0.035 | 0.008 | 0.015 | 22:00-05:00 |

Vehicles arrive as a Poisson process (65 % cars, 22 % motorcycles, 8 % trucks, 5 % buses; 60 % straight, 20 % left, 20 % right). Each episode scales every approach rate by a factor between 0.8 and 1.2, and the rate drifts every 300 s as a log-normal random walk. An episode has about 83 vehicles with a recorded trip at night and 562 to 761 in the other periods. Training, validation and test differ only by random seed from the same generator: imitation from 50,000, validation from 20,000 (6 episodes per profile), evaluation 10,000 to 10,019.

**SUMO setup.** The network is SUMO 1.27.1 with one signalised junction, four arms of 300 m, two inbound and two outbound lanes per arm and 50 km/h speed. A detector covers the last 80 m before each stop line and plays the role of the camera view, so the agent reads the same kind of counts YOLO produces. The time step is 1 s and the decision interval 5 s. An episode is 1,200 s (240 decisions) after a 90 s unrecorded warm-up. The reward is the negative number of halting vehicles on all approaches, weighted up for approaches that have waited long, divided by a demand level so quiet periods teach as much as rush hour; it uses SUMO ground truth. Wait per vehicle comes from SUMO trip records for vehicles that departed after the warm-up (unfinished trips included); throughput is vehicles arrived in the window, scaled to vehicles per hour.

**Training setup and hyperparameters.** @tbl:hyper lists the final run, produced by one training command; the values come from the training log.

Table [id=hyper]: Training setup and hyperparameters of the final run
| Item | Value |
|---|---|
| Algorithm; network | PPO (Stable-Baselines3 2.8.0), MlpPolicy; two hidden layers of 128 units; 20 inputs, 4 actions |
| Imitation | 240 episodes, 57,600 samples; weighted log-likelihood (switch decisions x5) plus value regression; Adam, learning rate 1e-3, 30 epochs, batch 512; 98.1 % action match (96.3 % on switch decisions) |
| PPO | Learning rate 3e-5; 1,024 steps per worker; batch 2,048; 4 epochs; discount 0.99; GAE lambda 0.95; clip 0.1; entropy 0.001; seed 0; 10 SUMO processes; 1,505,280 steps (about 6,270 episodes); 1,097 s (about 18 min) |
| Checkpoint rule; hardware | Every 100,000 steps score = mean RL wait / rule-based wait on validation seeds, keep only a better one; Intel Core i5-12400F, 15.8 GB RAM, CPU-only PyTorch 2.11.0 (RTX 3060 unused) |

**Results.** @fig:reward shows the mean episode reward PPO logged at each update and @fig:validation the validation score at each checkpoint. The reward varied between -113 and -198 over 147 updates (first -120, last -136) with no clear upward trend; it averages a random mix of profiles and cannot be read as wait time. The validation score (1.0 means equal to the rule-based controller) started at 0.995 after the warm start and stayed between 0.989 and 1.018. The best, 0.989, came at 500,000 steps and that checkpoint is the deployed model; the final model scored 1.018. The last logged update shows an approximate KL divergence of 4.8e-5 and a clip fraction of 0.0004, so each update changed the policy very little. PPO moved the wait by about 1 % at best.

Figure [id=reward] file=diagrams/fig_reward_curve.png width=11: Mean episode reward logged during PPO training (147 updates, 1,505,280 steps)

Figure [id=validation] file=diagrams/fig_validation_curve.png width=11: Validation score (RL wait divided by rule-based wait; lower is better) at each checkpoint; chosen checkpoint at 500,000 steps (0.989)

@tbl:eval_wait gives the final comparison on 20 episodes per period. All three controllers faced the same traffic and noisy observations; the fixed-time controller gives each approach 25 s in turn. A positive improvement means RL waited less.

Table [id=eval_wait]: Average wait per vehicle (seconds), mean of 20 simulated episodes per period
| Period | Fixed-time | Rule-based | RL (PPO) | RL vs fixed | RL vs rule-based |
|---|---|---|---|---|---|
| Morning rush | 99.4 | 38.0 | 38.3 | +62 % | -1 % |
| Midday | 37.4 | 21.0 | 20.5 | +45 % | +2 % |
| Evening rush | 98.4 | 67.0 | 67.4 | +31 % | -1 % |
| Night | 33.9 | 4.5 | 4.4 | +87 % | +2 % |

@tbl:eval_p95 gives the 95th-percentile wait and throughput for the same runs.

Table [id=eval_p95]: 95th-percentile wait (seconds) and throughput (vehicles per hour), 20 simulated episodes per period
| Period | Metric | Fixed-time | Rule-based | RL (PPO) |
|---|---|---|---|---|
| Morning rush | p95 wait (s) | 284 | 99 | 98 |
| Morning rush | Throughput (veh/h) | 1728 | 2028 | 2019 |
| Midday | p95 wait (s) | 86 | 55 | 56 |
| Midday | Throughput (veh/h) | 1651 | 1680 | 1684 |
| Evening rush | p95 wait (s) | 282 | 156 | 159 |
| Evening rush | Throughput (veh/h) | 1939 | 2083 | 2079 |
| Night | p95 wait (s) | 83 | 20 | 19 |
| Night | Throughput (veh/h) | 242 | 251 | 252 |

Figure [id=eval_wait_fig] file=diagrams/fig_eval_wait.png width=11: Average wait per vehicle by period for the three controllers (data of @tbl:eval_wait)

**Interpretation.** RL waited 31 % to 87 % less than fixed-time control; the smallest gain is in the evening rush and the largest at night, where a fixed cycle serves empty approaches. In the rush periods the adaptive controllers also moved 7 % to 17 % more vehicles per hour. RL and the rule-based controller are tied: average wait differs by 1 to 2 %, and p95 and throughput differences are similar in size. RL does not outperform the rule-based controller; this is expected, because RL started from that controller and PPO moved it very little. The saved mean per-episode maximum wait in the evening rush was 250.8 s for rule-based and 268.0 s for RL, so one tail is slightly longer for RL. The limits are clear: 20 episodes per period, no confidence intervals or significance test (the validation score alone varied by 1 to 2 % between checkpoints), synthetic demand and simulation only. In the rush periods the number of vehicles with a recorded trip differed between controllers (morning: 628 fixed-time, 707 rule-based, 705 RL); this was not investigated and is probably because vehicles blocked at the network entrance are not counted. A from-scratch PPO run trained earlier lost to the rule-based controller, especially at night; its records were overwritten, so no numbers are quoted. The wait on the dashboard is a snapshot of vehicles currently waiting and is not comparable with these tables.

**YOLO model evaluation.** The detector uses pretrained COCO weights from Ultralytics (YOLOv8n, 6.5 MB; YOLOv8m, 52 MB) with no fine-tuning. No accuracy was measured on local footage: precision, recall, F1 and mean average precision were not computed because no labelled footage exists (Future work). The vendor publishes COCO accuracy figures for these models in its documentation [20]; they are not repeated here because they were not measured on our footage. COCO has no auto-rickshaw class, and how such vehicles are labelled was not measured. What was measured is speed: @tbl:yolo_lat gives CPU latency on 100 frames of one sample clip at 1920x1080 (input size 640, confidence 0.40). "Raw" is the Ultralytics call; "wrapper" is the project's VehicleDetector, which adds the vehicle-class filter; their difference is within run-to-run spread.

Table [id=yolo_lat]: YOLO inference latency on this CPU (100 frames, one sample clip)
| Model | Path | Median (ms) | p95 (ms) | Median FPS | Mean vehicles per frame |
|---|---|---|---|---|---|
| YOLOv8n | Raw | 30.5 | 37.8 | 32.8 | 12.0 |
| YOLOv8n | Wrapper | 33.1 | 54.5 | 30.2 | 12.0 |
| YOLOv8m | Raw | 145.0 | 178.7 | 6.9 | 17.4 |
| YOLOv8m | Wrapper | 142.0 | 190.6 | 7.0 | 17.4 |

The medium model finds about 45 % more vehicles on this clip at about 4.7 times the latency. One tick on four approaches needs 8 detections (two frames each): about 0.25 s with YOLOv8n but about 1.2 s with YOLOv8m, so YOLOv8m does not fit the 1 s tick on this CPU and YOLOv8n is used in shadow mode. YOLOv8m remains the configured default. @tbl:bench_other gives the other measurements, from one run on this PC with no repeated trials.

Table [id=bench_other]: Other measured latencies and throughput (one run, this PC)
| Measurement | Sample | Median | p95 | Notes |
|---|---|---|---|---|
| RL decision (select) | 2,000 random valid snapshots | 0.197 ms | 0.306 ms | Observation build alone: 0.006 ms |
| Executor tick | 100,000 ticks | 0.8 us | 1.1 us | Maximum 126.7 us |
| SUMO step, morning rush | 240 steps | 0.88 ms | 1.28 ms | 1,105 steps per second |
| SUMO step, night | 240 steps | 0.16 ms | 0.33 ms | 5,212 steps per second |
| Edge tick, 4 clips, YOLOv8n | 30 ticks | 0.331 s | 0.532 s | Maximum 0.707 s; 0 of 30 over 1 s |
| Edge tick, SUMO night | 30 ticks | 0.09 ms | 0.53 ms | Report 993 bytes |
| GET /health, /signal, /metrics | 200 requests each | 1.03 to 1.09 ms | 1.28 to 1.39 ms | Localhost, sequential |
| POST /edge/report with frames | 200 requests | 1.73 ms | 2.05 ms | Body 124,253 bytes |

The decision and safety layer take well under a millisecond and SUMO is never the bottleneck. With YOLOv8n the video tick uses about a third of the 1 s budget at the median and 0.71 s at worst. The API figures show server handling cost only, not network delay or concurrent load.

**Support for the objectives.** BO-1 (wait at least 30 % below fixed-time in every period) is met in simulation, with 31 % to 87 %; the evening-rush margin is small (Implemented). BO-2 (within 5 % of rule-based) is met in simulation, within 2 % (Implemented; no significance test). BO-3 (camera-measurable inputs, same policy on video) holds by design and the policy ran on four clips in shadow mode (Partially implemented: no detection accuracy measured). BO-4 to BO-6 (no conflicting signals, operator override, running without the server) rest on the shared safety layer, the dashboard controls and the standalone edge, with tests in Chapter 5 (Implemented). BO-7 (Arduino hardware) is (Planned (FYP-II)).

## 4.3 Security Techniques (if applicable)

@tbl:security lists what exists and what does not. The prototype runs on one PC with no authentication. No intrusion-detection or anomaly-detection model is used, so there are no such results to report.

Table [id=security]: Security mechanisms in Signal-IQ
| Mechanism | Status | Detail |
|---|---|---|
| Input validation (Pydantic) | (Implemented) | Lane id must match lane_ plus digits; forced-green duration 10 to 120 s; lane count 1 to 8; invalid input is rejected. The edge report schema accepts extra fields |
| Command bounds | (Implemented) | Forced green expires; all-red and release return HTTP 409 when the edge is offline; the safety layer still enforces yellow and all-red |
| No personal data | (Implemented) | Only vehicle boxes are processed, no faces or plates; the latest annotated frame per approach is held in server memory only |
| Authentication and roles | (Future work) | All endpoints are open |
| HTTPS and encrypted WebSocket | (Future work) | Plain HTTP and WebSocket on localhost |
| Cross-origin policy | (Partially implemented: currently open) | CORS allows every origin; it should be limited to the dashboard |
| Rate limiting; audit log | (Future work) | None; overrides appear only in the server's text log |

## 4.4 External APIs/SDKs

@tbl:apis lists the third-party libraries with the versions installed in the project environment.

Table [id=apis]: External APIs and SDKs used in the project
| Name of API and version | Description | Purpose | Where used |
|---|---|---|---|
| Ultralytics 8.4.38 | YOLOv8 models and ByteTrack tracker | Vehicle detection with pretrained weights; counting in a tool | VehicleDetector.detect; counts_to_profile |
| OpenCV (opencv-python 4.13.0.92) | Image and video library | Read clips and cameras, draw boxes, encode JPEG | FrameSource; _annotate; /analyze |
| PyTorch 2.11.0 (CPU build) | Neural network library | Policy training and inference; imitation loss | imitation.pretrain; PPO model |
| Stable-Baselines3 2.8.0 | RL algorithms | PPO training, parallel workers, model save and load | train.py; RLPolicy |
| Gymnasium 1.2.3 | RL environment interface | Environment, observation and action spaces | TrafficSignalEnv |
| SUMO 1.27.1 (libsumo, traci, sumolib) | Traffic simulator and tools | Simulated junction, detectors, signal control, network build | SumoSim; build_network |
| FastAPI 0.136.0; Pydantic 2.13.1; Uvicorn 0.44.0 | Web framework; validation; server | REST and WebSocket server on port 8000; request validation | api/main.py; api/models.py |
| requests 2.33.1; NumPy 2.4.4 | HTTP client; array library | Post edge reports; observation vectors | ServerClient.report; build_observation |
| React 19.2.5; Axios 1.15.2; lucide-react 1.14.0 | UI library; browser HTTP client; icons | Dashboard pages, server calls, icons | Dashboard; IntersectionDetail; api/client.ts |
| pyserial 3.5; Arduino serial interface (115200 baud) | Serial access; ASCII line protocol | Send lights, read back state (Planned (FYP-II)) | ArduinoOutput; firmware sketch |

## 4.5 User Interface

The dashboard is a React web application with a dark theme, served on port 3000. It has a home page and an intersection detail page, and no login, menu or chart. The intersection and road names are fixed demo labels; they do not mean the simulated or recorded traffic came from those places. The screenshots were taken from the running system.

### 4.5.1 Home Screen

@fig:ui_home shows three summary cards (system-wide average wait, network throughput, uptime) above four intersection cards, each with a status badge (Autonomous, Manual Override or System Offline), road count and camera count. Only the first card is driven by the edge controller; the others are static demo entries. Selecting a card opens its detail page.

Figure [id=ui_home] file=screenshots/dashboard_home.png width=11: Home screen with summary cards and four intersection cards (the first is live; the others are static demo entries)

### 4.5.2 Intersection Detail: Simulation View

In closed-loop simulation, @fig:ui_sim shows a header with the name and a badge with the control state and policy ("Autonomous, RL agent (PPO)"), and a banner giving the mode, input, output and local time. Four tiles show each approach's detection zone as a row of bars, one per vehicle, with vehicle count, stopped count and wait. The Edge Decision panel shows the controller, the latest decision ("Hold South") and the number of decisions, one every 5 s. On the right are an intersection diagram, the signal phase per approach (South green) and the preemption controls. The diagram is a visual aid: its dots are placed at random and are not driven by measured counts.

Figure [id=ui_sim] file=screenshots/detail_simulation.png width=11: Intersection detail in closed-loop SUMO simulation mode

### 4.5.3 Intersection Detail: Shadow-Mode View

In shadow mode, @fig:ui_shadow shows the same layout with annotated frames from the recorded clips: YOLO boxes with the vehicle and stopped counts. The banner states that decisions are shown, not applied, because the footage cannot follow the lights. The clock reads 21:16 because the system clock feeds the time-of-day input (a start-hour option can change it). The tile wait is an estimate: the time since the approach last had green while it has a stopped queue.

Figure [id=ui_shadow] file=screenshots/detail_shadow.png width=11: Intersection detail in shadow mode with YOLO-annotated frames from the recorded clips

### 4.5.4 Operator Controls

The Signal Preemption Controls panel has four "Prioritize" buttons (forced green for 30 s), "Engage All-Red Emergency Phase" and "Resume AI Control"; results appear as a short inline message. A forced green changes the badge to "Manual override", and the all-red hold turns every light red and the badge reads "All-red hold". Decisions pause during an override, so the Edge Decision panel keeps the last AI decision. When no edge controller is reporting, @fig:ui_offline shows the badge "Edge controller offline" and a banner with the start command; the tiles play the recorded clips with zero counts and the all-red and resume buttons are dimmed. The same commands are available as REST calls on the automatic API page of the server at /docs.

Figure [id=ui_offline] file=screenshots/detail_edge_offline.png width=11: Intersection detail when the edge controller is offline

## 4.6 Deployment

Signal-IQ runs on a single Windows 11 Home PC (version 10.0.26300) with an Intel Core i5-12400F, 15.8 GB RAM and Python 3.11.0 in a virtual environment; SUMO 1.27.1 is installed as Python packages, and the dashboard uses Node v25.8.1 and npm 11.11.1 in a Chromium-based browser. Docker and cloud hosting are Out of scope; a database and TLS are Future work. The dashboard has the server address (port 8000) fixed in its code, so it works only on the same PC unless edited. The start order is server, edge controller, dashboard:

- Server: uvicorn signal_iq.api.main:app on port 8000; it loads YOLOv8m at start (healthy after about 6 s); API page at /docs.
- Edge controller: python -m signal_iq.edge.edge_runner with --sumo PROFILE or --video N E S W; options for policy (rl, rule, fixed), output (sim, arduino), start hour, no-server mode and YOLO weights.
- Dashboard: npm start in the frontend folder, port 3000 (development server, not a production build).
- Launcher: start_all.BAT opens one window per process and has three modes: no argument (closed-loop SUMO, morning rush), "sumo night" or another period, and "video" (shadow mode on the four clips).
- The video mode passes no model option, so it uses the default YOLOv8m (about 7 frames per second here); the shadow demonstration runs the edge command with YOLOv8n.
- Planned (FYP-II): an Arduino Uno on USB with 12 LEDs on pins 2 to 13; the board refuses conflicting commands, enforces yellow and all-red, reports every 500 ms and runs a fixed cycle after 5 s without commands. The firmware and driver are written; the driver is tested only against a simulated serial port and the sketch has not been compiled on a board.
