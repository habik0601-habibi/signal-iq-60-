"""
dg.py - tiny diagram toolkit on top of matplotlib (boxes, arrows, UML shapes).

Coordinates are INCHES on a canvas of w x h inches, origin top-left, y pointing down.
Because 1 data unit == 1 inch, font sizes in points can be reasoned about directly.

Readability rule used by every figure: the figure is meant to be printed 16 cm
(6.3 in) wide.  A canvas that is W inches wide is scaled by 6.3/W, so text must be
at least 9.1 * W / 6.3 points on the canvas.  Canvas.fs_min holds that number and
Canvas.check() warns about smaller text, text that overflows its container and
text labels that overlap each other.
"""
from __future__ import annotations

import math
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch, Ellipse, Polygon, Circle

FONT = "Arial"
MONO = "Consolas"
plt.rcParams["font.family"] = FONT
plt.rcParams["axes.unicode_minus"] = False

INK = "#1A202C"
LINE = "#2D3748"
GREY = "#718096"

# kind -> (fill, edge)
PAL = {
    "edge": ("#DCEBFA", "#2B6CB0"),      # edge node / decision logic
    "percep": ("#D5F0EE", "#2C7A7B"),    # perception / simulation
    "server": ("#E9E1F8", "#6B46C1"),    # central server
    "ui": ("#FDE8D6", "#C05621"),        # dashboard / operator UI
    "hw": ("#DAF2E3", "#2F855A"),        # actuation / hardware
    "train": ("#FBEFCF", "#B7791F"),     # offline training / data files
    "ext": ("#EDF2F7", "#4A5568"),       # external entities / actors
    "legacy": ("#F0F0F0", "#718096"),    # FYP-I legacy path
    "safety": ("#FDE0E0", "#C53030"),    # safety layer
    "white": ("#FFFFFF", "#2D3748"),
}
DASH = (0, (5, 3))


class Obj:
    """A rectangular or elliptical shape with anchor points."""

    def __init__(self, x, y, w, h, shape="rect"):
        self.x, self.y, self.w, self.h, self.shape = x, y, w, h, shape

    @property
    def cx(self):
        return self.x + self.w / 2

    @property
    def cy(self):
        return self.y + self.h / 2

    @property
    def c(self):
        return (self.cx, self.cy)

    def at(self, side, f=0.5):
        if side == "l":
            return (self.x, self.y + f * self.h)
        if side == "r":
            return (self.x + self.w, self.y + f * self.h)
        if side == "t":
            return (self.x + f * self.w, self.y)
        if side == "b":
            return (self.x + f * self.w, self.y + self.h)
        raise ValueError(side)

    def toward(self, pt):
        """Boundary point on the line from the centre to pt."""
        dx, dy = pt[0] - self.cx, pt[1] - self.cy
        if dx == 0 and dy == 0:
            return self.c
        if self.shape == "ellipse":
            a, b = self.w / 2, self.h / 2
            k = 1.0 / math.sqrt((dx / a) ** 2 + (dy / b) ** 2)
            return (self.cx + dx * k, self.cy + dy * k)
        k = min((self.w / 2) / abs(dx) if dx else 1e9, (self.h / 2) / abs(dy) if dy else 1e9)
        return (self.cx + dx * k, self.cy + dy * k)


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.fs_min = 9.1 * w / 6.3
        self.fig = plt.figure(figsize=(w, h), dpi=100)
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, w)
        self.ax.set_ylim(h, 0)
        self.ax.axis("off")
        self.fig.patch.set_facecolor("white")
        self.texts = []   # (artist, container Obj or None, label)

    # ---------------------------------------------------------------- text
    @property
    def FS(self):
        return round(self.fs_min + 0.1, 1)

    def text(self, x, y, s, fs=None, ha="center", va="center", bold=False, italic=False,
             color=INK, mono=False, bg=None, z=6, container=None, ls=1.22, rot=0):
        fs = fs or self.FS
        kw = {}
        if bg:
            kw["bbox"] = dict(fc=bg, ec="none", pad=1.2)
        t = self.ax.text(x, y, s, fontsize=fs, ha=ha, va=va, color=color, zorder=z,
                         fontweight="bold" if bold else "normal",
                         fontstyle="italic" if italic else "normal",
                         family=MONO if mono else FONT, linespacing=ls, rotation=rot, **kw)
        self.texts.append((t, container, s.replace("\n", " / ")[:40]))
        return t

    # ---------------------------------------------------------------- shapes
    def box(self, x, y, w, h, s="", kind="edge", fs=None, bold=False, dashed=False,
            rad=0.10, lw=1.8, head=None, va="center", ha="center", color=INK, fill=None,
            edge=None, z=2, mono=False, italic=False, ls=1.22):
        f, e = PAL[kind]
        f = fill or f
        e = edge or e
        r = min(rad, w / 2, h / 2)
        p = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}",
                           fc=f, ec=e, lw=lw, zorder=z, ls=DASH if dashed else "-")
        self.ax.add_patch(p)
        o = Obj(x, y, w, h)
        fs = fs or self.FS
        if head and s:
            lh = fs * ls / 72
            n = s.count("\n") + 1
            top = y + h / 2 - lh * (n + 1) / 2
            self.text(x + w / 2, top + lh / 2, head, fs=fs, bold=True, color=color, container=o)
            self.text(x + w / 2, top + lh + n * lh / 2, s,
                      fs=fs, color=color, container=o, mono=mono, italic=italic, ls=ls)
        elif head:
            self.text(x + w / 2, y + h / 2, head, fs=fs, bold=True, color=color, container=o)
        elif s:
            tx = x + w / 2 if ha == "center" else (x + 0.12 if ha == "left" else x + w - 0.12)
            ty = y + h / 2 if va == "center" else (y + 0.1 if va == "top" else y + h - 0.1)
            self.text(tx, ty, s, fs=fs, bold=bold, ha=ha, va=va, color=color, container=o,
                      mono=mono, italic=italic, ls=ls)
        return o

    def region(self, x, y, w, h, title="", kind="edge", dashed=False, fs=None, lw=1.6,
               title_pos="tl", alpha=0.35, z=0):
        """Large background region with a title in the corner."""
        f, e = PAL[kind]
        p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.14", fc=f, ec=e, lw=lw,
                           zorder=z, ls=DASH if dashed else "-")
        p.set_facecolor(matplotlib.colors.to_rgba(f, alpha))
        self.ax.add_patch(p)
        o = Obj(x, y, w, h)
        if title:
            fs = fs or self.FS
            if title_pos == "tl":
                self.text(x + 0.15, y + 0.2, title, fs=fs, bold=True, ha="left", color=e)
            else:
                self.text(x + w / 2, y + 0.22, title, fs=fs, bold=True, color=e)
        return o

    def ellipse(self, cx, cy, w, h, s="", kind="edge", fs=None, dashed=False, lw=1.8, bold=False):
        f, e = PAL[kind]
        self.ax.add_patch(Ellipse((cx, cy), w, h, fc=f, ec=e, lw=lw, zorder=2, ls=DASH if dashed else "-"))
        o = Obj(cx - w / 2, cy - h / 2, w, h, "ellipse")
        if s:
            ct = Obj(cx - w * 0.38, cy - h * 0.38, w * 0.76, h * 0.76)
            self.text(cx, cy, s, fs=fs, container=ct, bold=bold)
        return o

    def diamond(self, cx, cy, w, h, s="", kind="white", fs=None, lw=1.8):
        f, e = PAL[kind]
        self.ax.add_patch(Polygon([(cx, cy - h / 2), (cx + w / 2, cy), (cx, cy + h / 2), (cx - w / 2, cy)],
                                  fc=f, ec=e, lw=lw, zorder=2))
        o = Obj(cx - w / 2, cy - h / 2, w, h)
        if s:
            self.text(cx, cy, s, fs=fs, container=Obj(cx - w * 0.3, cy - h * 0.3, w * 0.6, h * 0.6))
        return o

    def dot(self, cx, cy, r=0.13, ring=False):
        if ring:
            self.ax.add_patch(Circle((cx, cy), r * 1.5, fc="white", ec=LINE, lw=1.8, zorder=3))
            self.ax.add_patch(Circle((cx, cy), r, fc=LINE, ec=LINE, lw=1.0, zorder=4))
            r = r * 1.5
        else:
            self.ax.add_patch(Circle((cx, cy), r, fc=LINE, ec=LINE, lw=1.8, zorder=3))
        return Obj(cx - r, cy - r, 2 * r, 2 * r, "ellipse")

    def actor(self, cx, cy, label, kind="ext", fs=None, k=1.0):
        """Stick figure with head centre at (cx, cy).  Returns Obj covering the figure (not the label)."""
        f, e = PAL[kind]
        a = self.ax
        r = 0.15 * k
        a.add_patch(Circle((cx, cy), r, fc=f, ec=e, lw=2.0, zorder=3))
        bt = cy + r
        bb = bt + 0.45 * k
        a.plot([cx, cx], [bt, bb], color=e, lw=2.0, zorder=3, solid_capstyle="round")
        a.plot([cx - 0.28 * k, cx + 0.28 * k], [bt + 0.12 * k, bt + 0.12 * k], color=e, lw=2.0, zorder=3,
               solid_capstyle="round")
        a.plot([cx, cx - 0.22 * k], [bb, bb + 0.38 * k], color=e, lw=2.0, zorder=3, solid_capstyle="round")
        a.plot([cx, cx + 0.22 * k], [bb, bb + 0.38 * k], color=e, lw=2.0, zorder=3, solid_capstyle="round")
        ty = bb + 0.38 * k + 0.08
        self.text(cx, ty, label, fs=fs, va="top")
        return Obj(cx - 0.3 * k, cy - r, 0.6 * k, 0.15 * k + r + 0.45 * k + 0.38 * k)

    # ---------------------------------------------------------------- arrows
    @staticmethod
    def _unit(a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy) or 1.0
        return dx / n, dy / n

    def _head(self, tip, prev, kind, color, L=0.21, W=0.085):
        """Draw an arrow head with its tip at 'tip'; return where the line should end."""
        if kind in (None, "none"):
            return tip
        d = self._unit(prev, tip)
        n = (-d[1], d[0])
        base = (tip[0] - d[0] * L, tip[1] - d[1] * L)
        if kind == "filled":
            self.ax.add_patch(Polygon([tip, (base[0] + n[0] * W, base[1] + n[1] * W),
                                       (base[0] - n[0] * W, base[1] - n[1] * W)], fc=color, ec=color, lw=1, zorder=5))
            return base
        if kind == "open":
            for sgn in (1, -1):
                self.ax.plot([tip[0], base[0] + sgn * n[0] * W * 1.1], [tip[1], base[1] + sgn * n[1] * W * 1.1],
                             color=color, lw=1.8, zorder=5, solid_capstyle="round")
            return tip
        if kind == "tri":
            self.ax.add_patch(Polygon([tip, (base[0] + n[0] * W * 1.15, base[1] + n[1] * W * 1.15),
                                       (base[0] - n[0] * W * 1.15, base[1] - n[1] * W * 1.15)],
                                      fc="white", ec=color, lw=1.8, zorder=5))
            return base
        if kind in ("dia_f", "dia_o"):
            back = (tip[0] - d[0] * L * 1.5, tip[1] - d[1] * L * 1.5)
            mid = (tip[0] - d[0] * L * 0.75, tip[1] - d[1] * L * 0.75)
            self.ax.add_patch(Polygon([tip, (mid[0] + n[0] * W, mid[1] + n[1] * W), back,
                                       (mid[0] - n[0] * W, mid[1] - n[1] * W)],
                                      fc=color if kind == "dia_f" else "white", ec=color, lw=1.8, zorder=5))
            return back
        raise ValueError(kind)

    def arrow(self, pts, head="filled", tail=None, dashed=False, color=LINE, lw=1.8, label=None,
              lpos=0.5, loff=(0, 0), lfs=None, lha="center", lcolor=INK, lbold=False, z=3, lbg="white",
              lmono=False, lva="center"):
        pts = [tuple(p) for p in pts]
        if len(pts) < 2:
            raise ValueError("need 2+ points")
        draw = list(pts)
        draw[-1] = self._head(pts[-1], pts[-2], head, color)
        if tail:
            draw[0] = self._head(pts[0], pts[1], tail, color)
        xs, ys = zip(*draw)
        self.ax.plot(xs, ys, color=color, lw=lw, zorder=z, solid_capstyle="butt", ls=DASH if dashed else "-")
        if label:
            self.path_label(pts, label, lpos, loff, lfs, lha, lcolor, lbold, lbg, lmono, lva)

    def path_label(self, pts, label, f=0.5, off=(0, 0), fs=None, ha="center", color=INK, bold=False,
                   bg="white", mono=False, va="center"):
        segs = [(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
        lens = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in segs]
        target = f * sum(lens)
        acc = 0.0
        p = pts[-1]
        for (a, b), ln in zip(segs, lens):
            if acc + ln >= target - 1e-9:
                k = (target - acc) / ln if ln else 0
                p = (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
                break
            acc += ln
        return self.text(p[0] + off[0], p[1] + off[1], label, fs=fs, ha=ha, color=color, bold=bold, bg=bg,
                         z=7, mono=mono, va=va)

    def line(self, pts, color=GREY, lw=1.5, dashed=False, z=1):
        xs, ys = zip(*pts)
        self.ax.plot(xs, ys, color=color, lw=lw, zorder=z, ls=DASH if dashed else "-", solid_capstyle="butt")

    # ---------------------------------------------------------------- UML class box
    def classbox(self, x, y, w, name, attrs=(), methods=(), stereo=None, kind="edge", fs=None,
                 dashed=False, lw=1.8, italic_name=False):
        """Compartments: [stereotype] name / attributes / methods (members in monospace)."""
        fs = fs or self.FS
        lh = fs * 1.30 / 72
        hh = (fs * 1.3 / 72) * (2 if stereo else 1) + 0.16
        ha_ = len(attrs) * lh + 0.14 if attrs else 0.12
        hm = len(methods) * lh + 0.14 if methods else 0.12
        h = hh + ha_ + hm
        f, e = PAL[kind]
        o = Obj(x, y, w, h)
        ls_ = DASH if dashed else "-"
        self.ax.add_patch(Rectangle((x, y), w, h, fc="white", ec=e, lw=lw, zorder=2, ls=ls_))
        self.ax.add_patch(Rectangle((x, y), w, hh, fc=f, ec=e, lw=lw, zorder=2, ls=ls_))
        self.ax.plot([x, x + w], [y + hh + ha_] * 2, color=e, lw=lw, zorder=3)
        ty = y + hh / 2
        if stereo:
            self.text(x + w / 2, y + 0.07 + (fs * 1.3 / 72) / 2, f"«{stereo}»", fs=fs, container=o)
            ty = y + 0.07 + (fs * 1.3 / 72) * 1.5
        self.text(x + w / 2, ty, name, fs=fs, bold=True, container=o, italic=italic_name)
        for i, a in enumerate(attrs):
            self.text(x + 0.1, y + hh + 0.07 + lh * (i + 0.5), a, fs=fs, ha="left", mono=True, container=o)
        for i, m in enumerate(methods):
            self.text(x + 0.1, y + hh + ha_ + 0.07 + lh * (i + 0.5), m, fs=fs, ha="left", mono=True, container=o)
        return o

    # ---------------------------------------------------------------- checks / output
    def check(self, name=""):
        self.fig.canvas.draw()
        r = self.fig.canvas.get_renderer()
        inv = self.ax.transData.inverted()
        boxes = []
        problems = 0
        for t, cont, lab in self.texts:
            bb = t.get_window_extent(r)
            (x0, y0), (x1, y1) = inv.transform((bb.x0, bb.y0)), inv.transform((bb.x1, bb.y1))
            ymin, ymax = min(y0, y1), max(y0, y1)
            boxes.append((x0, ymin, x1, ymax, lab))
            if t.get_fontsize() < self.fs_min - 0.05:
                print(f"  [{name}] SMALL FONT {t.get_fontsize():.1f}<{self.fs_min:.1f}: {lab}")
                problems += 1
            if x0 < -0.01 or x1 > self.w + 0.01 or ymin < -0.01 or ymax > self.h + 0.01:
                print(f"  [{name}] OFF CANVAS: {lab}  ({x0:.2f},{ymin:.2f},{x1:.2f},{ymax:.2f})")
                problems += 1
            if cont is not None:
                m = 0.03
                if x0 < cont.x + m or x1 > cont.x + cont.w - m or ymin < cont.y or ymax > cont.y + cont.h:
                    print(f"  [{name}] OVERFLOW: '{lab}' text=({x0:.2f},{ymin:.2f})-({x1:.2f},{ymax:.2f}) "
                          f"box=({cont.x:.2f},{cont.y:.2f})-({cont.x + cont.w:.2f},{cont.y + cont.h:.2f})")
                    problems += 1
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b = boxes[i], boxes[j]
                ox = min(a[2], b[2]) - max(a[0], b[0])
                oy = min(a[3], b[3]) - max(a[1], b[1])
                if ox > 0.02 and oy > 0.02:
                    print(f"  [{name}] TEXT OVERLAP: '{a[4]}' x '{b[4]}' ({ox:.2f}x{oy:.2f})")
                    problems += 1
        return problems

    def save(self, path, name=None):
        name = name or os.path.basename(path)
        n = self.check(name)
        self.fig.savefig(path, dpi=300, facecolor="white")
        plt.close(self.fig)
        print(f"saved {path}  ({self.w}x{self.h} in, fs_min {self.fs_min:.1f}, {n} warnings)")
