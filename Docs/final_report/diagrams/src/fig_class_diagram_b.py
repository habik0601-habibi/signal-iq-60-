import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dg import Canvas, PAL

c = Canvas(10, 11.7)
AX, AW = 0.5, 2.85
BX, BW = 4.1, 2.7
CX, CW = 7.2, 2.65
LN = "#2D3748"

# ---- column A: perception hierarchy
per = c.classbox(AX, 0.35, AW, "Perception", stereo="abstract", kind="percep",
                 attrs=["mode: str", "source: str"],
                 methods=["observe() -> tuple", "advance(lights)", "lane_metrics()", "frames() -> dict", "close()"])
vid = c.classbox(AX, 3.4, AW, "VideoPerception", kind="percep",
                 attrs=["feeds: list", "PAIR_GAP_S = 0.3"], methods=["observe() -> tuple", "frames() -> dict"])
sp = c.classbox(AX, 7.3, AW, "SumoPerception", kind="percep",
                attrs=["sim: SumoSim", "profile: DemandProfile"],
                methods=["observe() -> tuple", "advance(lights)", "lane_metrics()"])

# ---- column B: video internals + executor stub
stub = c.box(BX, 0.35, 2.4, 0.95, "PhaseExecutor\n(previous figure)", kind="safety", dashed=True)
fs_ = c.classbox(BX, 2.8, BW, "FrameSource", kind="percep", attrs=["src: str", "live: bool", "fps: float"],
                 methods=["read()", "read_after(gap_s)", "close()"])
vd = c.classbox(BX, 5.5, BW, "VehicleDetector", kind="percep",
                attrs=["model_path: str", "confidence = 0.40", "iou = 0.45"], methods=["detect(frame) -> list"])

# ---- column C: training environment and simulator
env = c.classbox(CX, 0.35, CW, "TrafficSignalEnv", stereo="gym.Env", kind="train",
                 attrs=["profiles: dict", "episode_seconds = 1200", "decision_interval = 5", "obs_noise = 0.10"],
                 methods=["reset()", "step(action)", "close()", "-_snapshot()"])
ss = c.classbox(CX, 4.55, CW, "SumoSim", kind="percep",
                attrs=["profile: DemandProfile", "duration: int", "t: int"],
                methods=["start()", "warmup(executor)", "step(lights)", "counts()", "queues()",
                         "reward_queues()", "approach_metrics()", "summary()", "close()"])
dp = c.classbox(CX, 9.0, CW, "DemandProfile", stereo="dataclass", kind="train",
                attrs=["name: str", "rates: list[float]", "hour_start, hour_end"], methods=["sample_hour(rng)"])

# ---- relationships
# inheritance (left bus)
bus = AX - 0.22
ym = per.cy + 0.5
c.arrow([(bus, vid.cy), (bus, ym), (AX, ym)], head="tri")
c.line([(AX, vid.cy), (bus, vid.cy)], color=LN, lw=1.8, z=3)
c.line([(AX, sp.cy), (bus, sp.cy)], color=LN, lw=1.8, z=3)
c.line([(bus, sp.cy), (bus, vid.cy)], color=LN, lw=1.8, z=3)
# Video owns FrameSource (4) and VehicleDetector
c.arrow([vid.at("r", 0.3), fs_.at("l", 0.3)], head="open", tail="dia_f", label="4", lpos=0.5, loff=(0, -0.25))
c.arrow([vid.at("r", 0.62), (3.725, vid.y + 0.62 * vid.h), (3.725, vd.y + 0.5), (BX, vd.y + 0.5)], head="open")
# SumoPerception owns SumoSim
y_sp = sp.y + 0.8
c.arrow([(AX + AW, y_sp), (CX, y_sp)], head="open", tail="dia_f")
# Env owns SumoSim, uses profiles, owns PhaseExecutor
c.arrow([env.at("b", 0.5), ss.at("t", 0.5)], head="open", tail="dia_f", label="1 per episode", lpos=0.5, loff=(-0.1, 0), lha="right")
c.arrow([(CX, 0.8), (BX + 2.4, 0.8)], head="open", tail="dia_f")
# SumoSim uses DemandProfile
c.arrow([ss.at("b", 0.5), dp.at("t", 0.5)], head="open", dashed=True, label="uses", lpos=0.5, loff=(0.5, 0))

c.text(0.5, 11.4, "solid + diamond = owns,  dashed + open arrow = uses,  hollow triangle = inherits",
       ha="left", color="#4A5568", italic=True)
c.save(os.path.join(HERE, "..", "fig_class_diagram_b.png"))
