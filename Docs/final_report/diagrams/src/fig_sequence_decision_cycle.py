import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from seqlib import Seq

parts = [("E", "Edge\nController", "edge", 0.85), ("P", "Perception", "percep", 2.2),
         ("L", "Policy", "edge", 3.55), ("X", "Phase\nExecutor", "safety", 4.9),
         ("O", "Signal\nOutput", "hw", 6.25), ("S", "Central\nserver", "server", 7.6),
         ("D", "Dash-\nboard", "ui", 8.95)]
s = Seq(10, 12.0, parts)
c = s.c
s.lifelines(11.55)
s.activation("E", 1.35, 10.95)

s.msg("E", "P", 1.55, "observe()")
s.msg("P", "E", 2.1, "counts, queues", ret=True)
s.self_msg("E", 2.45, "apply pending operator command")
s.frame(0.3, 3.35, 5.55, 6.4, "opt", "control = ai and t mod 5 = 0")
s.self_msg("E", 3.95, "build Snapshot")
s.msg("E", "L", 4.8, "select(Snapshot)")
s.msg("L", "E", 5.35, "approach", ret=True)
s.msg("E", "X", 5.95, "request(approach)")
s.msg("E", "X", 6.95, "tick(1 s, queues)")
s.msg("X", "E", 7.5, "lights()", ret=True)
s.msg("E", "O", 8.05, "apply(lights)")
s.msg("E", "P", 8.6, "advance(lights)")
s.self_msg("E", 8.95, "build report")
s.msg("E", "S", 9.95, "POST /edge/report")
s.msg("S", "E", 10.5, "pending command, or none", ret=True)
c.arrow([(7.68, 11.15), (8.87, 11.15)], head="open")
s.n += 1
c.text(8.3, 10.8, f"{s.n}  push state", bg="white", z=7)
c.text(8.3, 11.35, "WebSocket, 1 Hz", bg="white", z=7)

c.save(os.path.join(HERE, "..", "fig_sequence_decision_cycle.png"))
