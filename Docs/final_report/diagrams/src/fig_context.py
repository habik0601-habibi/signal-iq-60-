import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dg import Canvas

c = Canvas(10, 9.2)

# ---- system in the middle
sysb = c.box(3.4, 3.0, 3.1, 2.1, "adaptive traffic-signal\ncontrol system\n(edge node + central server)",
             kind="edge", head="Signal-IQ", lw=2.6, rad=0.25)

# ---- external entities
cam = c.box(0.2, 0.4, 2.7, 1.3, "Cameras /\nrecorded footage", kind="ext")
dev = c.box(3.55, 0.4, 2.8, 1.1, "Developer / trainer", kind="ext")
ard = c.box(7.1, 0.4, 2.7, 1.3, "Arduino signal\ncontroller + LEDs\n(planned, FYP-II)", kind="ext", dashed=True)
sumo = c.box(0.2, 6.5, 2.7, 1.3, "SUMO traffic\nsimulator", kind="ext")
dash = c.box(7.1, 6.0, 2.7, 1.2, "Central dashboard\n(browser)", kind="ext")
opr = c.box(7.1, 8.1, 2.7, 0.8, "Traffic operator", kind="ext")

# ---- flows
# cameras -> system
c.arrow([(1.55, 1.7), (1.55, 3.45), (3.4, 3.45)], label="video frames\nN, E, S, W", lpos=0.42, loff=(0.95, 0.0))
# developer <-> system
c.arrow([(4.35, 1.5), (4.35, 3.0)], label="train / evaluate\ncommands", lpos=0.5, loff=(-0.88, 0))
c.arrow([(5.6, 3.0), (5.6, 1.5)], label="model file,\nresults", lpos=0.7, loff=(0.85, 0))
# system -> arduino (commands), arduino -> system (status)
c.arrow([(6.5, 3.45), (7.6, 3.45), (7.6, 1.7)], label="light commands\nL,GRRR  1 Hz", lpos=0.72, loff=(-0.98, 0))
c.arrow([(8.55, 1.7), (8.55, 4.0), (6.5, 4.0)], label="status\nread-back", lpos=0.22, loff=(0.8, 0.0))
# sumo <-> system
c.arrow([(0.9, 6.5), (0.9, 4.45), (3.4, 4.45)], label="vehicle counts,\nstopped vehicles", lpos=0.72, loff=(0.0, -0.42))
c.arrow([(3.4, 4.9), (2.2, 4.9), (2.2, 6.5)], label="light states\n(TraCI)", lpos=0.62, loff=(0.8, 0.0))
# system -> dashboard, dashboard -> system
c.arrow([(6.5, 4.6), (7.7, 4.6), (7.7, 6.0)], label="live state,\nframes", lpos=0.82, loff=(-0.88, 0.0))
c.arrow([(8.6, 6.0), (8.6, 5.1), (6.5, 5.1)], label="override\ncommands", lpos=0.18, loff=(0.8, 0.12))
# dashboard <-> operator
c.arrow([(8.45, 7.2), (8.45, 8.1)], head="filled", tail="filled", label="views state,\nclicks override", lpos=0.5, loff=(-1.0, 0))

c.save(os.path.join(HERE, "..", "fig_context.png"))
