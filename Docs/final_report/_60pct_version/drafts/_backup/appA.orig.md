# Appendix A

## Context Diagram

Signal-IQ replaces fixed signal timing at a four-way junction with a decision made from camera-measured traffic. @fig:context shows the system as one block and the six external entities it exchanges data with. The system block contains both the edge node, which perceives, decides and shows the lights, and the central server, which relays state and operator commands.

Figure [id=context] file=diagrams/fig_context.png width=13: Context diagram of Signal-IQ

Cameras or recorded footage supply video frames for the north, east, south and west approaches. The SUMO simulator supplies vehicle counts and stopped vehicles from detection zones and receives the light states through TraCI. The Arduino controller, which is Planned (FYP-II), receives the light command (L,GRRR) once per second and returns a status read-back. The developer sends train and evaluate commands and receives the model file and the result files. The dashboard receives the live state and annotated frames and returns override commands, and the traffic operator views the state and clicks the controls. The diagram contains no data store, because the prototype keeps all state in memory.

## User Classes and Characteristics

@tbl:users_a describes the five user classes in more detail than Section 2.1. It adds the expected skill, the expected frequency of use and the way each class reaches the system.

Table [id=users_a]: User classes and characteristics
| User class | Description |
|---|---|
| Traffic operator | The person who supervises one or more junctions from the dashboard. The operator is expected to read the control state and mode, understand that shadow mode only shows decisions, and use the controls when the AI should be overruled, for example to clear a blocked approach or to stop all movement. The operator needs no programming skill and uses the system continuously during a shift but acts only occasionally. There is no login, so the role is defined only by who can open the dashboard |
| Developer / trainer | A technically skilled team member who prepares footage and demand profiles, trains and evaluates the agent, starts the edge runner with the chosen perception, policy and output, and reads the result files. This class works on the command line of the host PC and uses the dashboard only to watch results. At present the two project members form this class |
| Camera / video source | Not a person but a class of input. Each approach has one source: a camera, a network stream or a recorded clip. The sources are read-only. The recorded clips used for demonstration come from other junctions than the one simulated, so they show detection and decisions but not the effect of control |
| RL agent | An automated actor that receives a 20-number observation every 5 s and returns one of four requests. It has no direct access to the lights and cannot break the timing rules, because every request passes through the safety layer |
| Arduino signal controller | A hardware actor (Planned (FYP-II)) that accepts the desired light per approach, applies its own safety rules, drives the LEDs and reports what it shows. It is the last safety authority and acts on its own fixed cycle if the PC goes silent |

## Use case Diagram

The complete use case diagram is shown in @fig:usecase (Section 2.4), and the ten use cases are summarised in @tbl:uc_summary. Three of them carry the behaviour that matters most for safety and demonstration: monitoring an intersection (UC-01), forcing a green with safe clearance (UC-02) and running the closed-loop SUMO demonstration (UC-10). They are specified in @tbl:uc01, @tbl:uc02 and @tbl:uc10.

Table [id=uc01]: Use case specification UC-01: Monitor intersection
| Item | Description |
|---|---|
| Actor | Traffic operator |
| Precondition | The server and the dashboard are running; an edge controller is reporting for the intersection (otherwise the screen shows the standalone demonstration cycle) |
| Main flow | 1. The operator opens the home screen and sees the summary cards and the intersection list. 2. The operator selects an intersection. 3. The system shows the control state, the mode banner, the four approach tiles, the Edge Decision panel, the digital twin and the signal phases, refreshed every second. 4. The operator reads the latest decision and the signal states |
| Alternative flows | A1. No edge is reporting: the system shows a message that explains how to start one and the standalone cycle. A2. The server is unreachable: the home screen still lists the intersections and shows int-001 as offline. A3. The edge stops reporting for 5 s: the badge changes to Edge controller offline |
| Postcondition | No state is changed; the operator knows the current control state and mode |
| Status | (Implemented) |

Table [id=uc02]: Use case specification UC-02: Force green on an approach, with safe clearance
| Item | Description |
|---|---|
| Actor | Traffic operator |
| Precondition | The edge controller is online and the operator has selected the intersection |
| Main flow | 1. The operator presses Prioritize for an approach. 2. The dashboard sends a force request of 30 s to the server. 3. The server checks the request, stores a command with a new identifier and answers success. 4. The edge receives the command in the reply to its next report and applies it once. 5. The safety layer ends the current green with 3 s of yellow and 1 s of all-red and then gives green to the chosen approach. 6. The control state shows Manual override. 7. After 30 s the edge returns to AI control |
| Alternative flows | A1. The approach already has green: it keeps its green. A2. A hold is active: the force request replaces the hold. A3. No edge is online: the request acts on the standalone demonstration cycle and the notice shows the outcome. A4. The server rejects the request (invalid approach or duration): the dashboard shows the error message in a red notice |
| Postcondition | Exactly one approach is green after the clearance; the AI decides again when the duration ends |
| Business rules | BR-05, BR-06, BR-07, BR-11 |
| Status | (Implemented) |

Table [id=uc10]: Use case specification UC-10: Run closed-loop SUMO demo
| Item | Description |
|---|---|
| Actor | Developer / trainer; the RL agent takes part automatically |
| Precondition | SUMO 1.27.1 and the Python environment are installed; the trained model file exists (otherwise the rule-based policy is used); the server and dashboard are running if the dashboard is wanted |
| Main flow | 1. The developer starts the edge runner in SUMO mode with one of the four demand profiles, optionally with the SUMO GUI. 2. The edge warms the simulation up for 90 s without recording. 3. Every second the edge reads counts and stopped vehicles from the detection zones, lets the safety layer advance and steps SUMO with the lights it shows. 4. Every 5 s the agent chooses the approach to serve. 5. The edge reports to the server and the dashboard shows the mode Closed-loop SUMO simulation with simulated approach tiles |
| Alternative flows | A1. The server is not running: the edge continues alone. A2. The model file is missing: the rule-based policy decides and the dashboard names it. A3. An unknown profile name is given: the edge stops with a message that lists the valid names |
| Postcondition | The simulated traffic responds to the agent's decisions, so queues and waits can be observed |
| Business rules | BR-01 to BR-05, BR-09, BR-10, BR-15, BR-16 |
| Status | (Implemented) |

The three tables show that each use case ends in a state governed by the same safety rules. UC-02 is the only one in which a person changes the lights, and it still goes through the clearance.

## Mockup-Based Requirement Analysis

This appendix applies mockup-based requirement analysis to the three dashboard screens. The screens were captured from the implemented dashboard, so each requirement was derived from an element that is visible in the screenshot and then checked against the page source. The requirement ids FRM1.x to FRM3.x are element-level; Section 2.6 states the same content at feature level as FR1.x to FR3.x, and the last column of each table gives the mapping. Each requirement carries a status tag.

## Mockup M1 – Dashboard Home

@fig:m1 shows the home screen: the product title and subtitle, three summary cards, the heading Monitored Intersections and four intersection cards.

Figure [id=m1] file=screenshots/dashboard_home.png width=12: Mockup M1: Dashboard Home

### Functional Requirements Derived from Mockup M1 – Dashboard Home

Table [id=a_fr_m1]: Functional requirements derived from Mockup M1
| Feature (derived from UI) | Functional Requirement (FR-ID: Statement) | Business Rule and mapping |
|---|---|---|
| Title and subtitle | FRM1.1: The system shall show the name Signal-IQ and the subtitle Autonomous Traffic Intelligence Platform at the top of the home screen. (Implemented) | Presentation only |
| System-wide average wait card | FRM1.2: The system shall show the system-wide average waiting time in seconds. (Implemented) | Maps to FR1.1. Mean over the four approaches of the edge report |
| Network throughput card | FRM1.3: The system shall show the network throughput in vehicles per hour. (Implemented) | Maps to FR1.1. Measured only in simulation; 0 in shadow mode |
| System uptime card | FRM1.4: The system shall show the server uptime in minutes. (Implemented) | Maps to FR1.1. Refreshed every 3 s |
| Intersection cards | FRM1.5: The system shall show one card per intersection with its name, location, number of roads and number of cameras. (Partially implemented: static list; only int-001 has live data) | Maps to FR1.2 |
| Status badges | FRM1.6: The system shall show on each card the badge Autonomous, Manual Override or System Offline, with a coloured dot. (Implemented) | Maps to FR1.3. BR-08. The badges of the other three cards are fixed demonstration values |
| Card selection | FRM1.7: The system shall open the detail screen of an intersection when its card is selected. (Implemented) | Maps to FR1.2 |

The screenshot illustrates the limit of the home screen. The first card is driven by the edge report, while the other three show fixed demonstration states, which is why one of them appears as Manual Override and one as System Offline whatever the edge does.

## Mockup M2 – Intersection Detail

@fig:m2 shows the upper part of the detail screen during a closed-loop SUMO run: header, mode banner, four detection-zone tiles, the Edge Decision panel and the digital twin.

Figure [id=m2] file=screenshots/detail_simulation_top.png width=13: Mockup M2: Intersection Detail during a closed-loop SUMO run

### Functional Requirements Derived from Mockup M2 – Intersection Detail

Table [id=a_fr_m2]: Functional requirements derived from Mockup M2
| Feature (derived from UI) | Functional Requirement (FR-ID: Statement) | Business Rule and mapping |
|---|---|---|
| Back button, name, location | FRM2.1: The system shall show the intersection name and location and a Back button that returns to the home screen. (Implemented) | Maps to FR2.1 |
| Control badge | FRM2.2: The system shall show a badge with the control state and, under AI control, the policy name (for example RL agent (PPO)). (Implemented) | Maps to FR2.1. BR-15 |
| Mode banner | FRM2.3: The system shall show the mode name, a sentence explaining whether decisions are applied, and a line with the input, the output and the local time. (Implemented) | Maps to FR2.2. BR-12 |
| Detection-zone tiles | FRM2.4: The system shall show for each approach a tile with its source badge (Simulated, YOLO live or Recorded), the approach and road name, the vehicles, the stopped vehicles and the wait. (Implemented) | Maps to FR2.3. In simulation the tile draws one bar per vehicle, coloured by the signal for the stopped ones |
| Edge Decision panel | FRM2.5: The system shall show the controller, the latest decision as Hold or Switch to an approach with its age, and the number of decisions made with the note one every 5 s. (Implemented) | Maps to FR2.4. BR-10 |
| Intersection Digital Twin | FRM2.6: The system shall draw a top-down junction with a stop bar per approach in the colour of its signal and moving vehicle markers. (Partially implemented: markers are an animation, not the counts) | Maps to FR2.6 |
| Arduino read-back line | FRM2.7: The system shall show the board's connection, lights and flags below the Edge Decision panel when the Arduino output is in use. (Planned (FYP-II)) | Maps to FR2.5. Not visible in the screenshot because the output is simulated |
| Live refresh | FRM2.8: The system shall update all values once per second without a page reload. (Implemented) | Maps to FR2.7 |

The tiles in the screenshot show a bar chart instead of video because the mode is simulation. In shadow mode the same tiles show YOLO-annotated frames, and with no edge they show the recorded clips.

## Mockup M3 – Signal Controls

@fig:m3 shows the lower part of the same screen: the Current Signal Phases list and the Signal Preemption Controls panel.

Figure [id=m3] file=screenshots/detail_simulation_bottom.png width=13: Mockup M3: Signal phases and preemption controls

### Functional Requirements Derived from Mockup M3 – Signal Controls

Table [id=a_fr_m3]: Functional requirements derived from Mockup M3
| Feature (derived from UI) | Functional Requirement (FR-ID: Statement) | Business Rule and mapping |
|---|---|---|
| Current Signal Phases | FRM3.1: The system shall list North, East, South and West, each with a coloured dot for the light and the remaining seconds. (Implemented) | Maps to FR3.1. A green shows an upper bound, such as 59 s, while an edge is online |
| Prioritize North, East, South, West | FRM3.2: The system shall provide one button per approach that forces that approach green for 30 s. (Implemented) | Maps to FR3.2. BR-06, BR-07, BR-11 |
| Engage All-Red Emergency Phase | FRM3.3: The system shall provide a red button that holds all signals at red. It is disabled when no edge is online. (Implemented) | Maps to FR3.3. BR-07. The function is a manual hold, not emergency-vehicle handling |
| Resume AI Control | FRM3.4: The system shall provide a button that returns control to the policy. It is shown dimmed when the AI already has control or no edge is online. (Implemented) | Maps to FR3.4 |
| Result notice | FRM3.5: The system shall show a notice with the result of a command above the buttons. (Implemented) | Maps to FR3.5. Visible for 3.5 s |

The screenshot was taken while the AI had control, which is why Resume AI Control is dimmed. No element on this screen identifies the operator or asks for confirmation, so those requirements are Future work (FR3.6).

## Event-Response Tables

The events of the system were identified by following one second of the edge loop and then the operator's commands. They fall into four groups: periodic events (the one-second tick and the 5 s decision), safety-layer events (a request before or after the minimum green, the maximum green), operator events (force, all-red, release, expiry) and link events (server lost, server back, model missing). @tbl:event_response in Section 2.6 gives the main table for these. The Arduino controller adds events of its own. They are listed in @tbl:er_arduino, which is Planned (FYP-II), because the firmware is written but has not run on a board.

Table [id=er_arduino]: Event-response table of the Arduino controller (Planned (FYP-II))
| Event | System state | Response |
|---|---|---|
| Board powers up or resets | No command received yet | Start the fixed cycle and report flag F until the first valid command arrives |
| Valid command L,GRRR received | Normal or fallback | 1. Note the time of the command. 2. Leave fallback. 3. Aim for the requested lights. 4. Send a status line with flag N |
| Command with more than one non-red letter | Any state | 1. Set every desired light to red. 2. Raise the conflict flag X in the status line |
| Command asks a light to leave green | An approach is green | 1. Show yellow for 3 s. 2. Then show red |
| Command asks for green on an approach | Another approach is not yet red, or has been red for less than 1 s | Keep the lights as they are until every other approach has been red for 1 s, then grant the green |
| Line of the wrong length or with an unknown letter | Any state | Ignore the line; it does not count as a heartbeat |
| No valid command for 5 s | Normal state | 1. Enter fallback. 2. Run the fixed cycle of 15 s green, 3 s yellow and 1 s all-red per approach. 3. Report flag F |
| 500 ms since the last status line | Any state | Send the status line with the lights actually shown and the flag |
| Status differs from the last command at the PC | Arduino output in use | The PC marks the mismatch in the read-back, and the dashboard shows state mismatch; the board stays the safety authority |

The table shows that the board never depends on the PC for safety: every path ends in at most one non-red approach with the clearance respected, and the board alone keeps the junction cycling if the PC goes silent.
