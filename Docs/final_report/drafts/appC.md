# Appendix C

## Design Models

This appendix holds the models not shown in Chapter 3. The Arduino controller is (Planned (FYP-II)); everything else is (Implemented).

## Activity Diagram

The edge decision loop is described with the sequence diagram in Chapter 3 (@fig:seq_decision); other activities, such as showing a status page, are trivial and not modelled.

## Class Diagram

@fig:class_b adds the perception and training classes to @fig:class_a. `VideoPerception` owns four `FrameSource` objects and uses `VehicleDetector`; `SumoPerception` owns one `SumoSim`, which uses a `DemandProfile`; `TrafficSignalEnv` owns a `PhaseExecutor` and creates one `SumoSim` per episode.

Figure [id=class_b] file=diagrams/fig_class_diagram_b.png width=15: Class diagram: perception classes, SUMO simulation and the training environment

## Sequence Diagram

@fig:seq_override shows an operator forcing a green on one approach (message numbers as printed).

Figure [id=seq_override] file=diagrams/fig_sequence_override.png width=16: Sequence diagram of an operator override (force green) from the dashboard to the signal output

1. (1 to 3) The dashboard sends `POST /override`; the server validates the lane pattern and a duration of 10 to 120 s.
2. (3 to 6) If the edge is online, `AppState.issue()` stores a `force` command with a new id and expiry; the edge receives it in the reply to its next report (nothing is pushed).
3. (7 to 11) `_apply_command()` sets `control` to `override` and calls `preempt(lane)`; `PhaseExecutor` skips the minimum green but not yellow (3 s) and all-red (1 s), then grants the green.
4. (12 and 13) Reports carry `control = override`; the dashboard shows the badge.
5. (14 to 20) The override ends at its expiry (`_resume_ai()` calls `release()`) or on resume (command `auto`); the policy decides again within five seconds.

An all-red hold uses the type `all_red`; the server refuses it with HTTP 409 if the edge is offline.

## Behavioral State Machine Diagram

The `PhaseExecutor` guards are explained in Section 3.4.1. @fig:state_arduino shows the Arduino firmware (Planned (FYP-II): written, not run on a board): board mode (Fallback, Normal, Fault) and approach colour run together, and @tbl:fw_transitions lists the main transitions.

Figure [id=state_arduino] file=diagrams/fig_state_arduino.png width=14: State machine of the Arduino signal controller firmware (Planned (FYP-II))

Table [id=fw_transitions]: Transitions of the Arduino firmware (Planned (FYP-II))
| Level | From | Event and guard | To |
|---|---|---|---|
| Board mode | Power-up | `setup()` finishes | Fallback (15 s green, 3 s yellow, 1 s all-red per approach) |
| Board mode | Fallback | Valid `L,` line with four light letters, at most one non-red | Normal |
| Board mode | Fallback or Normal | Valid line with more than one non-red | Fault; all lights red |
| Board mode | Normal or Fault | No valid line for 5000 ms (watchdog) | Fallback |
| Approach | RED | Desired GREEN and all others red for 1000 ms | GREEN |
| Approach | GREEN / YELLOW | Desired not GREEN / 3000 ms in yellow | YELLOW / RED |

## Data Flow Diagram

@tbl:dfd_table lists the processes and stores of @fig:dfd0, @fig:dfd1 and @fig:dfd2; the data stores are only those that exist.

Table [id=dfd_table]: Processes, data stores and main flows of the data flow diagrams
| Element | Name | Description |
|---|---|---|
| Process 1.0 | Perceive traffic | `VideoPerception` or `SumoPerception`; counts, queues, frames |
| Process 2.0 | Choose approach | Policy turns a `Snapshot` into a requested approach |
| Process 3.0 | Enforce safe phase | Operator commands and timing in `PhaseExecutor`; lights and signal state |
| Processes 3.1 to 3.4 | Level 2 of 3.0 | Apply command; register request; `tick`; `lights()` and `signal_state()` |
| Process 4.0 | Drive signal output | `SimulatedOutput` or `ArduinoOutput`; hardware read-back |
| Process 5.0 | Report and relay state | `ServerClient` report; server storage, dashboard feed, command relay |
| Process 6.0 | Train and evaluate | Offline training and evaluation in SUMO |
| Store D1 | RL model file | `models/rl_model.zip`; written by 6.0, read by 2.0 |
| Store D2 | Demand profiles | `data/demand_profiles.json` or code defaults; read by 1.0 and 6.0 |
| Store D3 | Results files | `results/`; written by 6.0 |
| Store D4 | Server state (memory) | Latest report, command, frames; written and read by 5.0 |
| Main flows | counts, queues; request; lights; status; command | 1.0 to 2.0 and 3.0; 2.0 to 3.0; 3.0 to 4.0 (and SUMO via 1.0); 1.0 to 4.0 to 5.0; 5.0 to 3.0 in the report reply |
