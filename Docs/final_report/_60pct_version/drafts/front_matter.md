# Executive Summary

Many signalised junctions run on timings that are set in advance and changed rarely, while the number of vehicles arriving at a junction changes hour by hour. A signal that gives every approach the same green time wastes time on empty approaches and lets queues grow on busy ones. Signal-IQ is a prototype that tries to close this gap with a camera at each approach, a computer vision model that counts vehicles, and a controller that decides which approach should receive green next.

The prototype is built in two parts. At the junction, an edge program reads four video feeds, uses YOLOv8 to count the vehicles and the stopped vehicles on each approach, and asks a policy which approach should be served. The policy can be a fixed-time cycle, a rule-based controller or a reinforcement-learning agent trained with PPO in the SUMO traffic simulator on four time-of-day demand patterns. A safety layer then turns the request into a legal light sequence with minimum green, yellow and all-red intervals, so no policy can show conflicting signals. A central server and a web dashboard show the live state and allow an operator to force a phase, hold all-red or hand control back to the agent. The edge program keeps running if the server is lost. The same program runs on recorded footage in shadow mode, where it shows the decision it would make, and on a SUMO model in closed loop, where its decisions change the traffic.

In simulation the agent reduced the average waiting time per vehicle by 31 to 87 per cent compared with fixed-time control and matched the rule-based controller within 2 per cent. These results come from simulated traffic with synthetic demand profiles; they have not been confirmed on a real junction, and the learned agent does not yet outperform the rule-based controller. This report describes the 60% milestone. A physical Arduino signal controller with LEDs, retraining on footage of a single junction, and measurement of detection accuracy are planned for the final phase.

# Abstract

Fixed-time traffic signals give each approach a preset green time regardless of how many vehicles are waiting, so drivers lose time at busy approaches while other approaches stand empty. Adaptive systems such as SCATS and SCOOT adjust timings using detectors installed in the road, which adds installation and maintenance work at every junction. Published reinforcement-learning controllers are usually evaluated only in simulation and often read quantities, such as the exact waiting time of each vehicle, that a roadside camera cannot supply. The first challenge for a camera-based controller is therefore to learn from inputs that a vehicle detector can actually measure. The second is to keep the signals safe and under human control when the decision maker is a learned model. The gap addressed here is a camera-based prototype in which the decision policy can be exchanged, a safety layer enforces the signal timing, and the junction keeps running without its central server. Signal-IQ detects vehicles with YOLOv8 and measures the number of vehicles and stopped vehicles on each of four approaches. A PPO agent trained in SUMO on four time-of-day demand profiles chooses which approach receives green, and the safety layer enforces minimum green, yellow and all-red intervals. A web dashboard shows the live state and lets an operator force a phase, hold all-red or resume the agent. In simulation the agent cut average waiting time by 31 to 87 per cent against fixed-time control and matched a rule-based controller within 2 per cent, which gives a tested and exchangeable base for the physical Arduino demonstration planned for the final phase.

# Acknowledgement

All praise is to Almighty Allah, who gave us a small portion of His boundless knowledge and the ability to complete this demanding work.

We are deeply grateful to our project supervisor, Dr. Mariam Akbar. Her guidance, honest feedback and steady encouragement shaped the direction of this project, and without them its completion would have been doubtful.

We also thank our parents and families, whose support and the values of honesty and hard work they taught us carried us through this project.

# Abbreviations

AI :: Artificial Intelligence
API :: Application Programming Interface
CORS :: Cross-Origin Resource Sharing
COCO :: Common Objects in Context (image dataset)
CPU :: Central Processing Unit
DFD :: Data Flow Diagram
FPS :: Frames Per Second
FYP :: Final Year Project
GPU :: Graphics Processing Unit
HTTP :: Hypertext Transfer Protocol
JSON :: JavaScript Object Notation
LED :: Light-Emitting Diode
PPO :: Proximal Policy Optimization
REST :: Representational State Transfer
RL :: Reinforcement Learning
RTSP :: Real-Time Streaming Protocol
SB3 :: Stable-Baselines3
SCATS :: Sydney Coordinated Adaptive Traffic System
SCOOT :: Split, Cycle and Offset Optimisation Technique
SRS :: Software Requirements Specification
SUMO :: Simulation of Urban Mobility
TraCI :: Traffic Control Interface (SUMO)
UI :: User Interface
UML :: Unified Modeling Language
USB :: Universal Serial Bus
YOLO :: You Only Look Once
