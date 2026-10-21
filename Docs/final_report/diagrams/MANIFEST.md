# Diagram manifest

All figures are PNG at 300 dpi, white background, drawn with Python/matplotlib (small helper `src/dg.py`, `src/seqlib.py`, `src/dfdlib.py`).
Canvas widths are 10 in; fonts are at least 14.5 pt on the canvas, i.e. at least 9.1 pt when printed 16 cm wide.
Re-render everything with `python src/build_all.py` (script per figure: `src/<name>.py`).
Mermaid CLI was installed and tested but not used: its sequence-diagram fonts came out too small at report scale (about 3 pt). The private npm folder was deleted afterwards.
The Arduino and LED parts are drawn dashed and labelled "planned" (firmware written, not yet run on a board).

| File | Suggested caption | Report section | Produced with | Verdict |
|---|---|---|---|---|
| fig_context.png | Context of the Signal-IQ system and its external entities. | Appendix A | `src/fig_context.py` | good enough |
| srs_context.png | Context diagram from the original SRS (March 2026), shown for comparison. | Appendix A / 3.1 | copy of the 2nd image in the SRS docx | good enough (original, unmodified) |
| fig_use_case.png | Use cases of the Signal-IQ prototype. | Chapter 2 | `src/fig_use_case.py` | good enough (tall: 13.2 in on a 10 in canvas) |
| fig_architecture_conceptual.png | Conceptual architecture: edge node, central server, dashboard and offline training. | 3.1 | `src/fig_architecture_conceptual.py` | good enough |
| fig_architecture_layers.png | Layered, client-server structure and allowed dependency direction. | 3.3 | `src/fig_architecture_layers.py` | good enough |
| fig_class_diagram_a.png | Classes of the decision, safety and output side of the edge node. | 3.4 | `src/fig_class_diagram_a.py` | good enough |
| fig_class_diagram_b.png | Classes of perception, the SUMO simulator and the training environment. | 3.4 | `src/fig_class_diagram_b.py` | good enough |
| fig_class_diagram_c.png | Classes of the central server state and the FYP-I legacy pipeline. | 3.4 | `src/fig_class_diagram_c.py` | good enough |
| fig_sequence_decision_cycle.png | One decision cycle of the edge controller. | 3.4 | `src/fig_sequence_decision_cycle.py` | good enough |
| fig_sequence_override.png | Operator override and resume, from the dashboard to the signal output. | 3.4 | `src/fig_sequence_override.py` | good enough |
| fig_state_phase.png | State machine of PhaseExecutor with its guards. | 3.4 | `src/fig_state_phase.py` | good enough |
| fig_state_arduino.png | Arduino firmware: board modes and the light cycle of one approach. | 3.4 / Appendix B | `src/fig_state_arduino.py` | good enough |
| fig_activity_decision.png | Activity diagram of the edge decision loop. | 3.4 | `src/fig_activity_decision.py` | good enough |
| fig_dfd_0.png | Data flow diagram, level 0. | 3.4 | `src/fig_dfd_0.py` | good enough |
| fig_dfd_1.png | Data flow diagram, level 1. | 3.4 | `src/fig_dfd_1.py` | good enough (SUMO and D1 entities drawn twice to avoid long lines; one status-bus and a few line crossings) |
| fig_dfd_2.png | Data flow diagram, level 2: process 3.0 Enforce safe phase. | 3.4 | `src/fig_dfd_2.py` | good enough |
| fig_data_model.png | Logical data model: in-memory structures and files on disk. | 3.5 | `src/fig_data_model.py` | good enough |

Charts (fig_reward_curve, fig_validation_curve, fig_eval_wait, fig_eval_p95_throughput) were produced separately by the coordinator, not in this folder run.

## Notes where diagram and code might differ
- Policy is drawn as a "protocol" class (dashed): the code has no base class, only the duck-typed `select(Snapshot)` method.
- Class diagram: `EdgeController -> Perception` is shown as a stub box; `Clock` is omitted.
- DFD level 2 uses a local store L1 "Phase state (in memory)" (the PhaseExecutor attributes); it is not one of D1-D4.
- DFD 1: flow "lights (SUMO only)" 3.0 -> 1.0 is drawn dashed; in code it is `perception.advance(lights)`.
- fig_data_model: field lists are abridged (EdgeReport also carries `perception`, `output`, `decisions`, `hour`).
- Sequence diagrams show `ServerClient.report()` as the edge talking directly to the server.
- Use-case diagram: "extend" relations are a modelling choice; there are no `include` relations.
- Arduino hardware and firmware are shown as planned; nothing was compiled or run on a board.
