# Appendix C

## Design Models

This appendix holds the design models that are not shown in Chapter 3, together with the tables that explain them. The models of Chapter 3 are the edge decision loop, the core class diagram, the decision-cycle sequence diagram, the `PhaseExecutor` state machine and the three data flow diagrams. Here the remaining class diagrams, the operator override sequence, the Arduino state machine, the transition tables and the data flow diagram element table are given. The Arduino controller is (Planned (FYP-II)); everything else described in this appendix is (Implemented) unless stated.

## Activity Diagram

The only activity diagram needed for the core workflow is the edge decision loop of @fig:act_decision in Chapter 3. Other activities in the system, such as showing a status page, are trivial and are not modelled. @tbl:act_steps ties each step of that loop to the code that performs it, so that the diagram can be checked against the implementation.

Table [id=act_steps]: Steps of the edge decision loop and the code that performs them
| Step | Action | Code | Condition or note |
|---|---|---|---|
| 1 | Observe counts and queues | `perception.observe()` | Always |
| 2 | Apply the pending operator command | `EdgeController._apply_command()` | Each command id is applied once; an expired forced green calls `_resume_ai()` |
| 3 | Keep the forced approach requested | `executor.request(override_lane)` | Only when `control` is `override` |
| 4 | Take a policy decision | Build `Snapshot`; `policy.select()`; `executor.request()`; record `decision` | Only when `control` is `ai` and the tick number is a multiple of five |
| 5 | Advance the safety layer | `executor.tick(1.0, queues)` | Every tick; under `all_red` neither step 3 nor step 4 runs |
| 6 | Show the lights | `output.apply(lights)` | Every tick |
| 7 | Advance perception | `perception.advance(lights)` | SUMO takes one step; video does nothing |
| 8 | Report | `_report()` then `ServerClient.report()` | If the server is down the report is skipped and retried after five seconds |
| 9 | Wait for the next second | `time.sleep()` until the next tick time | The loop never stops because of the server |

## Class Diagram

Chapter 3 shows the edge-node classes. @fig:class_b adds the perception classes and the training environment. `Perception` is abstract. `VideoPerception` owns four `FrameSource` objects and uses `VehicleDetector`. `SumoPerception` owns one `SumoSim`. `TrafficSignalEnv` owns a `PhaseExecutor` (drawn as a placeholder box) and creates one `SumoSim` per episode, and `SumoSim` uses a `DemandProfile` to write its traffic flows.

Figure [id=class_b] file=diagrams/fig_class_diagram_b.png width=15: Class diagram B: perception classes, SUMO simulation and the training environment

@fig:class_c shows the server state and the first-term (FYP-I) path. The grey classes belong to the legacy pipeline used by `/analyze` and by the standalone demonstration cycle. `AppState` owns the detector, the rule-based `SignalController` and the `SignalPhaseManager`, and holds the edge reports, commands and frames of the connected intersections. `ActuatedPolicy` (drawn as a placeholder box) uses the scoring method `_compute_priorities()` of `SignalController`, which is why the rule-based policy and the first-term controller share the same priority formula.

Figure [id=class_c] file=diagrams/fig_class_diagram_c.png width=15: Class diagram C: server state and the first-term (FYP-I) analysis classes

@tbl:class_resp lists the responsibility and the main collaborators of every class drawn in @fig:class_b and @fig:class_c. The classes of Chapter 3 (@fig:class_a) are described in Section 3.2.

Table [id=class_resp]: Responsibilities and collaborators of the classes in the class diagrams B and C
| Class | Responsibility | Collaborators |
|---|---|---|
| `Perception` | Abstract source of per-approach counts and queues; defines `observe`, `advance`, `lane_metrics`, `frames` and `close` | `EdgeController`; `VideoPerception`; `SumoPerception` |
| `VideoPerception` | Counts vehicles and stopped vehicles on four feeds (mode `shadow`); two detections about 0.3 s apart per feed; builds annotated frames | `FrameSource`; `VehicleDetector`; `count_stopped` |
| `FrameSource` | Opens a camera index, a network address or a video file; files are played in real time and looped; returns frames | `VideoPerception`; OpenCV |
| `VehicleDetector` | Runs YOLOv8 on a frame and returns `bbox`, `confidence` and `class_name` for vehicle classes only (confidence 0.40, IoU 0.45) | `VideoPerception`; `AppState`; Ultralytics |
| `SumoPerception` | Reads counts and stopped vehicles from the SUMO detection zones (mode `simulation`); steps SUMO with the chosen lights; supplies ground-truth wait | `SumoSim`; `DemandProfile` |
| `SumoSim` | Writes the route file from a profile, starts SUMO, sets the light state each second, and returns counts, queues, halting vehicles, per-approach metrics and a trip summary | `DemandProfile`; `PhaseExecutor` (warm-up); SUMO |
| `DemandProfile` | Holds the arrival rate per approach and the clock window of one period; draws a clock time inside the window | `SumoSim`; `TrafficSignalEnv`; profile file |
| `TrafficSignalEnv` | Gymnasium environment: resets an episode, adds detection noise, sends the requested approach to `PhaseExecutor`, advances SUMO and computes the reward | `PhaseExecutor`; `SumoSim`; `DemandProfile`; `Snapshot` |
| `LaneMapper` | Assigns detections to lane polygons (equal vertical strips by default) by the centre of the box | `VehicleDetector`; `StateExtractor` |
| `StateExtractor` | Computes `count`, `density` and `queue_length` for each lane from lane detections | `LaneMapper`; `SignalController` |
| `SignalController` | First-term rule-based controller: weighted priority (0.4, 0.4, 0.2) turned into green times between 10 s and 60 s; its scoring method is reused by `ActuatedPolicy` | `StateExtractor`; `SignalPhaseManager`; `AppState` |
| `SignalPhaseManager` | First-term phase cycle with per-lane green times and `force_green`; used by the server only when no edge node is online | `SignalController`; `AppState` |
| `AppState` | Singleton holding the detector, the legacy controller objects, the latest edge report, last seen time, command, frames and WebSocket clients; `edge_online()` and `issue()` | FastAPI routes; `VehicleDetector`; `SignalController`; `SignalPhaseManager` |

## Sequence Diagram

@fig:seq_decision in Chapter 3 shows the automatic decision cycle. @fig:seq_override shows the second core workflow: an operator forcing a green on one approach. It involves the operator, the dashboard, the central server, the edge controller, `PhaseExecutor` and the signal output.

Figure [id=seq_override] file=diagrams/fig_sequence_override.png width=16: Sequence diagram of an operator override (force green) from the dashboard to the signal output

The sequence proceeds as follows; the numbers in brackets are the message numbers printed in the figure.

1. (Messages 1 and 2.) The operator chooses an approach on the intersection page of the dashboard. The page calls `overrideLane(laneId, duration)` in `api/client.ts`, which sends `POST /override` with `lane_id` and `duration`.
2. (Message 2 to 3.) The server validates the body with the `OverrideRequest` model: the lane identifier must match `lane_<number>` and the duration must be between 10 and 120 seconds.
3. (Messages 3 and 4.) If the edge node is online, the server calls `AppState.issue()`. This creates a command with a new sequence `id`, the type `force`, the lane, the duration and an expiry time, and stores it. The server answers the dashboard immediately with a success message saying the command goes via the edge. If the edge is offline, the server only switches its standalone demonstration cycle; no real signal is affected.
4. (Messages 5 and 6.) At its next report, `ServerClient` posts the status to `/edge/report`. The server replies with the stored command. The command is not pushed; the edge fetches it in the reply, within about one report interval.
5. (Messages 7 and 8.) `EdgeController._apply_command()` sees an id it has not applied before. It sets `control` to `override`, remembers the lane and the end time, and calls `executor.preempt(lane)`.
6. (Messages 9 to 11, the loop.) On each following tick the controller keeps requesting the forced approach and calls `executor.tick()`. `PhaseExecutor` skips the minimum green but not the clearance: the current green goes to yellow for 3 s, then to all-red for 1 s, and then the forced approach receives green. The lights go to the signal output every second.
7. (Messages 12 and 13.) The next reports carry `control = override` and the new signal state. The server forwards them over the WebSocket, and the dashboard shows the override badge and the new lights.
8. (Messages 14 to 20.) The override ends in one of two ways. When the end time is reached, the edge calls `_resume_ai()`, which calls `executor.release()`. Or the operator presses resume: the dashboard posts `/override/release`, the server issues a command of type `auto`, and the edge applies it in the same way. Control returns to the policy, whose next decision falls on the next multiple of five seconds.

An all-red hold follows the same path with the command type `all_red` and `executor.hold_all_red()`; the server refuses it with HTTP status 409 if the edge is offline. Because every override request ends in `PhaseExecutor`, an operator command can never produce conflicting greens or skip the clearance intervals.

## Behavioral State Machine Diagram

The `PhaseExecutor` state machine is in Chapter 3 (@fig:state_phase). @tbl:transitions lists every transition with the exact guard used in the code. The values are the configuration values: minimum green 10 s, maximum green 60 s, yellow 3 s and all-red 1 s.

Table [id=transitions]: Transitions of the PhaseExecutor state machine
| From | Event and guard | To |
|---|---|---|
| Start | `reset(start_approach)` | GREEN, holder is the start approach, timers zero |
| GREEN | `tick`: a different approach is requested and the green has run at least 10 s | YELLOW |
| GREEN | `tick`: `preempt(approach)` was called for a different approach (no minimum green) | YELLOW |
| GREEN | `tick`: `hold_all_red()` was called | YELLOW |
| GREEN | `tick`: green has run 60 s, no different approach requested, and another approach has a queue (the one waiting longest is chosen) | YELLOW |
| GREEN | `tick`: green has run 60 s and no other approach has a queue | GREEN (continues) |
| GREEN | `request(holder)` | GREEN (pending switch cancelled) |
| YELLOW | `tick`: 3 s in yellow | ALL_RED |
| ALL_RED | `tick`: 1 s in all-red and no hold active | GREEN for the target; if none, the longest-waiting approach with a queue; if none, the previous holder |
| ALL_RED | `hold_all_red()` active | ALL_RED (stays) |
| ALL_RED (hold) | `release()` then `tick` after 1 s in all-red | GREEN |

The Arduino firmware has its own small state machine, shown in @fig:state_arduino. It is (Planned (FYP-II)): the sketch is written but has not been compiled or run on a board. The figure has two parts that run together in the sketch. The first is the mode of the whole board: Fallback, Normal and Fault. The board starts in Fallback, and Normal is entered when the first valid command arrives. The second part is the colour of each approach: RED, YELLOW and GREEN. The board never trusts the command blindly. It ends a green by yellow, allows a new green only after all other approaches have been red for 1 s, and shows at most one non-red approach.

Figure [id=state_arduino] file=diagrams/fig_state_arduino.png width=14: State machine of the Arduino signal controller firmware (Planned (FYP-II))

@tbl:fw_transitions lists the transitions of both parts, and the fixed cycle that the board runs in the Fallback mode.

Table [id=fw_transitions]: Transitions of the Arduino firmware (Planned (FYP-II))
| Level | From | Event and guard | To |
|---|---|---|---|
| Board mode | Power-up | `setup()` finishes | Fallback (fixed cycle, status flag F) |
| Board mode | Fallback | Valid line `L,xxxx` with at most one non-red approach | Normal (flag N) |
| Board mode | Fallback or Normal | Valid line with more than one non-red approach | Fault (flag X); every desired light becomes red |
| Board mode | Fault | Next valid line with at most one non-red approach | Normal |
| Board mode | Normal or Fault | No valid line for 5000 ms (watchdog) | Fallback; the fixed cycle restarts |
| Approach | RED | Desired GREEN, and every other approach red for at least 1000 ms | GREEN (at most one green granted at a time) |
| Approach | GREEN | Desired colour is no longer GREEN | YELLOW |
| Approach | YELLOW | 3000 ms in yellow | RED |
| Fallback cycle | Approach k | 15 s green, then 3 s yellow, then 1 s all-red | Approach k+1 (modulo four) |

## Data Flow Diagram

Chapter 3 gives the three levels of data flow diagram: level 0 (@fig:dfd0), level 1 (@fig:dfd1) and level 2 for process 3.0 (@fig:dfd2). @tbl:dfd_table lists every element and the main flows so that the figures can be read without the code. The data stores are only those that exist: the model file, the demand profile file, the results files and the in-memory server state.

Table [id=dfd_table]: Elements and main flows of the data flow diagrams
| Element | Name | Description |
|---|---|---|
| External entity | Cameras or recorded footage | Source of video frames for the north, east, south and west approaches |
| External entity | SUMO traffic simulator | Provides counts and stopped vehicles; receives light states |
| External entity | Dashboard and operator | Receives live state and frames; sends override, all-red and resume requests |
| External entity | Arduino signal controller (Planned (FYP-II)) | Receives light commands; returns status read-back |
| External entity | Developer or trainer | Starts training and evaluation; receives model and results |
| Process 1.0 | Perceive traffic | `VideoPerception` or `SumoPerception`; produces counts, queues and annotated frames |
| Process 2.0 | Choose approach | Active policy turns a `Snapshot` into a requested approach |
| Process 3.0 | Enforce safe phase | Applies operator commands and enforces timing in `PhaseExecutor`; outputs lights and signal state |
| Process 3.1 | Apply operator command | `_apply_command`: force, all-red or auto, each id once |
| Process 3.2 | Register request | `request`, `preempt`, `hold_all_red`, `release` set the target or hold |
| Process 3.3 | Advance phase clock | `tick`: applies the timing guards for GREEN, YELLOW and ALL_RED |
| Process 3.4 | Produce lights and signal state | `lights()` and `signal_state()` for the output and the report |
| Process 4.0 | Drive signal output | `SimulatedOutput` or `ArduinoOutput` shows the lights; reads back hardware status |
| Process 5.0 | Report and relay state | `ServerClient` posts the edge report; the server stores it, serves the dashboard and returns commands |
| Process 6.0 | Train and evaluate | Offline training, validation and three-way evaluation in SUMO |
| Data store D1 | RL model file | `models/rl_model.zip`; written by 6.0, read by 2.0 |
| Data store D2 | Demand profiles | `data/demand_profiles.json` if present, otherwise default profiles in code; read by 1.0 (SUMO) and 6.0 |
| Data store D3 | Results files | Evaluation and training logs in `results/`; written by 6.0 |
| Data store D4 | Server state (in memory) | Latest report, command and frames per intersection; written and read by 5.0 |
| Flow | counts, queues | 1.0 to 2.0 and 3.0 (queues are also used for the maximum-green hand-over) |
| Flow | requested approach | 2.0 to 3.0 |
| Flow | lights | 3.0 to 4.0, and to the SUMO world through 1.0 |
| Flow | status information | 1.0 (counts, queues, frames), 2.0 (decision), 3.0 (phase, signal state) and 4.0 (read-back) to 5.0 |
| Flow | operator command | 5.0 to 3.0, in the reply to the edge report |
| Flow | live state, frames | 5.0 to the dashboard |
| Flow | override, all-red, resume request | Dashboard to 5.0 |
| Flow | light command and status | 4.0 to the Arduino and back (Planned (FYP-II)) |
| Flow | model, results | 6.0 to D1 and D3, and to the developer |
