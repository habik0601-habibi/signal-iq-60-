import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dg import Canvas, LINE
NL = chr(10)
c = Canvas(10, 13.45)
CX = 3.2
BW = 4.0

def act(y, h, text, kind="edge"):
    return c.box(CX - BW / 2, y, BW, h, text, kind=kind)

c.dot(CX, 0.25, r=0.13)
b1 = act(0.6, 0.65, "Observe: counts and queues", "percep")
b2 = act(1.6, 0.65, "Apply pending operator command", "ui")
da = c.diamond(CX, 3.35, 4.2, 1.3, "control = override?")
db = c.diamond(CX, 5.0, 4.2, 1.5, "control = ai and" + NL + "t mod 5 = 0?")
ya = c.box(6.4, 3.0, 3.5, 0.7, "request(override lane)", kind="edge")
yb = c.box(6.4, 4.45, 3.5, 1.1, "Snapshot, policy.select," + NL + "request(choice)", kind="edge")
MY = 6.15
b3 = act(6.5, 0.65, "executor.tick(1 s, queues)", "safety")
b4 = act(7.45, 0.65, "output.apply(lights)", "hw")
b5 = act(8.4, 0.65, "perception.advance(lights)", "percep")
b6 = act(9.35, 0.65, "build report", "server")
dc = c.diamond(CX, 11.0, 4.2, 1.3, "server reachable?")
b7 = act(12.0, 0.65, "POST /edge/report, read command", "server")
nb = c.box(6.4, 10.55, 3.5, 0.9, "no command;" + NL + "retry every 5 s", kind="legacy")
note = c.box(6.4, 6.55, 3.5, 3.3, "Operator command:" + NL + "force: control = override," + NL + "   preempt(approach)" + NL + "all_red: hold_all_red()" + NL + "auto, or force expired:" + NL + "   release()",
             kind="ui", dashed=True, ha="left", fill="#FFF8F0")

c.arrow([(CX, 0.38), (CX, 0.6)])
c.arrow([b1.at("b"), b2.at("t")])
c.arrow([b2.at("b"), da.at("t")])
c.arrow([da.at("r"), ya.at("l")], label="yes", lpos=0.5, loff=(0, -0.25))
c.arrow([da.at("b"), db.at("t")], label="no", lpos=0.5, loff=(0.3, 0))
c.arrow([db.at("r"), yb.at("l")], label="yes", lpos=0.5, loff=(0, -0.25))
c.arrow([db.at("b"), (CX, MY)], head="none", label="no", lpos=0.5, loff=(0.3, 0))
c.line([(CX, MY), (9.7, MY)], color=LINE, lw=1.8, z=3)
c.arrow([(CX, MY), b3.at("t")])
c.arrow([ya.at("r"), (9.7, 3.35), (9.7, MY)], head="none")
c.arrow([yb.at("b"), (8.15, MY)], head="none")
c.arrow([b3.at("b"), b4.at("t")])
c.arrow([b4.at("b"), b5.at("t")])
c.arrow([b5.at("b"), b6.at("t")])
c.arrow([b6.at("b"), dc.at("t")])
c.arrow([dc.at("b"), b7.at("t")], label="yes", lpos=0.5, loff=(0.3, 0))
c.arrow([dc.at("r"), nb.at("l")], label="no", lpos=0.5, loff=(0, -0.25))
MG = 13.0
c.line([(CX, b7.y + b7.h), (CX, MG)], color=LINE, lw=1.8, z=3)
c.arrow([nb.at("b"), (8.15, MG)], head="none")
c.line([(8.15, MG), (CX, MG)], color=LINE, lw=1.8, z=3)
c.arrow([(CX, MG), (0.5, MG), (0.5, 0.93), (b1.x, 0.93)], label="next tick (1 s)", lpos=0.12, loff=(1.05, 0))
c.save(os.path.join(HERE, "..", "fig_activity_decision.png"))
