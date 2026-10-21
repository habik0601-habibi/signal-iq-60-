# Related systems: notes for 1.8.2 (own wording, max four sentences each)

Source keys match `references_verified.md` (numbers in brackets are the entries there). All statements below were checked against the source named; items marked "vendor claim" are not independent evidence.

## Per-system notes

**Fixed-time controllers**
1. A fixed-time controller repeats a cycle, split and offset plan computed beforehand from average demand, and Webster's delay-minimising method is the classic way to set it [Webster58 = 2].
2. It does not watch the traffic it serves; the IntelliLight authors note that most signals still run on pre-defined fixed-time plans that were not designed by observing live traffic [Wei18 = 12].
3. The cost of this blindness was measured in early trials: SCAT reported 35-39% shorter peak journey times than optimised fixed-time coordination on an arterial, and SCOOT about 12% less delay than up-to-date fixed-time plans [Sims80 = 4, Hunt82 = 5]; both are decades-old, site-specific figures.

**SCATS**
1. SCATS is an adaptive signal system developed from 1975 by the New South Wales roads department and now maintained by Transport for NSW, which reports it at over 63,000 intersections in 32 countries [SCATS_NSW = 32].
2. Controllers send detector data to regional computers that adjust and coordinate the signals; one regional computer can control up to 250 sets of signals [TfNSW_TSO = 33; Sims80 = 4].
3. Its operating standard calls the in-pavement inductive loop the most reliable detector used in NSW, so the system leans on loops that must be installed and kept working at each approach (check that the standard is the current edition) [TfNSW_TSO = 33].

**SCOOT**
1. SCOOT, from the UK Transport and Road Research Laboratory, changes split, cycle time and offset in small, frequent steps using an on-line model of traffic fed by vehicle detectors [Hunt82 = 5].
2. Its original Glasgow and Coventry trials reported roughly 12% less delay than up-to-date fixed-time plans [Hunt82 = 5], and the current vendor claims typical delay reductions of 15% (vendor claim) [TRL_SCOOT = 34].
3. Detection is a recognised dependency: later releases added ways to cope with non-standard detector positions and with failed loops [TRL_SCOOT_Hist = 35].

**Surtrac (CMU)**
1. Surtrac is decentralised: each intersection reschedules its own green time about once a second from the traffic arriving at it, and passes its projected outflows to downstream neighbours [Smith13 = 11].
2. A nine-intersection pilot in Pittsburgh reported 25-40% better flow efficiency (depending on the metric) and over 20% lower emissions than the earlier coordinated/actuated operation [Smith13 = 11].
3. Every approach needs stop-bar, advance and exit detectors plus links to neighbouring intersections; the pilot used video detection [Smith13 = 11].
4. The evidence is one pilot site, and the authors note that dynamic phase sequencing was not allowed in it [Smith13 = 11].

**Published RL systems: IntelliLight and PressLight**
1. IntelliLight is a deep Q-network that decides at each step whether to keep or change the phase of a single intersection, tested on SUMO with traffic reconstructed from 1,704 surveillance cameras in Jinan [Wei18 = 12].
2. Its authors state that the work covers a simplified single-intersection, two-phase case, that feedback is simulated, and that a field study is still needed [Wei18 = 12].
3. PressLight uses a reward derived from max-pressure control to coordinate signals along an arterial, and was evaluated in the CityFlow simulator on synthetic and real-world flows [Wei19 = 13].
4. Its authors warn that vehicle behaviour was not modelled and that deploying an RL model that keeps learning online on real roads could be dangerous and costly [Wei19 = 13].

**Camera-based commercial product: InSync (Rhythm Engineering)**
1. InSync places an IP camera at each intersection; image processing estimates demand, and a processor in the controller cabinet ranks calls for green and shares demand with neighbouring intersections [Fontaine15 = 36].
2. In Virginia's 13-corridor pilot it generally improved mainline operations only when the corridor was not oversaturated and was not already working well [Fontaine15 = 36].
3. The same evaluation found that side-street delays generally rose, that adaptive systems typically cost more than ordinary actuated signals, and that the approach relies on good communications and detection that need more upkeep than time-of-day plans [Fontaine15 = 36].

(Only one camera-based product is included: it is the only one I could verify from an independent report.)

---

## (a) Rows for the "Related System Analysis" table

| Application Name | Weakness | Proposed Project Solution |
|---|---|---|
| Fixed-time controllers (Webster-style plans) | Plans are set in advance from average demand and cannot react to the traffic actually present; early SCAT and SCOOT trials measured clear delay gains from adapting [2], [4], [5]. | Signal-IQ chooses green from live per-approach vehicle and queue counts. In SUMO simulation of one four-way junction with synthetic demand, its rule-based and PPO controllers gave lower average waits than a 25 s fixed-time baseline; this has not been tested on a real road. |
| SCATS | Detection relies on in-pavement loops at each approach, and the system is designed around regional computers [32], [33]. | Counts come from camera video through a pretrained YOLOv8 model instead of loops. This was demonstrated only in shadow mode on recorded footage, without a measured detection accuracy, and Signal-IQ controls a single junction with no network coordination. |
| SCOOT | Depends on vehicle-detector data on its links, and its vendor has had to add logic for failed loops and non-standard detector positions [5], [34], [35]. | Same camera-based sensing idea as above, with the same limits: single junction, no corridor optimisation, no field evidence. |
| Surtrac | Needs stop-bar, advance and exit detectors and communication between neighbouring intersections; published evidence is one nine-intersection pilot [11]. | Signal-IQ runs its decision loop on an edge computer at the junction and reports to a FastAPI/React dashboard, so it shares the decentralised idea. It has no neighbour exchange and no field pilot. |
| IntelliLight and PressLight (RL research) | Evaluated in simulation; the authors themselves call for field studies and warn that learning online on real roads can be dangerous and costly [12], [13]. | Signal-IQ trains PPO offline in SUMO and puts a rule-based safety layer between the policy and the lights (minimum and maximum green, yellow, all-red, operator override and a fixed-cycle fallback in the Arduino sketch). The PPO agent only matches the rule-based controller in simulation, and the Arduino/LED model has not yet been run on a board. |
| InSync (camera-based adaptive product) | Gains depend on corridor conditions, side-street delay generally rose, and the system needs well-maintained detection and communications [36]. | Signal-IQ is also camera-driven but is a student prototype with open software and no vendor equipment; it has no independent evaluation, and its dashboard override and safety layer are untested outside simulation. |

## (b) "Gap" paragraph (about 190 words)

The systems reviewed above sit at two ends of a range. SCATS, SCOOT, Surtrac and InSync are proven in the field, yet each depends on dedicated detection and communications equipment installed and maintained at every approach, and the independent evaluation of InSync shows that its benefits depend on corridor conditions. Research agents such as IntelliLight and PressLight learn control policies from data, but their authors report simulated evaluation and caution that learning on live roads can be dangerous and costly. The sources reviewed here do not describe a small, inspectable pipeline that uses ordinary camera video as its only sensor, trains a policy offline, and places a rule-based safety layer between the policy and the signal heads. Signal-IQ is a prototype aimed at that gap, and its limits should be stated plainly. Its controllers are evaluated only in SUMO, on one four-way junction with synthetic demand. The PPO agent performs on par with a rule-based controller rather than better, and both beat a fixed-time baseline in simulation. Vehicle detection uses pretrained YOLOv8 weights without local fine-tuning, and the signal hardware is an Arduino and LED model. Its contribution is a tested architecture and a shadow-mode demonstration, not evidence of field performance.

## Claims to avoid

- That Signal-IQ outperforms, replaces or is "better than" SCATS, SCOOT, Surtrac or InSync; no comparison was run.
- That RL improves on the rule-based controller; the simulation shows parity (differences of about 1-2% with no statistical test).
- Any real-world result: no Islamabad traffic data, no real-road trial, no integration with Safe City or ITP systems.
- That the idea of camera-based AI signals is new for Islamabad; Safe City announced a plan for AI-powered signals in July 2026 [39].
- Any YOLO accuracy figure (none measured; weights are pretrained COCO, not fine-tuned) or any claim of waiting-time estimation from video.
- That DeepSORT is used; only ByteTrack appears, in an offline tool that has not been run.
- That the Arduino hardware is built and tested; the sketch has not been compiled or run on a board.
- That SCATS or SCOOT use "only" loops; they accept other detection in newer versions. Say "rely mainly on" and cite [33], [35].
- That the Surtrac and SCOOT percentages apply elsewhere; they come from one pilot or two trials each, and the SCOOT 15% is a vendor claim.
- That Islamabad's signals are fixed-time, unless attributed to the PakWheels blog [40] as its characterisation.
- The 35% traffic-flow improvement from ITP as a signal-control result; it was credited to road projects [42].
- The "1.7 million vehicles" figure and any Safe City camera count after 2016 (not verified).
- MARLIN-ATSC as "Transportation Research Part C, 2012"; the correct journal paper is IEEE T-ITS, 2013 [7].
