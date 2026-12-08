# Pending items for Chapter 3, Appendix B and Appendix C

## Figure files referenced but not yet present in diagrams/ (checked at the end of drafting)
- fig_activity_decision.png (id act_decision): used in ch03 Section 3.4.1 and appC Activity Diagram. Text describes the loop from the code (EdgeController.step/run); re-check wording against the picture once it exists.
- fig_state_phase.png (id state_phase): ch03 Section 3.4.1. Text describes the three states and the guards from the code.
- fig_dfd_0.png, fig_dfd_1.png, fig_dfd_2.png (ids dfd0, dfd1, dfd2): ch03 Section 3.4.2. IMPORTANT: the process numbering and data-store ids used in the text and in appC table dfd_table are MY proposal (processes 1.0 to 6.0; level 2 expands 3.0 into 3.1 to 3.4; stores D1 to D4; five external entities consistent with fig_context.png). The DFD figures must use the same numbering and names, or the text/tables must be changed.
- fig_data_model.png (id datamodel): ch03 Section 3.5. Text describes it as the relationships Snapshot -> Decision -> EdgeReport (lanes, signal state) -> Command; re-check against the picture once it exists.
- fig_sequence_override.png (id seq_override): EXISTS and was viewed. Text matches its 20 messages (lifelines Traffic operator, Dashboard, Central server, Edge Controller, Phase Executor, Signal Output). Visual defects for the figure agent: labels overlap at messages 7/8, 9 (loop title over 'request(lane), tick(1 s)') and 19/20, and the image appears cut off at the bottom (message 20 release() arrow is truncated).
- fig_state_arduino.png (id state_arduino): appC. Text written from signal_controller.ino.
- srs_context.png (id srs_arch): appB. The SRS context picture is not yet in diagrams/ (fig_context.png is the context of the implemented system, not the SRS one). Extract the SRS Figure 1 image into diagrams/srs_context.png.

## Figures that exist and were viewed
- fig_architecture_conceptual.png: Arduino Uno and the 12 LEDs are drawn with solid outlines, not dashed, so they do not look Planned (FYP-II). The caption in ch03 states the status. Consider dashing them (outline said dashed).
- fig_architecture_layers.png: five layers (presentation, API, decision, perception, actuation); layer_map in appB follows it.
- fig_sequence_decision_cycle.png: matches the text; it shows only the automatic path.
- fig_class_diagram_a.png, fig_class_diagram_b.png: described. NOTE (condensed edit): fig_class_diagram_c.png and id class_c were REMOVED from appC; only a and b are used. The figure agent made THREE class diagrams: a = edge core (Snapshot, EdgeController, ServerClient, Policy protocol, three policies, PhaseExecutor, Phase, SignalOutput and implementations); b = Perception classes, FrameSource, VehicleDetector, SumoSim, DemandProfile, TrafficSignalEnv; c = AppState, legacy classes. I added [id=class_c] file=diagrams/fig_class_diagram_c.png in appC (not in the original brief). class_resp covers the classes in b; the classes of a are described in Section 3.2 of the chapter.

## Items I could not verify or that need author confirmation
- appB Table arch_changes, "Reason" column: reasons marked with an asterisk, and several others (DQN not pursued, Redis not needed, CityFlow to SUMO, why Docker was dropped), are inferred from the code and project facts, not recorded decisions. Authors should confirm.
- appB Table arch_changes: status for Redis and Docker is given as (Out of scope); the status matrix only says "Not used". Confirm.
- appB: the SRS-stage description (six layers, 21 modules) is summarised from SRS v1.0 text; the SRS names no individual layers, so none are named.
- Test counts are not quoted in these drafts. The project facts say 21 tests; the tests folder now has seven test files (test_detection_logic.py and test_policies_and_observation.py were added after the facts file), so Chapter 5 should use the current pytest result. Section 3.3.1 only says which parts are tested, not how many tests.
- Section 3.3.1 states that the edge loop is tested with a fake perception and fake serial port (confirmed in tests/test_edge_and_api.py and test_arduino_output.py).

## [PENDING: ...] markers used in the text
- None.

## Contradictions with the plan or the code
- The outline expected a dashed Arduino in the conceptual figure; the produced figure draws it solid (see above).
- The policy interface is a convention (duck typing), not an abstract base class; the class diagram draws it as a protocol. Perception and SignalOutput are abstract base classes. The text says so.
- The server imports the FYP-I detection and controller modules (for /analyze and the demonstration cycle), so the layering is not perfectly strict; stated in Section 3.3.1 and appB.
