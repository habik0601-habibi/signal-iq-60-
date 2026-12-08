# Appendix A

## Context Diagram

@fig:context shows Signal-IQ as one block with its external entities. The block contains two parts:

- the edge controllers, which perceive, decide and set the lights;
- the central server with its database, which stores history and relays state and operator commands.

Figure [id=context] file=diagrams/fig_context.png width=8: Context diagram of Signal-IQ

The entities and their flows are:

- **Cameras or recorded footage** supply frames for four approaches.
- **The SUMO simulator** supplies vehicles, counts and stopped vehicles, and receives light states and ambulances through TraCI.
- **The developer** sends train, fine-tune and evaluate commands, and receives the model and result files.
- **Users** (viewer, operator, administrator) sign in on the dashboard. They receive live state, annotated frames, analytics and exports, and return commands, lane regions and settings according to their role.

## User Classes and Characteristics

@tbl:users_a adds the expected skill and frequency of use for each class described in Section 2.1.

Table [id=users_a]: User classes and characteristics
| User class | Skill, frequency and notes |
|---|---|
| Viewer | Needs no technical skill. Watches the dashboard, analytics and exports; cannot change anything |
| Traffic operator | Needs no programming skill. Watches continuously but acts only occasionally (override, all-red, emergency, lanes). Must understand that decisions on recorded footage are only shown |
| Administrator | Manages accounts and alert thresholds a few times a month. In the prototype, one of the team members |
| Developer / trainer | Technically skilled. Prepares footage and profiles, trains and evaluates the agents and the detector, and starts the processes; at present the two project members |
| Camera / video source | An input, not a person: camera, network stream or recorded clip, read-only. The demonstration clips come from different roads, so they show detection and decisions but not the effect of control |
| RL agent | Receives a 20-number observation every 5 s and returns one of four requests. Every request passes through the safety layer |

## Use case Diagram

The use case diagram is @fig:usecase (Section 2.4), and @tbl:uc_summary summarises the use cases. @tbl:uc02 specifies UC-02, because it is the main use case in which a person changes the lights and it carries the safety behaviour.

Table [id=uc02]: Use case specification UC-02: Force green on an approach, with safe clearance
| Item | Description |
|---|---|
| Actor and precondition | Traffic operator, signed in with the operator or administrator role; the edge controller is online and the junction is selected |
| Main flow | 1. The operator presses Prioritize for an approach. 2. The dashboard sends a force request of 30 s with the user's token. 3. The server checks the role and the input, stores a command with a new identifier, logs an event with the user's name and answers success. 4. The edge receives the command in the reply to its next report and applies it once. 5. The safety layer ends the current green with 3 s of yellow and 1 s of all-red, then gives green to the chosen approach; the badge shows Manual Override. 6. After 30 s the edge returns to AI control |
| Alternative flows | A1. The approach already has green: it keeps it. A2. A hold or an emergency is active: the higher priority wins (all-red, then emergency, then force). A3. No edge is online: HTTP 409 and a red notice. A4. The user has the viewer role: the buttons are hidden and the server answers HTTP 403 |
| Postcondition, rules, status | Exactly one approach is green after the clearance; the AI decides again when the duration ends. BR-05, BR-06, BR-07, BR-11, BR-19. (Implemented) |

## Mockup-Based Requirement Analysis

The three screens were captured from the implemented dashboard. Each element-level requirement (FRM1.x to FRM3.x) was derived from a visible element and checked against the page source. The last column gives the feature-level requirement of Section 2.6 (@tbl:fr).

## Mockup M1 – Dashboard Home

M1 is the home screen of @fig:ui_home (Section 4.5.1). It shows the product title, three summary cards and one card per junction. Junctions with a reporting edge controller are marked "edge connected"; the others are static demonstration entries.

### Functional Requirements Derived from Mockup M1 – Dashboard Home

Table [id=a_fr_m1]: Functional requirements derived from Mockup M1
| Feature (derived from UI) | Functional Requirement (FR-ID: Statement) | Maps to; rules |
|---|---|---|
| Top bar | FRM1.1: The system shall show the pages Intersections, Live junction, Analytics & reports and Settings, the user's name and role, and Sign out. (Implemented) | FR1.3. BR-19 |
| Summary cards | FRM1.2: The system shall show the average wait over the live junctions, the network throughput and the server uptime. (Implemented) | FR1.1 |
| Junction cards | FRM1.3: The system shall show per junction the name, location, roads, cameras and active alerts, and open the detail screen on selection. (Implemented) | FR1.2, FR2.4 |
| Status badges | FRM1.4: The system shall show Autonomous, Manual Override or System Offline, and whether an edge is connected. (Implemented) | FR1.2. BR-08 |

## Mockup M2 – Intersection Detail

@fig:m2 shows the detail screen during a closed-loop SUMO run, signed in as an operator. In simulation the tiles show detection-zone bars; on recorded footage they show annotated frames.

Figure [id=m2] file=screenshots/final_detail.png width=11: Mockup M2: Intersection Detail during a closed-loop SUMO run

### Functional Requirements Derived from Mockup M2 – Intersection Detail

Table [id=a_fr_m2]: Functional requirements derived from Mockup M2
| Feature (derived from UI) | Functional Requirement (FR-ID: Statement) | Maps to; rules |
|---|---|---|
| Header, badge, banner | FRM2.1: The system shall show the name, a Back button, a badge with the control state and policy, and a banner with mode, input, output and local time. (Implemented) | FR2.1. BR-12 |
| Approach tiles | FRM2.2: The system shall show per approach the vehicles, stopped vehicles, wait, a density label and a trend arrow. (Implemented) | FR2.2. BR-20 |
| Edge Decision panel | FRM2.3: The system shall show the controller, the latest decision with its age, the decision count and the model file with its checksum. (Implemented) | FR2.3. BR-10 |
| Digital twin | FRM2.4: The system shall draw the junction with a stop bar per approach in its signal colour. (Partially implemented: vehicle markers are an animation, not counts) | FR2.5 |
| Signal phases, preemption controls | FRM2.5: The system shall list the lights with remaining time and offer Prioritize, All-Red and Resume AI to operators only. (Implemented) | FR3.1 to FR3.3. BR-06, BR-07, BR-19 |
| Emergency, events | FRM2.6: The system shall let an operator give an approach emergency priority, and list recent events with the user who caused them. (Implemented) | FR3.4, FR2.4. BR-17 |

## Mockup M3 – Live Junction

M3 is the Live junction page of @fig:ui_live_sim (simulated traffic), @fig:ui_live_footage (recorded footage) and @fig:ui_lanes (lane editor), described in Sections 4.5.2 and 4.5.3.

### Functional Requirements Derived from Mockup M3 – Live Junction

Table [id=a_fr_m3]: Functional requirements derived from Mockup M3
| Feature (derived from UI) | Functional Requirement (FR-ID: Statement) | Maps to; rules |
|---|---|---|
| Tabs and junction choice | FRM3.1: The system shall offer a Simulated traffic and a Real junction footage tab, and a choice of the simulated junction. (Implemented) | FR2.6, FR2.8 |
| Bird's-eye view | FRM3.2: The system shall draw every vehicle near the simulated junction by type, the signal heads with countdowns and the camera zones, with left-hand traffic. (Implemented) | FR2.6 |
| Send ambulance | FRM3.3: The system shall let an operator send an ambulance from a chosen approach and show its progress until it clears. (Implemented) | FR2.7. BR-17 |
| Camera views | FRM3.4: The system shall show four annotated camera frames with the vehicles, stopped vehicles and counts per lane, and state that decisions are not applied. (Implemented) | FR2.8. BR-12, BR-21 |
| Lane editor | FRM3.5: The system shall let an operator click up to four lane polygons on a still frame, with Undo, Remove and Save, and show when the edge has applied them. (Implemented) | FR2.8. BR-21 |
| Side panel | FRM3.6: The system shall show the controller and last decision, a table of queues and waits per approach, and recent events. (Implemented) | FR2.3, FR2.4 |

## Event-Response Tables

The event-response table is @tbl:event_response in Section 2.6. The Arduino controller's events were listed in the 60 % report; that controller is now (Out of scope), so they are not repeated here.
