# -*- coding: utf-8 -*-
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dg import Canvas
NL = chr(10)
GE = "\u2265"
c = Canvas(10, 9.9)

c.text(0.2, 0.3, "Board mode (reported as N, F or X)", ha="left", bold=True, color="#2F855A")
fb = c.box(0.2, 1.3, 2.2, 1.3, "fixed cycle," + NL + "flag F", kind="hw", head="FALLBACK")
nm = c.box(3.9, 1.3, 2.2, 1.3, "follows the PC," + NL + "flag N", kind="hw", head="NORMAL")
ft = c.box(7.6, 1.3, 2.2, 1.3, "all red," + NL + "flag X", kind="safety", head="FAULT")
c.dot(1.3, 0.75, r=0.12)
c.arrow([(1.3, 0.87), fb.at("t")], label="power-up", lpos=0.5, loff=(0.75, 0))
c.arrow([(2.4, 1.7), (3.9, 1.7)], label="valid L,xxxx", lpos=0.5, loff=(0, -0.28))
c.arrow([(3.9, 2.2), (2.4, 2.2)], label="silent 5 s", lpos=0.5, loff=(0, 0.28))
c.arrow([(6.1, 1.7), (7.6, 1.7)], label="2+ lights on", lpos=0.5, loff=(0, -0.28))
c.arrow([(7.6, 2.2), (6.1, 2.2)], label="valid L,xxxx", lpos=0.5, loff=(0, 0.28))
c.arrow([ft.at("b", 0.5), (8.7, 3.5), (1.3, 3.5), fb.at("b", 0.5)], label="silent 5 s", lpos=0.5, loff=(0, 0.0))
c.text(0.2, 4.1, "Fixed cycle in FALLBACK: 15 s green, 3 s yellow, 1 s all-red per approach.", ha="left", italic=True, color="#4A5568", fs=None)

c.line([(0.2, 4.75), (9.8, 4.75)], color="#A0AEC0", lw=1.5, dashed=True)
c.text(0.2, 5.1, "Each approach (4 times: pins R, Y, G)", ha="left", bold=True, color="#2F855A")
gr = c.box(0.5, 5.9, 2.2, 1.2, "", kind="hw", head="GREEN")
ye = c.box(7.3, 5.9, 2.2, 1.2, "", kind="percep", head="YELLOW", fill="#FFF3C4", edge="#B7791F")
rd = c.box(3.9, 8.0, 2.2, 1.2, "", kind="safety", head="RED")
c.arrow([gr.at("r"), ye.at("l")], label="desired no longer G", lpos=0.5, loff=(0, -0.3))
c.arrow([ye.at("b", 0.5), (8.4, 8.6), rd.at("r")], label="yellow " + GE + " 3 s", lpos=0.35, loff=(0.12, 0), lha="left")
c.arrow([rd.at("l"), (1.6, 8.6), gr.at("b", 0.5)])
c.text(1.75, 8.05, "desired G and all" + NL + "others red " + GE + " 1 s", ha="left", ls=1.2)
c.save(os.path.join(HERE, "..", "fig_state_arduino.png"))
