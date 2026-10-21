import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dg import Canvas
from dfdlib import entity
c = Canvas(10, 9.0)
CX, CY, A, B = 5.0, 4.5, 1.6, 1.2
c.ellipse(CX, CY, 2 * A, 2 * B, "0\nSignal-IQ\nsystem", kind="edge", lw=2.6)
def ex(y, side):   # x on ellipse boundary at height y
    return CX + (1 if side == "r" else -1) * A * math.sqrt(1 - ((y - CY) / B) ** 2)
def ey(x, side):   # y on ellipse boundary at x
    return CY + (1 if side == "b" else -1) * B * math.sqrt(1 - ((x - CX) / A) ** 2)
entity(c, 0.2, 0.4, 2.7, 1.1, "Cameras or\nrecorded footage")
entity(c, 3.65, 0.3, 2.7, 1.0, "Developer or\ntrainer")
entity(c, 7.1, 0.4, 2.7, 1.3, "Arduino signal\ncontroller\n(planned, FYP-II)", dashed=True)
entity(c, 0.2, 6.9, 2.7, 1.1, "SUMO traffic\nsimulator")
entity(c, 7.1, 6.8, 2.7, 1.2, "Dashboard and\noperator")

c.arrow([(1.55, 1.5), (1.55, 3.9), (ex(3.9, "l"), 3.9)], label="video frames", lpos=0.3, loff=(0.95, 0))
c.arrow([(4.4, 1.3), (4.4, ey(4.4, "t"))], label="train / evaluate\ncommands", lpos=0.5, loff=(-0.95, 0))
c.arrow([(5.6, ey(5.6, "t")), (5.6, 1.3)], label="model file,\nresults", lpos=0.8, loff=(0.88, 0))
c.arrow([(ex(3.55, "r"), 3.55), (7.7, 3.55), (7.7, 1.7)], label="light commands", lpos=0.75, loff=(-0.1, 0), lha="right")
c.arrow([(8.6, 1.7), (8.6, 4.2), (ex(4.2, "r"), 4.2)], label="status\nread-back", lpos=0.25, loff=(0.8, 0))
c.arrow([(1.0, 6.9), (1.0, 5.0), (ex(5.0, "l"), 5.0)], label="counts,\nstopped vehicles", lpos=0.82, loff=(0.0, -0.45), lha="left")
c.arrow([(ex(5.55, "l"), 5.55), (2.2, 5.55), (2.2, 6.9)], label="light states", lpos=0.8, loff=(0.1, 0), lha="left")
c.arrow([(ex(5.4, "r"), 5.4), (7.7, 5.4), (7.7, 6.8)], label="live state,\nframes", lpos=0.8, loff=(-0.1, 0), lha="right")
c.arrow([(8.6, 6.8), (8.6, 4.8), (ex(4.8, "r"), 4.8)], label="operator\ncommands", lpos=0.4, loff=(0.1, 0), lha="left")
c.save(os.path.join(HERE, "..", "fig_dfd_0.png"))
