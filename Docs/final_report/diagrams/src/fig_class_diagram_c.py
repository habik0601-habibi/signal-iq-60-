import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dg import Canvas, PAL

c = Canvas(10, 11.2)
AX, AW = 0.3, 4.2
BX, BW = 5.4, 4.3

# ---- column A: FYP-I detection pipeline (legacy)
vd = c.classbox(AX, 0.35, AW, "VehicleDetector", kind="legacy",
                attrs=["model_path: str", "confidence = 0.40", "iou = 0.45"], methods=["detect(frame) -> list[dict]"])
lm = c.classbox(AX, 2.65, AW, "LaneMapper", kind="legacy",
                attrs=["num_lanes: int", "frame_width, frame_height"], methods=["assign(detections) -> dict"])
se = c.classbox(AX, 4.7, AW, "StateExtractor", kind="legacy",
                attrs=["stop_line_y: int", "max_vehicles = 20"], methods=["extract(lane_detections) -> dict"])
sc = c.classbox(AX, 6.95, AW, "SignalController", stereo="rule-based, legacy", kind="legacy",
                attrs=["weight_density = 0.4", "weight_queue = 0.4", "weight_count = 0.2"],
                methods=["decide(state) -> dict", "-_compute_priorities(state)"])

# ---- column B: server state
app = c.classbox(BX, 0.35, BW, "AppState", kind="server",
                 attrs=["detector: VehicleDetector", "controller: SignalController", "phase_manager: SignalPhaseManager",
                        "edge_reports: dict", "edge_seen: dict", "commands: dict", "frames: dict",
                        "command_seq: int", "ws_clients: list"],
                 methods=["edge_online(iid) -> bool", "issue(iid, command) -> dict"])
spm = c.classbox(BX, 6.0, BW, "SignalPhaseManager", kind="legacy",
                 attrs=["-_current_lane: int", "-_phase: PhaseState", "-_green_times: list"],
                 methods=["set_green_times(times)", "force_green(lane, duration)", "tick(seconds)",
                          "get_current_state() -> dict"])
act = c.box(BX, 9.1, BW, 0.95, "ActuatedPolicy (rule-based policy,\nsee class diagram A)", kind="edge", dashed=True)

# ---- relationships
# pipeline (data flow)
c.arrow([vd.at("b", 0.5), lm.at("t", 0.5)], head="open", dashed=True, label="detections", lpos=0.5, loff=(0.12, 0), lha="left")
c.arrow([lm.at("b", 0.5), se.at("t", 0.5)], head="open", dashed=True, label="lane detections", lpos=0.5, loff=(0.12, 0), lha="left")
c.arrow([se.at("b", 0.5), sc.at("t", 0.5)], head="open", dashed=True, label="lane state", lpos=0.5, loff=(0.12, 0), lha="left")
# AppState owns detector, controller, phase manager
c.arrow([(BX, 1.05), (AX + AW, 1.05)], head="open", tail="dia_f")
bus = 4.95
c.arrow([(BX, 3.45), (bus, 3.45), (bus, sc.y + 0.4), (AX + AW, sc.y + 0.4)], head="open", tail="dia_f")
c.arrow([app.at("b", 0.5), spm.at("t", 0.5)], head="open", tail="dia_f")
# controller output -> phase manager
c.arrow([(AX + AW, sc.y + 1.05), (BX, sc.y + 1.05)], head="open", dashed=True, label="green\ntimes", lpos=0.5, loff=(0, 0.42))
# policy uses scorer
c.arrow([act.at("l", 0.5), (bus, act.cy), (bus, sc.y + 2.0), (AX + AW, sc.y + 2.0)], head="open", dashed=True)
c.text(BX, 10.3, "dashed arrow: uses _compute_priorities()", ha="left")

c.text(0.3, 10.9, "Grey classes: FYP-I legacy path (/analyze, main.py, run_simulation.py).",
       ha="left", color="#4A5568", italic=True)
c.save(os.path.join(HERE, "..", "fig_class_diagram_c.png"))
