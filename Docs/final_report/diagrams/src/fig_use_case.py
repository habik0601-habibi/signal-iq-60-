import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dg import Canvas, PAL

# Final-phase use case diagram: three dashboard roles (generalisation viewer <- operator <- administrator),
# the developer, the camera source and the RL agent.  UC numbers follow Table uc_summary in Chapter 2.
c = Canvas(10, 12.2)

c.region(1.55, 0.35, 6.85, 11.5, "Signal-IQ", kind="ext", alpha=0.0, lw=2.0, title_pos="tl")

LX, RX, W, H = 3.25, 6.75, 2.75, 0.82

# ---- dashboard use cases (left column)
signin = c.ellipse(LX, 1.35, W, H, "Sign in (UC-09)", kind="ui")
monitor = c.ellipse(LX, 2.35, W, H, "Monitor junction\n(UC-01)", kind="ui")
analytics = c.ellipse(LX, 3.35, W, H, "View analytics,\nexport (UC-10)", kind="ui")
force = c.ellipse(LX, 4.75, W, H, "Force green\n(UC-02)", kind="ui")
hold = c.ellipse(LX, 5.75, W, H, "Hold all-red\n(UC-03)", kind="ui")
resume = c.ellipse(LX, 6.75, W, H, "Resume AI control\n(UC-04)", kind="ui")
amb = c.ellipse(LX, 7.75, W, H, "Send simulated\nambulance (UC-08)", kind="ui")
lanes = c.ellipse(LX, 8.75, W, H, "Draw lane regions\n(UC-11)", kind="ui")
admin_uc = c.ellipse(LX, 10.35, W, H, "Manage accounts,\nthresholds (UC-09)", kind="ui")

# ---- developer and automated use cases (right column)
train = c.ellipse(RX, 2.6, W, H, "Train RL agent\n(UC-06)", kind="train")
evalu = c.ellipse(RX, 3.6, W, H, "Evaluate controllers\n(UC-05)", kind="train")
tune = c.ellipse(RX, 4.6, W, H, "Fine-tune, measure\ndetector (UC-12)", kind="train")
shadow = c.ellipse(RX, 7.2, W, H, "Run shadow mode\n(UC-07)", kind="percep")
sumo = c.ellipse(RX, 8.6, W, H, "Run closed-loop\nSUMO demo (UC-08)", kind="percep")

# ---- actors
c.actor(0.75, 1.7, "Viewer", kind="ui")
c.actor(0.75, 5.9, "Operator", kind="ui")
c.actor(0.75, 9.9, "Admin-\nistrator", kind="ui")
c.actor(9.2, 3.0, "Developer /\ntrainer", kind="train")
c.actor(9.2, 6.6, "Camera /\nvideo", kind="percep")
c.actor(9.2, 9.4, "RL agent", kind="edge")

# generalisation: operator is a viewer, administrator is an operator
c.arrow([(0.75, 5.72), (0.75, 3.15)], head="tri", color=PAL["ui"][1], lw=1.6)
c.arrow([(0.75, 9.72), (0.75, 7.25)], head="tri", color=PAL["ui"][1], lw=1.6)


def assoc(a_pt, shape_pt, color):
    c.arrow([a_pt, shape_pt], head="none", color=color, lw=1.5)


for s in (signin, monitor, analytics):
    assoc((1.12, 2.1), s.at("l"), PAL["ui"][1])
for s in (force, hold, resume, amb, lanes):
    assoc((1.12, 6.3), s.at("l"), PAL["ui"][1])
assoc((1.12, 10.3), admin_uc.at("l"), PAL["ui"][1])

for s in (train, evalu, tune, shadow, sumo):
    assoc((8.85, 3.4), s.at("r"), PAL["train"][1])
assoc((8.85, 7.0), shadow.at("r"), PAL["percep"][1])
for s in (shadow, sumo):
    assoc((8.85, 9.8), s.at("r"), PAL["edge"][1])

c.save(os.path.join(HERE, "..", "fig_use_case.png"))
