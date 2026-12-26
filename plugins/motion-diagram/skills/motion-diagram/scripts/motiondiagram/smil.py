"""Turn a series of drawings into one SVG that moves by itself.

No script and no style sheet: every change becomes an <animate> element inside the
shape it belongs to. The attributes of the shapes hold the first drawing, so a
program that ignores animation shows that picture, complete.

The drawings are compared as trees. Equal elements are paired from one drawing to
the next, elements that come and go get a display switch, and each number that
changes keeps only the moments a straight line between them cannot reproduce.
"""
from __future__ import annotations

import difflib
import re
import xml.etree.ElementTree as ET
from functools import lru_cache
from xml.sax.saxutils import escape, quoteattr

from . import aws

NUMBER = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
FUNCTION = re.compile(r"(\w+)\(([^)]*)\)")
PLAIN = {"x", "y", "cx", "cy", "r", "rx", "ry", "width", "height", "x1", "y1", "x2", "y2", "opacity", "fill-opacity",
         "stroke-opacity", "stroke-width", "stroke-dashoffset"}
LISTS = {"d", "points", "transform"}
# how far a value may be off between two kept moments, and how big a leap must be to count as a jump
TOLERANCE = {"opacity": .012, "fill-opacity": .012, "stroke-opacity": .012, "rotate": .35, "scale": .005, "stroke-width": .05}
LEAP = {"opacity": .4, "fill-opacity": .4, "stroke-opacity": .4, "rotate": 40, "scale": .45}
DIGITS = {"opacity": 3, "fill-opacity": 3, "stroke-opacity": 3, "rotate": 1, "scale": 3, "translate": 2}


@lru_cache(maxsize=200_000)
def _split(key: str, value: str) -> tuple[str, tuple[float, ...]]:
    """(value with its numbers taken out, the numbers); other values stay whole."""
    if key in PLAIN and NUMBER.fullmatch(value):
        return "#", (float(value),)
    if key in LISTS:
        return NUMBER.sub("#", value), tuple(map(float, NUMBER.findall(value)))
    return value, ()


class Track:
    """One element through all drawings. `values[key][i]` is None where it is not drawn."""
    __slots__ = ("tag", "shapes", "values", "children", "shown", "text", "shallow", "deep")

    def __init__(self, node, count: int) -> None:
        self.tag, self.text = node.tag, node.text or ""
        self.shapes: dict[str, str] = {}
        self.values: dict[str, list] = {}
        self.children: list[Track] = []
        self.shown = [False] * count
        self.shallow, self.deep = _signs(node)

    def put(self, node, i: int, signs) -> None:
        self.shown[i] = True
        self.shallow, self.deep = signs
        for key, value in node.attrib.items():
            shape, numbers = _split(key, value)
            self.shapes[key] = shape
            self.values.setdefault(key, [None] * len(self.shown))[i] = numbers if numbers else value


_known: dict[int, tuple] = {}


def _signs(node) -> tuple[int, int]:
    """Two fingerprints: the element alone, and with everything inside it."""
    found = _known.get(id(node))
    if found is None:
        shallow = hash((node.tag, node.text or "", tuple(sorted((k, _split(k, v)[0]) for k, v in node.attrib.items()))))
        found = _known[id(node)] = shallow, hash((shallow, tuple(_signs(child)[1] for child in _inside(node))))
    return found


def _inside(node) -> list:
    """An AWS icon is one thing: what it is made of is never compared and never written anew."""
    return [] if aws.MARK in node.attrib else list(node)


def _pair(tracks: list[Track], nodes: list, last: int) -> list[Track | None]:
    """For every node the track it continues, keeping the drawing order."""
    before = [t for t in tracks if t.shown[last]]
    if len(before) == len(nodes) and all(t.deep == _signs(n)[1] for t, n in zip(before, nodes)):
        return before
    out: list[Track | None] = [None] * len(nodes)

    def match(t0, t1, n0, n1, level) -> None:
        if t0 >= t1 or n0 >= n1 or level > 1:
            return
        a = [t.deep if level == 0 else t.shallow for t in tracks[t0:t1]]
        b = [_signs(n)[1 - level] for n in nodes[n0:n1]]
        at, bt = 0, 0
        for block in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
            match(t0 + at, t0 + block.a, n0 + bt, n0 + block.b, level + 1)
            for k in range(block.size):
                out[n0 + block.b + k] = tracks[t0 + block.a + k]
            at, bt = block.a + block.size, block.b + block.size
    match(0, len(tracks), 0, len(nodes), 0)
    return out


def _add(track: Track, node, i: int, count: int) -> None:
    track.put(node, i, _signs(node))
    nodes = _inside(node)
    if not nodes:
        return
    pairs = _pair(track.children, nodes, i - 1) if i else [None] * len(nodes)
    place = 0
    for child, found in zip(nodes, pairs):
        if found is None:
            found = Track(child, count)
            track.children.insert(place, found)
            place += 1
        else:
            place = track.children.index(found) + 1
        _add(found, child, i, count)


# --- numbers over time ---------------------------------------------------------
def _hold(values: list) -> list:
    """Where the element is hidden, keep its last value (or the first one to come)."""
    first = next(v for v in values if v is not None)
    out, current = [], next((v for v in reversed(values) if v is not None), first)
    for v in values:
        current = v if v is not None else current
        out.append(current)
    return out


def _period(values: list) -> int:
    count = len(values)
    for p in range(2, count // 2 + 1):
        if count % p == 0 and all(all(abs(a - b) < .025 for a, b in zip(values[i], values[(i + p) % count])) for i in range(count)):
            return p
    return count


def _keys(values: list, kind: str) -> list[tuple[float, tuple]]:
    """(moment 0..1, value) pairs that reproduce the series, with steps where it jumps."""
    count, slack, leap = len(values), TOLERANCE.get(kind, .13), LEAP.get(kind, 7)
    closed = [*values, values[0]]
    moves = [max(abs(a - b) for a, b in zip(p, q)) for p, q in zip(closed, closed[1:])]
    beside = lambda i: max(moves[(i + d) % count] for d in (-2, -1, 1, 2))           # a jump stands alone, a quick move does not
    steps = {i for i, m in enumerate(moves) if m > leap and m > 5 * beside(i)}
    keys, i = [(0.0, closed[0])], 0
    while i < count:
        if i in steps:
            keys += [((i + 1) / count - 2e-4, closed[i]), ((i + 1) / count, closed[i + 1])]
            i += 1
            continue
        low, high = [-1e9] * len(closed[i]), [1e9] * len(closed[i])
        best, j = i + 1, i + 1
        while j <= count and (j - 1) not in steps:
            gone = j - i
            slopes = [(v - s) / gone for v, s in zip(closed[j], closed[i])]
            if all(lo - 1e-9 <= s <= hi + 1e-9 for lo, s, hi in zip(low, slopes, high)):
                best = j
            low = [max(lo, s - slack / gone) for lo, s in zip(low, slopes)]
            high = [min(hi, s + slack / gone) for hi, s in zip(high, slopes)]
            if any(lo > hi + 1e-9 for lo, hi in zip(low, high)):
                break
            j += 1
        keys.append((best / count, closed[best]))
        i = best
    return keys


def _n(value: float, digits: int) -> str:
    text = f"{value:.{digits}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def _fill(shape: str, numbers: tuple, digits: int) -> str:
    parts = shape.split("#")
    return "".join(a + _n(v, digits) for a, v in zip(parts, numbers)) + parts[-1]


def _seconds(value: float) -> str:
    return _n(value, 4) + "s"


def _animate(name: str, keys: list, write, seconds: float, extra: str = "", tag: str = "animate") -> str:
    values = ";".join(write(v) for _, v in keys)
    times = ";".join(_n(t, 5) for t, _ in keys)
    return f'<{tag} attributeName="{name}"{extra} values="{values}" keyTimes="{times}" dur="{_seconds(seconds)}" repeatCount="indefinite"/>'


def _switch(shown: list[bool], seconds: float) -> str:
    total = len(shown)
    period = next((p for p in range(2, total // 2 + 1) if total % p == 0 and shown == shown[:p] * (total // p)), total)
    keys = [(0.0, shown[0])]
    keys += [(i / period, now) for i, now in enumerate(shown[:period]) if i and now != shown[i - 1]]
    return _animate("display", keys, lambda on: "inline" if on else "none", seconds * period / total, ' calcMode="discrete"')


# --- writing -------------------------------------------------------------------
def _write(track: Track, seconds: float, out: list[str], parent_shown: list[bool] | None = None) -> None:
    count = len(track.shown)
    static, moving, wraps = [], [], []
    for key, series in track.values.items():
        series = _hold(series)
        if isinstance(series[0], str) or all(v == series[0] for v in series):
            first = series[0]
            value = first if isinstance(first, str) else _fill(track.shapes[key], first, 3)
            static.append((key, value))
            continue
        if key == "transform":
            wraps, last_static, last_moving = _split_transform(track.shapes[key], series, seconds)
            if last_static:
                static.append((key, last_static))
            moving += last_moving
            continue
        period = _period(series)
        digits = DIGITS.get(key, 1)
        shape = track.shapes[key]
        static.append((key, _fill(shape, series[0], max(digits, 2))))
        moving.append(_animate(key, _keys(series[:period], key), lambda v, s=shape, d=digits: _fill(s, v, d), seconds * period / count))
    shown = track.shown
    if parent_shown is not None:        # hidden together with its parent: no switch of its own
        shown = [a or not b for a, b in zip(shown, parent_shown)]
    if not all(shown):
        if not track.shown[0]:
            static.append(("display", "none"))
        moving.append(_switch(shown, seconds))
    for value, animation in wraps:
        out.append(f"<g transform={quoteattr(value)}>{animation}")
    head = "".join(f" {k}={quoteattr(v)}" for k, v in static)
    icon = track.values.get(aws.MARK)
    if track.children or moving or track.text.strip() or icon:
        out.append(f"<{track.tag}{head}>{escape(track.text) if track.text.strip() else ''}")
        out += moving
        if icon:
            out.append(aws.icon(next(filter(None, icon))).body)
        for child in track.children:
            _write(child, seconds, out, track.shown)
        out.append(f"</{track.tag}>")
    else:
        out.append(f"<{track.tag}{head}/>")
    out += ["</g>"] * len(wraps)


def _split_transform(shape: str, series: list, seconds: float):
    """One moving function per element; the ones before it move onto wrapping groups."""
    functions, start, parts = FUNCTION.findall(shape), 0, []
    for name, inside in functions:
        size = inside.count("#")
        parts.append((name, inside, [v[start:start + size] for v in series]))
        start += size
    joined = []
    for name, inside, values in parts:
        still = all(v == values[0] for v in values)
        digits = DIGITS.get(name, 2)
        text = f"{name}({_fill(inside, values[0], digits)})"
        if still:
            if joined and joined[-1][1] == "":
                joined[-1] = (f"{joined[-1][0]} {text}", "")
            else:
                joined.append((text, ""))
            continue
        period = _period(values)
        move = _animate("transform", _keys(values[:period], name), lambda v, s=inside, d=digits: _fill(s, v, d),
                        seconds * period / len(series), f' type="{name}"', "animateTransform")
        joined.append((text, move))
    last = joined.pop()
    return joined, last[0], [last[1]] if last[1] else []


def moving(drawings: list[str], seconds: float, head: str, tail: str = "</svg>", before: str = "") -> str:
    """One SVG document from drawings spread evenly over `seconds`; the first one is the resting picture."""
    _known.clear()
    roots = [ET.fromstring(f"<g>{drawing}</g>") for drawing in drawings]
    base = Track(roots[0], len(roots))
    for i, root in enumerate(roots):
        _add(base, root, i, len(roots))
    _known.clear()
    out: list[str] = [head, before]
    for child in base.children:
        _write(child, seconds, out)
    out.append(tail)
    return "".join(out)


# --- reading it back (for checks without a browser) ------------------------------
def frozen(svg: str, t: float) -> str:
    """The moving SVG as it looks after `t` seconds, without any animation left in it."""
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    root = ET.fromstring(svg)
    for parent in list(root.iter()):
        for child in [c for c in parent if c.tag.split("}")[-1] in ("animate", "animateTransform")]:
            length = float(child.get("dur")[:-1])
            u = t % length / length
            times = [float(v) for v in child.get("keyTimes").split(";")]
            values = child.get("values").split(";")
            k = max(i for i, at in enumerate(times) if at <= u + 1e-9)
            value = values[k]
            if child.get("calcMode") != "discrete" and k + 1 < len(times) and times[k + 1] > times[k]:
                part = (u - times[k]) / (times[k + 1] - times[k])
                a, b = (list(map(float, NUMBER.findall(values[j]))) for j in (k, k + 1))
                shape = NUMBER.sub("#", values[k])
                value = _fill(shape, tuple(p + (q - p) * part for p, q in zip(a, b)), 3)
            name = child.get("attributeName")
            parent.set(name, f"{child.get('type')}({value})" if name == "transform" else value)
            parent.remove(child)
    return ET.tostring(root, encoding="unicode")
