# Appendix A

## Context Diagram

@fig:context shows Signal-IQ as one block with its six external entities. The block contains the edge node, which perceives, decides and shows the lights, and the central server, which relays state and operator commands.

Figure [id=context] file=diagrams/fig_context.png width=8: Context diagram of Signal-IQ

Cameras or recorded footage supply frames for four approaches; the SUMO simulator supplies counts and stopped vehicles and receives light states through TraCI; the Arduino controller (Planned (FYP-II)) receives the command L,GRRR each second and returns a status read-back; the developer sends train and evaluate commands and receives the model and result files; the dashboard receives live state and annotated frames and returns override commands; the operator views the state and uses the controls. There is no data store, because all state is in memory.

## User Classes and Characteristics

@tbl:users_a adds the expected skill and use of each class described in Section 2.1.

Table [id=users_a]: User classes and characteristics
| User class | Skill, frequency and notes |
|---|---|
| Traffic operator | Supervises junctions from the dashboard; needs no programming skill; watches continuously but acts only occasionally; must understand that shadow mode only shows decisions. No login, so the role is defined only by who can open the dashboard |
| Developer / trainer | Technically skilled; prepares footage and profiles, trains and evaluates the agent and starts the edge runner from the command line; at present the two project members |
| Camera / video source | An input, not a person: camera, network stream or recorded clip, read-only. Demonstration clips come from other junctions than the one simulated, so they show detection and decisions but not the effect of control |
| RL agent | Receives a 20-number observation every 5 s and returns one of four requests; every request passes through the safety layer |
| Arduino signal controller | (Planned (FYP-II)) Applies its own safety rules, drives the LEDs and reports what it shows; acts on a fixed cycle if the PC goes silent |

## Use case Diagram

The use case diagram is @fig:usecase (Section 2.4) and the use cases are summarised in @tbl:uc_summary. UC-02 is specified in @tbl:uc02, because it is the only use case in which a person changes the lights and it carries the safety behaviour.

Table [id=uc02]: Use case specification UC-02: Force green on an approach, with safe clearance
| Item | Description |
|---|---|
| Actor and precondition | Traffic operator; the edge controller is online and the intersection is selected |
| Main flow | 1. The operator presses Prioritize for an approach. 2. The dashboard sends a force request of 30 s. 3. The server validates it, stores a command with a new identifier and answers success. 4. The edge receives the command in the reply to its next report and applies it once. 5. The safety layer ends the current green with 3 s of yellow and 1 s of all-red, then gives green to the chosen approach; the badge shows Manual override. 6. After 30 s the edge returns to AI control |
| Alternative flows | A1. The approach already has green: it keeps it. A2. A hold is active: the request replaces it. A3. No edge is online: the request acts on the standalone cycle. A4. The server rejects the request: a red notice shows the message |
| Postcondition, rules, status | Exactly one approach is green after the clearance; the AI decides again when the duration ends. BR-05, BR-06, BR-07, BR-11. (Implemented) |

## Mockup-Based Requirement Analysis

The three screens were captured from the implemented dashboard. Each element-level requirement FRM1.x to FRM3.x was derived from a visible element and checked against the page source; the last column gives the feature-level requirement of Section 2.6 (@tbl:fr).

## Mockup M1 – Dashboard Home

@fig:m1 shows the product title, three summary cards and four intersection cards. Only the first card is driven by the edge report; the others show fixed demonstration states.

Figure [id=m1] file=screenshots/dashboard_home.png width=8: Mockup M1: Dashboard Home

### Functional Requirements Derived from Mockup M1 – Dashboard Home

Table [id=a_fr_m1]: Functional requirements derived from Mockup M1
| Feature (derived from UI) | Functional Requirement (FR-ID: Statement) | Maps to; rules |
|---|---|---|
| Title | FRM1.1: The system shall show the name Signal-IQ and the subtitle Autonomous Traffic Intelligence Platform. (Implemented) | Presentation only |
| Summary cards | FRM1.2: The system shall show average wait, network throughput and server uptime. (Implemented) | FR1.1. Throughput 0 in shadow mode |
| Intersection cards | FRM1.3: The system shall show per intersection the name, location, roads and cameras, and open the detail screen on selection. (Partially implemented: static list; only int-001 is live) | FR1.2 |
| Status badges | FRM1.4: The system shall show Autonomous, Manual Override or System Offline with a coloured dot. (Implemented) | FR1.2. BR-08. Other three badges are fixed demonstration values |

## Mockup M2 – Intersection Detail

@fig:m2 shows the upper part of the detail screen during a closed-loop SUMO run. In simulation the tiles show bar charts; in shadow mode they show YOLO-annotated frames, and with no edge the recorded clips.

Figure [id=m2] file=screenshots/detail_simulation_top.png width=9: Mockup M2: Intersection Detail during a closed-loop SUMO run

### Functional Requirements Derived from Mockup M2 – Intersection Detail

Table [id=a_fr_m2]: Functional requirements derived from Mockup M2
| Feature (derived from UI) | Functional Requirement (FR-ID: Statement) | Maps to; rules |
|---|---|---|
| Header, control badge | FRM2.1: The system shall show the name, location, a Back button and a badge with the control state and, under AI, the policy name. (Implemented) | FR2.1. BR-15 |
| Mode banner | FRM2.2: The system shall show the mode, whether decisions are applied, and the input, output and local time. (Implemented) | FR2.1. BR-12 |
| Approach tiles | FRM2.3: The system shall show per approach a source badge, the vehicles, the stopped vehicles and the wait. (Implemented) | FR2.2 |
| Edge Decision panel, refresh | FRM2.4: The system shall show the controller, the latest decision with its age and the decision count, updated once per second. (Implemented) | FR2.3. BR-10 |
| Digital twin | FRM2.5: The system shall draw the junction with a stop bar per approach in its signal colour. (Partially implemented: vehicle markers are an animation, not counts) | FR2.4 |
| Arduino read-back | FRM2.6: The system shall show the board's connection, lights and flags. (Planned (FYP-II)) | FR2.5. BR-17. Not visible: output is simulated |

## Mockup M3 – Signal Controls

@fig:m3 shows the lower part of the screen: the Current Signal Phases list and the Signal Preemption Controls. The AI had control, so Resume AI Control is dimmed.

Figure [id=m3] file=screenshots/detail_simulation_bottom.png width=9: Mockup M3: Signal phases and preemption controls

### Functional Requirements Derived from Mockup M3 – Signal Controls

Table [id=a_fr_m3]: Functional requirements derived from Mockup M3
| Feature (derived from UI) | Functional Requirement (FR-ID: Statement) | Maps to; rules |
|---|---|---|
| Current Signal Phases | FRM3.1: The system shall list the four approaches with a coloured dot and the remaining seconds. (Implemented) | FR3.1 |
| Prioritize buttons | FRM3.2: The system shall provide one button per approach that forces it green for 30 s. (Implemented) | FR3.2. BR-06, BR-07, BR-11 |
| Engage All-Red | FRM3.3: The system shall provide a red button that holds all signals at red, disabled when no edge is online. (Implemented) | FR3.3. BR-07. A manual hold, not emergency-vehicle handling |
| Resume AI Control | FRM3.4: The system shall provide a button that returns control to the policy, dimmed when the AI already has control. (Implemented) | FR3.3 |
| Result notice | FRM3.5: The system shall show the result of each command for 3.5 s. (Implemented) | FR3.3. No operator identification or confirmation (Future work, FR3.4) |

## Event-Response Tables

The main event-response table is @tbl:event_response in Section 2.6. @tbl:er_arduino lists the events of the Arduino controller, which is Planned (FYP-II) because the firmware has not run on a board.

Table [id=er_arduino]: Event-response table of the Arduino controller (Planned (FYP-II))
| Event | System state | Response |
|---|---|---|
| Power-up or reset | No command yet | Start the fixed cycle and report flag F until the first valid command |
| Valid command L,GRRR | Normal or fallback | Leave fallback, aim for the requested lights, send status with flag N |
| Command with more than one non-red letter | Any | Set all lights to red and raise flag X |
| Light asked to leave green; green asked for | Another approach not yet red for 1 s | Show yellow 3 s, then red; grant the new green only after every other approach has been red for 1 s |
| Invalid line | Any | Ignore it; not a heartbeat |
| No valid command for 5 s | Normal | Enter fallback: fixed cycle of 15 s green, 3 s yellow, 1 s all-red per approach; flag F |
| 500 ms since the last status line | Any | Send the status line with the lights actually shown and the flag |
