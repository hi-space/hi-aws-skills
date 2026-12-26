"""Things to draw in a scene. Every function returns SVG text; nothing keeps state.

A scene is 320 wide and 160 high, y grows downward. Positions and progress values
are plain numbers, so the same call with the same numbers always draws the same
picture. Moving parts take a distance, an angle or a progress from 0 to 1.
"""
from __future__ import annotations

import math
from xml.sax.saxutils import escape

from . import aws, glyphs
from .colors import INK, NAMES, SUB, color, mix

W, H = 320, 160
GOLD, SKY, VIOLET, MINT = NAMES["gold"], NAMES["sky"], NAMES["violet"], NAMES["mint"]
ROSE, AMBER, GREEN = NAMES["rose"], NAMES["amber"], NAMES["green"]
SIM, ROOM, MIND, DESK = "#06141d", "#1b1611", "#120e1f", "#101418"     # backdrops
TAU = 2 * math.pi
ROLLER_TURN = TAU * 2.6            # how far a belt travels while its rollers turn once


# --- numbers -----------------------------------------------------------------
def clamp(x, low=0.0, high=1.0):
    """Keep a number between low and high."""
    return max(low, min(high, x))


def ease(x):
    """0 to 1 with a soft start and a soft stop."""
    x = clamp(x)
    return x * x * (3 - 2 * x)


def span(t, start, length):
    """Progress 0 to 1 of something that starts at `start` and takes `length` seconds."""
    return clamp((t - start) / length)


def fade(t, start, length=.3):
    """0 before `start`, 1 when `length` seconds have passed, soft in between: for an opacity or a short move."""
    return ease(span(t, start, length))


def between(t, start, end, soft=.2):
    """1 from `start` to `end` and 0 outside, with soft edges."""
    return fade(t, start, soft) * (1 - fade(t, end, soft))


def lerp(a, b, u):
    """The value at fraction u of the way from a to b."""
    return a + (b - a) * u


def n(value):
    """A number as short text for an SVG attribute."""
    return f"{value:.2f}".rstrip("0").rstrip(".") if isinstance(value, float) else str(value)


def around(x, y, rx, ry, count, start=-90.0):
    """[x, y: centre] The places of `count` pieces on a ring, clockwise from the angle `start`; -90 is the top."""
    return [(x + rx * math.cos(math.radians(start + 360 * k / count)), y + ry * math.sin(math.radians(start + 360 * k / count))) for k in range(count)]


def arc(x, y, rx, ry, start, end):
    """[x, y: centre] Points along a ring from one angle to another, for the points of a connector; clockwise when end is larger."""
    steps = max(8, int(abs(end - start) / 3))
    return [(x + rx * math.cos(a), y + ry * math.sin(a)) for a in (math.radians(start + (end - start) * k / steps) for k in range(steps + 1))]


# --- basic shapes ------------------------------------------------------------
def _attrs(given):
    out = []
    for key, value in given.items():
        if value is None:
            continue
        name = {"w": "stroke-width", "cap": "stroke-linecap", "join": "stroke-linejoin"}.get(key, key.replace("_", "-"))
        out.append(f' {name}="{n(value)}"')
    return "".join(out)


def rect(x, y, w, h, fill="none", r=0, **more):
    """[x, y: top left] A box; r rounds its corners. More SVG attributes: stroke=, sw= (line width), stroke_opacity=, fill_opacity= ..."""
    width = more.pop("sw", None)
    return f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" rx="{n(r)}" fill="{fill}"{_attrs({"w": width, **more})}/>'


def circle(x, y, r, fill="none", **more):
    """[x, y: centre] A disc, or a ring with fill='none' and stroke=, sw=."""
    width = more.pop("sw", None)
    return f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" fill="{fill}"{_attrs({"w": width, **more})}/>'


def path(d, stroke=None, w=None, fill="none", **more):
    """Any SVG path; w is the line width. round=False gives square ends."""
    round_ends = {"cap": "round", "join": "round"} if stroke and more.pop("round", True) else {}
    return f'<path d="{d}" fill="{fill}"{_attrs({"stroke": stroke, "w": w, **round_ends, **more})}/>'


def points(pts):
    """SVG path data through these (x, y) pairs."""
    return "M" + "L".join(f"{x:.2f} {y:.2f}" for x, y in pts)


def line(pts, stroke, w=2, **more):
    """Straight pieces through these (x, y) pairs."""
    return path(points(pts), stroke, w, **more)


def group(content, x=0, y=0, scale=None, turn=None, opacity=None):
    """Move, scale (one number or a pair) and rotate (degrees) a drawing."""
    move = [f"translate({x:.2f} {y:.2f})"] if x or y else []
    if scale is not None:
        sx, sy = scale if isinstance(scale, tuple) else (scale, scale)
        move.append(f"scale({n(float(sx))} {n(float(sy))})")
    if turn is not None:
        move.append(f"rotate({turn:.2f})")
    head = f' transform="{" ".join(move)}"' if move else ""
    fade = f' opacity="{clamp(opacity):.3f}"' if opacity is not None else ""
    return f"<g{head}{fade}>{content}</g>"


def text(x, y, words, size=14, fill=INK, weight=600, anchor="middle"):
    """[x, y: middle of the base line; its start or end with anchor='start' or 'end'] A few words. Most scenes need none, the card has a name."""
    return (f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="{anchor}" font-size="{n(size)}" '
            f'font-weight="{weight}" fill="{fill}">{escape(str(words))}</text>')


def window(c, name, x, y, w, h, content, fill=None, stroke=None):
    """[x, y: top left] A small stage with its own clipping, for several situations side by side."""
    key = c.id(name)
    back = rect(0, 0, w, h, fill) if fill else ""
    edge = rect(.7, .7, w - 1.4, h - 1.4, stroke=stroke, sw=1.2, stroke_opacity=.55) if stroke else ""
    return (f'<g transform="translate({n(x)} {n(y)})"><clipPath id="{key}"><rect width="{n(w)}" height="{n(h)}"/></clipPath>'
            f'<g clip-path="url(#{key})">{back}{content}</g>{edge}</g>')


# --- marks and labels --------------------------------------------------------
def pill(c, x, y, words, stroke, sign="+", opacity=1.0):
    """[x, y: centre] A small verdict label, as wide as its words. In a picture without words it shows the sign alone."""
    wide = max(54, round(glyphs.width(words, 17, 700)) + 22) if c.words else 54
    body = rect(-wide / 2, -15, wide, 29, "#0a0a0a", 14.5, stroke=stroke, sw=1.8)
    if c.words:
        body += text(0, 6, words, 17, stroke, 700)
    else:
        body += path("M-6 -.5H6" + ("M0 -6.5V5.5" if sign == "+" else ""), stroke, 2.6)
    return group(body, x, y, opacity=opacity)


def tick(x, y, size=16, stroke=MINT, progress=1.0, w=3):
    """[x, y: centre] A check mark, drawn from its left end as progress goes from 0 to 1."""
    pts = [(-.5, -.05), (-.15, .33), (.5, -.42)]
    return _partial([(x + a * size, y + b * size) for a, b in pts], progress, stroke, w)


def cross(x, y, size=10, stroke=ROSE, w=2.4):
    """[x, y: centre] A cross, for wrong."""
    h = size / 2
    return path(f"M{n(x - h)} {n(y - h)}l{n(size)} {n(size)}m0 {n(-size)}l{n(-size)} {n(size)}", stroke, w)


def verdict(x, y, good, r=9.5, opacity=1.0):
    """[x, y: centre] A disc with a tick (good=True), a cross (False) or a question mark (None: not known yet)."""
    if opacity <= 0:
        return ""
    tint = GOLD if good is None else MINT if good else ROSE
    sign = path("M-2.8 -2.8a2.9 2.9 0 1 1 3.6 2.8q-.8 .4 -.8 1.7M0 5v.2", "#0a0a0a", 2) if good is None else \
        tick(0, 0, 11, "#0a0a0a", 1, 2.5) if good else cross(0, 0, 7.6, "#0a0a0a", 2.5)
    return group(circle(0, 0, 9.5, tint) + sign, x, y, r / 9.5, opacity=opacity)


def _partial(pts, progress, stroke, w, **more):
    """A polyline drawn up to `progress` of its length, always with the same number of points."""
    lengths = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
    left, out = clamp(progress) * sum(lengths), [pts[0]]
    for a, b, size in zip(pts, pts[1:], lengths):
        u = clamp(left / size) if size else 1
        out.append((lerp(a[0], b[0], u), lerp(a[1], b[1], u)) if left > 0 else out[-1])
        left -= size
    fade = clamp(progress * 12)
    return line(out, stroke, w, stroke_opacity=round(fade, 3), **more)


def draw_line(pts, progress, stroke, w=2, **more):
    """A line that grows as progress goes from 0 to 1."""
    return _partial(pts, progress, stroke, w, **more)


def along(pts, u):
    """The (x, y) at fraction u of a line."""
    lengths = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
    left = clamp(u) * sum(lengths)
    for a, b, size in zip(pts, pts[1:], lengths):
        if left <= size and size:
            return lerp(a[0], b[0], left / size), lerp(a[1], b[1], left / size)
        left -= size
    return pts[-1]


def packet(x, y, fill=GOLD, size=9, opacity=1.0):
    """[x, y: centre] A small square: one request, message or value on its way."""
    return rect(x - size / 2, y - size / 2, size, size, fill, 2, fill_opacity=round(clamp(opacity), 3))


def warning(x, y, size=26):
    """[x, y: centre] A warning triangle."""
    s = size / 26
    return group(path("M-13 11l13 -23l13 23Z", "#1b1611", 1, AMBER) + path("M0 -5v8m0 3v2", "#1b1611", 3, round=False), x, y, s)


# --- ground and rooms --------------------------------------------------------
def grid_floor(y, shift=0.0, stroke=SKY):
    """The floor of a computed world: a grid that runs toward the viewer."""
    out = [path(f"M0 {n(y)}H{W}", stroke, 1.6, round=False)]
    for i, below in enumerate((6, 14, 25)):
        out.append(path(f"M0 {n(y + below)}H{W}", stroke, .8, round=False, stroke_opacity=round(.45 - .1 * i, 2)))
    for i in range(-14, 15):
        a = i * 24 - shift % 24
        out.append(path(f"M{160 + a:.2f} {n(y)}L{160 + a * 1.7:.2f} {H}", stroke, .8, round=False, stroke_opacity=.35))
    return "".join(out)


def floor(y, fill="#2b231b", stroke=GOLD):
    """A plain floor at height y."""
    return rect(0, y, W, H - y, fill) + path(f"M0 {n(y)}H{W}", stroke, 1.4, round=False, stroke_opacity=.8)


def slope(tilt, shift=0.0, fill=SIM, stroke=SKY, gap=24.0):
    """Tilted ground with hatch marks that pass by as someone walks on it."""
    marks = "".join(path(f"M{k * gap - shift % gap:.2f} 0l-7 9", stroke, 1, stroke_opacity=.6) for k in range(-3, 5))
    return group(path("M-60 0H60V40H-60Z", fill=fill) + path("M-60 0H60", stroke, 1.4, round=False) + marks, turn=tilt)


def fence(x, y=66, h=60, bars=3):
    """[x, y: top left] A striped safety post."""
    stripes = "".join(path(f"M{n(x)} {n(y + 10 + k * 16)}l7 -6v7l-7 6Z", fill="#1b1611") for k in range(bars))
    return rect(x, y, 7, h, AMBER, 2) + stripes


# --- robot -------------------------------------------------------------------
LOOKS = {
    "real": dict(body="#efe8df", back="#a99b8b", joint=GOLD, visor="#14100c", eye=AMBER, edge="#5c5146", w=1.2),
    "sim": dict(body="#0f3a52", back="#0b2636", joint=SKY, visor="#041019", eye="#a5e8ff", edge=SKY, w=1.5),
}


def reach(ax, ay, bx, by, first, second, bend):
    """Two-bone reach from a to b: returns the joint and the reachable end.

    bend -1: the joint is on the left of the way from a to b (above it when b is to the right); 1: on the right (below)."""
    dx, dy = bx - ax, by - ay
    d, longest = math.hypot(dx, dy) or .01, (first + second) * .998
    if d > longest:
        bx, by = ax + dx * longest / d, ay + dy * longest / d
        dx, dy, d = bx - ax, by - ay, longest
    a = (first * first - second * second + d * d) / (2 * d)
    h = math.sqrt(max(0, first * first - a * a))
    return ax + a * dx / d - bend * h * dy / d, ay + a * dy / d + bend * h * dx / d, bx, by


def limb(pts, fill, w, look="real"):
    """An arm or leg through these points."""
    c = LOOKS[look]
    return line(pts, c["edge"], w + 2 * c["w"]) + line(pts, fill, w)


def walk(distance, stride=46, lift=11, ground=None):
    """Feet, hands and body bob after walking `distance`; repeats every `stride`."""
    ground, feet = ground or (lambda x: 0), []
    for half in (0, .5):
        f = (distance / stride + half) % 1
        if f < .5:
            x, y = stride / 4 - stride * f, 0
        else:
            q = (f - .5) * 2
            x, y = -stride / 4 + stride / 2 * ease(q), -lift * math.sin(math.pi * q)
        feet.append((x, min(y, -ground(x))))
    phase = TAU * distance / stride
    swing = 11 * math.sin(phase)
    return feet, [(-swing + 3, 25), (swing + 3, 25)], -1.2 * abs(math.sin(phase))


def stand(hands=((8, 24), (-4, 25))):
    """Feet, hands and bob of someone who stands still."""
    return [(5, 0), (-6, 0)], list(hands), 0


def robot(x, y, look, feet, hands, size=1.0, lean=0.0, fall=0.0, facing=1.0, bob=0.0, nod=0.0, holding=None, down=False):
    """[x, y: the ground under its hip] A two-legged robot.

    feet are relative to that point, hands to the shoulder; knees and elbows are
    solved. facing runs from 1 (right) to -1 (left), so it can turn smoothly.
    """
    c, hip, out = LOOKS[look], -39 + bob, []
    facing = math.copysign(max(.3, abs(facing)), facing)        # never thinner than this while it turns
    tilt = math.radians(lean)
    sx, sy = math.sin(tilt) * 30, hip - math.cos(tilt) * 30

    def leg(foot, fill):
        kx, ky, fx, fy = reach(0, hip, foot[0], foot[1] - 4, 20, 20, -1)
        shoe = rect(fx - 5, fy - 1, 15, 6, fill, 2.6, stroke=c["edge"], sw=c["w"])
        return limb([(0, hip), (kx, ky), (fx, fy)], fill, 7, look) + shoe + circle(kx, ky, 2.4, c["joint"])

    def arm(hand, fill):
        ex, ey, hx, hy = reach(sx, sy + 3, sx + hand[0], sy + 3 + hand[1], 15, 15, 1)
        return limb([(sx, sy + 3), (ex, ey), (hx, hy)], fill, 5.4, look) + circle(hx, hy, 3.8, c["joint"])

    eyes = (cross(3, -13, 4, ROSE, 1.6) if down else
            circle(3, -12.5, 1.9, c["eye"]) + circle(8.4, -12.5, 1.9, c["eye"]))
    head = (rect(-3, -3, 6, 6, c["back"]) + rect(-11, -22, 23, 20, c["body"], 8, stroke=c["edge"], sw=c["w"])
            + rect(-3, -17, 15, 9, c["visor"], 4.5) + eyes)
    torso = (rect(-10, -34, 20, 37, c["body"], 8, stroke=c["edge"], sw=c["w"]) + circle(3, -20, 3.4, c["joint"])
             + rect(-6, -9, 12, 2.4, c["joint"], 1.2, fill_opacity=.7) + group(head, 1, -36, turn=nod - lean * .6))
    out += [arm(hands[1], c["back"]), leg(feet[1], c["back"]), group(torso, 0, hip, turn=lean), leg(feet[0], c["body"])]
    if holding:
        out.append(group(holding, sx + 26, sy + 17))
    out.append(arm(hands[0], c["body"]))
    return group("".join(out), x, y, (facing * size, size), fall)


def arm(x, y, bend, look="real"):
    """[x, y: middle of the top of its base] A one-elbow robot arm; bend 0 is lowered, 1 is raised."""
    ex, ey, angle = x - 8, y - 38, .75 - 1.1 * bend
    hx, hy = ex + 30 * math.cos(angle), ey + 30 * math.sin(angle)
    return (rect(x - 18, y, 36, 12, GOLD, 4) + limb([(x, y - 2), (ex, ey), (hx, hy)], LOOKS[look]["body"], 8, look)
            + circle(ex, ey, 3.4, GOLD) + circle(hx, hy, 6, GOLD))


# --- workplace ---------------------------------------------------------------
def carton(x, y, w=24, h=None):
    """[x, y: centre] A box with tape."""
    h = h or w * .84
    return (rect(x - w / 2, y - h / 2, w, h, "#b98350", 2, stroke="#6f4a28", sw=1.2)
            + rect(x - 2.5, y - h / 2, 5, h, "#e2b98a"))


def conveyor(x, y, w=64, shift=0.0, ground=132):
    """[x, y: top left] A belt whose rollers turn as things travel by `shift`; whole ROLLER_TURNs close a loop."""
    out = [rect(x, y, w, 9, "#4c4238", 4.5, stroke=GOLD, sw=1.2),
           path(f"M{n(x + 18)} {n(y + 9)}V{ground}M{n(x + w - 16)} {n(y + 9)}V{ground}", "#4c4238", 5, round=False)]
    for k in range(int(w // 15)):
        cx, a = x + 10 + k * 15, TAU * shift / ROLLER_TURN
        out.append(circle(cx, y + 4.5, 2.6, GOLD) + line([(cx, y + 4.5), (cx + 2 * math.cos(a), y + 4.5 + 2 * math.sin(a))], "#4c4238", 1.2))
    return "".join(out)


def shelf(x, y, w=50, boards=(38, 79), ground=132, stroke=GREEN):
    """[x, y: top of its left post] Shelves at the heights in boards."""
    out = path(f"M{n(x)} {n(y)}V{ground}M{n(x + w)} {n(y)}V{ground}", stroke, 4, round=False)
    return out + "".join(path(f"M{n(x - 2)} {n(y + b)}H{n(x + w + 2)}", stroke, 4, round=False) for b in boards)


def clipboard(x, y, done, w=82, h=96):
    """[x, y: top left] A checklist; done holds one progress value from 0 to 1 for each line."""
    out = [rect(x, y, w, h, "#0f0c09", 7, stroke=GOLD, sw=1.6), rect(x + 26, y - 6, 30, 11, GOLD, 4)]
    for i, progress in enumerate(done):
        row = y + 26 + i * 24
        out.append(rect(x + 12, row - 8, 15, 15, "none", 3, stroke=SUB, sw=1.5)
                   + path(f"M{n(x + 36)} {n(row)}h{(34, 26, 31, 28)[i % 4]}", SUB, 3, stroke_opacity=.6)
                   + path(f"M{n(x + 15)} {n(row - 1)}l4 5l8 -11", MINT, 3, stroke_opacity=round(clamp(progress), 3)))
    return "".join(out)


def cylinder(x, y, w=60, h=66, stroke=ROSE, levels=3, glow=None):
    """[x, y: centre of its lid] A data store. glow(i) gives the brightness of ring i, counted from the bottom."""
    rx, ry = w / 2, w * .15
    fill, top = mix("#14100e", stroke, .16), mix("#14100e", stroke, .36)
    out = [path(f"M{n(x - rx)} {n(y)}V{n(y + h)}A{n(rx)} {n(ry)} 0 0 0 {n(x + rx)} {n(y + h)}V{n(y)}", stroke, 2, fill, round=False)]
    for i in range(levels):
        ring = y + h - 18 - i * (h - 14) / levels
        out.append(path(f"M{n(x - rx)} {n(ring)}A{n(rx)} {n(ry)} 0 0 0 {n(x + rx)} {n(ring)}", stroke, 2.4, round=False,
                        stroke_opacity=round(clamp(glow(i) if glow else .6), 3)))
    return "".join(out) + f'<ellipse cx="{n(x)}" cy="{n(y)}" rx="{n(rx)}" ry="{n(ry)}" fill="{top}" stroke="{stroke}" stroke-width="2"/>'


def eye(x, y, look=0.0, stroke=SKY):
    """[x, y: centre] An eye or camera that looks to the side by `look`."""
    return (path(f"M{n(x - 22)} {n(y)}Q{n(x)} {n(y - 22)} {n(x + 22)} {n(y)}Q{n(x)} {n(y + 22)} {n(x - 22)} {n(y)}Z", stroke, 2, "#0f1c26")
            + circle(x + look, y, 7, stroke))


def network(layers, phase, stroke=VIOLET, dots=9, spark=GOLD):
    """Connected nodes with signals running left to right; phase 0 to 1 is one full round."""
    out, wave = [], lambda k: max(0.0, math.sin(TAU * (phase + k)))
    for a, (left, right) in enumerate(zip(layers, layers[1:])):
        for i, p in enumerate(left):
            for j, q in enumerate(right):
                out.append(line([p, q], stroke, 1.3, stroke_opacity=round(.18 + .34 * wave((i * 3 + j * 5) * .13 - a * .18), 2)))
    steps = len(layers) - 1
    for k in range(dots):
        at = (phase + k / dots) % 1 * steps
        a = min(steps - 1, int(at))
        pick = lambda col: layers[col][(k * (col + 2) + col) % len(layers[col])]
        (x0, y0), (x1, y1) = pick(a), pick(a + 1)
        out.append(circle(lerp(x0, x1, at - a), lerp(y0, y1, at - a), 3, spark))
    for a, nodes in enumerate(layers):
        for i, (x, y) in enumerate(nodes):
            g = .5 + .5 * math.sin(TAU * (phase - a * .25 + i * .21))
            out.append(circle(x, y, 6 + 1.2 * g, mix("#0c0a14", stroke, .28), stroke=stroke, sw=1.8) + circle(x, y, 2 + 1.6 * g, "#e9defe"))
    return "".join(out)


def beam(x, y, near, far, tint=ROSE, aim=None, opacity=.2):
    """[x, y: the sensor] What it can see: a cone to the two far points, with an optional aim line."""
    cone = path(points([(x, y), near, far]) + "Z", fill=tint, fill_opacity=opacity)
    return cone + (line([(x, y), aim], tint, 1.6, stroke_dasharray="4 4", round=False) if aim else "")


# --- software ----------------------------------------------------------------
def page(x, y, w=78, h=104, stroke=SKY, lines=7, lit=None, paper="#0d1b26"):
    """[x, y: top left] A document with a folded corner. lit(i) gives the brightness of text line i."""
    fold = w * .2
    out = [path(f"M{n(x)} {n(y + 4)}q0 -4 4 -4H{n(x + w - fold)}l{n(fold)} {n(fold)}V{n(y + h - 4)}q0 4 -4 4H{n(x + 4)}q-4 0 -4 -4Z", stroke, 1.6, paper),
           path(f"M{n(x + w - fold)} {n(y)}v{n(fold)}h{n(fold)}", stroke, 1.6)]
    step = (h - fold - 14) / max(1, lines - 1) if lines > 1 else 0
    for i in range(lines):
        length = (w - 20) * (.94, .8, 1, .7, .9, .84, .6)[i % 7]
        out.append(path(f"M{n(x + 10)} {n(y + fold + 6 + i * step)}h{n(length)}", stroke, 3,
                        stroke_opacity=round(clamp(lit(i) if lit else .55), 3)))
    return "".join(out)


def snippet(x, y, w=46, h=26, stroke=SKY, paper="#0d1b26", lines=2, lit=.6, opacity=1.0):
    """[x, y: centre] One piece of a document."""
    out = [rect(-w / 2, -h / 2, w, h, paper, 4, stroke=stroke, sw=1.5)]
    for i in range(lines):
        out.append(path(f"M{n(-w / 2 + 7)} {n(-h / 2 + (i + 1) * h / (lines + 1))}h{n((w - 14) * (1, .66)[i % 2])}", stroke, 2.6, stroke_opacity=lit))
    return group("".join(out), x, y, opacity=opacity)


def chart_field(x, y, w, h, stroke=VIOLET, step=26):
    """[x, y: top left] Faint axes and a dot grid: a space where distance means difference in meaning."""
    dots = "".join(circle(x + step * (i + .5), y + step * (j + .5), .9, stroke, fill_opacity=.35)
                   for i in range(int(w // step)) for j in range(int(h // step)))
    return dots + path(f"M{n(x)} {n(y)}V{n(y + h)}H{n(x + w)}", stroke, 1.6, stroke_opacity=.6)


def token(x, y, kind=0, size=6.0, fill=SKY, opacity=1.0, stroke=None):
    """[x, y: centre] A point in a meaning map. Things that mean the same share a shape (kind 0, 1 or 2)."""
    s = size
    d = ("M{r} 0A{r} {r} 0 1 1 -{r} 0A{r} {r} 0 1 1 {r} 0Z".format(r=n(float(s))) if kind % 3 == 0 else
         f"M{n(-s * .9)} {n(-s * .9)}H{n(s * .9)}V{n(s * .9)}H{n(-s * .9)}Z" if kind % 3 == 1 else
         f"M0 {n(-s * 1.15)}L{n(s * 1.05)} {n(s * .8)}H{n(-s * 1.05)}Z")
    return group(path(d, stroke, 1.6 if stroke else None, fill), x, y, opacity=opacity)


def ring(x, y, r, stroke=GOLD, opacity=1.0, w=2):
    """[x, y: centre] A ring, for something that has just happened there."""
    return circle(x, y, r, stroke=stroke, sw=w, stroke_opacity=round(clamp(opacity), 3))


def bubble(x, y, w, h, stroke=SKY, side="left", content="", fill="#0f1a22", opacity=1.0):
    """[x, y: top left; its content too] A chat bubble whose tail points to the speaker on the given side."""
    tail = (f"M10 {n(h)}l-9 9l2 -14" if side == "left" else f"M{n(w - 10)} {n(h)}l9 9l-2 -14")
    shape = path(tail, stroke, 1.6, fill) + rect(0, 0, w, h, fill, 10, stroke=stroke, sw=1.6)
    cover = rect(3, h - 7, 16, 5, fill) if side == "left" else rect(w - 19, h - 7, 16, 5, fill)
    return group(shape + cover + content, x, y, opacity=opacity)


def words(x, y, widths, stroke, progress=1.0, gap=11, w=3.4):
    """[x, y: start of the first line] Lines of writing that appear one after another as progress goes from 0 to 1."""
    out, total = [], sum(widths)
    done = clamp(progress) * total
    for i, width in enumerate(widths):
        part = clamp(done / width)
        out.append(path(f"M{n(x)} {n(y + i * gap)}h{max(.01, width * part):.2f}", stroke, w, stroke_opacity=round(min(1.0, part * 8), 3)))
        done -= width
    return "".join(out)


def typing(x, y, turn, fill=SUB):
    """[x, y: the first dot] Three waiting dots; turn 0 to 1 is one round."""
    return "".join(circle(x + 10 * i, y - 3 * max(0.0, math.sin(TAU * (turn - i * .16))), 2.6, fill) for i in range(3))


def server(x, y, w=54, h=30, stroke=SKY, load=.5, blink=0.0, opacity=1.0):
    """[x, y: top left] A server with a load bar and lamps; blink 0 to 1 is one round of the lamps."""
    lamps = "".join(circle(w - 9 - 8 * i, 9, 2.1, MINT, fill_opacity=round(.35 + .65 * max(0.0, math.sin(TAU * (blink + i * .33))), 3)) for i in range(2))
    bar = path(f"M9 {n(h - 9)}H{n(w - 9)}", mix("#0d1b26", stroke, .3), 4.5) + path(f"M9 {n(h - 9)}h{max(.01, (w - 18) * clamp(load)):.2f}", ROSE if load > .85 else stroke, 4.5)
    return group(rect(0, 0, w, h, "#0d1b26", 5, stroke=stroke, sw=1.6) + path(f"M9 9h{n(w * .3)}", stroke, 2.6, stroke_opacity=.7) + lamps + bar, x, y, opacity=opacity)


def chip(x, y, size=54, stroke=VIOLET, glow=0.0):
    """[x, y: centre] The model: a processor with pins; glow 0 to 1 brightens its core."""
    h, pins = size / 2, ""
    for k in (-1, 0, 1):
        p = k * size * .27
        pins += path(f"M{n(p)} {n(-h - 6)}v5M{n(p)} {n(h + 1)}v5M{n(-h - 6)} {n(p)}h5M{n(h + 1)} {n(p)}h5", stroke, 2.4, stroke_opacity=.8)
    core = rect(-h * .52, -h * .52, h * 1.04, h * 1.04, stroke, 5, fill_opacity=round(.25 + .6 * clamp(glow), 3))
    return group(pins + rect(-h, -h, size, size, mix("#0c0a14", stroke, .16), 9, stroke=stroke, sw=2) + core, x, y)


def tool(kind, x, y, size=40, stroke=GOLD, active=0.0, spin=0.0):
    """[x, y: centre] A tool an agent can call: search, calculator, calendar, code, mail or database. While it works, active (0 to 1) lights it and draws an arc round it, and spin (degrees) turns the arc; leave both out for a tool at rest."""
    s, ink = size / 40, stroke
    icon = {
        "search": circle(-3, -3, 7.5, stroke=ink, sw=2.6) + path("M3 3L10 10", ink, 3.2),
        "calculator": rect(-9, -11, 18, 22, stroke=ink, r=3, sw=2.2) + path("M-5 -6H5", ink, 3) + "".join(circle(a, b, 1.5, ink) for a in (-5, 0, 5) for b in (1, 6)),
        "calendar": rect(-10, -9, 20, 19, stroke=ink, r=3, sw=2.2) + path("M-10 -3H10M-5 -12v5M5 -12v5", ink, 2.2) + rect(1, 2, 5, 5, ink, 1),
        "code": path("M-5 -7L-11 0L-5 7M5 -7L11 0L5 7M2 -10L-2 10", ink, 2.4),
        "mail": rect(-11, -8, 22, 16, stroke=ink, r=2.5, sw=2.2) + path("M-10 -6L0 2L10 -6", ink, 2.2),
        "database": path("M-9 -7V7A9 3.4 0 0 0 9 7V-7", ink, 2.2) + path("M-9 0A9 3.4 0 0 0 9 0", ink, 2.2) + f'<ellipse rx="9" ry="3.4" cy="-7" fill="none" stroke="{ink}" stroke-width="2.2"/>',
    }[kind]
    halo = path("M0 -24A24 24 0 0 1 24 0", ink, 2.4, stroke_opacity=round(clamp(active), 3))
    plate = circle(0, 0, 18.5, mix("#14110e", ink, .1 + .24 * clamp(active)), stroke=ink, sw=1.6, stroke_opacity=round(.45 + .55 * clamp(active), 3))
    return group(plate + icon + group(halo, turn=spin), x, y, s)


def person(x, y, size=1.0, fill="#e8c49a", coat=SKY):
    """[x, y: middle of the lower edge] Head and shoulders of whoever asks."""
    return group(path("M-17 0V-7A17 15 0 0 1 17 -7V0Z", fill=coat) + circle(0, -29, 9.5, fill), x, y, size)


def loop_arrow(x, y, r, start=-60.0, sweep=300.0, stroke=ROSE, w=3):
    """[x, y: centre] An open ring with an arrow head: the work goes round again."""
    a, b = math.radians(start), math.radians(start + sweep)
    x0, y0, x1, y1 = r * math.cos(a), r * math.sin(a), r * math.cos(b), r * math.sin(b)
    head = path("M0 -5.5L9 0L0 5.5Z", fill=stroke)
    return group(path(f"M{n(x0)} {n(y0)}A{n(r)} {n(r)} 0 {int(sweep > 180)} 1 {n(x1)} {n(y1)}", stroke, w)
                 + group(head, x1, y1, turn=math.degrees(b) + 90), x, y)


# --- AWS ---------------------------------------------------------------------
def aws_icon(name, x, y, size=64):
    """[x, y: centre] The official AWS icon of this name, such as "AWS Lambda" or "Res_Amazon-EC2_Instance_48"; it takes no colour and must not be turned, stretched or cut off."""
    return aws.drawn(name, x, y, size)


def aws_group(kind, x, y, w, h, label=None):
    """[x, y: top left] The official frame of a place in AWS with its badge, for a ground: "Region", "VPC", "Private subnet" ... `label` replaces the name on it."""
    if kind not in aws.GROUPS:
        raise aws.UnknownIcon(f"there is no AWS group called {kind!r}; the groups are {', '.join(aws.GROUPS)}")
    tint, dashed, badge = aws.GROUPS[kind]
    frame = rect(x, y, w, h, stroke=aws.fixed(tint), sw=1.4, stroke_dasharray="6 4" if dashed else None)
    return frame + (aws.drawn(badge, x + 14, y + 14, 28) if badge else "") + text(x + (36 if badge else 10), y + 20, label or kind, 15, INK, 600, "start")


def backdrop(tint):
    """A plain colour behind everything."""
    return rect(0, 0, W, H, color(tint))
