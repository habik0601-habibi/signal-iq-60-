import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dg import Canvas, PAL

c = Canvas(10, 12.3)
EX = PAL["edge"][1]

AX, AW = 0.5, 2.85
BX, BW = 3.8, 2.9
CX, CW = 7.15, 2.7

# ---------------- column A: Snapshot + policies
snap = c.classbox(AX, 0.35, AW, "Snapshot", stereo="dataclass", kind="edge",
                  attrs=["counts: list[float]", "queues: list[float]", "green_approach: int",
                         "in_clearance: bool", "green_elapsed: float", "since_green: list", "hour: float"])
pol = c.classbox(AX, 3.85, AW, "Policy", stereo="protocol", kind="edge", dashed=True,
                 methods=["select(s) -> int", "reset()"])
fixed = c.classbox(AX, 5.95, AW, "FixedTimePolicy", kind="edge", attrs=["green = 25.0 s"], methods=["select(s) -> int"])
act = c.classbox(AX, 7.75, AW, "ActuatedPolicy", kind="edge", attrs=["switch_ratio = 1.25"], methods=["select(s) -> int"])
rl = c.classbox(AX, 10.0, AW, "RLPolicy", kind="edge", attrs=["model_path: str", "using_rl: bool"], methods=["select(s) -> int"])

# ---------------- column B: edge controller, executor, phase
edge = c.classbox(BX, 0.35, BW, "EdgeController", kind="edge",
                  attrs=["control: str", "decisions: int", "t: int"],
                  methods=["step(cmd) -> dict", "run(speed)", "-_apply_command(cmd)", "-_resume_ai()", "-_report()"])
pe = c.classbox(BX, 4.0, BW, "PhaseExecutor", kind="safety",
                attrs=["holder: int", "phase: Phase", "green_elapsed: float", "since_green: list",
                       "min/max green: 10/60", "yellow/all-red: 3/1"],
                methods=["request(approach)", "preempt(approach)", "hold_all_red()", "release()",
                         "tick(dt, queues)", "lights() -> tuple"])
ph = c.classbox(BX, 8.55, BW, "Phase", stereo="enumeration", kind="safety",
                attrs=["GREEN", "YELLOW", "ALL_RED"])

# ---------------- column C: perception stub, server client, outputs
perc = c.box(CX, 0.35, CW, 0.9, "Perception\n(see next figure)", kind="percep", dashed=True)
sc = c.classbox(CX, 1.95, CW, "ServerClient", kind="server", attrs=["url: str", "online: bool"],
                methods=["report(payload)"])
so = c.classbox(CX, 4.0, CW, "SignalOutput", stereo="abstract", kind="hw", attrs=["name: str"],
                methods=["apply(lights)", "read_back() -> dict", "close()"])
sim = c.classbox(CX, 6.75, CW, "SimulatedOutput", kind="hw", attrs=["lights: tuple"],
                 methods=["apply(lights)", "read_back()"])
ard = c.classbox(CX, 8.9, CW, "ArduinoOutput", stereo="kept, not used", kind="hw", dashed=True, attrs=["port: str", "baud = 115200"],
                 methods=["apply(lights)", "read_back()", "close()", "-_connect()"])

# ---------------- relationships
# Edge -> Snapshot (creates)
c.arrow([(BX, 1.0), (AX + AW, 1.0)], head="open", dashed=True)
# Policy -> Snapshot (uses)
c.arrow([pol.at("t", 0.5), snap.at("b", 0.5)], head="open", dashed=True, label="uses", lpos=0.5, loff=(0.0, 0))
# Edge -> Policy
c.arrow([(BX, 2.9), (3.575, 2.9), (3.575, 4.4), (AX + AW, 4.4)], head="open", label="policy", lpos=0.45, loff=(0.0, 0))
# Edge <>-- PhaseExecutor (composition)
c.arrow([edge.at("b", 0.5), pe.at("t", 0.5)], head="none", tail="dia_f", label="1", lpos=0.82, loff=(0.17, 0))
# PhaseExecutor -> Phase
c.arrow([pe.at("b", 0.5), ph.at("t", 0.5)], head="open")
# Edge -> Perception, ServerClient, SignalOutput
c.arrow([(BX + BW, 0.8), (CX, 0.8)], head="open")
c.arrow([(BX + BW, 2.55), (CX, 2.55)], head="open", label="0..1", lpos=0.5, loff=(0, -0.2))
c.arrow([(BX + BW, 3.15), (6.925, 3.15), (6.925, 4.6), (CX, 4.6)], head="open")
# realisations: Fixed, Actuated, RL -> Policy (hollow triangle, dashed)
bus = AX - 0.22
ymid = pol.cy + 0.2
c.arrow([(bus, fixed.cy), (bus, ymid), (AX, ymid)], head="tri", dashed=True)
c.line([(AX, fixed.cy), (bus, fixed.cy)], color="#2D3748", lw=1.8, dashed=True, z=3)
c.line([(AX, act.cy), (bus, act.cy)], color="#2D3748", lw=1.8, dashed=True, z=3)
c.line([(AX, rl.cy), (bus, rl.cy)], color="#2D3748", lw=1.8, dashed=True, z=3)
c.line([(bus, rl.cy), (bus, act.cy)], color="#2D3748", lw=1.8, dashed=True, z=3)
c.line([(bus, act.cy), (bus, fixed.cy)], color="#2D3748", lw=1.8, dashed=True, z=3)
# RLPolicy <>-> ActuatedPolicy (fallback)
c.arrow([rl.at("t", 0.8), act.at("b", 0.8)], head="open", tail="dia_f", label="fallback", lpos=0.5, loff=(-0.55, 0))
# outputs
c.arrow([sim.at("t", 0.5), so.at("b", 0.5)], head="tri")
c.arrow([(CX, ard.cy), (6.8, ard.cy), (6.8, 5.7), (CX, 5.7)], head="tri")

# legend
c.text(0.5, 12.0, "solid + diamond = owns,  dashed + open arrow = uses,  hollow triangle = implements",
       ha="left", fs=c.FS, color="#4A5568", italic=True)

c.save(os.path.join(HERE, "..", "fig_class_diagram_a.png"))
