# Chapter 5: Testing and Evaluation

Testing follows the three levels of the template: unit tests of single functions and classes, functional tests of what the operator sees through the server API and dashboard, and integration tests of data flow between modules written by different team members. The signal safety layer is also tested with a decision table (Section 5.3 and Appendix E). The automated suite has 51 pytest tests; all 51 passed in the final run (51 passed in 6.29 s; output in `benchmarks\pytest_final.txt`).

**Test Environment:** Windows 11 Home (10.0.26300), Python 3.11.0 in the project virtual environment, pytest 9.0.3, Intel Core i5-12400F, CPU-only PyTorch.

Not tested: the React dashboard source (`App.test.tsx` is the unchanged Create React App stub), the accuracy of the YOLO detector (no labelled footage exists), performance at a real junction, the Arduino hardware (Planned (FYP-II)) and the loading of the trained model by `RLPolicy`, which needs the model file. The recorded clips are sample footage, so tests that use them show that the code runs, not that the detections are correct.

## 5.1 Unit Testing

Every row below is one or more automated pytest tests; "Passed" is the result of the final run. The rule-by-rule tests of the safety layer are in Section 5.3.

**Unit Testing 1: PhaseExecutor safety rules (M5, Habibullah Khan Tareen)**

Testing Objective: To ensure that the safety layer enforces the minimum green, the clearance sequence, the maximum green handover, pre-emption and the all-red hold, and never shows two conflicting lights.

Table [id=ut_executor]: Unit tests of PhaseExecutor
| No. | Test case/Test script | Attribute and Value | Expected Result | Actual Result |
|---|---|---|---|---|
| 1 | Random requests never conflict | 20,000 random requests, pre-emptions, holds, releases | At most one non-red light each step; green ends only through yellow | Passed |
| 2 | Minimum green | Request approach 2 at time 0 | Approach 0 stays green 9 ticks, then yellow, then 2 | Passed |
| 3 | Clearance timing | Request after 10 s of green | 3 s yellow, 1 s all-red, then green | Passed |
| 4 | Maximum green handover | 60 s green; queues (5, 0, 3, 0) | Green passes to approach 2 | Passed |
| 5 | Maximum green, nobody waits | 70 s green; queues (5, 0, 0, 0) | Green stays on approach 0 | Passed |
| 6 | Pre-emption | Pre-empt approach 1 after 1 s | Yellow at once; green on 1 after clearance | Passed |
| 7 | All-red hold and release | Hold 30 s, release with a queue on 2 | All red during hold; green on 2 after release | Passed |
| 8 | Constants; hold and pre-emption exclusion (2 tests) | Default values; hold then pre-empt and the reverse | 10, 60, 3, 1 s; newer command replaces older | Passed |

**Unit Testing 2: Observation, policies and training environment (M2, M4, M5, Habibullah Khan Tareen)**

Testing Objective: To ensure that the observation vector, demand profiles, rule-based formula, policies and SUMO environment behave as defined.

Table [id=ut_policy]: Unit tests of observation, policies, demand profiles and the SUMO environment
| No. | Test case/Test script | Attribute and Value | Expected Result | Actual Result |
|---|---|---|---|---|
| 1 | Rule-based formula (2 tests) | Four lanes with different load; equal lanes; weights summing to 1.5 | Busiest lane 60 s, empty lane 10 s; equal lanes equal green; ValueError for bad weights | Passed |
| 2 | FixedTimePolicy | Green 25 s; elapsed 24 and 25 s; holder 3 | Keeps at 24 s; next approach at 25 s; wraps 3 to 0 | Passed |
| 3 | ActuatedPolicy (3 tests) | Below minimum green; empty holder with a queue elsewhere; holder still busiest | Holds; gaps out to the queue; keeps green | Passed |
| 4 | Observation (3 tests) | Counts 0 to 40; holder 2; hours 0, 12, 24 | 20 values in -1 to 1; one-hot holder; square-root scaling capped at 1; time on a circle | Passed |
| 5 | Demand profiles (2 tests) | 300 sampled hours per profile; save and load | Hours inside window, also across midnight; defaults if file missing; round trip exact | Passed |
| 6 | SUMO environment (2 tests) | 150 s episode, morning rush; 100 s evening rush, noise off | 30 steps, finite reward not above 0, metrics reported; stopped never above present | Passed |

**Unit Testing 3: Detection and perception logic (M1, M2; Muhammad Laraib Afridi and Habibullah Khan Tareen)**

Testing Objective: To ensure that detections are assigned to the right lane, lane state is computed correctly and the stopped-vehicle matching counts queued vehicles only.

Table [id=ut_detect]: Unit tests of LaneMapper, StateExtractor and stopped-vehicle matching
| No. | Test case/Test script | Attribute and Value | Expected Result | Actual Result |
|---|---|---|---|---|
| 1 | LaneMapper (3 tests) | Equal strips; wide box centred in lane 1; custom polygon with one box outside | Assignment by box centre; outside box dropped | Passed |
| 2 | StateExtractor (2 tests) | Three boxes, two past the stop line (85 % of height); 12 boxes, maximum 5 | Count 3, queue 2, density 3/20; density capped at 1.0 | Passed |
| 3 | Stopped-vehicle matching (4 tests) | Queue jittered 1-2 px; platoon moved 30 px; one old box and two new; no old boxes | 3 stopped; 0; 1; 0 | Passed |
| 4 | Looping video (1 test) | 12-frame clip read 40 times; a feed returning no frame | No missing frame at wrap-around; last good counts kept if a frame is missing | Passed |

**Unit Testing 4: Arduino driver against a simulated serial port (M6, Habibullah Khan Tareen)**

Testing Objective: To ensure that the PC-side driver writes and parses the serial protocol. The board and firmware are Planned (FYP-II) and were not run.

Table [id=ut_arduino]: Unit tests of ArduinoOutput and parse_status (fake serial port)
| No. | Test case/Test script | Attribute and Value | Expected Result | Actual Result |
|---|---|---|---|---|
| 1 | Status parsing | S,GRRR,N; S,RRRR,F; S,RRRR,X; malformed lines | Lights and flags parsed; malformed lines give None | Passed |
| 2 | Command and read-back | apply(G,R,R,R) | L,GRRR written; read-back GRRR, no mismatch | Passed |
| 3 | Fallback and mismatch | Board reports RRRG with flag F | Both reported | Passed |
| 4 | Unplug | Write raises an error | Marked disconnected, no exception | Passed |

All 36 unit tests passed. Test 1 of Table @tbl:ut_executor is the main evidence for BR-05 (at most one non-red light): it covers 20,000 random operator and policy actions, not hand-picked cases.

## 5.2 Functional Testing

Functional testing checks user-facing behaviour through the server API and the dashboard. Two kinds of evidence are kept apart in Table @tbl:ft_1. "Automated" rows are pytest tests that call the real FastAPI application and the real edge controller. "Manual (screenshot)" rows were observed on the running system (edge, server and dashboard on one PC, SUMO or recorded-video mode, sample clips) and recorded in `screenshots\MANIFEST.md`; the images were opened and checked for this chapter. They are single runs, not repeatable by the suite. No usability study was done.

**Functional Testing 1: Edge report, operator commands and dashboard screens**

Objective: To ensure that the edge report has the content the dashboard needs, that operator commands are applied once and relayed by the server, and that the dashboard shows the control state correctly.

Table [id=ft_1]: Functional tests of the edge report, operator commands and dashboard screens
| No. | Test Case | Attribute and value | Expected Result | Actual Result | Result |
|---|---|---|---|---|---|
| 1 | Edge report content (Automated) | One edge step, fake perception | Mode shadow, control ai, four lane states, one decision | As expected | Pass |
| 2 | Commands applied once (Automated) | force lane 2, all_red, auto, each repeated 6 times | Lane 2 green; all red; control ai with a green; repeats ignored | As expected | Pass |
| 3 | Server relays override, all-red, release (Automated) | POST /override lane_3 20 s; /override/all-red; /override/release | Next edge report returns force, then all_red, then auto | As expected | Pass |
| 4 | Edge state streamed (Automated, same test) | GET /intersections, frame, live message, /signal | Edge online with mode; image/jpeg frame; queue 4.0 on lane 0; HTTP 200 | As expected | Pass |
| 5 | All-red rejected, no edge (Automated) | POST /override/all-red without an edge | HTTP 409 | HTTP 409 | Pass |
| 6 | Override countdown (Automated) | Force lane 2 for 30 s, 9 ticks | Green on lane 2; remaining time above 0 and at most 30 s | As expected (test_override_countdown_shows_override_time_left_not_max_green) | Pass |
| 7 | Home page (Manual, dashboard_home.png) | Edge in SUMO mode | Four intersection cards; Faizabad Autonomous | As expected; the other three cards are static demo entries | Pass |
| 8 | Prioritize North (Manual, detail_override.png) | Click, screenshot about 9 s later | Badge Manual override; only North green; twin agrees | As expected | Pass |
| 9 | Engage All-Red (Manual, detail_allred.png) | Click, screenshot about 7 s later | Badge All-red hold; all phases red | As expected | Pass |
| 10 | Edge offline (Manual, detail_edge_offline.png) | Stop edge, wait over 5 s | Badge Edge controller offline; start-command banner; All-Red and Resume disabled | As expected | Pass |
| 11 | Shadow mode (Manual, detail_shadow.png) | Four clips, YOLOv8n | Banner Shadow mode; annotated frames with counts; decision panel | As expected | Pass |

All 11 rows passed. During the screenshot session two display faults were noted. The remaining time under a 30 s override showed the maximum-green bound; this was fixed in the edge report and is covered by row 6. A tile could show a zero count for one tick when the looping clip wrapped; this was fixed and is covered by the automated test of Table @tbl:ut_detect, row 4. The screenshots were captured before both fixes and were not retaken.

## 5.3 Business Rules Testing

The decision-table technique is used to test business rules: conditions are inputs and actions are outputs, rules with the same action are combined, and one test case is written for every remaining rule. It is applied to the signal safety layer because its rules (BR-01 to BR-07, Chapter 2) decide when a light may change. The full and reduced tables and the test cases are in Appendix E.

There are five conditions (C1 a different approach is requested, C2 minimum green elapsed, C3 operator pre-emption active, C4 all-red hold active, C5 maximum green reached with a queue elsewhere), 32 combinations, of which 14 cannot occur. The 18 reachable combinations reduce to the six rules of Table @tbl:bt_summary.

Table [id=bt_summary]: Summary decision table of the safety layer (reduced rules)
| Rule | Conditions that hold | Action | Test | Result |
|---|---|---|---|---|
| R1 | All-red hold (C4) | Yellow, then all-red until release | test_rule_1 | Passed |
| R2 | Request with pre-emption (C1, C3) | Yellow, all-red, pre-empted approach; minimum green skipped | test_rule_2 | Passed |
| R3 | Request, minimum green elapsed (C1, C2) | Yellow, all-red, requested approach | test_rule_3 | Passed |
| R4 | Request, minimum green not elapsed (C1) | Keep green until 10 s | test_rule_4 | Passed |
| R5 | No request, maximum green, queue elsewhere (C2, C5) | Hand over to longest-waiting approach with a queue | test_rule_5 | Passed |
| R6 | No request, or nobody waits | Keep green | test_rule_6 | Passed |

## 5.4 Integration Testing

The four tests in `test_integration.py` each cross a module boundary between the team members; module leads are those of the work split in Chapter 1. Three scenarios are reported.

**Integration Testing 1: Video detection to traffic state to policy and safety layer**

Testing Objective: To ensure that detections from M1 (lead Muhammad Laraib Afridi) become lane state in M2 (lead Habibullah Khan Tareen), that the policy in M5 (lead Habibullah Khan Tareen) reacts to it and that only legal lights are shown. Case 2 runs the real YOLOv8n detector on a recorded clip.

Table [id=it_1]: Integration scenario 1, detection to lights
| No. | Test case/Test script | Attribute and value | Expected result | Actual result | Result |
|---|---|---|---|---|---|
| 1 | Detections to lights | Eight boxes stacked in lane 2, one in lane 0; 12 s into green on approach 0 | Lane 2 count 8; policy chooses 2; one non-red at most; green on 2 | Lane 2 count 8, queue 2; choice 2; Y, Y, Y, all red, then green on 2 | Pass |
| 2 | Real YOLO on a clip frame | Frame 120 of road_north.mp4 (1920x1080, sample clip), yolov8n.pt | At least one detection; lane count equals detections; density 0 to 1 | 15 detections (car, motorcycle, truck); density 0.75; queue 1 | Pass |

**Integration Testing 2: Dashboard API to server to edge controller to safety layer**

Testing Objective: To ensure that a command sent to the server (M7, joint) reaches the edge controller (M6, Habibullah Khan Tareen), is executed by the safety layer (M5) and is released. The test calls the endpoints the dashboard uses; the browser is not part of it.

Table [id=it_2]: Integration scenario 2, force green then release
| No. | Test case/Test script | Attribute and value | Expected result | Actual result | Result |
|---|---|---|---|---|---|
| 1 | Edge registers | 3 edge reports to the in-process server | /intersections shows the edge online | Online | Pass |
| 2 | Force green, executed | POST /override lane_2, 30 s; 12 ticks | HTTP 200; control override; yellow, all-red, green on lane 2; never two non-red | HTTP 200; green on 0, 3 ticks yellow, all red, then green on 2 | Pass |
| 3 | Release | POST /override/release; 3 ticks | HTTP 200; control ai at edge and in live message | HTTP 200; ai; ai | Pass |

**Integration Testing 3: Server unreachable while the edge keeps controlling**

Testing Objective: To ensure that the edge controller (M6) does not depend on the central server (M7).

Table [id=it_3]: Integration scenario 3, server unreachable
| No. | Test case/Test script | Attribute and value | Expected result | Actual result | Result |
|---|---|---|---|---|---|
| 1 | Edge without server | Server address http://127.0.0.1:9; 40 ticks; fixed-time policy, 10 s green | No command returned; client marked offline; at least two approaches get green; at least 8 decisions | No command; offline; approaches 0, 1 and 2 held green; 8 decisions | Pass |

The server-down run completed in about 0.2 s because the client stops retrying for 5 s after the first failure.

**Interpretation of results**

The evidence shows that the modules work together: detections flow to lane state, policy and lights without a conflicting light; an operator command travels from the server API to the signal and back to autonomous control; and the edge keeps cycling when the server cannot be reached. The safety layer passed every case of its decision table and a 20,000-step random test, so the timing rules (10 s, 60 s, 3 s, 1 s) and the one-non-red-light rule hold in software.

The evidence does not show that the detections are correct: the real YOLO test checks consistency, not that 15 is the true vehicle count, and the clip is sample footage. It does not show performance at a real junction (the only performance evidence is the SUMO simulation of Chapter 4), anything about the Arduino board or firmware, which remain Planned (FYP-II), or the dashboard code beyond the manual screenshots.
