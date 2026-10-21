"""Sequence-diagram helpers on top of dg.Canvas."""
from dg import Canvas, PAL, GREY, LINE
from matplotlib.patches import Rectangle, Polygon


class Seq:
    def __init__(self, w, h, parts, y0=0.25, box_h=0.85, box_w=1.25):
        """parts: list of (key, label, kind, x)."""
        self.c = Canvas(w, h)
        self.x = {}
        self.n = 0
        self.h = h
        self.boxes = {}
        for key, label, kind, x in parts:
            self.x[key] = x
            self.boxes[key] = self.c.box(x - box_w / 2, y0, box_w, box_h, label, kind=kind, bold=True)
        self.top = y0 + box_h
        self.kinds = {k: kd for k, _, kd, _ in parts}

    def lifelines(self, y_end):
        for key, x in self.x.items():
            self.c.line([(x, self.top), (x, y_end)], color="#A0AEC0", lw=1.5, dashed=True, z=1)

    def activation(self, key, y0, y1, w=0.16):
        x = self.x[key]
        f, e = PAL[self.kinds[key]]
        self.c.ax.add_patch(Rectangle((x - w / 2, y0), w, y1 - y0, fc=f, ec=e, lw=1.4, zorder=2))

    def msg(self, a, b, y, label, ret=False, number=True, off=-0.2, async_=False, lha="center", lx=None):
        if number and not ret:
            self.n += 1
            label = f"{self.n}  {label}"
        elif number and ret:
            self.n += 1
            label = f"{self.n}  {label}"
        xa, xb = self.x[a], self.x[b]
        d = 1 if xb > xa else -1
        pa, pb = (xa + d * 0.08, y), (xb - d * 0.08, y)
        self.c.arrow([pa, pb], head="open" if (ret or async_) else "filled", dashed=ret, label=None)
        mid = (min(xa, xb) + 0.3) if lx is None else lx
        lha = "left" if lx is None else lha
        self.c.text(mid, y + off, label, ha=lha, bg="white", z=7)

    def self_msg(self, a, y, label, h=0.38, w=0.5):
        self.n += 1
        x = self.x[a] + 0.08
        self.c.arrow([(x, y), (x + w, y), (x + w, y + h), (x + 0.02, y + h)], head="filled")
        self.c.text(x + w + 0.1, y + h / 2, f"{self.n}  {label}", ha="left", bg="white", z=7)

    def frame(self, x0, y0, x1, y1, tag, cond):
        self.c.ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="none", ec="#4A5568", lw=1.6, zorder=2))
        tw = 0.55 + 0.11 * len(tag)
        self.c.ax.add_patch(Polygon([(x0, y0), (x0 + tw, y0), (x0 + tw, y0 + 0.2), (x0 + tw - 0.15, y0 + 0.38), (x0, y0 + 0.38)],
                                    fc="#EDF2F7", ec="#4A5568", lw=1.4, zorder=3))
        self.c.text(x0 + tw / 2 - 0.03, y0 + 0.19, tag, bold=True, z=7)
        self.c.text(x0 + tw + 0.12, y0 + 0.19, cond, ha="left", z=7)

    def note(self, x0, y0, w, h, text):
        self.c.box(x0, y0, w, h, text, kind="train", fill="#FFF8DC", edge="#B7791F", lw=1.5, rad=0.05)

    def sep(self, y, text, x0=0.2, x1=9.8):
        self.c.line([(x0, y), (x1, y)], color="#B7791F", lw=1.5, dashed=True, z=1)
        self.c.text((x0 + x1) / 2, y, text, italic=True, color="#975A16", bg="white", z=7)
