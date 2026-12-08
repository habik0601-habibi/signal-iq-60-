# Chapter 5: Testing and Evaluation

Testing follows the three levels of the template:

- **Unit tests** of single functions and classes.
- **Functional tests** of what a user sees through the server API and the dashboard.
- **Integration tests** of the data flow between modules written by different team members.

The signal safety layer is also tested with a decision table (Section 5.3 and Appendix E). The automated suite has 90 pytest tests in 16 files, and all 90 passed in the final run (90 passed in 10.17 s; output in `benchmarks\pytest_final.txt`). @tbl:suite shows where the tests are. Chapter 4 reports the model evaluation (agents, detector), the latency measurements and the 60-minute stability run, which are measurements rather than pass or fail tests.

**Test environment:** Windows 11 Home (10.0.26300), Python 3.11.0 in the project virtual environment, pytest 9.0.3, Intel Core i5-12400F, RTX 3060, SUMO 1.27.1 (libsumo).

Table [id=suite]: The automated test suite by area
| Area | Test files | Tests |
|---|---|---|
| Signal safety layer and business rules | test_phase_executor, test_business_rules | 15 |
| Policies, observation, demand profiles, SUMO | test_policies_and_observation, test_sumo_env, test_islamabad_profiles | 16 |
| Perception, tracking, lane regions, detector tools | test_detection_logic, test_perception, test_lane_regions, test_eval_bmd45, test_finetune_bmd45 | 19 |
| Edge controller, server API, dashboard data | test_edge_and_api, test_tier1_features, test_section3_features, test_sim_junction | 32 |
| Integration across team members' modules | test_integration | 4 |
| Arduino driver (Out of scope; kept from the first term) | test_arduino_output | 4 |

**Not tested:**

- **React dashboard code.** App.test.tsx is still the unchanged Create React App stub. The dashboard was checked only through the API tests and the screenshots of Chapter 4.
- **Detector accuracy on Islamabad footage.** There is no labelled Islamabad footage. Accuracy was measured on BMD-45 (Chapter 4), not in pytest.
- **Performance at a real junction.**
- **Arduino hardware.** It is (Out of scope).

## 5.1 Unit Testing

Every row below is one or more automated pytest tests, and "Passed" is the result of the final run. Section 5.3 gives the rule-by-rule tests of the safety layer.

**Unit Testing 1: PhaseExecutor safety rules (M5, Habibullah Khan Tareen)**

Testing Objective: To ensure that the safety layer enforces the minimum green, the clearance sequence, the maximum-green handover, preemption and the all-red hold, and never shows two conflicting lights.

Table [id=ut_executor]: Unit tests of PhaseExecutor
| No. | Test case/Test script | Attribute and Value | Expected Result | Actual Result |
|---|---|---|---|---|
| 1 | Random requests never conflict | 20,000 random requests, preemptions, holds, releases | At most one non-red light each step; green ends only through yellow | Passed |
| 2 | Minimum green | Request approach 2 at time 0 | Approach 0 stays green 9 ticks, then yellow, then 2 | Passed |
| 3 | Clearance timing | Request after 10 s of green | 3 s yellow, 1 s all-red, then green | Passed |
| 4 | Maximum green handover | 60 s green; queues (5, 0, 3, 0) | Green passes to approach 2 | Passed |
| 5 | Maximum green, nobody waits | 70 s green; queues (5, 0, 0, 0) | Green stays on approach 0 | Passed |
| 6 | Preemption | Preempt approach 1 after 1 s | Yellow at once; green on 1 after clearance | Passed |
| 7 | All-red hold and release | Hold 30 s, release with a queue on 2 | All red during the hold; green on 2 after release | Passed |

**Unit Testing 2: Observation, policies, demand profiles and training environment (M2, M4, M5, Habibullah Khan Tareen)**

Testing Objective: To ensure that the observation vector, demand profiles, rule-based formula, policies and SUMO environment behave as defined.

Table [id=ut_policy]: Unit tests of observation, policies, demand profiles and the SUMO environment
| No. | Test case/Test script | Attribute and Value | Expected Result | Actual Result |
|---|---|---|---|---|
| 1 | Rule-based formula (2 tests) | Four lanes with different load; equal lanes; weights summing to 1.5 | Busiest lane 60 s, empty lane 10 s; equal lanes equal green; error for bad weights | Passed |
| 2 | Fixed-time and rule-based policies (4 tests) | Green 25 s; below minimum green; empty holder; holder still busiest | Cycles in order; holds; gaps out to the queue; keeps green | Passed |
| 3 | Observation (3 tests) | Counts 0 to 40; holder 2; hours 0, 12, 24 | 20 values in -1 to 1; one-hot holder; square-root scaling capped at 1; time on a circle | Passed |
| 4 | Demand profiles (5 tests) | 300 sampled hours per profile; save and load; Islamabad file; custom vehicle mix | Hours inside the window, also across midnight; exact round trip; Islamabad file loads; training mix unchanged by default; bad mix rejected | Passed |
| 5 | SUMO environment (3 tests) | 150 s morning-rush episode; 100 s with noise off; ambulances every 40 s | 30 steps, finite reward, metrics reported; stopped never above present; an ambulance reaches the camera zone | Passed |

**Unit Testing 3: Perception, tracking, lane regions and detector tools (M1, M2; Muhammad Laraib Afridi and Habibullah Khan Tareen)**

Testing Objective: To ensure that stopped vehicles are found correctly with and without tracker identities, waits and departures are counted, vehicles are assigned to lanes correctly, and the detector evaluation and fine-tuning tools compute what they claim.

Table [id=ut_detect]: Unit tests of perception, tracking, lane regions and detector tools
| No. | Test case/Test script | Attribute and Value | Expected Result | Actual Result |
|---|---|---|---|---|
| 1 | Stopped vehicles, untracked (4 tests) | Queue jittered 1-2 px; platoon moved 30 px; one old box and two new; no old boxes | 3 stopped; 0; 1; 0 | Passed |
| 2 | Stopped vehicles, tracked (2 tests) | Same id kept or moved; ids swapped; stopped since 0 s and 4 s, then gone for 5 s | Matched by id, not position; mean wait computed; departure counted once a track was seen 3 times | Passed |
| 3 | Lane regions (3 tests) | Box ground point inside or above a lane; polygons with 2 points, 5 lanes or points outside the image; four cameras with and without lanes | Lane by ground point, outside ignored; bad polygons rejected; per-lane counts, others counted whole | Passed |
| 4 | Lane mapper and state extractor of the first term (5 tests) | Equal strips; wide box; custom polygon; boxes past the stop line | Assignment by box centre; count, queue and density; density capped at 1 | Passed |
| 5 | Looping video and camera loss (4 tests) | Clip read past its end; live camera down at start, lost, restored; unopenable file | No empty road at the wrap-around; reconnects and reports lost frames; camera-lost and restored events; file error raised | Passed |
| 6 | Detector tools (5 tests) | Perfect, half and late-correct detections; BMD-45 labels with ignored classes; dataset preparation | AP 1.0, 0.5 and between; count MAE 2.0; class mapping and hold-out split correct | Passed |

**Unit Testing 4: Server-side rules (M7, joint)**

Testing Objective: To ensure that passwords, tokens, density labels, congestion alerts, trends, settings and the model registry follow their rules.

Table [id=ut_server]: Unit tests of server-side rules
| No. | Test case/Test script | Attribute and Value | Expected Result | Actual Result |
|---|---|---|---|---|
| 1 | Demonstration accounts | First start | Three accounts; only salted hashes stored; right and wrong password checked | Passed |
| 2 | Tokens | Altered signature; expired token; deleted user | All refused with HTTP 401 | Passed |
| 3 | Density labels | Counts 0, 7, 8, 14, 15, 30 | Low, Low, Medium, Medium, High, High | Passed |
| 4 | Congestion alert | Queue of 12 or more held 30 s, then cleared | Alert raised, then cleared; both logged | Passed |
| 5 | Trend indicator | Too little history; rising; flat queues | None; "up" by 6.0; "steady" | Passed |
| 6 | Model registry | Four saves, the same file twice, rollback | Last three kept; no duplicate; rollback restores the file | Passed |

All the unit tests passed. Row 1 of @tbl:ut_executor is the main evidence for BR-05 (at most one non-red light). It covers 20,000 random operator and policy actions, not hand-picked cases. The four tests of the unused Arduino driver (fake serial port) also still pass.

## 5.2 Functional Testing

Functional testing checks user-facing behaviour through the server API and the dashboard. @tbl:ft_1 and @tbl:ft_2 keep two kinds of evidence apart:

- **"Automated" rows** are pytest tests that call the real FastAPI application and the real edge controller.
- **"Manual" rows** were observed on the running system and are the screenshots of Chapter 4: three edge controllers, the server and the dashboard on one PC, signed in as an operator. They are single runs, and the suite cannot repeat them.

No usability study was done.

**Functional Testing 1: Junction control, emergency priority and live views**

Objective: To ensure that operator commands and emergency priority reach the lights in the right order, and that the dashboard shows the result.

Table [id=ft_1]: Functional tests of control, emergency priority and the live views
| No. | Test Case | Attribute and value | Expected Result | Actual Result | Result |
|---|---|---|---|---|---|
| 1 | Commands applied once (Automated) | force lane 2, all_red, auto, each repeated 6 times | Lane 2 green; all red; AI with a green; repeats ignored | As expected | Pass |
| 2 | Server relays override, all-red, release (Automated) | POST /override, /override/all-red, /override/release | Next edge report returns force, then all_red, then auto | As expected | Pass |
| 3 | Commands rejected with no edge (Automated, 3 tests) | All-red, emergency, ambulance without an edge; ambulance to a camera (shadow) edge | HTTP 409 | HTTP 409 | Pass |
| 4 | Detected emergency (Automated, 3 tests) | Ambulance seen 3 s on approach 2; low confidence or flickering; operator all-red during an emergency | Priority green after clearance, AI resumes once it leaves; no trigger; all-red wins and the emergency waits | As expected | Pass |
| 5 | Ambulance from the dashboard (Automated) | POST /simulation/emergency lane_2 on a SUMO edge | Ambulance spawned, seen, given green, passes; events logged | As expected | Pass |
| 6 | Ambulance priority (Manual, @fig:ui_live_sim) | Send ambulance on IJP Road (West) | Emergency badge; West green with countdown; events in order | As expected | Pass |
| 7 | Recorded footage and lanes (Manual, @fig:ui_live_footage, @fig:ui_lanes) | Camera junction; open lane editor on North | Annotated frames, counts per lane; saved lanes shown on the frame | As expected | Pass |

**Functional Testing 2: Accounts, history, analytics and settings**

Objective: To ensure that each role can do only what it should, and that stored history, analytics and exports are correct.

Table [id=ft_2]: Functional tests of accounts, history, analytics and settings
| No. | Test Case | Attribute and value | Expected Result | Actual Result | Result |
|---|---|---|---|---|---|
| 1 | Sign-in and roles (Automated) | Wrong password; viewer; operator | 401; viewer reads analytics but gets 403 on commands; operator commands logged with the name | As expected | Pass |
| 2 | Settings and accounts (Automated, 2 tests) | Operator changes a setting; admin changes thresholds, adds and deletes an account; admin deletes self | 403; applied at once and logged; out-of-range or High at or below Medium gives 422; self-delete gives 409 | As expected | Pass |
| 3 | History, analytics, exports (Automated) | Edge reports for some seconds, then an override | Per-approach averages; green shares sum to 1 or less; CSV header and rows; PDF starts with %PDF; override event logged | As expected | Pass |
| 4 | Heatmap (Automated) | Stored samples at one hour with one congestion alert | One cell per approach and hour; mean queue 14; 1 alert | As expected | Pass |
| 5 | Several junctions (Automated, 2 tests) | Two edges; WebSocket asks for int-002 | Independent states and commands; stream carries only int-002 | As expected | Pass |
| 6 | Edge goes silent (Automated) | No report for over 5 s | Edge-offline event and alert | As expected | Pass |
| 7 | Home and analytics pages (Manual, @fig:ui_home, @fig:ui_analytics) | Three edges running; analytics for 7 days | Live cards marked edge connected; heatmap, charts and summary filled | As expected | Pass |

All the functional rows passed. The first-term screenshots of the override, all-red and offline states were not retaken; the automated rows 1 to 3 of @tbl:ft_1 cover the same behaviour.

## 5.3 Business Rules Testing

Business rules are tested with the decision-table technique:

- conditions are the inputs and actions are the outputs;
- rules with the same action are combined;
- one test case is written for every remaining rule.

It is applied to the signal safety layer because its rules (BR-01 to BR-07, Chapter 2) decide when a light may change. Appendix E gives the full and reduced tables and the test cases.

There are five conditions:

- C1: a different approach is requested;
- C2: the minimum green has elapsed;
- C3: operator preemption is active;
- C4: an all-red hold is active;
- C5: the maximum green is reached with a queue elsewhere.

That gives 32 combinations, of which 14 cannot occur. The 18 reachable combinations reduce to the six rules of @tbl:bt_summary. Two more tests check the rule values (10, 60, 3 and 1 s) and that a hold and a preemption replace each other.

Table [id=bt_summary]: Summary decision table of the safety layer (reduced rules)
| Rule | Conditions that hold | Action | Test | Result |
|---|---|---|---|---|
| R1 | All-red hold (C4) | Yellow, then all-red until release | test_rule_1 | Passed |
| R2 | Request with preemption (C1, C3) | Yellow, all-red, preempted approach; minimum green skipped | test_rule_2 | Passed |
| R3 | Request, minimum green elapsed (C1, C2) | Yellow, all-red, requested approach | test_rule_3 | Passed |
| R4 | Request, minimum green not elapsed (C1) | Keep green until 10 s | test_rule_4 | Passed |
| R5 | No request, maximum green, queue elsewhere (C2, C5) | Hand over to the longest-waiting approach with a queue | test_rule_5 | Passed |
| R6 | No request, or nobody waits | Keep green | test_rule_6 | Passed |

Emergency priority (BR-06, BR-17) follows the preemption rule R2 and the priority order all-red > emergency > operator force > AI. Rows 4 and 5 of @tbl:ft_1 test it. Rows 1 and 2 of @tbl:ft_2 test the role rule (BR-19), row 4 of @tbl:ut_server the congestion rule (BR-20) and row 3 of @tbl:ut_detect the lane rule (BR-21).

## 5.4 Integration Testing

Each integration scenario crosses a module boundary between the two team members. Module leads are those of the work split in Chapter 1.

**Integration Testing 1: Video detection to traffic state to policy and safety layer**

Testing Objective: To ensure that:

- detections from M1 (lead Muhammad Laraib Afridi) become traffic state in M2 (lead Habibullah Khan Tareen);
- the policy in M5 reacts to that state;
- only legal lights are shown.

Case 2 runs the real YOLOv8n detector on a recorded clip.

Table [id=it_1]: Integration scenario 1, detection to lights
| No. | Test case/Test script | Attribute and value | Expected result | Actual result | Result |
|---|---|---|---|---|---|
| 1 | Detections to lights | Eight boxes stacked in lane 2, one in lane 0; 12 s into green on approach 0 | Lane 2 count 8; policy chooses 2; one non-red at most; green on 2 | Lane 2 count 8, queue 2; choice 2; yellow, all red, then green on 2 | Pass |
| 2 | Real YOLO on a clip frame | Frame 120 of road_north.mp4 (1920x1080), yolov8n.pt | At least one detection; lane count equals detections; density 0 to 1 | 15 detections (car, motorcycle, truck); density 0.75; queue 1 | Pass |

**Integration Testing 2: Dashboard to server to edge controller to camera counting**

Testing Objective: To ensure that a command or a lane drawing sent from the dashboard to the server (M7, joint) reaches the edge controller (M6, Habibullah Khan Tareen), is applied there (M5, M2) and comes back to the dashboard (M8, Muhammad Laraib Afridi). The tests call the endpoints the dashboard uses; the browser is not part of them.

Table [id=it_2]: Integration scenario 2, dashboard commands and lane regions through the server to the edge
| No. | Test case/Test script | Attribute and value | Expected result | Actual result | Result |
|---|---|---|---|---|---|
| 1 | Force green, executed, released | POST /override lane_2, 30 s; 12 ticks; POST /override/release | Yellow, all-red, green on lane 2, never two non-red; AI again after release | Green on 0, 3 ticks yellow, all red, then green on 2; ai | Pass |
| 2 | Lanes drawn reach the edge | PUT /lanes with two lanes; edge reports | Version 1 stored; sent to the edge once; edge confirms the version; event logged; a 2-point lane gives 422 | As expected | Pass |
| 3 | Per-lane counts reach the dashboard | Edge report with counts for two lanes | /metrics shows lane counts 3 and 2 with 1 and 0 stopped | As expected | Pass |

**Integration Testing 3: Server unreachable while the edge keeps controlling**

Testing Objective: To ensure that the edge controller (M6) does not depend on the central server (M7).

Table [id=it_3]: Integration scenario 3, server unreachable
| No. | Test case/Test script | Attribute and value | Expected result | Actual result | Result |
|---|---|---|---|---|---|
| 1 | Edge without server | Server address http://127.0.0.1:9; 40 ticks; fixed-time policy, 10 s green | No command returned; client marked offline; at least two approaches get green; at least 8 decisions | No command; offline; approaches 0, 1 and 2 held green; 8 decisions | Pass |

**Interpretation of results**

The evidence shows that the modules work together:

- Detections flow to traffic state, policy and lights without a conflicting light.
- An operator command, an emergency or a lane drawing travels from the dashboard through the server to the junction and back.
- Each role is limited to its own actions.
- The edge keeps cycling when the server cannot be reached.

The safety layer passed every case of its decision table and a 20,000-step random test. So the timing rules (10 s, 60 s, 3 s and 1 s) and the one-non-red-light rule hold in software. Over the 60-minute stability run (Chapter 4) both simulated junctions stayed online 100 % of the time.

The evidence also has limits:

- **Detector accuracy.** The real-YOLO test checks consistency, not that 15 is the true count. Detector accuracy rests on the BMD-45 evaluation, which is Bengaluru footage.
- **Real junction.** It does not show performance at a real junction. The only performance evidence is the SUMO simulation of Chapter 4.
- **Dashboard code.** It does not test the dashboard code itself, beyond the API tests and the screenshots.
