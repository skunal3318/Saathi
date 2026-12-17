"""Shared drawing helpers for the SAATHI diagrams.

Every figure uses the same canvas: 24 drawing units wide, rendered 1600 px
wide (12 in at 133.3 dpi), so one unit is 0.5 in. Because the scale is the
same in every figure, font sizes, line weights and symbol sizes match.

The module has three parts:
  1. canvas, text and block-diagram helpers (box, group, arrow, wire)
  2. schematic symbols (resistor, diode, transistor, switch, ...)
  3. save(), which also checks the finished figure for overlapping or
     clipped text and prints a warning for each problem it finds
"""
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle

# ---------------------------------------------------------------- constants
WIDTH_UNITS = 24.0
WIDTH_IN = 12.0
WIDTH_PX = 1600
UNIT_IN = WIDTH_IN / WIDTH_UNITS

OUT_DIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

# Palette: ink for structure, blue for wired data (I2C, USB), orange for
# radio links and for anything provisional.
INK = "#1f2933"
MUTED = "#5b6770"
RULE = "#c5cbd3"
PANEL = "#f3f5f7"
BLUE = "#1f5fa8"
BLUE_FILL = "#e6eff9"
ORANGE = "#c25a12"
ORANGE_FILL = "#fcefe3"
WHITE = "#ffffff"

FS_TITLE = 15
FS_HEAD = 11
FS_BODY = 10
FS_SMALL = 9

LW = 1.4        # outlines and schematic wires
LW_LINK = 2.2   # cables and data links

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": FS_BODY,
    "text.color": INK,
})


# ------------------------------------------------------- canvas and text
def canvas(height_units):
    """Return (fig, ax) for a white canvas 24 units wide and height_units tall."""
    fig = plt.figure(figsize=(WIDTH_IN, WIDTH_IN * height_units / WIDTH_UNITS),
                     dpi=WIDTH_PX / WIDTH_IN, facecolor=WHITE)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, WIDTH_UNITS)
    ax.set_ylim(0, height_units)
    ax.axis("off")
    ax.saathi_boxes = []   # (x, y, w, h, [texts]) checked in save()
    return fig, ax


def line_step(fs):
    """Line spacing, in drawing units, for text of size fs points."""
    return fs * 1.5 / 72.0 / UNIT_IN


def text(ax, x, y, s, fs=FS_BODY, color=INK, ha="left", va="center", weight="normal",
         mono=False, style="normal", backing=False):
    kw = dict(fontsize=fs, color=color, ha=ha, va=va, weight=weight, style=style, zorder=6)
    if mono:
        kw["family"] = "DejaVu Sans Mono"
    if backing:
        kw["bbox"] = dict(fc=WHITE, ec="none", pad=1.5)
    return ax.text(x, y, s, **kw)


def text_width(ax, s, fs=FS_BODY, weight="normal"):
    """Width of a string in drawing units."""
    t = ax.text(0, 0, s, fontsize=fs, weight=weight)
    bb = t.get_window_extent(ax.figure.canvas.get_renderer())
    t.remove()
    return bb.width / ax.figure.dpi / UNIT_IN


def title(ax, height_units, main, sub=None):
    text(ax, 0.5, height_units - 0.6, main, fs=FS_TITLE, weight="bold")
    if sub:
        text(ax, 0.5, height_units - 1.2, sub, fs=FS_BODY, color=MUTED)


# --------------------------------------------------------- block diagrams
class Box:
    """Rectangle with named anchor points for attaching arrows."""

    def __init__(self, x, y, w, h):
        self.x, self.y, self.w, self.h = x, y, w, h
        self.cx, self.cy = x + w / 2, y + h / 2

    def left(self, dy=0.0):
        return (self.x, self.cy + dy)

    def right(self, dy=0.0):
        return (self.x + self.w, self.cy + dy)

    def top(self, dx=0.0):
        return (self.cx + dx, self.y + self.h)

    def bottom(self, dx=0.0):
        return (self.cx + dx, self.y)


def box(ax, x, y, w, h, head, lines=(), fill=WHITE, edge=INK, lw=LW, head_color=INK,
        fs=FS_BODY, mono=False, pad=0.24):
    """Rounded box with a bold heading and body lines, all left aligned."""
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.14",
                                fc=fill, ec=edge, lw=lw, zorder=3))
    texts = []
    ty = y + h - pad
    texts.append(text(ax, x + pad, ty, head, fs=FS_HEAD, weight="bold", va="top", color=head_color))
    ty -= line_step(FS_HEAD) + 0.08
    for ln in lines:
        colour = INK
        if isinstance(ln, tuple):       # (string, colour)
            ln, colour = ln
        texts.append(text(ax, x + pad, ty, ln, fs=fs, va="top", mono=mono, color=colour))
        ty -= line_step(fs)
    ax.saathi_boxes.append((x, y, w, h, texts))
    return Box(x, y, w, h)


def group(ax, x, y, w, h, label, fill=PANEL, edge="none", label_color=MUTED):
    """Shaded background that groups several boxes, labelled at top left."""
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.2",
                                fc=fill, ec=edge, lw=1.0, zorder=1))
    t = text(ax, x + 0.3, y + h - 0.28, label, fs=FS_HEAD, weight="bold", va="top", color=label_color)
    ax.saathi_boxes.append((x, y, w, h, [t]))
    return Box(x, y, w, h)


def panel(ax, x, y, w, h, label):
    """Outlined panel with a heading, used to frame one circuit."""
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.2",
                                fc=WHITE, ec=RULE, lw=1.2, zorder=1))
    t = text(ax, x + 0.35, y + h - 0.32, label, fs=FS_HEAD, weight="bold", va="top")
    ax.saathi_boxes.append((x, y, w, h, [t]))
    return Box(x, y, w, h)


def arrow(ax, p, q, color=INK, lw=LW_LINK, dashed=False, heads="->"):
    """Straight arrow from p to q. heads: '->', '<->' or '-' (no head)."""
    if dashed:
        # Dashed shaft with a solid head, so the head keeps its shape.
        p1, p2, length, u, _ = _axis(p, q)
        neck = p2 - u * 0.3
        wire(ax, [p1, neck], color=color, lw=lw, dashed=True, zorder=4)
        p = tuple(neck)
    style = {"->": "-|>", "<->": "<|-|>", "-": "-"}[heads]
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=15, lw=lw, color=color,
                                 shrinkA=0, shrinkB=0, zorder=4))


def wire(ax, pts, color=INK, lw=LW, dashed=False, zorder=2):
    """Polyline through pts."""
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=color, lw=lw, solid_joinstyle="miter", solid_capstyle="butt",
            linestyle=(0, (4, 3)) if dashed else "solid", zorder=zorder)


def plug(ax, x, y, color=BLUE, size=0.2):
    """Small filled square marking a cable connector."""
    ax.add_patch(Rectangle((x - size / 2, y - size / 2), size, size, fc=color, ec=color, zorder=5))


def legend_line(ax, x, y, label, color=INK, lw=LW_LINK, dashed=False, length=1.0):
    """One legend entry: a short line sample followed by its label. Returns the end x."""
    wire(ax, [(x, y), (x + length, y)], color=color, lw=lw, dashed=dashed)
    text(ax, x + length + 0.2, y, label, fs=FS_SMALL, color=MUTED)
    return x + length + 0.2 + text_width(ax, label, FS_SMALL)


# ------------------------------------------------------ schematic symbols
def _axis(p1, p2):
    p1, p2 = np.asarray(p1, float), np.asarray(p2, float)
    length = np.linalg.norm(p2 - p1)
    u = (p2 - p1) / length
    return p1, p2, length, u, np.array([-u[1], u[0]])


def dot(ax, x, y):
    """Junction dot."""
    ax.add_patch(Circle((x, y), 0.075, fc=INK, ec=INK, zorder=5))


def resistor(ax, p1, p2, body=1.2, amp=0.19):
    """Zigzag resistor between p1 and p2, leads included."""
    p1, p2, length, u, n = _axis(p1, p2)
    a = p1 + u * (length - body) / 2
    pts = [p1, a]
    for k, sign in zip((1, 3, 5, 7, 9, 11), (1, -1, 1, -1, 1, -1)):
        pts.append(a + u * body * k / 12 + n * amp * sign)
    pts += [a + u * body, p2]
    wire(ax, pts, zorder=3)


def diode(ax, anode, cathode, size=0.5):
    """Diode between anode and cathode; the bar (band) is at the cathode end."""
    p1, p2, length, u, n = _axis(anode, cathode)
    mid = (p1 + p2) / 2
    base, tip, half = mid - u * size / 2, mid + u * size / 2, size / 2
    wire(ax, [p1, base])
    wire(ax, [tip, p2])
    ax.add_patch(Polygon([base + n * half, base - n * half, tip], closed=True,
                         fc=INK, ec=INK, lw=LW, joinstyle="miter", zorder=3))
    wire(ax, [tip + n * half, tip - n * half], lw=LW * 1.6, zorder=3)


def npn(ax, bx, by):
    """NPN transistor with its base terminal at (bx, by), base on the left.

    Returns (collector, emitter) terminal points; collector is the upper one.
    """
    bar_x, leg_x = bx + 0.45, bx + 0.95
    ax.add_patch(Circle((bx + 0.68, by), 0.64, fc=WHITE, ec=INK, lw=LW, zorder=2))
    wire(ax, [(bx, by), (bar_x, by)], zorder=3)
    wire(ax, [(bar_x, by - 0.36), (bar_x, by + 0.36)], lw=LW * 2.0, zorder=3)
    wire(ax, [(bar_x, by + 0.14), (leg_x, by + 0.5), (leg_x, by + 0.9)], zorder=3)
    wire(ax, [(bar_x, by - 0.14), (leg_x, by - 0.5), (leg_x, by - 0.9)], zorder=3)
    ax.add_patch(FancyArrowPatch((bar_x, by - 0.14), (leg_x, by - 0.5), arrowstyle="-|>",
                                 mutation_scale=11, lw=LW, color=INK, shrinkA=0, shrinkB=0, zorder=3))
    return (leg_x, by + 0.9), (leg_x, by - 0.9)


def ground(ax, x, y, lead=0.3):
    """Ground symbol hanging below (x, y)."""
    wire(ax, [(x, y), (x, y - lead)])
    for k, half in enumerate((0.28, 0.18, 0.08)):
        yy = y - lead - 0.11 * k
        wire(ax, [(x - half, yy), (x + half, yy)], zorder=3)


def supply(ax, x, y, label, lead=0.35):
    """Supply rail symbol above (x, y) with its name."""
    wire(ax, [(x, y), (x, y + lead)])
    wire(ax, [(x - 0.3, y + lead), (x + 0.3, y + lead)], lw=LW * 1.4, zorder=3)
    text(ax, x, y + lead + 0.12, label, ha="center", va="bottom")


def switch(ax, p1, p2):
    """Horizontal single-pole switch, drawn open, between p1 (left) and p2 (right)."""
    (x1, y), (x2, _) = p1, p2
    cx = (x1 + x2) / 2
    a, b = cx - 0.4, cx + 0.4
    wire(ax, [(x1, y), (a, y)])
    wire(ax, [(b, y), (x2, y)])
    wire(ax, [(a, y), (b - 0.05, y + 0.34)], zorder=3)
    for xx in (a, b):
        ax.add_patch(Circle((xx, y), 0.08, fc=WHITE, ec=INK, lw=LW, zorder=4))


def pushbutton(ax, p1, p2):
    """Horizontal normally-open push button between p1 (left) and p2 (right)."""
    (x1, y), (x2, _) = p1, p2
    cx = (x1 + x2) / 2
    a, b = cx - 0.4, cx + 0.4
    wire(ax, [(x1, y), (a, y)])
    wire(ax, [(b, y), (x2, y)])
    wire(ax, [(a - 0.1, y + 0.24), (b + 0.1, y + 0.24)], zorder=3)
    wire(ax, [(cx, y + 0.24), (cx, y + 0.5)], zorder=3)
    for xx in (a, b):
        ax.add_patch(Circle((xx, y), 0.08, fc=WHITE, ec=INK, lw=LW, zorder=4))


def motor(ax, top, bottom, radius=0.45):
    """Vertical motor symbol (circle with M) between top and bottom."""
    (x, y1), (_, y2) = top, bottom
    cy = (y1 + y2) / 2
    wire(ax, [(x, y1), (x, cy + radius)])
    wire(ax, [(x, cy - radius), (x, y2)])
    ax.add_patch(Circle((x, cy), radius, fc=WHITE, ec=INK, lw=LW, zorder=3))
    text(ax, x, cy, "M", ha="center", weight="bold")


def battery(ax, plus, minus):
    """Vertical single cell between plus (top) and minus (bottom)."""
    (x, y1), (_, y2) = plus, minus
    cy = (y1 + y2) / 2
    wire(ax, [(x, y1), (x, cy + 0.1)])
    wire(ax, [(x, cy - 0.1), (x, y2)])
    wire(ax, [(x - 0.36, cy + 0.1), (x + 0.36, cy + 0.1)], zorder=3)
    wire(ax, [(x - 0.2, cy - 0.1), (x + 0.2, cy - 0.1)], lw=LW * 2.4, zorder=3)
    text(ax, x + 0.5, cy + 0.32, "+", ha="center", fs=FS_BODY)


def tag(ax, x, y, label, side="left", color=BLUE):
    """Net label flag whose tip touches (x, y). side says where the flag lies."""
    body = text_width(ax, label, FS_BODY) + 0.36
    tip, half = 0.22, 0.27
    s = -1 if side == "left" else 1
    pts = [(x, y), (x + s * tip, y + half), (x + s * (tip + body), y + half),
           (x + s * (tip + body), y - half), (x + s * tip, y - half)]
    ax.add_patch(Polygon(pts, closed=True, fc=BLUE_FILL if color == BLUE else ORANGE_FILL,
                         ec=color, lw=LW, joinstyle="miter", zorder=3))
    text(ax, x + s * (tip + body / 2), y, label, ha="center", color=color)
    return x + s * (tip + body)


def ic_block(ax, x, y, w, h, left=None, right=None, stub=0.5):
    """Rectangular module with named pins. left/right map pin name to its y.

    Returns a dict of pin name to the outer end of its lead.
    """
    ax.add_patch(Rectangle((x, y), w, h, fc=WHITE, ec=INK, lw=LW, zorder=3))
    ends = {}
    for name, py in (left or {}).items():
        wire(ax, [(x - stub, py), (x, py)])
        text(ax, x + 0.15, py, name, fs=FS_SMALL)
        ends[name] = (x - stub, py)
    for name, py in (right or {}).items():
        wire(ax, [(x + w, py), (x + w + stub, py)])
        text(ax, x + w - 0.15, py, name, fs=FS_SMALL, ha="right")
        ends[name] = (x + w + stub, py)
    return ends


# ------------------------------------------------------------- save, check
def _check(fig, ax, name):
    """Print a warning for text that overlaps other text, leaves the canvas
    or sticks out of the box it belongs to."""
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    items = [(t, t.get_window_extent(rend)) for t in ax.texts if t.get_text().strip()]
    fw, fh = fig.canvas.get_width_height()
    problems = []
    for t, bb in items:
        if bb.x0 < 2 or bb.y0 < 2 or bb.x1 > fw - 2 or bb.y1 > fh - 2:
            problems.append("outside canvas: %r" % t.get_text())
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            a, b = items[i][1], items[j][1]
            if a.x0 < b.x1 - 1 and b.x0 < a.x1 - 1 and a.y0 < b.y1 - 1 and b.y0 < a.y1 - 1:
                problems.append("overlap: %r / %r" % (items[i][0].get_text(), items[j][0].get_text()))
    for x, y, w, h, texts in ax.saathi_boxes:
        (x0, y0), (x1, y1) = ax.transData.transform([(x, y), (x + w, y + h)])
        for t in texts:
            bb = t.get_window_extent(rend)
            if bb.x0 < x0 + 4 or bb.x1 > x1 - 4 or bb.y0 < y0 + 4 or bb.y1 > y1 - 4:
                problems.append("text leaves its box: %r" % t.get_text())
    for p in problems:
        print("  [%s] %s" % (name, p))
    return not problems


def save(fig, ax, name):
    """Check the figure and write it to docs/diagrams/<name>."""
    ok = _check(fig, ax, name)
    path = os.path.join(OUT_DIR, name)
    fig.savefig(path, dpi=fig.dpi, facecolor=WHITE)
    plt.close(fig)
    print("%s  %s" % ("ok     " if ok else "check  ", path))
    return path
