from dg import Canvas, PAL, Obj

def proc(c, cx, cy, pid, name, w=2.4, h=1.4, kind="edge"):
    return c.ellipse(cx, cy, w, h, f"{pid}\n{name}", kind=kind)

def store(c, x, y, w, sid, name, h=0.7, kind="train", mark=False):
    f, e = PAL[kind]
    from matplotlib.patches import Rectangle
    c.ax.add_patch(Rectangle((x, y), w, h, fc=f, ec="none", zorder=2))
    c.ax.plot([x, x + w], [y, y], color=e, lw=2.0, zorder=3)
    c.ax.plot([x, x + w], [y + h, y + h], color=e, lw=2.0, zorder=3)
    c.ax.plot([x + 0.55, x + 0.55], [y, y + h], color=e, lw=1.5, zorder=3)
    o = Obj(x, y, w, h)
    c.text(x + 0.27, y + h / 2, sid, bold=True, container=Obj(x, y, 0.55, h))
    c.text(x + 0.62 + (w - 0.62) / 2, y + h / 2, name, container=Obj(x + 0.55, y, w - 0.55, h))
    return o

def entity(c, x, y, w, h, name, dashed=False):
    return c.box(x, y, w, h, name, kind="ext", dashed=dashed)
