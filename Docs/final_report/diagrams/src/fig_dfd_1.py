import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dg import Canvas, LINE
from dfdlib import proc, store, entity

c = Canvas(10, 12.6)
CX = 4.0
p1 = proc(c, CX, 1.5, "1.0", "Perceive\ntraffic", kind="percep")
p2 = proc(c, CX, 3.8, "2.0", "Choose\napproach", kind="edge")
p3 = proc(c, CX, 6.1, "3.0", "Enforce safe\nphase", kind="safety")
p4 = proc(c, CX, 8.4, "4.0", "Drive signal\noutput", kind="hw")
p5 = proc(c, 8.6, 2.6, "5.0", "Report and\nrelay state", kind="server")
p6 = proc(c, 4.5, 10.9, "6.0", "Train and\nevaluate", kind="train")

cam = entity(c, 0.1, 0.25, 1.9, 0.8, "Cameras or\nfootage")
sumo = entity(c, 0.1, 1.35, 1.9, 0.8, "SUMO\nsimulator")
d1 = store(c, 0.1, 4.6, 2.3, "D1", "RL model file")
d4 = store(c, 7.3, 0.2, 2.6, "D4", "Server state")
dash = entity(c, 7.3, 4.3, 2.6, 0.9, "Dashboard and\noperator")
ard = entity(c, 7.3, 7.9, 2.6, 1.4, "Arduino signal\ncontroller\n(planned)", dashed=True)
sumo2 = entity(c, 0.1, 9.1, 1.9, 0.8, "SUMO\nsimulator")
d2 = store(c, 0.1, 10.4, 2.3, "D2", "Demand profiles")
d1b = store(c, 0.1, 11.6, 2.3, "D1", "RL model file")
dev = entity(c, 7.3, 10.2, 2.6, 0.9, "Developer or\ntrainer")
d3 = store(c, 7.3, 11.6, 2.6, "D3", "Results files")

# inputs to 1.0
c.arrow([(2.0, 0.65), p1.toward((2.0, 0.65))], label="video frames", lpos=0.3, loff=(0.55, -0.4))
c.arrow([(2.0, 1.75), p1.toward((2.0, 1.75))], label="counts,\nqueues", lpos=0.5, loff=(0.25, 0.58), lha="center")
# main chain
c.arrow([p1.at("b"), p2.at("t")], label="counts, queues", lpos=0.5, loff=(0.12, 0), lha="left")
c.arrow([d1.at("r"), p2.toward((2.4, 4.9))], label="model", lpos=0.5, loff=(0.0, 0.35))
c.arrow([p2.at("b"), p3.at("t")], label="requested\napproach", lpos=0.5, loff=(0.12, 0), lha="left")
c.arrow([p3.at("b"), p4.at("t")], label="lights", lpos=0.5, loff=(0.12, 0), lha="left")
# queues down / lights (SUMO) up, right-hand route
c.arrow([p1.toward((5.75, 2.0)), (5.75, 2.0), (5.75, 5.75), p3.toward((5.75, 5.75))], tail="filled")
c.text(5.75, 4.75, "queues down,\nlights up\n(SUMO only)", bg="white", ls=1.15)
# status bus
BUS = 6.7
for pr, y in ((p1, 1.5), (p2, 3.8), (p3, 6.1)):
    c.line([(pr.toward((BUS, y))[0], y), (BUS, y)], color=LINE, lw=1.8, z=3)
q = (4.0 + 1.2 * (1 - (0.6 / 0.7) ** 2) ** 0.5, 7.8)
c.line([q, (BUS, q[1])], color=LINE, lw=1.8, z=3)
c.line([(BUS, 1.5), (BUS, q[1])], color=LINE, lw=1.8, z=3)
c.arrow([(BUS, 2.6), p5.toward((BUS, 2.6))], label="status", lpos=0.5, loff=(0.0, -0.25))
c.arrow([p5.at("t", 0.5), d4.at("b", 0.5)], tail="filled", label="state", lpos=0.5, loff=(0.1, 0.0), lha="left")
# dashboard
c.arrow([(8.0, p5.toward((8.0, 4.3))[1]), (8.0, 4.3)], label="live state", lpos=0.5, loff=(-0.1, 0), lha="right")
c.arrow([(9.5, 4.3), (9.5, p5.toward((9.5, 4.3))[1])], label="commands", lpos=0.5, loff=(-0.1, 0), lha="right")
# operator command 5.0 -> 3.0
c.arrow([p5.toward((7.5, 3.3)), (6.95, 3.3), (6.95, 6.6), p3.toward((6.95, 6.6))],
        label="operator\ncommand", lpos=0.9, loff=(0.0, 0.5))
# 4.0 <-> Arduino
c.arrow([p4.toward((7.3, 8.5)), (7.3, 8.5)], label="L,GRRR", lpos=0.5, loff=(0.0, -0.25))
c.arrow([(7.3, 9.05), p4.toward((7.3, 9.05))], label="status", lpos=0.5, loff=(0.0, 0.25))
# 6.0
c.arrow([sumo2.at("r"), p6.toward((2.0, 9.4))], tail="filled", label="lights,\ncounts", lpos=0.5, loff=(-0.2, -0.5))
c.arrow([d2.at("r"), p6.toward((2.4, 10.7))], label="profiles", lpos=0.5, loff=(0.0, -0.3))
c.arrow([p6.toward((2.4, 11.5)), d1b.at("r")], label="model", lpos=0.5, loff=(0.0, 0.3))
c.arrow([dev.at("l"), p6.toward((7.3, 10.7))], label="commands", lpos=0.5, loff=(0, -0.3))
c.arrow([p6.toward((6.0, 11.5)), d3.at("l")], label="results", lpos=0.5, loff=(0.0, 0.3))
c.save(os.path.join(HERE, "..", "fig_dfd_1.png"))
