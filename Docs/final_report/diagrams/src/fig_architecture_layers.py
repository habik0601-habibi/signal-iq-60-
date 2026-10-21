import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dg import Canvas, GREY

c = Canvas(10, 11.35)

def row(y, kind, items, title, x0=0.2, w=9.6, bw=2.8, gap=0.2):
    c.region(x0, y, w, 1.85, title, kind=kind, alpha=0.35)
    n = len(items)
    total = n * bw + (n - 1) * gap
    xs = x0 + (w - total) / 2
    out = []
    for i, t in enumerate(items):
        out.append(c.box(xs + i * (bw + gap), y + 0.62, bw, 1.05, t, kind=kind))
    return out

# 1 presentation
p = row(0.3, "ui", ["Dashboard page", "IntersectionDetail\n+ AerialView", "api/client.ts\nAxios + WebSocket"],
        "Presentation layer (React)")
# 2 API
a = row(2.95, "server", ["REST endpoints", "WebSocket\n/ws/live", "AppState\n(in-memory)"],
        "API layer (FastAPI central server)")
# 3 decision
d = row(5.65, "edge", ["EdgeController", "Policies\nRL | rule | fixed", "PhaseExecutor\n(safety layer)"],
        "Decision layer (edge node)")
# 4 perception | actuation
c.region(0.2, 8.05, 4.7, 1.85, "Perception layer", kind="percep", alpha=0.35)
pv = c.box(0.35, 8.67, 2.15, 1.05, "VideoPerception\n(YOLO)", kind="percep")
ps = c.box(2.6, 8.67, 2.15, 1.05, "SumoPerception\n(SUMO)", kind="percep")
c.region(5.1, 8.05, 4.7, 1.85, "Actuation layer", kind="hw", alpha=0.35)
ao = c.box(5.25, 8.67, 2.15, 1.05, "SignalOutput\nSim | Arduino", kind="hw")
af = c.box(7.5, 8.67, 2.15, 1.05, "Arduino + LEDs\n(planned)", kind="hw", dashed=True)

# arrows: uses / depends on
c.arrow([(5.0, 2.15), (5.0, 2.95)], label="HTTP + WebSocket", lpos=0.5, loff=(0.12, 0), lha="left", lbg=None)
c.arrow([(5.0, 5.65), (5.0, 4.8)], label="POST /edge/report, command in reply", lpos=0.5, loff=(0.12, 0.28), lha="left", lbg=None)
c.line([(0.2, 5.22), (9.8, 5.22)], color=GREY, lw=1.6, dashed=True)
c.text(0.25, 5.05, "network boundary: HTTP only", ha="left", italic=True, color="#4A5568")
c.arrow([(2.6, 7.5), (2.6, 8.05)], label="Perception\ninterface", lpos=0.5, loff=(0.12, 0), lha="left", lbg=None)
c.arrow([(7.4, 7.5), (7.4, 8.05)], label="SignalOutput\ninterface", lpos=0.5, loff=(0.12, 0), lha="left", lbg=None)

c.box(0.2, 10.05, 9.6, 1.1,
      "Arrow = 'uses'.  Dashboard and edge are both clients of the server;\n"
      "the server never calls the edge.  Policies see only a Snapshot,\n"
      "never YOLO or SUMO objects.",
      kind="white", dashed=True, fill="#FFFDF5", edge="#B7791F")

c.save(os.path.join(HERE, "..", "fig_architecture_layers.png"))
