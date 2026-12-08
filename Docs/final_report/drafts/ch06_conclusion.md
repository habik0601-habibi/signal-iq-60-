# Chapter 6: Conclusion and Future Work

This chapter closes the report. It compares what was achieved with the objectives set in Chapter 1, states the limits of the evidence, and lists the work that remains.

## 6.1 Conclusion

Signal-IQ set out to show two things. First, that a traffic signal can adapt to demand using only what a roadside camera can measure. Second, that a learned controller can be made safe enough to put behind a real signal.

The project delivers a working software system that covers the whole path from video to signal:

- **Perception.** A YOLOv8n detector, fine-tuned on Indian Safe City CCTV and combined with ByteTrack, measures the vehicles, stopped vehicles and per-vehicle waiting times on each of four approaches, optionally per lane.
- **Decision.** A PPO or DQN agent chooses which approach should get green every five seconds.
- **Safety.** A safety layer turns that request into a legal light sequence, and gives an emergency vehicle priority when one is seen.
- **Operation.** A central server stores the history in a database, and a dashboard with role-based sign-in lets operators watch several junctions, intervene and analyse congestion.

The same edge controller runs on simulated junctions in closed loop and on recorded Safe City footage in shadow mode.

**What the results show.** The problem in Chapter 1 was that fixed-time signals cannot follow a junction's changing demand through the day. The agents were trained on four demand patterns in SUMO and compared with fixed-time and rule-based control on the same demand seeds.

- Against fixed-time control, the deployed PPO agent cut the average wait per vehicle by 61 % in the morning rush, 46 % at midday, 32 % in the evening rush and 87 % at night.
- On estimated Islamabad-style traffic, which it was not trained on, the gains were 47 % to 66 %.
- Against the rule-based controller, the difference was 2 % or less in every period, which is within the variation expected from 20 simulated episodes.
- Both agents reached their best validation score at the imitation warm start, and further online training did not improve on it.

The honest reading is that the learned agents match a good hand-written rule on a single junction; they do not beat it.

**Where the value lies.** The value of the project is in the pipeline around the policy:

- The observation is limited to what a camera can supply.
- Policies, perception sources and signal outputs can be swapped without changing other code.
- The safety rules are enforced in one place that training and deployment share.

The fine-tuning step made the camera input usable. On BMD-45 test images the share of vehicles found rose from 22 % to 76 %, and the share of motorbikes from 6 % to 72 %.

@tbl:bo_outcome summarises each objective and its outcome.

Table [id=bo_outcome]: Objectives of Chapter 1 and their outcome
| Objective | Outcome | Evidence | Status |
|---|---|---|---|
| BO-1 Reduce average wait by at least 30 % against fixed-time control in each period | PPO 61 %, 46 %, 32 % and 87 % (SUMO, 20 seeded episodes each); DQN similar | @tbl:eval_wait | (Implemented; simulation only) |
| BO-2 Stay within 5 % of the rule-based controller | PPO within 2 % in all periods (the deployed agent); DQN within 1 % except night, 5.2 % (0.2 s) | @tbl:eval_wait | (Implemented; simulation only) |
| BO-3 Use only camera-measurable inputs and run the same policy on video in shadow mode | One observation module for training and deployment; recorded Safe City clips processed with the fine-tuned detector; accuracy measured on BMD-45 | Sections 4.1 and 4.2 | (Partially implemented: no labelled Islamabad footage) |
| BO-4 Never show conflicting signals; always enforce minimum green, yellow and all-red | No violation in a 20,000-step random test; decision table fully passed | Section 5.1, Appendix E | (Implemented) |
| BO-5 Let an authorised operator force a phase, hold all-red and resume the agent | Commands travel from the dashboard to the edge with role checks and are logged with the user's name | Sections 5.2 and 5.4 | (Implemented) |
| BO-6 Keep controlling when the central server is lost | The edge kept cycling with the server unreachable | Section 5.4 | (Implemented) |
| BO-7 Drive physical LEDs through an Arduino | Dropped in the final phase (software-only project); the earlier driver is kept but unused | Section 1.5 | (Out of scope) |

**Main limitations.**

- **Training data.** Training used synthetic demand profiles, because no whole-day footage of one junction was available. The Islamabad profiles are estimates from about 2 minutes of footage.
- **Simulation only.** Performance was evaluated in simulation, since a recording cannot react to the agent's decisions.
- **Detector accuracy.** It was measured on Bengaluru images that may share cameras with the training images, not on labelled Islamabad footage.
- **Stopped test.** On free-flowing footage the stopped-vehicle test counts slow or distant vehicles as stopped.
- **Emergency vehicles.** They are detected only in the simulation.
- **Hardware.** No physical signal is driven, and everything runs on one PC without HTTPS.

**Who benefits.**

- **Operators.** The dashboard shows what the system sees, which approach it has chosen and why the lights are as they are. It lets an authorised person take control, or send an ambulance in simulation, without waiting for a cycle to end. The analytics page shows where and when congestion recurs.
- **Developers.** The evaluation script and the fixed seeds make it possible to compare any new policy with the existing ones in a few minutes.

## 6.2 Future Work

The following work is proposed. None of it should be read as completed.

- **Real-junction data (Future work).** Record several hours of one junction in each period with the Safe City cameras. Convert the tracked counts into measured demand profiles, retrain the agents and repeat the evaluation. This is the experiment most likely to show whether learning can beat the rule-based controller.
- **Online learning with rollback (M-14, Future work).** Let the agent adapt to a junction over weeks under supervision. The model registry already keeps three checkpoints for rollback, but adaptation needs real junction data to be meaningful.
- **Traffic forecasting (M-20, Future work).** Predict the next hour's demand per approach with an LSTM network and feed it to the controller or the analytics page. This also needs weeks of stored counts from a real junction.
- **Measured perception in Islamabad.** Label a few hundred Islamabad Safe City frames, report precision, recall and mAP there, fine-tune on them, and check the stopped-vehicle test against labelled queues.
- **Emergency vehicles on camera.** Add an ambulance class to the detector, or detect sirens by audio, so the priority already in place works on real footage.
- **Security for deployment.** HTTPS, a cross-origin policy limited to the dashboard, request limits, and tokens for edge controllers so that only known edges can report.
- **Robustness.** Handle night, rain and glare, and fall back from the learned policy to the rule-based one if the model fails during operation.
- **City scale.** Coordinate neighbouring junctions along a corridor (green waves) and study multi-agent learning. A realistic pilot would start with central inference on existing camera feeds and add edge devices later. Integration with a signal-controller standard such as NTCIP and containerised deployment belong to this stage.
- **Physical signals (Out of scope for this project).** Connecting the edge controller to a real signal controller, or to the Arduino prototype written in the first term, would be done with a hardware partner.
- **Wider scope.** Pedestrian phases, weather-aware timing, and a formal usability and accessibility study with traffic operators.
