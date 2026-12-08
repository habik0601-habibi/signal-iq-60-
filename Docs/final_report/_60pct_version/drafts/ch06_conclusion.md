# Chapter 6: Conclusion and Future Work

This chapter closes the report. It compares what was achieved with the objectives set in Chapter 1, states the limits of the evidence, and lists the work that remains. The report describes the 60% milestone of the project, so some objectives are met in simulation and software only, and the hardware demonstration is planned for the final phase.

## 6.1 Conclusion

Signal-IQ set out to show that a traffic signal can adapt to demand using only what a roadside camera can measure, and that a learned controller can be made safe enough to be put behind a real signal. At this milestone the project delivers a working software prototype that covers the whole path from video to signal. YOLOv8 measures the number of vehicles and the number of stopped vehicles on each of four approaches. A policy chooses which approach should receive green every five seconds. A safety layer turns that request into a legal light sequence. A central server and a web dashboard show the state and let an operator intervene. The same code runs against recorded footage in shadow mode and against a SUMO simulation in closed loop.

The problem defined in Chapter 1 was that fixed-time signals cannot follow the changing demand of a junction through the day. The project addressed this by training one agent on four demand patterns (morning rush, midday, evening rush and night) in SUMO and measuring it against fixed-time and rule-based control on the same demand seeds. Against fixed-time control the agent reduced the average waiting time per vehicle by 62 % in the morning rush, 45 % at midday, 31 % in the evening rush and 87 % at night. Against the rule-based controller the difference was between -1 % and +2 % in every period, which is within the variation expected from 20 simulated episodes. The honest reading is that the learned agent matches a good hand-written rule on this junction model; it does not yet beat it. The value of the project lies in the pipeline around the policy: the observation is limited to quantities a camera can supply, policies and signal outputs can be exchanged without changing other code, and the safety rules are enforced in one place that is shared by training and deployment.

@tbl:bo_outcome summarises each objective and its outcome.

Table [id=bo_outcome]: Objectives of Chapter 1 and their outcome at the 60% milestone
| Objective | Outcome | Evidence | Status |
|---|---|---|---|
| BO-1 Reduce average waiting time by at least 30 % against fixed-time control in each period | 62 %, 45 %, 31 % and 87 % in the four periods (SUMO, 20 seeded episodes each) | @tbl:eval_wait | Implemented (simulation only) |
| BO-2 Stay within 5 % of the rule-based controller | Between -1 % and +2 % in all periods | @tbl:eval_wait | Implemented (simulation only) |
| BO-3 Use only camera-measurable inputs and run the same policy on video in shadow mode | Observation defined in one module and used by training and deployment; four recorded clips processed with YOLOv8n in shadow mode | Section 4.1, Section 5.4 | Implemented; detection accuracy not measured |
| BO-4 Never show conflicting signals; always enforce minimum green, yellow and all-red | 20,000-step random test found no violation; clearance timing tested | Section 5.1, Appendix E | Implemented |
| BO-5 Let an operator force a phase, hold all-red and resume the agent from the dashboard | Commands travel dashboard to server to edge and are applied through the safety layer | Section 5.4 | Implemented; no login |
| BO-6 Keep controlling when the central server is lost | Edge controller kept cycling with the server unreachable | Section 5.4 | Implemented |
| BO-7 Drive physical LEDs through an Arduino | Firmware and PC driver written; driver tested against a simulated serial port | Section 2.8.3 | Planned (FYP-II) |

The main limitations are as follows. Training used synthetic demand profiles, because no footage of a single junction across the day was available; the real Safe City clips come from different intersections and were used only to demonstrate shadow mode and to time the detector. Performance was evaluated in simulation only, since a recording cannot react to the agent's decisions. The detector is a pretrained COCO model that was not fine-tuned or measured on local footage, so its accuracy on Islamabad traffic is unknown. The prototype handles one intersection end to end, has no login or database, and runs YOLO on the processor because the installed PyTorch build does not use the graphics card. The Arduino hardware has not been built.

For the people who would use it, the dashboard shows what the system sees, which approach it has chosen and why the lights are in their current state, and it lets a person take control without waiting for a cycle to end. For the developers, the evaluation script and the fixed seeds make it possible to compare any new policy with the existing ones in a few minutes.

## 6.2 Future Work

The following work is proposed. Items marked Planned (FYP-II) are intended for the final phase; the rest are directions beyond the project. None of them should be read as completed.

- **Hardware demonstration (Planned (FYP-II)).** Build the Arduino Uno controller with twelve LEDs, compile and run the firmware, check the conflict monitor and the five-second fallback timer on the board, and demonstrate that the junction keeps running when the central server is unplugged.
- **Real-junction data (Planned (FYP-II)).** Record several hours of one junction in each period, convert the counts into demand profiles with the provided tool, retrain the agent and repeat the evaluation. This is the experiment most likely to show whether learning can outperform the rule-based controller.
- **Measured perception.** Label a small set of local frames, report precision, recall and mAP for the detector, consider fine-tuning it, and benchmark it on the graphics card.
- **Stronger tracking.** Replace the two-frame stopped-vehicle test with a multi-object tracker so that waiting time per vehicle can be estimated from video.
- **Emergency vehicles.** Add an emergency-vehicle class and connect the existing preemption function to automatic detection.
- **Security and operations.** Add login with roles, HTTPS, an audit log of every override, a database for history, and analytics screens, heatmaps and exportable reports.
- **Robustness.** Handle night, rain and glare, reconnect to a dropped camera automatically, and fall back from the learned policy to the rule-based one if the model fails during operation.
- **Learning over time.** Allow supervised online adaptation with rollback, and evaluate the effect of the time-of-day input on a real junction.
- **City scale.** Coordinate neighbouring intersections along a corridor (green waves), study multi-agent learning, and consider a three-tier layout in which an edge device at each junction reports to a corridor coordinator and then to a city monitoring centre. A realistic pilot would start with centralised inference on existing camera feeds and move to edge devices later. Integration with a signal-controller standard such as NTCIP, a time-series database with Grafana, and containerised deployment belong to this stage.
- **Wider scope.** Pedestrian phases, siren detection by audio, weather-aware timing, and a formal usability and accessibility study with traffic operators.
