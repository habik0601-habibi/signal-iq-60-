# Chapter 5: Testing and Evaluation

Testing follows the three levels of the template. Unit tests check single functions and classes, functional tests check what the operator sees through the dashboard and the server API, and integration tests check data flow across modules written by different team members. The safety layer is also tested with a decision table (Section 5.3 and Appendix E). The automated suite has 50 pytest tests; all 50 passed in the final run (50 passed in 4.87 s, output saved in `benchmarks\pytest_final.txt`). Eight of the 50 tests are the new business-rule tests of Section 5.3, and one is a regression test for the looping video source.

**Test Environment:** Windows 11 Home (10.0.26300), Python 3.11.0 in the project virtual environment, pytest 9.0.3, Intel Core i5-12400F, CPU-only PyTorch.

The tests do not cover everything. They do not test the React dashboard source (`App.test.tsx` is the unchanged Create React App stub and there are no real frontend tests), the accuracy of the YOLO detector (no labelled footage exists), the performance of the system at a real junction, the Arduino hardware (Planned (FYP-II)), or the loading of the trained model by `RLPolicy`, which needs the model file. The recorded clips are placeholder footage, so tests that use them show that the code runs, not that the detections are correct.

## 5.1 Unit Testing

Unit testing was done with pytest on the smallest testable parts of modules M1, M2, M4, M5 and M6. Every table row below is one automated test; "Passed" is the pytest result of the final run. The business-rule tests of the safety layer are in Section 5.3.

**Unit Testing 1: PhaseExecutor safety rules (M5, Habibullah Khan Tareen)**

Testing Objective: To ensure that the safety layer enforces the minimum green, the clearance sequence, the maximum green handover, pre-emption and the all-red hold, and never shows two conflicting lights.

Table [id=ut_executor]: Unit tests of PhaseExecutor (test_phase_executor.py and two supporting tests)
| No. | Test case/Test script | Attribute and Value | Expected Result | Actual Result |
|---|---|---|---|---|
| 1 | test_random_requests_never_conflict_and_always_clear | 20,000 steps of random requests, pre-emptions, holds and releases; random queues | At most one non-red light at every step; green ends only through yellow; no green straight after another approach's yellow | Passed |
| 2 | test_min_green_respected_for_normal_requests | Request approach 2 at time 0 | Approach 0 stays green for 9 ticks; yellow then starts; approach 2 becomes green | Passed |
| 3 | test_full_clearance_sequence_timing | Request approach 3 after 10 s of green | 3 s yellow, 1 s all-red, then green on 3 | Passed |
| 4 | test_max_green_hands_over_to_longest_waiting_queue | 60 s of green; queues (5, 0, 3, 0) | Green passes to approach 2 | Passed |
| 5 | test_max_green_keeps_green_when_nobody_else_waits | 70 s of green; queues (5, 0, 0, 0) | Green stays on approach 0 | Passed |
| 6 | test_preempt_skips_min_green_but_not_clearance | Pre-empt approach 1 after 1 s | Yellow starts at once; green on 1 after clearance | Passed |
| 7 | test_all_red_hold_and_release | Hold for 30 s, then release with a queue on approach 2 | All red during the hold; green on 2 after release | Passed |
| 8 | test_business_rule_values_match_the_specification | Default constructor values | 10 s, 60 s, 3 s, 1 s | Passed |
| 9 | test_operator_all_red_hold_and_preemption_cancel_each_other | Hold then pre-empt; pre-empt then hold | The newer operator command replaces the older one | Passed |

**Unit Testing 2: Observation and policies (M2 and M5, Habibullah Khan Tareen)**

Testing Objective: To ensure that the observation vector, the demand profiles, the rule-based formula and the fixed-time and rule-based policies behave as defined.

Table [id=ut_policy]: Unit tests of observation, demand profiles and policies (test_policies_and_observation.py)
| No. | Test case/Test script | Attribute and Value | Expected Result | Actual Result |
|---|---|---|---|---|
| 1 | test_rule_based_gives_longest_green_to_busiest_lane | Four lanes with different count, density and queue | Busiest lane gets 60 s, empty lane 10 s, order follows load | Passed |
| 2 | test_rule_based_equal_lanes_get_equal_mid_green_and_bad_weights_are_rejected | Equal lanes; weights summing to 1.5 | Equal mid-range green; ValueError for the bad weights | Passed |
| 3 | test_fixed_time_policy_switches_after_its_green_and_cycles_in_order | Green 25 s; elapsed 24 s, 25 s; holder 3 | Keeps at 24 s; next approach at 25 s; wraps 3 to 0 | Passed |
| 4 | test_rule_based_policy_holds_during_min_green | Approach 1 busier, elapsed below 10 s | Keeps approach 0 | Passed |
| 5 | test_rule_based_policy_gaps_out_an_empty_approach | Holder empty, approach 1 has a queue, past minimum green | Chooses approach 1 | Passed |
| 6 | test_rule_based_policy_keeps_green_when_current_is_still_busiest | Holder busiest, past minimum green | Keeps approach 0 | Passed |
| 7 | test_observation_shape_range_and_one_hot | Counts up to 40, holder 2, clearance on | 20 values, within -1 and 1, one-hot holder, flag 1, since-green capped at 1 | Passed |
| 8 | test_observation_scales_counts_by_square_root_and_caps | Counts 5, 0, 20, 40 | sqrt(5/20) for 5; 0 for 0; 1.0 at and above 20 | Passed |
| 9 | test_observation_encodes_time_of_day_on_a_circle | Hours 0, 24 and 12 | Hour 0 equals hour 24; sine 0 and cosine 1 at midnight; cosine -1 at noon | Passed |
| 10 | test_sample_hour_stays_inside_window_including_across_midnight | 300 samples per default profile | Every hour inside the profile window, including the night profile | Passed |
| 11 | test_profiles_round_trip_and_defaults_when_file_missing | Missing file; save then load | Defaults when missing; saved profile read back unchanged | Passed |

**Unit Testing 3: Detection and perception logic (M1, M2; Muhammad Laraib Afridi and Habibullah Khan Tareen)**

Testing Objective: To ensure that detections are assigned to the right lane, that per-lane state is computed correctly, and that the stopped-vehicle matching counts queued vehicles but not moving ones.

Table [id=ut_detect]: Unit tests of LaneMapper, StateExtractor and stopped-vehicle matching
| No. | Test case/Test script | Attribute and Value | Expected Result | Actual Result |
|---|---|---|---|---|
| 1 | test_default_lane_mapper_makes_equal_vertical_strips | 400 px wide frame, 4 lanes, three boxes | One box in lanes 0, 1 and 3, none in lane 2 | Passed |
| 2 | test_detection_is_assigned_by_box_centre_not_by_edge | Wide box whose centre is in lane 1 | Counted in lane 1 only | Passed |
| 3 | test_custom_polygons_and_detections_outside_all_lanes_are_dropped | One polygon; one box inside, one outside | One lane; the outside box dropped | Passed |
| 4 | test_state_extractor_counts_density_and_queue | Three boxes, two with bottom edge past the stop line (85 % of height) | Count 3, queue 2, density 3/20 | Passed |
| 5 | test_density_is_capped_at_one | 12 boxes, maximum 5 | Density 1.0 | Passed |
| 6 | test_queued_vehicles_count_as_stopped | Three boxes shifted by 1 to 2 px | 3 stopped | Passed |
| 7 | test_flowing_platoon_is_not_stopped | Three boxes moved 30 px | 0 stopped | Passed |
| 8 | test_one_previous_box_matches_only_one_vehicle | One old box, two new boxes close to it | 1 stopped | Passed |
| 9 | test_new_arrivals_are_not_stopped | No old boxes, one new box | 0 stopped | Passed |
| 10 | test_looping_video_never_reports_an_empty_road_at_the_clip_end | 12-frame clip read 40 times; a feed that returns no frame | No missing frames when the clip wraps; last good counts kept when a frame is missing | Passed |

**Unit Testing 4: Arduino driver protocol against a simulated serial port (M6, Habibullah Khan Tareen)**

Testing Objective: To ensure that the PC-side driver writes and parses the serial protocol correctly. The tests use a fake serial object; the board itself and its firmware are Planned (FYP-II) and were not run.

Table [id=ut_arduino]: Unit tests of ArduinoOutput and parse_status (fake serial port)
| No. | Test case/Test script | Attribute and Value | Expected Result | Actual Result |
|---|---|---|---|---|
| 1 | test_parse_status | S,GRRR,N; S,RRRR,F; S,RRRR,X; malformed lines | Lights and flags parsed; malformed lines return None | Passed |
| 2 | test_sends_commands_and_reads_back | apply(G,R,R,R) | Line L,GRRR written; read-back GRRR, connected, no mismatch | Passed |
| 3 | test_reports_fallback_and_mismatch | Board answers RRRG with flag F to a command for approach 1 | Fallback and mismatch reported | Passed |
| 4 | test_unplug_marks_disconnected | Write raises an error | Marked disconnected without an exception | Passed |

**Unit Testing 5: SUMO training environment (M4, Habibullah Khan Tareen)**

Testing Objective: To ensure that the Gymnasium environment over SUMO runs and reports valid values.

Table [id=ut_sumo]: Smoke tests of TrafficSignalEnv (test_sumo_env.py)
| No. | Test case/Test script | Attribute and Value | Expected Result | Actual Result |
|---|---|---|---|---|
| 1 | test_short_sumo_episode_runs_and_reports_metrics | 150 s episode, morning_rush, seed 3 | 30 steps; observation in range; reward finite and not positive; metrics reported | Passed |
| 2 | test_detection_zone_never_reports_more_stopped_than_present | 100 s evening_rush, noise off | Stopped count never above vehicle count | Passed |

Tables @tbl:ut_executor to @tbl:ut_sumo show that the unit-level logic passed in all 36 rows. The random test in row 1 of Table @tbl:ut_executor is the strongest evidence for BR-05 (at most one non-red light) because it covers 20,000 random operator and policy actions, not hand-picked cases.

## 5.2 Functional Testing

Functional testing checks user-facing behaviour through the server API and the dashboard. Two kinds of evidence are used and they are kept apart in Table @tbl:ft_1. Rows marked "Automated" are pytest tests that call the real FastAPI application with a test client and the real EdgeController. Rows marked "Manual (screenshot)" were observed on the running system (edge, server and dashboard started on one PC) and recorded as screenshots listed in `screenshots\MANIFEST.md`; the screenshots were opened and checked for this chapter. The manual runs used the SUMO or recorded-video mode and the placeholder clips, not a real junction. No usability study was carried out.

**Functional Testing 1: Operator commands, edge report and dashboard screens**

Objective: To ensure that the edge report has the content the dashboard needs, that operator commands are applied once and relayed through the server, and that the dashboard shows the control state correctly.

Table [id=ft_1]: Functional tests of the edge report, operator commands and dashboard screens
| No. | Test Case | Attribute and value | Expected Result | Actual Result | Result |
|---|---|---|---|---|---|
| 1 | Edge report content (Automated, test_edge_report_shape) | One edge step with a fake perception | Mode shadow, control ai, four lane signal states, a decision for one of four approaches | As expected | Pass |
| 2 | Operator commands applied once (Automated, test_edge_applies_operator_commands_once) | Commands force lane 2, all_red, auto, each repeated 6 times | Lane 2 green; then all red; then control ai and a green appears; repeats do not restart the command | As expected | Pass |
| 3 | Server relays override, all-red, release (Automated, test_server_relays_override_and_streams_edge_state) | POST /override lane_3 20 s; /override/all-red; /override/release | Override reply mentions the edge; the next edge report returns a force command for lane 3; then all_red and auto commands | As expected | Pass |
| 4 | Edge state streamed and frame served (Automated, same test) | GET /intersections, /edge/{id}/frame/lane_0, live message, GET /signal | Edge online with mode and frame list; image/jpeg frame; queue 4.0 in lane 0 metrics; /signal answers 200 | As expected | Pass |
| 5 | All-red rejected with no edge (Automated, test_all_red_rejected_when_edge_offline) | POST /override/all-red with no edge report | HTTP 409 | HTTP 409 | Pass |
| 6 | Home page (Manual (screenshot), dashboard_home.png) | Edge running in SUMO mode | Four intersection cards and three summary cards; Faizabad shows Autonomous | As expected; the other three cards are static demo entries and do not reflect real systems | Pass |
| 7 | Prioritize North (Manual (screenshot), detail_override.png) | Click Prioritize North, screenshot about 9 s later | Badge Manual override; only North green; other three red; twin agrees | As expected | Pass |
| 8 | Engage All-Red (Manual (screenshot), detail_allred.png) | Click Engage All-Red, screenshot about 7 s later | Badge All-red hold; all four phases red | As expected | Pass |
| 9 | Edge offline (Manual (screenshot), detail_edge_offline.png) | Stop all edge processes, wait over 5 s | Badge Edge controller offline; banner with the start command; All-Red and Resume disabled | As expected | Pass |
| 10 | Shadow mode view (Manual (screenshot), detail_shadow.png) | Edge on four clips with YOLOv8n | Banner Shadow mode; annotated frames with vehicle and stopped counts; decision panel | As expected | Pass |
| 11 | Remaining time under override (Manual (screenshot), detail_override.png) | 30 s override | Phase list shows time left of the override | Shows the maximum-green bound (about 55 s), not the override length | Fail (known, not fixed) |

Ten of the eleven rows passed. Rows 1 to 5 are repeatable automated evidence. Rows 6 to 10 rest on single manual runs and are not repeatable by the test suite. Row 11 is a real defect in the display: the remaining-time field is computed from the maximum green. It does not affect the control of the signals. The capture notes also record that a tile could show a zero count for one tick when the looping clip wrapped; the edge code was changed afterwards and a regression test now covers it (Unit Testing 3, row 10), but the screenshots were not retaken after that change. [PENDING: re-run the shadow-mode manual check after the loop fix]

## 5.3 Business Rules Testing

The decision-table technique is used to test business rules. Conditions are the inputs and actions are the outputs; a table lists every combination of conditions, rules that give the same action are combined, and one test case is written for every remaining rule. This is done for the signal safety layer, because its rules (BR-01 to BR-07 in Chapter 2) decide when a light may change and are the main safety property of the system. The full tables, the reduced table and the six test cases are in Appendix E.

Table @tbl:bt_summary summarises the result. There are five conditions (C1 a different approach is requested, C2 minimum green elapsed, C3 operator pre-emption active, C4 all-red hold active, C5 maximum green reached with a queue elsewhere), 32 combinations and 14 that cannot occur. The remaining 18 reduce to six rules, each with one test.

Table [id=bt_summary]: Summary decision table of the safety layer (reduced rules)
| Rule | Conditions that hold | Action | Test | Result |
|---|---|---|---|---|
| R1 | All-red hold active (C4) | Yellow, then all-red held until release | test_rule_1 | Passed |
| R2 | Different approach requested with pre-emption (C1, C3) | Yellow, all-red, then the pre-empted approach, minimum green skipped | test_rule_2 | Passed |
| R3 | Different approach requested, minimum green elapsed, no pre-emption (C1, C2) | Yellow, all-red, then the requested approach | test_rule_3 | Passed |
| R4 | Different approach requested, minimum green not elapsed (C1 only) | Keep green until 10 s | test_rule_4 | Passed |
| R5 | Nothing requested, maximum green reached, another approach has a queue (C2, C5) | Hand over to the longest-waiting approach with a queue | test_rule_5 | Passed |
| R6 | Nothing requested, or nobody waits at maximum green | Keep green | test_rule_6 | Passed |

All six cases passed. The three supporting tests listed in Appendix E (values 10, 60, 3 and 1 s, exclusion of C3 and C4, and the random conflict test of Table @tbl:ut_executor) also passed.

## 5.4 Integration Testing

The four tests in `test_integration.py` each cross a module boundary between the two team members. Three scenarios are described, and the lead of each module is taken from the work split of Chapter 1.

**Integration Testing 1: Video detection to traffic state to policy and safety layer**

Testing Objective: To ensure that detections from M1 (lead Muhammad Laraib Afridi) become lane state in M2 (lead Habibullah Khan Tareen), that the policy in M5 (lead Habibullah Khan Tareen) reacts to that state, and that the safety layer shows only legal lights. Case 2 also runs the real YOLOv8n detector on a recorded clip.

Table [id=it_1]: Integration scenario 1, detection to lights
| No. | Test case/Test script | Attribute and value | Expected result | Actual result | Result |
|---|---|---|---|---|---|
| 1 | Detections to lights (test_detections_flow_through_lane_state_policy_and_safety_layer) | Nine boxes: eight stacked in lane 2, one in lane 0; executor 12 s into green on approach 0 | Lane 2 count 8, lane 0 count 1; rule-based policy chooses approach 2; at most one non-red light; green on approach 2 after the clearance | Lane 2 count 8 with queue 2, lane 0 count 1; choice 2; lights Y, Y, Y, all red, then green on 2 | Pass |
| 2 | Real YOLO on a clip frame (test_real_yolo_on_a_recorded_clip_produces_a_valid_snapshot) | Frame 120 of road_north.mp4 (1920x1080 placeholder clip), yolov8n.pt | At least one detection; lane count equals detections; density between 0 and 1 | 15 detections (car, motorcycle, truck); count 15, density 0.75, queue 1 | Pass |

**Integration Testing 2: Dashboard and API to server to edge controller to safety layer**

Testing Objective: To ensure that an operator command sent to the server (M7, shared by both members) reaches the edge controller (M6, Habibullah Khan Tareen), is executed by the safety layer (M5), and is released again. The dashboard calls these same endpoints; the test calls them directly, so the browser is not part of it.

Table [id=it_2]: Integration scenario 2, force green then release
| No. | Test case/Test script | Attribute and value | Expected result | Actual result | Result |
|---|---|---|---|---|---|
| 1 | Edge registers (test_dashboard_override_reaches_the_signal_through_server_and_edge) | Edge reports to the in-process server for 3 ticks | GET /intersections shows the edge online | Online | Pass |
| 2 | Force green | POST /override lane_2, 30 s | HTTP 200 | HTTP 200, reply states the command goes via the edge | Pass |
| 3 | Command executed | 12 further ticks | Control state override; yellow, all-red, then green on lane 2; never two non-red | First tick still green on 0, then yellow for 3 ticks, all red, then green on 2 for the rest | Pass |
| 4 | Release | POST /override/release, 3 ticks | HTTP 200; control state ai; live message shows ai | HTTP 200; ai; ai | Pass |

**Integration Testing 3: Server unreachable while the edge keeps controlling**

Testing Objective: To ensure that the edge controller (M6) does not depend on the central server (M7): with nothing listening at the server address the junction must keep cycling.

Table [id=it_3]: Integration scenario 3, server unreachable
| No. | Test case/Test script | Attribute and value | Expected result | Actual result | Result |
|---|---|---|---|---|---|
| 1 | Edge without server (test_edge_keeps_controlling_when_the_server_is_unreachable) | Server address http://127.0.0.1:9; 40 edge ticks; queue only on approach 0; fixed-time policy 10 s | Every report returns no command; client marked offline | No command on any tick; client offline | Pass |
| 2 | Control continues | Same run | At least two different approaches hold green; at least 8 decisions | Both conditions held (assertions passed) | Pass |

**Interpretation of results**

The evidence shows that the modules work together as designed. Detections flow to lane state, policy and lights without a conflicting light (scenario 1); an operator command travels from the server API to the signal and back to autonomous control (scenario 2); and the edge keeps cycling when the server cannot be reached (scenario 3). The safety layer passed every case of its decision table, a 20,000-step random test, and the pre-emption and hold cases, so the timing rules (10 s, 60 s, 3 s, 1 s) and the one-non-red-light rule hold in software. The simulated serial port tests show that the PC-side protocol is consistent with itself.

The evidence does not show that the detections are correct: the real YOLO test checks that counts are consistent, not that 15 is the true number of vehicles, and the clip is placeholder footage. It does not show how the system performs at a real junction; the only performance evidence is the SUMO simulation of Chapter 4. It says nothing about the Arduino board or firmware, which remain Planned (FYP-II), about the dashboard code beyond the manual screenshots, or about the RL model loading. One display defect (remaining time under override) was found and left unfixed.
