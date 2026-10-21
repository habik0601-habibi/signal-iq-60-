import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dg import Canvas, PAL

c = Canvas(10, 13.2)
EXT = "\u00abextend\u00bb"

# system boundary
c.region(1.5, 0.4, 6.95, 12.4, "Signal-IQ", kind="ext", alpha=0.0, lw=2.0, title_pos="tl")

LX = 3.1
H = 0.9
# ---- operator group
force = c.ellipse(LX, 2.0, 2.7, H, "Force green on\nan approach", kind="ui")
hold = c.ellipse(LX, 3.1, 2.7, H, "Hold all-red", kind="ui")
resume = c.ellipse(LX, 4.2, 2.7, H, "Resume AI control", kind="ui")
monitor = c.ellipse(7.0, 3.1, 2.5, 1.1, "Monitor\nintersection", kind="ui")

# ---- developer group (order chosen so that association lines do not cross ellipses)
evalu = c.ellipse(LX, 5.9, 3.0, H, "Evaluate controllers", kind="train")
train = c.ellipse(LX, 7.0, 3.0, H, "Train RL agent", kind="train")
build = c.ellipse(LX, 8.25, 3.0, H, "Build demand profile\nfrom footage", kind="train")
shadow = c.ellipse(LX, 9.45, 3.0, H, "Run shadow-mode\non footage", kind="percep")
drive = c.ellipse(LX, 10.7, 3.0, H, "Drive LED signal\nvia Arduino (planned)", kind="hw", dashed=True)
sumo = c.ellipse(LX, 11.95, 3.0, H, "Run closed-loop\nSUMO demo", kind="percep")

# ---- actors
c.actor(0.75, 3.0, "Traffic\nOperator", kind="ui")
c.actor(0.75, 8.1, "Developer /\nTrainer", kind="train")
c.actor(9.2, 8.0, "Camera /\nvideo source", kind="percep")
c.actor(9.2, 9.75, "Arduino\ncontroller", kind="hw")
c.actor(9.2, 11.55, "RL agent", kind="edge")

def assoc(a_pt, shape_pt, color):
    c.arrow([a_pt, shape_pt], head="none", color=color, lw=1.6)

ob = (1.15, 3.45)
for s in (force, hold, resume):
    assoc(ob, s.at("l"), PAL["ui"][1])
c.arrow([(0.75, 2.75), (0.75, 1.15), (7.0, 1.15), (7.0, monitor.y)], head="none", color=PAL["ui"][1], lw=1.6)

db = (1.15, 8.55)
for s in (evalu, train, build, shadow, sumo):
    assoc(db, s.at("l"), PAL["train"][1])

camb = (8.85, 8.75)
assoc(camb, build.at("r"), PAL["percep"][1])
assoc(camb, shadow.at("r"), PAL["percep"][1])
assoc((8.85, 10.3), drive.at("r"), PAL["hw"][1])
rlb = (8.85, 12.0)
assoc(rlb, shadow.at("r"), PAL["edge"][1])
assoc(rlb, sumo.at("r"), PAL["edge"][1])

# ---- extend relations (dashed, open arrow, from extending to base)
for s, lp, lo in ((force, 0.35, (0, 0)), (hold, 0.5, (0, -0.27)), (resume, 0.35, (0, 0))):
    p0 = s.toward(monitor.c)
    p1 = monitor.toward(s.c)
    c.arrow([p0, p1], head="open", dashed=True, label=EXT, lpos=lp, loff=lo)
c.arrow([drive.at("t"), shadow.at("b")], head="open", dashed=True, label=EXT, lpos=0.5, loff=(0.7, 0))
c.arrow([drive.at("b"), sumo.at("t")], head="open", dashed=True, label=EXT, lpos=0.5, loff=(0.7, 0))
c.arrow([build.at("t"), train.at("b")], head="open", dashed=True, label=EXT, lpos=0.5, loff=(0.7, 0))

c.save(os.path.join(HERE, "..", "fig_use_case.png"))
