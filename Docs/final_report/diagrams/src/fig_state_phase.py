# -*- coding: utf-8 -*-
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dg import Canvas

GE = "\u2265"   # >=
NE = "\u2260"   # !=
c = Canvas(10, 10.2)

green = c.box(0.5, 2.1, 2.4, 1.4, "holder G, others R\nup to 60 s", kind="hw", head="GREEN")
yellow = c.box(7.1, 2.1, 2.4, 1.4, "holder Y, others R\n3 s", kind="percep", head="YELLOW", fill="#FFF3C4", edge="#B7791F")
allred = c.box(3.8, 5.4, 2.4, 1.4, "all lights R\n1 s", kind="safety", head="ALL_RED")
hold = c.box(3.8, 8.2, 2.4, 1.4, "all lights R\nuntil release()", kind="ui", head="ALL_RED (held)")

# initial
c.dot(1.7, 1.3, r=0.14)
c.arrow([(1.7, 1.44), (1.7, 2.1)], label="reset()", lpos=0.5, loff=(0.7, 0), lbg=None)

# GREEN -> YELLOW
c.arrow([green.at("r", 0.5), yellow.at("l", 0.5)])
c.text(5.0, 1.78, f"request(a), a {NE} holder, green {GE} 10 s\nor green {GE} 60 s and a queue waits\nor preempt(a), min green skipped\nor hold_all_red()", ls=1.2)

# YELLOW -> ALL_RED
c.arrow([yellow.at("b", 0.5), (8.3, 6.1), allred.at("r", 0.5)], label=f"yellow {GE} 3 s", lpos=0.3, loff=(0.12, 0), lha="left", lbg=None)

# ALL_RED -> GREEN
c.arrow([allred.at("l", 0.5), (1.7, 6.1), green.at("b", 0.5)])
c.text(1.85, 4.6, f"all-red {GE} 1 s\nand not held", ha="left", ls=1.2)

# ALL_RED -> HOLD
c.arrow([allred.at("b", 0.5), hold.at("t", 0.5)], label="hold_all_red()", lpos=0.5, loff=(0.1, 0), lha="left", lbg=None)

# HOLD -> GREEN
c.arrow([hold.at("l", 0.5), (0.9, 8.9), (0.9, 3.5)])
c.text(1.0, 8.5, f"release(), then all-red {GE} 1 s", ha="left")

# note
c.box(6.6, 6.9, 3.2, 3.0, "After all-red the green goes to\nthe requested approach; if there\nis none, to the longest-waiting\napproach that has a queue; if\nnobody waits, to the same one.",
      kind="train", fill="#FFF8DC", edge="#B7791F", dashed=True, head="Who gets green", ls=1.2)
c.save(os.path.join(HERE, "..", "fig_state_phase.png"))
