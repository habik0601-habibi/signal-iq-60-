# Executive Summary

Many signalised junctions run on timings that are set in advance and rarely changed, while the number of vehicles arriving changes hour by hour. A signal that gives every approach the same green time wastes time on empty approaches and lets queues grow on busy ones. Signal-IQ is a software system that closes this gap with the cameras a city already has: a computer vision model counts the vehicles, and a controller decides which approach should get green next.

**At each junction**, an edge program:

- reads four camera feeds;
- detects and tracks vehicles with a YOLOv8 model fine-tuned on Indian Safe City CCTV;
- measures the vehicles, stopped vehicles and waiting times on each approach, optionally per lane;
- asks a policy which approach to serve.

The policy can be a fixed-time cycle, a rule-based controller, or one of two reinforcement learning agents (PPO and DQN) trained in the SUMO traffic simulator. A safety layer turns each request into a legal light sequence, so no policy can show conflicting signals. An emergency vehicle seen by the camera gets priority green.

**At the centre**, a server stores the traffic history in a database. A web dashboard with role-based sign-in lets operators:

- watch several junctions live, from above or through the cameras;
- force a phase, hold all-red or send an ambulance in simulation;
- draw lane regions on a camera;
- study congestion by approach and hour.

The edge program keeps running if the server is lost.

**Results.** In simulation, the deployed PPO agent cut the average wait per vehicle by 32 % to 87 % compared with fixed-time control, and by 47 % to 66 % on estimated Islamabad-style traffic it had not been trained on. It matched the rule-based controller within 2 %, but did not beat it. Fine-tuning raised the share of vehicles the detector finds on Safe City-style images from 22 % to 76 %.

**Limits.** These results come from simulated traffic and from Bengaluru test images. They have not been confirmed at a real junction, and the system drives no physical signal.

# Abstract

Fixed-time traffic signals give each approach a preset green time, however many vehicles are waiting. Adaptive systems such as SCATS and SCOOT need detectors installed in the road. Published reinforcement learning controllers are usually tested only in simulation, and often read quantities that a roadside camera cannot supply, such as each vehicle's exact waiting time.

This project addresses three gaps:

- learning from inputs a camera detector can actually measure;
- making that detector work on South Asian CCTV, where most vehicles are motorbikes;
- keeping a learned controller safe and under human control.

Signal-IQ detects and tracks vehicles with a YOLOv8n model fine-tuned on the BMD-45 Safe City dataset. On 300 held-out images this raised mAP@0.5 from 0.459 to 0.799 and motorbike recall from 0.06 to 0.72. PPO and DQN agents, warm-started by imitating a rule-based controller and trained in SUMO on four time-of-day demand profiles, choose which approach gets green. A shared safety layer enforces minimum green, yellow and all-red times and gives emergency vehicles priority. A central server with a database and a role-based dashboard supports live monitoring, operator control, lane drawing and congestion analytics.

In simulation the deployed agent cut the average wait by 32 % to 87 % against fixed-time control and matched the rule-based controller within 2 %. Online training did not improve on the warm start. The project therefore gives a tested, camera-ready base, whose next step is measurement on real junction data.

# Acknowledgement

All praise is to Almighty Allah, who gave us a small portion of His boundless knowledge and the ability to complete this demanding work.

We are deeply grateful to our project supervisor, Dr. Mariam Akbar. Her guidance, honest feedback and steady encouragement shaped the direction of this project, and without them its completion would have been doubtful.

We also thank our parents and families, whose support and the values of honesty and hard work they taught us carried us through this project.

# Abbreviations

AI :: Artificial Intelligence
AP :: Average Precision
API :: Application Programming Interface
BMD-45 :: Bengaluru Mobility Dataset (45 classes)
CCTV :: Closed-Circuit Television
CORS :: Cross-Origin Resource Sharing
COCO :: Common Objects in Context (image dataset)
CPU :: Central Processing Unit
CSV :: Comma-Separated Values
DFD :: Data Flow Diagram
DQfD :: Deep Q-learning from Demonstrations
DQN :: Deep Q-Network
FPS :: Frames Per Second
FYP :: Final Year Project
GPU :: Graphics Processing Unit
HMAC :: Hash-based Message Authentication Code
HTTP :: Hypertext Transfer Protocol
JSON :: JavaScript Object Notation
LSTM :: Long Short-Term Memory
mAP :: mean Average Precision
MAE :: Mean Absolute Error
PBKDF2 :: Password-Based Key Derivation Function 2
PPO :: Proximal Policy Optimization
REST :: Representational State Transfer
RL :: Reinforcement Learning
RTSP :: Real-Time Streaming Protocol
SB3 :: Stable-Baselines3
SCATS :: Sydney Coordinated Adaptive Traffic System
SCOOT :: Split, Cycle and Offset Optimisation Technique
SQL :: Structured Query Language
SRS :: Software Requirements Specification
SUMO :: Simulation of Urban Mobility
TraCI :: Traffic Control Interface (SUMO)
UI :: User Interface
UML :: Unified Modeling Language
YOLO :: You Only Look Once
