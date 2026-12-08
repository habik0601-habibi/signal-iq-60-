# Chapter 4: Implementation

This chapter describes how Signal-IQ was implemented. No source code is reproduced; the core logic is documented as pseudocode and tables, and the coding standards that the code follows are given in Appendix D. Because the system uses artificial intelligence (AI), the chapter also states the details the template requires.

The **techniques** are a pretrained YOLOv8 object detector (You Only Look Once, version 8) for perception, and a Proximal Policy Optimisation (PPO) reinforcement learning (RL) agent for the signal decision, started from a behaviour-cloning warm start. Both are (Implemented). The **dataset** for the agent is not a stored file: traffic is generated in the Simulation of Urban MObility (SUMO) from four synthetic demand profiles, so no measured traffic data were used for training. YOLOv8 was not trained here; it uses pretrained Common Objects in Context (COCO) weights. The **training procedure** is imitation of a rule-based controller followed by 1,505,280 PPO steps, with checkpoints chosen on validation seeds. The **metrics** are average wait per vehicle, 95th-percentile (p95) wait and throughput against two baselines, plus measured central processing unit (CPU) latency. No detection accuracy was measured. @tbl:bo_support at the end of Section 4.2 shows how these results support the project objectives.

## 4.1 Project Methodology & Algorithms

This section explains the step-by-step methodology and the three algorithms that carry the core logic. Login, form handling and simple data display are not described.

### 4.1.1 Project Methodology (Step-by-Step Approach)

**Stage 1: Demand and data collection**

- **What.** Traffic demand for training and evaluation: arrival rates per approach for four periods of the day. For the demonstration, four short recorded traffic clips (1920x1080, 30 frames per second, 14 to 15 s each) stand in for the four approaches.
- **How.** The rates are four synthetic profiles in the code (Implemented). The clips are from different Islamabad locations, so they cannot describe one junction's demand; they are used only for the shadow-mode demonstration and the speed tests. A tool (counts_to_profile) turns clips of at least 60 s per approach into a measured profile with YOLO and ByteTrack counting. It is (Partially implemented: written, not yet run on real footage); the data folder is empty.
- **Why.** The agent needs many varied episodes, which footage cannot give. Measured profiles from one junction are the planned replacement and would need retraining.

**Stage 2: Preprocessing**

- **What.** Turning raw frames and simulator readings into clean per-approach counts.
- **How.** Each feed is sampled about once per second as a pair of frames 0.3 s apart; YOLO resizes each frame internally to 640 pixels. A missing frame gives an empty detection list. Duplicates are avoided in the stopped-vehicle test by one-to-one matching. In training, multiplicative Gaussian noise (standard deviation 0.10) is applied to counts and queues, which are rounded and clipped so that queue never exceeds count. Values are normalised as described in Stage 3. There is no tabular dataset, so missing-value filling and duplicate removal do not apply.
- **Why.** The noise imitates detector error so that the policy does not rely on exact counts.

**Stage 3: Feature extraction and selection**

- **What.** A 20-number observation, built by one function used in both training and deployment. @tbl:features lists the groups.
- **How.** Features were chosen by availability and purpose, not by correlation filtering or dimensionality reduction. Counts use a square-root scale so that a single vehicle at night stays distinguishable from none.
- **Why.** Exact per-vehicle waiting time is excluded because a camera cannot measure it; a policy trained with it would meet a missing input on real video. The reward may use SUMO ground truth because it is used only in training.

Table [id=features]: Groups of the 20-feature observation
| Group | Values | Scaling | Why it is included |
|---|---|---|---|
| Vehicles and stopped vehicles per approach | 8 | square root of min(value/20, 1) | What the camera measures; shows demand and queue |
| Approach holding the green | 4 | one-hot | The agent must know the current state |
| Green elapsed; clearance flag | 2 | min(elapsed/60, 1); 0 or 1 | Lets it judge lost time and when a switch is possible |
| Seconds since each approach last had green | 4 | min(value/120, 1) | Fairness and starvation awareness |
| Time of day | 2 | sine and cosine of the hour | Demand differs by period; the circle avoids a jump at midnight |

**Stage 4: Model training**

- **What.** A policy that maps the 20 features to the approach that should get green next, every 5 s.
- **How.** (1) Behaviour cloning: the rule-based controller is run for 240 episodes and the policy network learns its choices. (2) PPO fine-tuning in SUMO. (3) Every 100,000 steps the policy is scored on validation seeds and only the best checkpoint is kept. The rule-based controller scores each approach as 0.4 x density + 0.4 x normalised queue + 0.2 x normalised count, holds green during the minimum green, ends an empty green if another approach has a queue, and otherwise switches only when the best score exceeds 1.25 times the current score. Training, validation and test runs use different random seeds from the same generator.
- **Why.** An earlier from-scratch PPO run scored worse than the rule-based controller, so the warm start gives a safe starting point. A small learning rate keeps PPO close to it. Validation-based selection is needed because the score fluctuates by about 1 to 2 % between checkpoints (Section 4.2). The SRS named a Deep Q-Network; PPO replaced it, and the code is the reference.

**Stage 5: Computer vision**

- **What.** Vehicle count and stopped-vehicle count per approach from video.
- **How.** A pretrained YOLOv8 model detects car, truck, bus, motorcycle and bicycle at confidence 0.40 and non-maximum suppression (NMS) threshold 0.45, on CPU. Two detections 0.3 s apart are matched one by one; a vehicle that moved less than 25 % of its box height counts as stopped (Algorithm 3). The whole frame is one approach; polygon lane regions exist only in the first-generation path (Partially implemented: not used by the edge path). Tracking-based waiting time (DeepSORT, a tracking algorithm) is (Future work).
- **Why.** No labelled local data exist for fine-tuning. The two-frame test needs no tracker and measures what the agent was trained on. It is not identical to SUMO's definition of a halting vehicle (speed below about 0.1 m/s), and this difference was not measured.

**Stage 6: Deployment**

- **What.** Three programs on one Windows PC: an edge controller, a central server and a browser dashboard (Implemented).
- **How.** The edge controller perceives every second, asks the policy every fifth second, makes the choice safe through the safety layer and reports to the server once per second. The server relays operator commands in its reply. Section 4.6 gives the commands. The Arduino signal controller is (Planned (FYP-II)): its firmware enforces one non-red approach, a 3 s yellow, a 1 s all-red and a fixed-cycle fallback after 5 s without commands, but it has not been compiled on a board.
- **Why.** The split keeps the junction running if the server is lost and lets the operator monitor and override from a browser.

### 4.1.2 Algorithm

@tbl:algorithms gives the three algorithms that carry the core logic: the safety rule that decides when a phase may change, the decision cycle of the learned policy, and the perception step that estimates stopped vehicles. Each lists input, output and numbered pseudocode steps.

Table [id=algorithms]: Core algorithms of Signal-IQ

```pseudo name=SafePhaseTransition type=Business-rule
Input: queues (stopped vehicles per approach); executor state (holder, phase, timers, requested, preempt, hold_red); MIN_GREEN = 10 s, MAX_GREEN = 60 s, YELLOW = 3 s, ALL_RED = 1 s
Output: lights, G / Y / R per approach, with at most one approach not red
1: procedure SafePhaseTransition(queues)   // once per second, dt = 1 s
2:   for each approach a do
3:     if a == holder and phase == GREEN then since_green[a] <- 0 else since_green[a] <- since_green[a] + dt
4:   phase_elapsed <- phase_elapsed + dt
5:   if phase == GREEN then
6:     green_elapsed <- green_elapsed + dt
7:     if hold_red then enter YELLOW   // operator hold skips minimum green only
8:     else
9:       target <- requested
10:      if green_elapsed >= MAX_GREEN and (target is none or target == holder) then
11:        target <- LongestWaiting(queues)   // max-green handover
12:      if target is not none and target != holder and (preempt or green_elapsed >= MIN_GREEN) then
13:        requested <- target; enter YELLOW
14:  else if phase == YELLOW then
15:    if phase_elapsed >= YELLOW then enter ALL_RED
16:  else   // ALL_RED
17:    if hold_red then return   // stay all-red until released
18:    if phase_elapsed >= ALL_RED then
19:      target <- requested
20:      if target is none then target <- LongestWaiting(queues)
21:      if target is none then target <- holder
22:      holder <- target; requested <- none; preempt <- false; green_elapsed <- 0; enter GREEN
23:  lights <- all R; if phase == GREEN then lights[holder] <- G; if phase == YELLOW then lights[holder] <- Y
24:  return lights
25: end procedure
26: procedure LongestWaiting(queues)
27:   candidates <- approaches other than holder with queues[a] > 0
28:   if candidates is empty then return none
29:   return the candidate with the largest since_green
30: end procedure
31: procedure Request(a): if a == holder and phase == GREEN then requested <- none else requested <- a
32: procedure Preempt(a): requested <- a; preempt <- true; hold_red <- false
33: procedure HoldAllRed(): hold_red <- true; requested <- none; preempt <- false
34: procedure Release(): hold_red <- false; preempt <- false; requested <- none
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

The three algorithms are linked. Every second, RLDecisionCycle builds the observation from perception, and its output goes through SafePhaseTransition. In SafePhaseTransition, a request is only a request: the green changes after the 10 s minimum, a 3 s yellow and a 1 s all-red. After 60 s of green, the right of way passes to the approach that has waited longest and has a queue, or stays put if nobody waits. Operator preempt and all-red hold skip only the minimum green; yellow and all-red are always kept. After an all-red hold is released, the next green goes to the longest-waiting other approach with a queue, or back to the previous holder. Because the training environment calls the same class, the lost time the agent sees in training equals the lost time on the edge. The tests for this class are in Chapter 5.

In shadow mode the footage cannot react to the lights, so StoppedVehicleEstimate only measures traffic; it does not show a benefit. For recorded files the 0.3 s gap is counted in frames. For live streams the gap is not controlled and was not tested.

### 4.1.3 Implementation Notes

These three were chosen because each is a decision rule that the rest of the system depends on: the safety rule protects every output, the decision cycle is the intelligent feature, and the stopped-vehicle estimate is the only link from video to the agent's queue input. Trivial operations are omitted.

Other logic is described elsewhere. The rule-based priority formula (0.4, 0.4, 0.2) is in Stage 4, because it is the baseline and the teacher for imitation. The Arduino conflict monitor and watchdog are in Stage 6 and Section 4.6 (Planned (FYP-II)). The first-generation path (lane mapper, state extractor, green-time mapping from 10 s to 60 s) remains in the code and serves the /analyze endpoint.

The Appendix D standards were applied as follows. Every tunable value is a named constant in one configuration module. The observation is built by one function in both training and deployment. Policies, perception sources and signal outputs are separate classes behind small interfaces (select, observe, apply), so a new one does not change the edge loop. Modules carry a short docstring, and network and serial failures become visible states instead of crashes. The known gaps, such as the legacy scripts and empty placeholder components, are in Appendix D.

## 4.2 Training Results & Model Evaluation (Mandatory for AI/ML/Data Science Projects)

**Dataset.** The agent was trained on synthetic traffic, not on a measured dataset. @tbl:profiles gives the four demand profiles: mean arrival rate per approach (north, east, south, west) and the clock window from which each episode's time of day is drawn. The values were chosen by the team as plausible commuter patterns (heavy north flow in the morning, heavy south and west flow in the evening, sparse night traffic). They are not measured. If a measured profile file exists the code loads it instead; none exists.

Table [id=profiles]: Synthetic demand profiles (vehicles per second per approach)
| Profile | North | East | South | West | Clock window |
|---|---|---|---|---|---|
| Morning rush | 0.30 | 0.08 | 0.10 | 0.11 | 07:00-10:00 |
| Midday | 0.12 | 0.11 | 0.12 | 0.11 | 11:00-15:00 |
| Evening rush | 0.11 | 0.09 | 0.28 | 0.16 | 16:00-19:30 |
| Night | 0.010 | 0.035 | 0.008 | 0.015 | 22:00-05:00 |

Vehicles arrive as a Poisson process. The mix is 65 % cars (4.5 m), 22 % motorcycles (2.2 m, at most 16 m/s), 8 % trucks (9 m) and 5 % buses (11 m). Turning ratios are 60 % straight, 20 % left and 20 % right. In every episode each approach rate is scaled by a random factor between 0.8 and 1.2. The rate then drifts every 300 s as a log-normal random walk (standard deviation 0.12, kept between 0.6 and 1.6), so the agent cannot memorise a fixed pattern. The vehicles with a recorded trip per 1,200 s episode averaged about 83 at night and 562 to 761 in the other periods. The data are split by random seed, not by separate data: imitation episodes use seeds from 50,000, validation seeds from 20,000 (6 episodes per profile) and the final evaluation seeds 10,000 to 10,019. All come from the same generator.

**SUMO setup.** @tbl:sumo_setup lists the simulator settings. The detection zone plays the role of the camera's field of view, so the agent reads the same kind of vehicle and stopped-vehicle counts that YOLO produces on real footage.

Table [id=sumo_setup]: SUMO environment settings
| Item | Value |
|---|---|
| Simulator | SUMO 1.27.1; libsumo in-process for training and evaluation, traci for the graphical view |
| Network | One signalised junction, four arms (N, E, S, W), 300 m each, 2 inbound and 2 outbound lanes per arm, 13.89 m/s (50 km/h), no turnarounds |
| Detection zone | Last 80 m before the stop line on every inbound lane |
| Time step; decision interval | 1 s; 5 s (one action per 5 s) |
| Episode | 1,200 s recorded (240 decisions) after a 90 s unrecorded warm-up |
| Observation noise | Multiplicative Gaussian, standard deviation 0.10 |
| Reward | Halting vehicles on all approaches, weighted up by 0.25 x min(since green, 120)/120, divided by (1 + 60 x sum of the profile's rates); ground truth from SUMO |
| Evaluation metrics | Wait per vehicle from SUMO trip records for vehicles that departed after the warm-up (unfinished trips included); throughput = vehicles arrived in the window, scaled to vehicles per hour |
| Seeds | Imitation 50,000+; validation 20,000+; evaluation 10,000-10,019 |

**Training setup and hyperparameters.** @tbl:hyper lists the settings of the final run, produced by one training command. The numbers come from the training log.

Table [id=hyper]: Training setup and hyperparameters of the final run
| Item | Value |
|---|---|
| Algorithm; network | PPO (Stable-Baselines3 2.8.0), MlpPolicy; two hidden layers of 128 units; 20 inputs, 4 actions |
| Imitation | 240 episodes of the rule-based controller, 57,600 samples; weighted log-likelihood (switch decisions x5) plus value regression; Adam, learning rate 1e-3, 30 epochs, batch 512 |
| Imitation result | 98.1 % action match (96.3 % on switch decisions) |
| PPO settings | Learning rate 3e-5; 1,024 steps per worker; batch 2,048; 4 epochs; discount 0.99; GAE lambda 0.95; clip 0.1; entropy coefficient 0.001; seed 0 |
| Parallel workers | 10 SUMO processes |
| Steps | 1,505,280 (147 updates, about 6,270 episodes) |
| Wall time | PPO phase 1,097 s (about 18 min), plus imitation data collection and validation runs |
| Checkpoint rule | Every 100,000 steps, score = mean over profiles of RL wait / rule-based wait on validation seeds; keep only a strictly better checkpoint |
| Hardware | Intel Core i5-12400F (6 cores, 12 threads), 15.8 GB RAM, CPU-only PyTorch 2.11.0; the RTX 3060 was not used |

**Results.** @fig:reward shows the mean episode reward that PPO logged at each update, and @fig:validation shows the validation score at each checkpoint. The reward varied between -113 and -198 over the 147 logged updates, starting at -120 and ending at -136, with no clear upward trend. It is an average over a random mix of the four profiles, so it moves with the profile mix and cannot be read as wait time. The validation score (1.0 means equal to the rule-based controller) started at 0.995 after the warm start and then stayed between 0.989 and 1.018. The best value, 0.989, came at 500,000 steps and that checkpoint is the deployed model. The final model scored 1.018, so keeping the best checkpoint mattered. The last logged update shows an approximate KL divergence of 4.8e-5 and a clip fraction of 0.0004, which means each PPO update changed the policy very little. In short, PPO moved the wait by about 1 % at best.

Figure [id=reward] file=diagrams/fig_reward_curve.png width=12: Mean episode reward logged during PPO training (147 updates, 1,505,280 steps)

Figure [id=validation] file=diagrams/fig_validation_curve.png width=12: Validation score (RL wait divided by rule-based wait; lower is better) at each 100,000-step checkpoint; the chosen checkpoint is at 500,000 steps (0.989)

@tbl:eval_wait gives the final comparison on 20 episodes per period with seeds 10,000 to 10,019. All three controllers faced the same traffic and the same noisy observations. The fixed-time controller gives each approach 25 s in turn. Improvement columns are (baseline minus RL) divided by baseline, so a positive value means RL waited less.

Table [id=eval_wait]: Average wait per vehicle (seconds), mean of 20 simulated episodes per period
| Period | Fixed-time | Rule-based | RL (PPO) | RL vs fixed | RL vs rule-based |
|---|---|---|---|---|---|
| Morning rush | 99.4 | 38.0 | 38.3 | +62 % | -1 % |
| Midday | 37.4 | 21.0 | 20.5 | +45 % | +2 % |
| Evening rush | 98.4 | 67.0 | 67.4 | +31 % | -1 % |
| Night | 33.9 | 4.5 | 4.4 | +87 % | +2 % |

@tbl:eval_p95 gives the 95th-percentile wait and the throughput for the same runs.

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

Figure [id=eval_wait_fig] file=diagrams/fig_eval_wait.png width=13: Average wait per vehicle by period for fixed-time, rule-based and RL control (data of @tbl:eval_wait)

Figure [id=eval_p95_fig] file=diagrams/fig_eval_p95_throughput.png width=13: p95 wait and throughput by period for the three controllers (data of @tbl:eval_p95)

**Interpretation.** RL waited 31 % to 87 % less than fixed-time control; the smallest gain is in the evening rush and the largest at night, where the fixed cycle serves empty approaches. In the two rush periods the adaptive controllers also moved 7 % to 17 % more vehicles per hour. RL and the rule-based controller are tied: the average wait differs by 1 to 2 %, and the p95 and throughput differences are of similar size. RL does not outperform the rule-based controller. The tie is expected because RL started from that controller and PPO moved it very little. The saved per-episode maximum wait in the evening rush was 250.8 s for rule-based and 268.0 s for RL, so one tail is slightly longer for RL. Several limits apply. There are 20 episodes per period and no confidence intervals or significance test; the validation score alone varied by 1 to 2 % between checkpoints, so differences of that size are noise. All demand is synthetic and all results come from simulation only. In the two rush periods the number of vehicles with a recorded trip differed between controllers (morning: 628 fixed-time, 707 rule-based, 705 RL); this was not investigated and is probably because vehicles blocked at the network entrance are not counted. A from-scratch PPO run, trained earlier, lost to the rule-based controller, especially at night; its records were overwritten, so no numbers are quoted. The dashboard wait shown in Section 4.5 is a snapshot of vehicles currently waiting and is not comparable with these tables.

**YOLO model evaluation.** The detector uses pretrained COCO weights from Ultralytics (YOLOv8n, 6.5 MB; YOLOv8m, 52 MB). There was no fine-tuning, and no accuracy was measured on local footage: precision, recall, F1 and mean average precision (mAP) were not computed because no labelled footage exists (Future work). COCO has no auto-rickshaw class, and how such vehicles are labelled was not measured. Published accuracy: [PENDING: vendor COCO mAP]. Such a figure would be the vendor's result on COCO, not a measurement on our footage. What was measured is speed. @tbl:yolo_lat gives CPU latency on 100 frames of one placeholder clip at 1920x1080 (input size 640, confidence 0.40). "Raw" is the Ultralytics call; "wrapper" is the project's VehicleDetector, which adds the vehicle-class filter. The difference between them is within run-to-run spread.

Table [id=yolo_lat]: YOLO inference latency on this CPU (100 frames, one placeholder clip)
| Model | Path | Median (ms) | p95 (ms) | Median FPS | Mean vehicles per frame |
|---|---|---|---|---|---|
| YOLOv8n | Raw | 30.5 | 37.8 | 32.8 | 12.0 |
| YOLOv8n | Wrapper | 33.1 | 54.5 | 30.2 | 12.0 |
| YOLOv8m | Raw | 145.0 | 178.7 | 6.9 | 17.4 |
| YOLOv8m | Wrapper | 142.0 | 190.6 | 7.0 | 17.4 |

The medium model finds about 45 % more vehicles on this clip, at about 4.7 times the latency. One control tick on four approaches needs 8 detections (two frames each). That is about 0.25 s with YOLOv8n but about 1.2 s with YOLOv8m, so YOLOv8m does not fit the 1 s tick on this CPU. YOLOv8n is therefore used in shadow mode. YOLOv8m remains the configured default (about 7 frames per second here); the shadow demonstration passes YOLOv8n explicitly. @tbl:bench_other gives the other measurements, all from one run on this PC with no repeated trials.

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

The decision and the safety layer take well under a millisecond, and SUMO is never the bottleneck. With YOLOv8n the video tick uses about a third of the 1 s budget at the median and 0.71 s at worst. The API figures show server handling cost only, not network delay or concurrent load.

**Support for the objectives.** @tbl:bo_support relates the results to the objectives BO-1 to BO-6 of Section 1.5. BO-7 (Arduino hardware) is (Planned (FYP-II)).

Table [id=bo_support]: Evidence in this chapter for the objectives
| Objective | Evidence | Status |
|---|---|---|
| BO-1 wait at least 30 % below fixed-time in every period | 31 % to 87 % lower in simulation | (Implemented): simulation only; the margin in the evening rush is small |
| BO-2 within 5 % of rule-based | Within 2 % in all four periods | (Implemented): simulation only; no significance test |
| BO-3 camera-measurable inputs; same policy on video | Observation uses counts, stopped counts, signal state and clock; policy ran on four clips in shadow mode | (Partially implemented: no detection accuracy measured) |
| BO-4 never conflicting signals; enforce timing | One safety class shared by training and deployment | (Implemented) in software; tests in Chapter 5 |
| BO-5 operator override, all-red, resume | Section 4.5.4 | (Implemented); tests in Chapter 5 |
| BO-6 keep controlling if the server is lost | Edge runs standalone and retries every 5 s | (Implemented); test in Chapter 5 |

## 4.3 Security Techniques (if applicable)

@tbl:security lists what exists and what does not. The prototype runs on one PC with no authentication. No intrusion-detection or anomaly-detection model is used, so there are no such results to report.

Table [id=security]: Security mechanisms in Signal-IQ
| Mechanism | Status | Detail |
|---|---|---|
| Input validation (Pydantic) | (Implemented) | Lane id must match lane_ followed by digits; forced-green duration 10 to 120 s; frame request lane count 1 to 8; invalid input is rejected. The edge report schema accepts extra fields |
| Command bounds | (Implemented) | Forced green expires; all-red and release return HTTP 409 when the edge is offline; the safety layer still enforces yellow and all-red |
| No personal data | (Implemented) | Only vehicle boxes are processed; no faces or plates. The latest annotated frame per approach is held in server memory only and not written to disk |
| Authentication and roles | (Future work) | All endpoints are open |
| HTTPS and WebSocket encryption | (Future work) | Plain HTTP and WebSocket on localhost |
| Cross-origin policy | (Partially implemented: currently open) | CORS (cross-origin resource sharing) allows every origin; it should be limited to the dashboard origin |
| Rate limiting and lockout | (Future work) | None |
| Audit log | (Future work) | Overrides appear only in the server's text log |

## 4.4 External APIs/SDKs

@tbl:apis lists the third-party libraries, with the versions installed in the project environment and the places where they are used.

Table [id=apis]: External APIs and SDKs used in the project
| Name of API and version | Description | Purpose | Where used |
|---|---|---|---|
| Ultralytics 8.4.38 | YOLOv8 models and ByteTrack tracker | Vehicle detection with pretrained weights; unique-vehicle counting in a tool | VehicleDetector.detect; counts_to_profile |
| OpenCV (opencv-python 4.13.0.92) | Image and video library | Read clips and cameras, draw boxes, encode JPEG | FrameSource; _annotate; /analyze |
| PyTorch 2.11.0 (CPU build) | Tensor and neural network library | Policy training and inference; imitation loss | imitation.pretrain; PPO model |
| Stable-Baselines3 2.8.0 | RL algorithms | PPO training, parallel workers, model save and load | train.py; RLPolicy |
| Gymnasium 1.2.3 | RL environment interface | Define the environment, observation and action spaces | TrafficSignalEnv |
| SUMO 1.27.1 (libsumo, traci, sumolib) | Traffic simulator and tools | Simulated junction, detectors, signal control, network build | SumoSim; build_network |
| FastAPI 0.136.0 | Web framework | REST and WebSocket server; generated API page | api/main.py |
| Pydantic 2.13.1 | Data validation | Validate request bodies | api/models.py |
| Uvicorn 0.44.0 | Server for ASGI (Python web apps) | Serve the API on port 8000 | start_all.BAT; server command |
| requests 2.33.1 | HTTP client | Post edge reports, read commands | ServerClient.report |
| pyserial 3.5 | Serial port access | Talk to the Arduino (Planned (FYP-II)) | ArduinoOutput |
| NumPy 2.4.4 | Array library | Observation vectors, statistics | build_observation; evaluate |
| React 19.2.5 | User interface library | Dashboard pages | Dashboard; IntersectionDetail |
| Axios 1.15.2 | HTTP client for browsers | Calls to the server | api/client.ts |
| lucide-react 1.14.0 | Icon set | Dashboard icons | Dashboard; IntersectionDetail |
| Arduino serial interface | ASCII lines at 115200 baud | Send lights, read back state (Planned (FYP-II)) | ArduinoOutput; firmware sketch |

## 4.5 User Interface

The dashboard is a React web application with a dark theme, served at port 3000. It has two pages: a home page and an intersection detail page. It has no login, no navigation menu and no chart. The intersection names and road names are fixed demo labels in a data file. They do not mean that the simulated or recorded traffic came from those places. The screenshots were taken from the running system.

### 4.5.1 Home Screen

@fig:ui_home shows the home page. A title bar is followed by three cards: system-wide average wait, network throughput and uptime. Below them are four intersection cards, each with a status badge (Autonomous, Manual Override or System Offline), the number of roads and the number of cameras. Only the first card is driven by the edge controller; the other three are static demo entries. The wait card shows the mean current wait of vehicles on the approaches, and the throughput card shows vehicles passed since the edge came online, scaled to one hour. Selecting a card opens its detail page.

Figure [id=ui_home] file=screenshots/dashboard_home.png width=13: Home screen with the three summary cards and four intersection cards (the first is live; the others are static demo entries)

### 4.5.2 Intersection Detail: Simulation View

In closed-loop simulation mode, @fig:ui_sim shows the page. The header has a back button, the name and a badge with the control state and policy (here "Autonomous, RL agent (PPO)"). A banner states the mode (closed-loop SUMO simulation) with the input, output and local time. Four tiles show the detection zone of each approach as a row of bars, one per vehicle, with the vehicle count, stopped count and wait. The Edge Decision panel shows the controller, the latest decision ("Hold South") and the number of decisions made, one every 5 s. On the right are the intersection diagram, the signal phase of each approach (South green, up to 56 s remaining, the others red) and the preemption controls. The diagram is a visual aid; its dots are placed at random and are not driven by the measured counts.

Figure [id=ui_sim] file=screenshots/detail_simulation.png width=13: Intersection detail in closed-loop SUMO simulation mode

### 4.5.3 Intersection Detail: Shadow-Mode View

In shadow mode, @fig:ui_shadow shows the same layout with annotated frames from the recorded clips. YOLO boxes are drawn on each frame, with the vehicle and stopped counts printed in the corner and in the tile. The banner states that decisions are shown, not applied, because the footage cannot follow the lights. The clock reads 21:16 because the system clock feeds the time-of-day input; it can be set with a start-hour option. The tile wait is an estimate: the time since the approach last had green while it has a stopped queue.

Figure [id=ui_shadow] file=screenshots/detail_shadow.png width=13: Intersection detail in shadow mode with YOLO-annotated frames from the recorded clips

### 4.5.4 Operator Controls

The Signal Preemption Controls panel has four "Prioritize" buttons (forced green for 30 s), "Engage All-Red Emergency Phase" and "Resume AI Control". Results appear as a short inline message. @fig:ui_override shows a forced green: the badge becomes "Manual override" and North is green. The "up to" label on the time is the remaining maximum green; the forced green itself lasts 30 s. The Edge Decision panel still shows the last AI decision, because decisions pause during an override. @fig:ui_allred shows the all-red hold: every approach is red and the badge reads "All-red hold".

Figure [id=ui_override] file=screenshots/detail_override.png width=13: Manual override with North forced green

Figure [id=ui_allred] file=screenshots/detail_allred.png width=13: All-red hold engaged by the operator

When no edge controller is reporting, @fig:ui_offline shows the page with the badge "Edge controller offline" and a banner giving the start command. The tiles play the recorded clips with zero counts, the Edge Decision panel is empty, the all-red and resume buttons are dimmed, and the diagram shows a standalone demo cycle. The same commands are available as REST calls on the automatic API page (@fig:ui_api), which lists the ten HTTP routes and the data schemas; the WebSocket route is not listed there.

Figure [id=ui_offline] file=screenshots/detail_edge_offline.png width=13: Intersection detail when the edge controller is offline

Figure [id=ui_api] file=screenshots/api_docs.png width=13: Automatic API documentation page of the central server (version 1.0.0)

## 4.6 Deployment

Signal-IQ runs on a single Windows 11 Home PC (version 10.0.26300) with an Intel Core i5-12400F, 15.8 GB RAM and Python 3.11.0 in a virtual environment. SUMO 1.27.1 is installed as Python packages. The dashboard uses Node v25.8.1 and npm 11.11.1 and is opened in a Chromium-based browser. The graphics card is not used. Docker, cloud hosting, a database and TLS are not deployed (Docker and cloud: Out of scope; database and TLS: Future work). The dashboard address of the server (port 8000) is fixed in the code, so the dashboard works only on the same PC unless edited.

Table [id=processes]: Processes of the demonstration setup
| Process | Command | Port | Notes |
|---|---|---|---|
| Central server | uvicorn signal_iq.api.main:app --host 0.0.0.0 --port 8000 | 8000 | Loads YOLOv8m at start; healthy after about 6 s in the benchmark; API page at /docs |
| Edge controller | python -m signal_iq.edge.edge_runner with --sumo PROFILE or --video N E S W | none | Options: --policy rl, rule or fixed; --output sim or arduino; --hour; --no-server; --yolo |
| Dashboard | npm start in the frontend folder | 3000 | Development server, not a production build |

The start order is server, then edge controller, then dashboard. The launcher start_all.BAT opens one window for each, waits 6 s after the server, and has three modes. With no argument it starts the closed-loop SUMO demo for the morning rush with the graphical view. "start_all.BAT sumo night" (or another period) selects the profile. "start_all.BAT video" starts shadow mode on the four clips in order N, E, S, W. In video mode the launcher does not pass a model option, so the edge uses the configured default YOLOv8m, which runs at about 7 frames per second on this CPU; the shadow demonstration runs the edge command directly with YOLOv8n.

The planned Arduino setup is (Planned (FYP-II)). An Arduino Uno is connected to the PC by USB and 12 LEDs (red, yellow, green per approach) are wired to pins 2 to 13 through 220 to 330 ohm resistors. The edge is started with the arduino output option and the board's serial port. The PC sends the desired lights every second as a text line; the board shows them, reports back every 500 ms, refuses conflicting commands, enforces yellow and all-red, and runs a fixed cycle if no command arrives for 5 s. The firmware and PC driver are written; the driver is tested only against a simulated serial port and the sketch has not been compiled on a board.
