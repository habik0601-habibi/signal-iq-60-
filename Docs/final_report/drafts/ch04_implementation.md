# Chapter 4: Implementation

This chapter explains how Signal-IQ was implemented. It does not reproduce source code. The core logic is shown as pseudocode and tables, and Appendix D lists the coding standards. Because the system uses artificial intelligence (AI), the chapter also covers the details the template asks for.

- **Techniques.** A YOLOv8 (You Only Look Once, version 8) detector, fine-tuned on Indian Safe City CCTV, with ByteTrack tracking for perception. Two reinforcement learning (RL) agents for the signal decision: Proximal Policy Optimisation (PPO), which is deployed by default, and a Deep Q-Network (DQN). Both start from a behaviour-cloning warm start (all Implemented).
- **Data.** The agents are trained on traffic generated in the Simulation of Urban MObility (SUMO) from four synthetic demand profiles. The detector is fine-tuned on 1,350 labelled images from the BMD-45 dataset [33]. About 2 minutes of Islamabad Safe City footage was used only to set three test profiles and to inspect the detector. Nothing was trained on it.
- **Metrics.** Average wait per vehicle, 95th-percentile (p95) wait and throughput, compared with a fixed-time and a rule-based controller. Mean average precision (mAP), recall and count error for the detector. Measured latency on the project PC.

Section 4.2 ends by relating the results to the objectives.

## 4.1 Project Methodology & Algorithms

This section gives the step-by-step method and the three algorithms that carry the core logic. Sign-in, forms and plain data display are not covered.

### 4.1.1 Project Methodology (Step-by-Step Approach)

**Stage 1: Demand and data collection**

- **What.** Four synthetic demand profiles (Implemented). Three Islamabad-style test profiles estimated from about 2 minutes of Safe City footage (Implemented; estimates, not measurements). The BMD-45 detection dataset (Implemented).
- **How.** The synthetic profiles are defined in code. The Islamabad profiles were set by watching six daytime clips and checking the result against YOLO and ByteTrack counts (385 tracked vehicles). From BMD-45, a 1,350-image training subset, 150 images for choosing the epoch and 300 validation images for testing were drawn at random.
- **Why.** The agent needs thousands of varied episodes, which footage cannot provide. Short mid-block clips cannot give arrival rates at a junction, so they only set the profile shape and vehicle mix.

**Stage 2: Preprocessing (design decision)**

- **What.** No image enhancement (M-02 in the SRS) is applied. The detector receives raw frames.
- **How.** In training, Gaussian noise (standard deviation 0.10) is added to the counts and queues instead. Missing-value and duplicate handling do not apply because there is no tabular input. A missing camera frame keeps the last good reading instead of reporting an empty road.
- **Why.** Fine-tuning on CCTV frames of the same kind (Stage 5) addressed the detector's weakness more directly than filtering would. The noise imitates detector error so the agent does not rely on exact counts.

**Stage 3: Feature extraction and selection**

- **What.** An observation of 20 numbers:
  - vehicles and stopped vehicles per approach (8 values; count divided by 20, capped at 1, then square-rooted);
  - which approach holds green (4);
  - green time elapsed divided by 60, and a clearance flag (2);
  - seconds since each approach last had green, divided by 120 (4, for fairness);
  - sine and cosine of the hour (2).
- **How.** The features were chosen because a camera can measure them and because of what they are for, not by correlation filtering. One function builds the observation in both training and deployment.
- **Why.** Exact waiting time is left out because a camera cannot measure it reliably. The reward may use SUMO ground truth because it is used only in training.

**Stage 4: Model training**

- **What.** A policy that chooses, every 5 s, which approach should get green.
- **How.**
  1. Imitate the rule-based controller over 240 episodes. It scores each approach as 0.4 x density + 0.4 x normalised queue + 0.2 x normalised count, and switches only when the best score is more than 1.25 times the current one.
  2. Fine-tune in SUMO, with PPO for 2,002,944 steps or DQN for 1,000,000 steps.
  3. Keep the checkpoint that scores best on validation seeds. The last three checkpoints are kept for rollback.
- **Why.** An earlier PPO run trained from scratch scored worse than the rule-based controller, so the warm start gives a safe starting point. The SRS asked for both agents (M-12), so both were trained and compared.

**Stage 5: Computer vision**

- **What.** Per approach: the vehicle count, the stopped-vehicle count, the wait of each stopped vehicle and, where lanes are drawn, counts per lane.
- **How.**
  - YOLOv8n is fine-tuned on BMD-45 for 60 epochs at 640 px (confidence 0.40, NMS 0.45). It adds rickshaw and bicycle classes.
  - ByteTrack [32] gives each vehicle an identity, and Algorithm 3 tests whether it has moved.
  - Optional lane polygons drawn in the dashboard assign each vehicle to a lane by the bottom centre of its box. Vehicles outside every lane are ignored.
- **Why.** The pretrained model found only 22 % of labelled vehicles and 6 % of motorbikes on CCTV views like Islamabad's (Section 4.2). Tracking turns two-frame guesses into per-vehicle waiting times.

**Stage 6: Deployment**

- **What.** On one PC: two edge controllers on simulated junctions, one edge controller on recorded camera footage, a central server with a SQLite database, and a browser dashboard with sign-in (Implemented).
- **How.** Each edge controller perceives every second and decides every fifth second. It passes the request through the safety layer and reports to the server (Section 4.6). The Arduino output is (Out of scope).
- **Why.** A junction keeps running if the server is lost, and operators can watch and override from a browser.

### 4.1.2 Algorithm

@tbl:algorithms gives the three algorithms that carry the core logic:

1. the safety rule that decides when a phase may change;
2. the decision cycle, including emergency priority;
3. the tracked stopped-vehicle estimate that links video to the agent's queue input.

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

```pseudo name=DecisionCycle type=AI
Input: Perception (counts, queues, emergency confidence per approach); executor; clock hour; policy (PPO, DQN, rule-based or fixed); operator command from the last server reply; tick counter t
Output: one approach requested from the executor; decision and event records for the server
1: procedure DecisionCycle(t)   // called every second by the edge controller
2:   (counts, queues) <- Perception.observe()
3:   apply the operator command, if any (force, all_red, emergency, auto)
4:   for each approach k: seen[k] <- seen[k] + 1 if an emergency vehicle is detected on k, else 0
5:   if control == all_red then hold all approaches red              // priority 1
6:   else if some seen[k] >= 3 or control == emergency then           // priority 2
7:     Request(k) with preempt; keep green at least 10 s, end 3 s after the vehicle leaves view
8:   else if control == override then Request(override_lane)           // priority 3
9:   else if t mod 5 == 0 then                                         // priority 4: AI
10:    obs <- BuildObservation(counts, queues, holder, in_clearance, green_elapsed, since_green, hour)
11:    choice <- policy.select(obs)   // deterministic: best action
12:    Request(choice); store decision (choice, keep = (choice == holder), counts, queues, time)
13:  SafePhaseTransition(queues)
14:  Output.apply(lights); Perception.advance(lights)
15:  post the report (state, metrics, decision, events, frames) to the server; keep the reply's command
16: end procedure
```

```pseudo name=StoppedVehicleEstimate type=Perception
Input: frames F1, F2 of one approach about 0.3 s apart; fine-tuned YOLOv8n with ByteTrack (persistent ids); lane polygons (optional); still_fraction = 0.25
Output: count, stopped, stopped-since time per tracked vehicle, per-lane counts
1: procedure StoppedVehicleEstimate(F1, F2)
2:   A <- tracked boxes in F1; B <- tracked boxes in F2
3:   if lane polygons exist then keep only boxes whose bottom-centre lies in a lane; label each with its lane
4:   still <- {}
5:   for each box b in B with id i that also appears in A as box a do
6:     if distance(centre(a), centre(b)) < still_fraction * height(b) then add i to still
7:   stopped <- |still| + two-frame nearest-centre matches among boxes without an id
8:   for each i in still: stopped_since[i] <- stopped_since[i] or now; drop ids that moved
9:   forget ids unseen for 5 s; count one departure if the id was seen at least 3 times
10:  return (|B|, stopped, mean of now - stopped_since, per-lane counts)
11: end procedure
```

In SafePhaseTransition a request is only a request. The green changes only after the 10 s minimum, a 3 s yellow and a 1 s all-red. After 60 s of green, right of way passes to the approach that has waited longest and has a queue, or stays where it is if nobody is waiting. Operator preemption, an emergency and an all-red hold skip only the minimum green; the yellow and all-red always run. The training environment uses the same class, so the time lost to phase changes in training is the same as on the edge.

On recorded footage the lights cannot change the traffic. The decision cycle therefore runs in shadow mode: decisions are shown, not applied. Emergency vehicles are detected only in simulation, because the fine-tuned detector has no ambulance class.

### 4.1.3 Implementation Notes

These three algorithms were chosen because the rest of the system depends on them: the safety rule protects every output, the decision cycle holds the intelligent feature and the priority order, and the stopped-vehicle estimate is the only link from video to the agent's queue input. The first-generation path (lane mapper, green time from 10 s to 60 s) remains in the code and serves the /analyze endpoint.

Following Appendix D, every tunable value is a named constant in one configuration module, and administrator settings are validated and take effect without a restart. Policies, perception sources and signal outputs sit behind small interfaces (select, observe, apply), so adding the DQN policy or a footage source did not change the edge loop. Network and camera failures become visible states, not crashes.

## 4.2 Training Results & Model Evaluation (Mandatory for AI/ML/Data Science Projects)

**Dataset.** @tbl:profiles gives the demand profiles: the mean arrival rate on each approach, and the clock window from which an episode's time of day is drawn.

- **Synthetic profiles (used for training).** The team chose these as plausible commuter patterns; they were not measured.
- **Islamabad-style profiles (used only for testing).** These are estimates from about 2 minutes of Safe City footage (six daytime clips). North and south are the major road. The peak profile is an extrapolation, because no rush-hour footage was available.

Table [id=profiles]: Demand profiles (vehicles per second per approach)
| Profile | North | East | South | West | Clock window |
|---|---|---|---|---|---|
| Morning rush | 0.30 | 0.08 | 0.10 | 0.11 | 07:00-10:00 |
| Midday | 0.12 | 0.11 | 0.12 | 0.11 | 11:00-15:00 |
| Evening rush | 0.11 | 0.09 | 0.28 | 0.16 | 16:00-19:30 |
| Night | 0.010 | 0.035 | 0.008 | 0.015 | 22:00-05:00 |
| Islamabad peak (est., test only) | 0.24 | 0.09 | 0.22 | 0.08 | 08:00-10:00 |
| Islamabad daytime (est., test only) | 0.14 | 0.07 | 0.13 | 0.06 | 10:00-16:00 |
| Islamabad light (est., test only) | 0.06 | 0.03 | 0.05 | 0.025 | 20:00-23:00 |

**Traffic generation.**

- Vehicles arrive as a Poisson process. The synthetic mix is 65 % cars, 22 % motorcycles, 8 % trucks and 5 % buses. The Islamabad mix is 60 % cars, 30 % motorcycles, 8 % trucks and 2 % buses.
- 60 % of vehicles go straight, 20 % turn left and 20 % turn right.
- Each episode scales every approach rate by a random factor between 0.8 and 1.2. The rates then drift every 300 s as a log-normal random walk.
- Training, validation and test episodes differ only by random seed:
  - imitation: seeds from 50,000;
  - validation: seeds from 20,000, 6 episodes per profile;
  - evaluation: seeds 10,000 to 10,019.

**SUMO setup.**

- **Network.** SUMO 1.27.1 [21] with one signalised junction and left-hand traffic, as in Pakistan. Four 300 m arms, each with two inbound and two outbound lanes, at 50 km/h.
- **Detection zone.** A detector covers the last 80 m before each stop line. It plays the role of the camera view, so the agent reads the same kind of counts that YOLO produces.
- **Time.** The time step is 1 s and a decision is made every 5 s. An episode is 1,200 s (240 decisions) after a 90 s warm-up that is not recorded.
- **Reward.** The negative number of halting vehicles on all approaches. Approaches that have waited long are weighted up, and the total is divided by a demand level so that quiet periods teach as much as rush hour. The reward uses SUMO ground truth.
- **Metrics.** Wait per vehicle comes from SUMO trip records for vehicles that departed after the warm-up, including unfinished trips. Throughput is vehicles arrived in the window, scaled to vehicles per hour.

**Training setup and hyperparameters.** @tbl:hyper lists the two final runs. The values come from the training logs.

Table [id=hyper]: Training setup and hyperparameters of the final PPO and DQN runs
| Item | PPO (deployed) | DQN |
|---|---|---|
| Library; network | Stable-Baselines3 2.8.0; MlpPolicy, two hidden layers of 128; 20 inputs, 4 actions | Same library; Q-network of two layers of 128; 20 inputs, 4 actions |
| Warm start | 240 rule-based episodes, 57,600 samples; weighted log-likelihood (switch decisions x5) plus value regression; 98.4 % action match (96.6 % on switches) | Same 57,600 samples; large-margin loss as in DQfD [35]; 93.1 % action match (94.5 % on switches) |
| Main settings | Learning rate 3e-5; 1,024 steps per worker; batch 2,048; 4 epochs; discount 0.99; GAE lambda 0.95; clip 0.1; entropy 0.001 | Learning rate 5e-5; replay buffer 300,000; learning starts 5,000; batch 256; 2 gradient steps per step; target update 10,000; exploration 0.10 to 0.02 over 20 % of the run |
| Run | 6 SUMO workers; 2,002,944 steps; 1,706 s (about 28 min) | 1 SUMO process; 1,000,000 steps; about 17 min |
| Checkpoint rule | Every 100,000 steps: score = mean RL wait / rule-based wait on validation seeds; keep a better one only | Same rule |
| Hardware | Intel Core i5-12400F, 16 GB RAM, RTX 3060 GPU (used for the detector; the agents trained on the CPU) | Same |

**Results.** @fig:validation shows the validation score of both agents at each checkpoint. A score of 1.0 means the same wait as the rule-based controller, and lower is better.

- **PPO** started at 0.987 after the warm start and then moved between 0.988 and 1.024. It never improved on the warm start, so the deployed PPO model is the warm-start policy.
- **DQN** started at 1.025, jumped to 2.330 when online learning began (exploration and an untrained target network), and then settled between 1.16 and 1.30. Its best checkpoint is also the warm start.
- **What this shows.** Online RL did not add anything measurable on top of imitation. The warm start already reaches the rule-based controller's level, and more steps only move the score within run-to-run noise. A score of 1.024 at 600,000 steps is worse, not better: it means 2.4 % more wait than the rule-based controller.

Figure [id=validation] file=diagrams/fig_validation_curve.png width=11: Validation score (RL wait divided by rule-based wait; lower is better) at each checkpoint of the PPO and DQN runs; both best at the warm start

@tbl:eval_wait gives the final comparison over 20 episodes per period. All controllers faced the same traffic and the same noisy observations. The fixed-time controller gives each approach 25 s in turn. A positive improvement means PPO waited less.

Table [id=eval_wait]: Average wait per vehicle (seconds), mean of 20 simulated episodes per period (left-hand network)
| Period | Fixed-time | Rule-based | PPO | DQN | PPO vs fixed / vs rule |
|---|---|---|---|---|---|
| Morning rush | 99.3 | 38.2 | 38.6 | 38.0 | +61 % / -1 % |
| Midday | 37.4 | 20.5 | 20.1 | 20.6 | +46 % / +2 % |
| Evening rush | 98.2 | 65.4 | 66.7 | 65.8 | +32 % / -2 % |
| Night | 33.9 | 4.4 | 4.4 | 4.7 | +87 % / +1 % |

@tbl:eval_p95 gives the 95th-percentile wait and the throughput for the same runs.

Table [id=eval_p95]: 95th-percentile wait (s) and throughput (veh/h), 20 simulated episodes per period
| Period | Metric | Fixed-time | Rule-based | PPO | DQN |
|---|---|---|---|---|---|
| Morning rush | p95 wait / throughput | 284 / 1,729 | 97 / 2,025 | 100 / 2,024 | 100 / 2,028 |
| Midday | p95 wait / throughput | 86 / 1,652 | 55 / 1,682 | 55 / 1,685 | 57 / 1,685 |
| Evening rush | p95 wait / throughput | 282 / 1,942 | 152 / 2,090 | 151 / 2,080 | 152 / 2,086 |
| Night | p95 wait / throughput | 83 / 242 | 19 / 251 | 19 / 251 | 21 / 251 |

Figure [id=eval_wait_fig] file=diagrams/fig_eval_wait.png width=11: Average wait per vehicle by period for the four controllers (data of @tbl:eval_wait)

**Interpretation.**

- **Against fixed-time control.** PPO waited 32 % to 87 % less than the fixed-time controller. The smallest gain is in the evening rush. The largest is at night, when a fixed cycle keeps serving empty approaches. In the rush periods the adaptive controllers also moved 7 % to 17 % more vehicles per hour, and cut the p95 wait by about half.
- **Against the rule-based controller.** PPO, DQN and the rule-based controller are tied. Average wait differs by 2 % or less (DQN at night by 5.2 %, which is 0.2 s), and the p95 and throughput differences are of similar size. The RL agents do not outperform the rule-based controller. This is expected: both started from that controller, and online training did not improve on it. On a single four-arm junction a queue-based rule is already close to the best possible, and the remaining wait is set by demand.
- **Limits.**
  - Only 20 episodes per period, with no confidence intervals or significance test. The validation score alone varied by 1 % to 2 % between checkpoints.
  - Synthetic demand, in simulation only.
- **Earlier work.** A from-scratch PPO run trained earlier lost to the rule-based controller, especially at night. Its records were overwritten, so no numbers are given. The previous PPO model, trained on a right-hand network, scored within 1 % of the retrained one.
- **Dashboard wait.** The wait shown on the dashboard is measured from tracked vehicles that are waiting now. It cannot be compared with these tables.

**Islamabad-style test.** @tbl:eval_isb runs the controllers on the three estimated Islamabad profiles. This test was run on 7 December 2026 with the previous PPO model on the right-hand network, before the left-hand retraining, and was not repeated.

The agent was not trained on these profiles, so the test shows how it copes with a different demand shape and 30 % motorcycles. The results follow the same pattern: 47 % to 66 % less wait than fixed-time control, and within 2 % of the rule-based controller. These are estimated profiles, not measured Islamabad traffic.

Table [id=eval_isb]: Average wait per vehicle (seconds) on estimated Islamabad-style traffic, 20 episodes per profile (previous PPO model, not retrained)
| Profile | Fixed-time | Rule-based | PPO | PPO vs fixed | PPO vs rule-based |
|---|---|---|---|---|---|
| Islamabad peak (est.) | 99.4 | 53.8 | 52.8 | +47 % | +2 % |
| Islamabad daytime (est.) | 38.4 | 16.8 | 16.6 | +57 % | +1 % |
| Islamabad light (est.) | 33.4 | 11.4 | 11.2 | +66 % | +2 % |

**Detector evaluation.** @tbl:det_acc compares three Ultralytics YOLOv8 detectors [20] on 300 randomly chosen BMD-45 validation images. These are Bengaluru Safe City CCTV frames at 1920x1080 with 2,945 labelled vehicles, and none of them was used in training.

- BMD-45's classes are mapped to the four COCO vehicle classes: car, motorcycle, bus and truck.
- Three-wheelers, bicycles and vans have no clean COCO class. They count toward recall and count error but not toward the per-class scores.
- Count error is the detected count minus the labelled count per image, at confidence 0.40. A negative bias means the detector undercounts.

Table [id=det_acc]: Detector accuracy on 300 BMD-45 validation images (2,945 vehicles) at input size 640
| Model | mAP@0.5 (4 classes) | mAP@0.5:0.95 | Recall at conf 0.40 | Count error per image (MAE / bias) | CPU ms per image |
|---|---|---|---|---|---|
| YOLOv8n, COCO weights | 0.459 | 0.305 | 0.223 | 7.26 / -7.25 | 30.8 |
| YOLOv8m, COCO weights | 0.671 | 0.469 | 0.483 | 4.26 / -4.02 | 143.8 |
| YOLOv8n fine-tuned on BMD-45 (deployed) | 0.799 | 0.617 | 0.755 | 2.02 / -1.46 | 28.8 |

Table [id=det_class]: Average precision (AP@0.5) per class and recall on three-wheelers (auto-rickshaws)
| Model | Car | Motorcycle | Bus | Truck | Three-wheeler recall |
|---|---|---|---|---|---|
| YOLOv8n, COCO weights | 0.714 | 0.224 | 0.472 | 0.427 | 0.151 |
| YOLOv8m, COCO weights | 0.858 | 0.444 | 0.721 | 0.662 | 0.398 |
| YOLOv8n fine-tuned (deployed) | 0.887 | 0.847 | 0.731 | 0.732 | 0.806 |

**Effect of fine-tuning.**

- The pretrained small model found only 22 % of labelled vehicles and 5.8 % of motorbikes at the deployed threshold. Most motorbikes in a CCTV view are small and partly hidden.
- The fine-tuned model was trained for 60 epochs at 640 px on 1,350 BMD-45 training images (13,705 vehicles), with 150 more images held out to choose the epoch. Training took about 50 minutes on the RTX 3060.
- It raised mAP@0.5 from 0.459 to 0.799, recall from 0.223 to 0.755 and motorbike recall from 0.058 to 0.718. It cut the mean count error from 7.3 to 2.0 vehicles per image, at the same speed.
- It is more accurate than the eight-times-larger YOLOv8m.

**Detector caveats.**

- BMD-45 comes from 3,679 cameras, and its documentation does not say whether the training and validation splits use different cameras. If they share cameras, these numbers may be optimistic for an unseen camera.
- Bengaluru is not Islamabad: the viewpoint and vehicle mix are similar, but Bengaluru has more three-wheelers.
- On two unlabelled Islamabad clips (60 frames each) the fine-tuned model reports 14.9 and 12.7 vehicles per frame, against 8.5 and 7.9 for the COCO model, mostly from motorbikes. Without labels this shows more detections, not proven accuracy.
- A few duplicate boxes and class mix-ups are visible in @fig:isb_before_after.

BMD-45 is licensed CC BY 4.0 and is cited as [33].

Figure [id=isb_before_after] file=diagrams/fig_islamabad_before_after.jpg width=10: The same Islamabad Safe City frame with the COCO model (top) and the fine-tuned model (bottom)

**Speed.** @tbl:bench gives the measured latencies from one run on the project PC, with no repeated trials.

- The detector is timed on 1920x1080 frames.
- The edge cycle covers four feeds, two frames each, with tracking.
- API figures are in-process server times, without network delay.

Table [id=bench]: Measured latency on the project PC (Intel Core i5-12400F; RTX 3060 where stated)
| Measurement | Hardware | Mean | p95 | Requirement |
|---|---|---|---|---|
| Fine-tuned YOLOv8n, detect / track | GPU | 8.2 / 11.1 ms | 9.9 / 14.7 ms | PER-01: at least 10 FPS |
| YOLOv8n (COCO), detect | CPU only | 27.6 ms | 30.3 ms | PER-01 |
| YOLOv8m (COCO), detect | GPU / CPU | 13.2 / 136.6 ms | 14.0 / 143.1 ms | PER-01 |
| Edge perception cycle (4 feeds x 2 frames, tracking) | GPU / CPU | 300.7 / 352.2 ms | 435.9 / 511.4 ms | Fits the 1 s cycle |
| RL decision (observation and PPO forward pass, 500 decisions) | CPU | 0.2 ms | 0.3 ms | PER-02: 200 ms or less |
| POST /edge/report; GET /intersections; GET /analytics; CSV export | CPU | 2.3; 2.0; 3.8; 3.4 ms | 2.4; 2.3; 4.4; 3.9 ms | PER-05: p95 under 500 ms |

On the GPU the fine-tuned detector runs at about 90 tracked frames per second, nine times the PER-01 target. The edge cycle barely changed between CPU and GPU, because most of it is reading and decoding eight 1080p frames and encoding the preview images, not YOLO. The decision takes well under a millisecond.

**Stability.** A 60.2-minute run with two simulated edge controllers and the server polled the system 300 times, with 0 failed polls.

- Both junctions were online 100 % of the time and made 654 and 719 decisions.
- Server memory rose from 425 MB to 472 MB.
- There were no errors in the logs.
- 11 single edge reports were missed, each recovered the next second. No junction was ever marked offline, which needs 5 s without a report.

**Support for the objectives.** BO-1 (at least 30 % less wait than fixed-time) is met in simulation at 32 % to 87 %, with a small margin in the evening rush. BO-2 (within 5 % of rule-based) is met within 2 % for PPO, without a significance test. BO-3 is (Partially implemented: no labelled Islamabad footage): the policy runs on Safe City footage in shadow mode and the detector is measured on a comparable public dataset. BO-4 to BO-6 are tested in Chapter 5, and BO-7 is (Out of scope). Section 6.1 gives the full assessment.

## 4.3 Security Techniques (if applicable)

@tbl:security lists the security mechanisms and their status. The system runs on one PC or a closed network. No intrusion-detection or anomaly-detection model is used, so there are no such results to report.

Table [id=security]: Security mechanisms in Signal-IQ
| Mechanism | Status | Detail |
|---|---|---|
| Sign-in and passwords | (Implemented) | Passwords stored as PBKDF2-SHA256 hashes with 200,000 iterations and a random salt; demonstration accounts are created on first start |
| Session tokens | (Implemented) | Signed with HMAC-SHA256 using a server secret; valid for 12 hours; kept in the browser's local storage |
| Role-based access | (Implemented) | Viewer reads history, analytics and exports; operator also sends commands and draws lane regions; administrator also changes settings and manages users |
| Input validation (Pydantic) | (Implemented) | Lane id must match lane_ plus digits; forced green 10 to 120 s; lane polygons need 3 to 24 corners inside the image and at most 4 lanes per camera; settings within set ranges |
| Command bounds and audit | (Implemented) | Forced green expires; commands are refused (HTTP 409) when the edge is offline; every command is stored as an event with the user's name |
| No personal data | (Implemented) | Only vehicle boxes are processed; no faces or number plates; annotated frames are held in server memory only |
| Open live-state endpoints | (Partially implemented: read-only) | Junction state, the live WebSocket, the edge report and camera frames need no token, so edge controllers and displays can connect; they cannot change anything |
| HTTPS; cross-origin policy; rate limiting | (Future work) | Plain HTTP; CORS allows every origin; no request limits |

## 4.4 External APIs/SDKs

@tbl:apis lists the third-party libraries, with the versions installed in the project environment.

Table [id=apis]: External APIs and SDKs used in the project
| Name of API and version | Description | Purpose | Where used |
|---|---|---|---|
| Ultralytics 8.4.38 | YOLOv8 models, ByteTrack tracker, training | Vehicle detection and tracking; fine-tuning on BMD-45 | VideoPerception; finetune_bmd45; eval_bmd45 |
| OpenCV (opencv-python 4.13.0.92) | Image and video library | Read clips and cameras, lane tests, draw boxes, encode JPEG | FrameSource; assign_lane; _annotate |
| PyTorch 2.11.0 (CUDA 12.8 build) | Neural network library | Detector on the GPU; policy training and inference; imitation loss | VehicleDetector; imitation; RL models |
| Stable-Baselines3 2.8.0; Gymnasium 1.2.3 | RL algorithms; environment interface | PPO and DQN training, parallel workers, save and load | train.py; TrafficSignalEnv; RLPolicy |
| SUMO 1.27.1 (libsumo, traci, sumolib) | Traffic simulator and tools | Simulated junctions, detectors, signal control, ambulances | SumoSim; build_network |
| FastAPI 0.136.0; Pydantic 2.13.1; Uvicorn 0.44.0 | Web framework; validation; server | REST and WebSocket server on port 8000 | api/main.py; api/models.py |
| SQLite (Python sqlite3); requests 2.33.1; NumPy 2.4.4 | Database; HTTP client; arrays | Traffic history; edge reports; observation vectors | TrafficLog; ServerClient; build_observation |
| React 19.2.5; Axios 1.15.2; lucide-react 1.14.0 | UI library; HTTP client; icons | Dashboard pages and server calls | App; LiveJunction; Analytics; api/client.ts |
| BMD-45 dataset (CC BY 4.0) | Labelled Indian CCTV vehicle images | Fine-tuning and testing the detector | finetune_bmd45; eval_bmd45 |

## 4.5 User Interface

The dashboard is a React web application with a dark theme, served on port 3000. After sign-in it has four pages, chosen from a top bar: Dashboard, Live junction, Analytics and Settings. The page and buttons shown depend on the user's role. The junction and road names are demonstration labels; the simulated traffic did not come from those places. The screenshots were taken from the running system with the three edge controllers of Section 4.6.

### 4.5.1 Sign-in and Home Screen

After sign-in, @fig:ui_home shows three summary cards (average wait, throughput, uptime) above one card per junction. Each card has a status badge (Autonomous, Manual Override or System Offline) and its camera count. Junctions with a reporting edge controller show their live state; the others are static demonstration entries. Two live junctions are simulated, and one is driven by recorded Safe City footage. Selecting a card opens its detail page. The detail page has the approach tiles, the signal state, the event log and, for operators, the preemption controls (force green, all-red hold, emergency priority, resume AI).

Figure [id=ui_home] file=screenshots/final_home.png width=11: Home screen after sign-in, with one card per junction

### 4.5.2 Live Junction: Simulated Traffic

@fig:ui_live_sim shows the Live junction page for a simulated junction.

- **Junction view.** A bird's-eye view drawn from the SUMO vehicles themselves, with left-hand traffic and two lanes per direction. It shows each approach's signal head with a countdown and the camera detection zone.
- **Side panel.** The controller and its last decision, a table of queues per approach, and recent events.
- **Ambulance.** An operator can send an ambulance on any approach. The edge then gives that approach priority (Algorithm 2), and the dashboard marks the emergency until it clears.

Figure [id=ui_live_sim] file=screenshots/final_live_sim.png width=11: Live junction page, simulated traffic with an ambulance being given priority

### 4.5.3 Live Junction: Recorded Footage and Lane Regions

@fig:ui_live_footage shows the second tab, the camera junction run on recorded Safe City clips.

- **Camera views.** Each of the four views shows the fine-tuned detector's boxes, the vehicle and stopped counts, and the counts per lane when lanes are drawn. The banner states that decisions are shown, not applied.
- **Lane editor.** An operator can open the editor (@fig:ui_lanes) on a still frame and click the corners of up to four lanes. The edge controller picks up the saved regions within a few seconds and then counts vehicles per lane, ignoring parked cars and the opposite carriageway.

The footage view also shows a limit of the stopped-vehicle test. These clips are free-flowing mid-block roads, yet many vehicles are counted as stopped (for example 7 of 10 on the east camera). Distant and slow vehicles move less than a quarter of their box height in 0.3 s, so they pass the test. At a real stop line most stopped vehicles would be genuinely queued, but the test was not checked against labelled queues (Future work).

Figure [id=ui_live_footage] file=screenshots/final_live_footage.png width=11: Live junction page, recorded footage with detections and per-lane counts

Figure [id=ui_lanes] file=screenshots/final_lane_editor.png width=10: Lane-region editor on a still camera frame

### 4.5.4 Analytics and Settings

@fig:ui_analytics shows the Analytics page. Its sources are the stored history (SQLite, one row per approach every 5 s) and the stored decisions.

- **Summary.** Counts over a chosen window (15 minutes to 7 days): AI decisions, operator overrides, emergency priorities, congestion alerts and the busiest hour. Line charts show stopped vehicles and wait per approach, and a chart compares each approach's share of green time with its average queue.
- **Heatmap.** Rows are approaches and columns are the hour of the day; each cell is the mean number of stopped vehicles, with congestion alerts counted.
- **Exports.** CSV files of the samples and the events, and a PDF traffic report.

The Settings page lets an administrator change the alert thresholds, which apply immediately and are logged, and manage accounts. Other roles see the settings read-only.

Figure [id=ui_analytics] file=screenshots/final_analytics.png width=11: Analytics page with the congestion heatmap by approach and hour

## 4.6 Deployment

Signal-IQ runs on one Windows 11 PC: Intel Core i5-12400F, 16 GB RAM and an NVIDIA RTX 3060.

- **Software.** Python 3.11 in a virtual environment, with SUMO 1.27.1 installed as Python packages. The dashboard uses Node 25 in a Chromium-based browser. The database is a single SQLite file in the data folder and needs no separate server.
- **Out of scope / Future work.** Docker and cloud hosting are (Out of scope). TLS is (Future work).
- **Launcher.** start_all.BAT starts every process in its own window, in this order:
  1. **Server.** uvicorn signal_iq.api.main:app on port 8000. The API page is at /docs.
  2. **Junction int-001.** An edge controller on SUMO with the PPO agent. An optional argument opens the SUMO graphical view.
  3. **Junction int-002.** An edge controller on the estimated Islamabad daytime profile.
  4. **Junction cam-001.** An edge controller on the four recorded clips, with the fine-tuned detector on the GPU (it falls back to the CPU when no GPU is present).
  5. **Dashboard.** npm start in the frontend folder, on port 3000 (development server).
- **Footage only.** The argument "video" starts only the server, the camera junction and the dashboard.
- **Edge options.** The edge command takes the policy (rl for PPO, rl_dqn, rule or fixed), the demand profile or video files, the start hour, the detector weights and a no-server mode.
- **Rollback.** The last three agent checkpoints are kept, and a command rolls back to an earlier one.
- **Demonstration accounts.** Accounts for the three roles are created on first start. Their passwords should be changed before any use outside a demonstration.
