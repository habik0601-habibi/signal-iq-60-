import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from seqlib import Seq

parts = [("O", "Traffic\noperator", "ext", 0.9), ("D", "Dashboard\n(browser)", "ui", 2.5),
         ("S", "Central\nserver", "server", 4.1), ("E", "Edge\nController", "edge", 5.7),
         ("X", "Phase\nExecutor", "safety", 7.3), ("U", "Signal\nOutput", "hw", 8.9)]
H = 11.8
s = Seq(10, H, parts, box_w=1.3)
c = s.c
s.lifelines(H - 0.3)
y = 1.65
P = 0.5       # pitch of a plain message
Q = 0.6       # pitch after a self message

s.msg("O", "D", y, 'click "Force green"'); y += P
s.msg("D", "S", y, "POST /override (server stores command)"); y += P
s.msg("S", "D", y, "success", ret=True); y += P + 0.1
s.sep(y, "within about 1 s: next status report from the edge"); y += 0.5
s.msg("E", "S", y, "POST /edge/report (1 Hz)"); y += P
s.msg("S", "E", y, "command: force lane", ret=True); y += P
s.msg("E", "X", y, "apply command: preempt(lane)"); y += P - 0.05
fy0 = y
y += 0.62
s.msg("E", "X", y, "request(lane), tick(1 s)"); y += P
s.msg("X", "E", y, "lights(): Y 3 s, R 1 s, then G", ret=True); y += P
s.msg("E", "U", y, "apply(lights)"); y += P - 0.1
s.frame(4.6, fy0, 9.75, y, "loop", "every second while control = override"); y += 0.35
s.msg("E", "S", y, "POST /edge/report (control = override)"); y += P
s.msg("S", "D", y, "push state (WebSocket)", async_=True); y += P + 0.1
s.sep(y, "later: operator returns control (or the forced green expires)"); y += 0.5
s.msg("O", "D", y, 'click "Resume AI"'); y += P
s.msg("D", "S", y, "POST /override/release (stores command)"); y += P
s.msg("E", "S", y, "POST /edge/report"); y += P
s.msg("S", "E", y, "command: auto", ret=True); y += P
s.msg("E", "X", y, "resume AI: release()"); y += P
print("end y", y)
c.save(os.path.join(HERE, "..", "fig_sequence_override.png"))
