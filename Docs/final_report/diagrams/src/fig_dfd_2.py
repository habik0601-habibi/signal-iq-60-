import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dg import Canvas, PAL, Obj
from dfdlib import proc, entity
from matplotlib.patches import Rectangle

NL = chr(10)
c = Canvas(10, 11.2)
CX = 4.0
p31 = proc(c, CX, 1.6, "3.1", "Apply operator" + NL + "command", kind="safety", w=3.0, h=1.5)
p32 = proc(c, CX, 3.9, "3.2", "Register" + NL + "request", kind="safety", w=3.0, h=1.5)
p33 = proc(c, CX, 6.2, "3.3", "Advance" + NL + "phase clock", kind="safety", w=3.0, h=1.5)
p34 = proc(c, CX, 8.7, "3.4", "Produce lights" + NL + "and signal state", kind="safety", w=3.0, h=1.8)

# local data store (vertical)
SX, SW, SY0, SY1 = 6.6, 0.7, 0.9, 7.6
f, e = PAL["train"]
c.ax.add_patch(Rectangle((SX, SY0), SW, SY1 - SY0, fc=f, ec="none", zorder=2))
c.ax.plot([SX, SX], [SY0, SY1], color=e, lw=2.0, zorder=3)
c.ax.plot([SX + SW, SX + SW], [SY0, SY1], color=e, lw=2.0, zorder=3)
c.text(SX + SW / 2, (SY0 + SY1) / 2, "L1  Phase state (in memory)", rot=90, bold=True)

# external processes / entities (left)
e5 = entity(c, 0.05, 1.15, 1.5, 0.9, "5.0 Report" + NL + "and relay")
e2 = entity(c, 0.05, 3.45, 1.5, 0.9, "2.0 Choose" + NL + "approach")
e1 = entity(c, 0.05, 5.75, 1.5, 0.9, "1.0 Perceive" + NL + "traffic")
e4 = entity(c, 0.05, 8.05, 1.5, 0.9, "4.0 Drive" + NL + "output")
e5b = entity(c, 0.05, 9.75, 1.5, 0.9, "5.0 Report" + NL + "and relay")

c.arrow([e5.at("r"), p31.toward((1.55, 1.6))], label="operator" + NL + "command", lpos=0.5, loff=(0.2, -0.48))
c.arrow([e2.at("r"), p32.toward((1.55, 3.9))], label="requested" + NL + "approach", lpos=0.5, loff=(0.2, -0.48))
c.arrow([e1.at("r"), p33.toward((1.55, 6.2))], label="queues", lpos=0.5, loff=(0, -0.28))
c.arrow([p31.at("b"), p32.at("t")], label="forced" + NL + "approach", lpos=0.5, loff=(0.1, 0), lha="left")
# to / from the store
c.arrow([p31.toward((SX, 1.6)), (SX, 1.6)], label="flags", lpos=0.5, loff=(0, -0.25))
c.arrow([p32.toward((SX, 3.9)), (SX, 3.9)], label="target", lpos=0.5, loff=(0, -0.25))
c.arrow([p33.toward((SX, 6.2)), (SX, 6.2)], tail="filled", label="phase," + NL + "timers", lpos=0.5, loff=(0.2, -0.48))
c.arrow([(SX + SW / 2, SY1), (SX + SW / 2, 8.7), p34.toward((SX + SW / 2, 8.7))], label="phase," + NL + "holder", lpos=0.75, loff=(0.1, 0), lha="left")
# outputs
c.arrow([p34.toward((1.55, 8.5)), e4.at("r")], label="lights", lpos=0.5, loff=(0, -0.3))
c.arrow([p34.toward((1.55, 9.8)), e5b.at("r")], label="phase," + NL + "signal state", lpos=0.5, loff=(0.3, 0.45))

# code mapping note
c.box(7.5, 1.0, 2.45, 3.6, "PhaseExecutor methods" + NL + "3.1 preempt()," + NL + "      hold_all_red()," + NL + "      release()" + NL + "3.2 request()" + NL + "3.3 tick()" + NL + "3.4 lights()," + NL + "      signal_state()",
      kind="train", fill="#FFF8DC", edge="#B7791F", dashed=True, ha="left", ls=1.2)
c.save(os.path.join(HERE, "..", "fig_dfd_2.png"))
