# Appendix C

## Design Models

This appendix holds the models not shown in Chapter 3. All of them are (Implemented).

## Activity Diagram

The edge decision loop is described with the sequence diagram in Chapter 3 (@fig:seq_decision); other activities, such as showing a status page, are trivial and not modelled.

## Class Diagram

@fig:class_b adds the perception and training classes to @fig:class_a. `VideoPerception` owns four `FrameSource` objects and uses `VehicleDetector`; `SumoPerception` owns one `SumoSim`, which uses a `DemandProfile`; `TrafficSignalEnv` owns a `PhaseExecutor` and creates one `SumoSim` per episode.

Figure [id=class_b] file=diagrams/fig_class_diagram_b.png width=12: Class diagram: perception classes, SUMO simulation and the training environment

## Sequence Diagram

@fig:seq_override shows an operator forcing a green on one approach (message numbers as printed).

Figure [id=seq_override] file=diagrams/fig_sequence_override.png width=12: Sequence diagram of an operator override (force green) from the dashboard to the signal output

1. (1 to 3) The dashboard sends `POST /override` with the operator's sign-in token; the server checks the operator role, the lane pattern and a duration of 10 to 120 s.
2. (3 to 6) If the edge is online, `AppState.issue()` stores a `force` command with a new id and expiry and the server writes an `override_force` event, with the user name, to the traffic log; the edge receives the command in the reply to its next report (nothing is pushed).
3. (7 to 11) `_apply_command()` sets `control` to `override` and calls `preempt(lane)`; `PhaseExecutor` skips the minimum green but not yellow (3 s) and all-red (1 s), then grants the green.
4. (12 and 13) Reports carry `control = override`; the dashboard shows the badge.
5. (14 to 20) The override ends at its expiry (`_resume_ai()` calls `release()`) or on resume (command `auto`); the policy decides again within five seconds.

An all-red hold uses the type `all_red`; the server refuses it with HTTP 409 if the edge is offline.

## Behavioral State Machine Diagram

The only state machine in the final system is `PhaseExecutor`, shown in Chapter 3 (@fig:state_phase) with its guards explained in Section 3.4.1. The Arduino firmware state machine of the 60 % report is not repeated because the Arduino is (Out of scope).

## Data Flow Diagram

@tbl:dfd_table lists the processes and stores of @fig:dfd0, @fig:dfd1 and @fig:dfd2; the data stores are only those that exist.

Table [id=dfd_table]: Processes, data stores and main flows of the data flow diagrams
| Element | Name | Description |
|---|---|---|
| Process 1.0 | Perceive traffic | `VideoPerception` or `SumoPerception`; counts, queues, frames |
| Process 2.0 | Choose approach | Policy turns a `Snapshot` into a requested approach |
| Process 3.0 | Enforce safe phase | Operator commands and timing in `PhaseExecutor`; lights and signal state |
| Processes 3.1 to 3.4 | Level 2 of 3.0 | Apply command; register request; `tick`; `lights()` and `signal_state()` |
| Process 4.0 | Drive signal output | `SimulatedOutput`; lights read back into the report |
| Process 5.0 | Report and relay state | `ServerClient` report; traffic log, dashboard feed, command and lane-region relay |
| Process 6.0 | Train and evaluate | Offline training and evaluation in SUMO |
| Store D1 | RL model file | `models/rl_model.zip` (PPO) or `rl_dqn.zip`; written by 6.0, read by 2.0 |
| Store D2 | Demand profiles | `data/demand_profiles.json` or code defaults; read by 1.0 and 6.0 |
| Store D3 | Results files | `results/`; written by 6.0 |
| Store D4 | Traffic log (SQLite) | `data/signal_iq.db`: samples, decisions, events; written and read by 5.0. Latest report and frames stay in memory |
| Other server files | Users, settings, lanes | `data/users.json`, `settings.json`, `lane_regions.json`; read and written by 5.0, not drawn in the DFDs |
| Main flows | counts, queues; request; lights; status; command | 1.0 to 2.0 and 3.0; 2.0 to 3.0; 3.0 to 4.0 (and SUMO via 1.0); 1.0 to 4.0 to 5.0; 5.0 to 3.0 in the report reply |
