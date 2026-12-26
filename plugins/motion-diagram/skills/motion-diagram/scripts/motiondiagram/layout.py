"""Where everything goes: cards, zones, connector routes and labels.

Cards stand in rows here. A connector between neighbours is a straight line; every other
connector leaves through the space between two rows, on a lane of its own. For
flow="columns" the same rules run with the two axes exchanged. A diagram with a canvas
is placed by hand: see placed.py.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from itertools import permutations

from . import glyphs
from .spec import Connector, Diagram, SpecError

CARD_W, CARD_H, PICTURE_H = 320, 252, 160
TERM_H = 9                          # extra height when cards show an original term under the name
MARGIN, PAD, ZONE_TITLE, ZONE_FOOT, LANE = 40, 24, 44, 20, 34
CAPTION_H, LEAST_WIDTH = 52, 960
LABEL_SIZE, LABEL_WEIGHT, ZONE_SIZE = 16, 600, 20
TITLE_SIZE, SUBTITLE_SIZE = 34, 18
Point = tuple[float, float]


@dataclass(frozen=True)
class Box:
    x: float
    y: float
    w: float
    h: float

    @property
    def right(self):
        return self.x + self.w

    @property
    def bottom(self):
        return self.y + self.h

    def grown(self, by: float) -> "Box":
        return Box(self.x - by, self.y - by, self.w + 2 * by, self.h + 2 * by)

    def meets(self, other: "Box") -> bool:
        return self.x < other.right and other.x < self.right and self.y < other.bottom and other.y < self.bottom


@dataclass
class Label:
    text: str
    x: float
    y: float
    anchor: str
    box: Box


@dataclass
class Layout:
    width: float
    height: float
    cards: dict[str, Box]               # the frame of a card; the picture alone of a disc or an open piece
    zones: list[Box]
    zone_titles: list[Box | None]
    caption: Box
    tall: dict[str, float]              # height of each card before scaling
    routes: dict[str, list[Point]] = field(default_factory=dict)
    labels: dict[str, Label] = field(default_factory=dict)
    names: dict[str, Box] = field(default_factory=dict)         # placed by hand: the words of a disc or an open piece
    head: list[Box] = field(default_factory=list)               # placed by hand: title and subtitle


@dataclass
class _Ride:
    """One connector passing through the space below row `gap`."""
    connector: Connector
    gap: int
    upper: list[str]        # which of its two ends hang from the row above
    lower: list[str]
    lane: int = 0


def title_box(x: float, y: float, words: str) -> Box:
    return Box(x, y, glyphs.width(words, ZONE_SIZE, 700), ZONE_SIZE * 1.1)


def _rows(diagram: Diagram) -> list[tuple[int, list[str]]]:
    rows = []
    for z, zone in enumerate(diagram.zones):
        count = len(zone.cards)
        per_row = zone.columns or (count if count <= 3 else 2 if count == 4 else 3)
        if diagram.flow == "columns":
            per_row = zone.columns or count
        rows += [(z, zone.cards[i:i + per_row]) for i in range(0, count, per_row)]
    return rows


def arrange(diagram: Diagram) -> Layout:
    """Place everything. The first pass finds out which connectors are straight and need no lane."""
    if diagram.canvas:
        from .placed import place
        return place(diagram)
    first, used = _arrange(diagram, None)
    return first if used is None else _arrange(diagram, used)[0]


def _arrange(diagram: Diagram, lanes: list[int] | None) -> tuple[Layout, list[int] | None]:
    rows = _rows(diagram)
    row_of = {key: (r, i) for r, (_, keys) in enumerate(rows) for i, key in enumerate(keys)}
    rides, direct = _choose_ways(diagram, rows, row_of)
    down = diagram.flow == "columns"
    widest = max(len(keys) for _, keys in rows)
    across = len(rows) if down else widest
    card_w = diagram.card_width or {1: 440, 2: 400}.get(across, CARD_W)
    scale = card_w / CARD_W
    card_h = CARD_H + (TERM_H if any(card.term for card in diagram.cards.values()) else 0)
    size = (card_w, card_h * scale)
    along, thick = (size[1], size[0]) if down else size
    names = {c.id: glyphs.width(c.label, LABEL_SIZE, LABEL_WEIGHT) if c.label else 0 for c in diagram.connectors}

    # distance between neighbours in a row, wide enough for the labels that sit there
    longest = max((names[c.id] for c in direct), default=0)
    step = max(64, 0) if down else max(96 if widest > 2 else 132, longest + 36)
    length = widest * along + (widest - 1) * step
    if down:
        start = (108 if diagram.subtitle else 84) + ZONE_TITLE
    else:
        length = max(length, LEAST_WIDTH - 2 * (MARGIN + PAD))
        start = MARGIN + PAD
    reserved = _lanes_needed(rides, len(rows))
    lanes = lanes or reserved

    # place the rows one after another
    place, zone_span, v = {}, {}, (MARGIN if down else (108 if diagram.subtitle else 84))
    gap_start: list[float] = []
    for r, (z, keys) in enumerate(rows):
        first, last = r == 0 or rows[r - 1][0] != z, r == len(rows) - 1 or rows[r + 1][0] != z
        named = bool(diagram.zones[z].name)
        head = (PAD if down else ZONE_TITLE if named else ZONE_FOOT) if first else 0
        if first:
            zone_span[z] = [v, v]
        v += head
        taken = len(keys) * along + (len(keys) - 1) * step
        u = start + (length - taken) / 2
        for key in keys:
            place[key] = (u, v)
            u += along + step
        v += thick
        need = lanes[r]
        if last:
            inside = (need * LANE + 6) if (r == len(rows) - 1 and need) else 0
            gap_start.append(v if r == len(rows) - 1 else v + (PAD if down else ZONE_FOOT))
            v += (PAD if down else ZONE_FOOT) + inside
            zone_span[z][1] = v
            if r < len(rows) - 1:
                v += (_open(rides, r) if not need else max(76, need * LANE + 28)) + (_side_room(rides, r, names) if down else 0)
        else:
            gap_start.append(v)
            v += (_open(rides, r) if not need else max(76, need * LANE + 28))
    if down:
        width, bottom = v + MARGIN, start + length + ZONE_FOOT
        if width < LEAST_WIDTH:         # keep room for the caption: move everything to the middle
            shift, width = (LEAST_WIDTH - width) / 2, LEAST_WIDTH
            place = {key: (u, w + shift) for key, (u, w) in place.items()}
            zone_span = {z: [a + shift, b + shift] for z, (a, b) in zone_span.items()}
            gap_start = [g + shift for g in gap_start]
        zones = [Box(zone_span[z][0], start - ZONE_TITLE, zone_span[z][1] - zone_span[z][0], bottom - start + ZONE_TITLE) for z in range(len(diagram.zones))]
        cards = {key: Box(w, u, *size) for key, (u, w) in place.items()}
    else:
        width, bottom = 2 * (MARGIN + PAD) + length, v
        zones = [Box(MARGIN, zone_span[z][0], width - 2 * MARGIN, zone_span[z][1] - zone_span[z][0]) for z in range(len(diagram.zones))]
        cards = {key: Box(u, w, *size) for key, (u, w) in place.items()}
    caption = Box(MARGIN, bottom + 16, width - 2 * MARGIN, CAPTION_H)
    titles = [title_box(box.x + PAD, box.y + 10, zone.name) if zone.name else None for zone, box in zip(diagram.zones, zones)]
    result = Layout(round(width), round(caption.bottom + 16), cards, zones, titles, caption, dict.fromkeys(cards, card_h))
    used = _route(diagram, result, row_of, rides, direct, gap_start, down, len(rows))
    _place_labels(diagram, result, names)
    return result, used if used != lanes else None


def _open(rides: list[_Ride], gap: int) -> float:
    """Space between two rows without lanes; straight connectors still need room for a label."""
    return 76 if any(r.gap == gap for r in rides) else 28


def _side_room(rides: list[_Ride], gap: int, names: dict[str, float]) -> float:
    """Upright lanes need room beside them for their labels."""
    return max((names[r.connector.id] for r in rides if r.gap == gap), default=0) * .55


def _choose_ways(diagram, rows, row_of):
    """Split the connectors into straight ones and ones that ride between rows."""
    sides = ("right", "left", "bottom", "top") if diagram.flow == "rows" else ("bottom", "top", "right", "left")
    ahead, behind, below, above = sides
    rides, direct = [], []
    for c in diagram.connectors:
        (r1, i1), (r2, i2) = row_of[c.source], row_of[c.target]
        if r1 == r2 and abs(i1 - i2) == 1 and (c.leave or (ahead,))[0] in (ahead, behind):
            way = (ahead, behind) if i2 > i1 else (behind, ahead)
            c.leave, c.enter = c.leave or (way[0], None), c.enter or (way[1], None)
            direct.append(c)
        elif r1 == r2:
            c.leave, c.enter = c.leave or (below, None), c.enter or (below, None)
            rides.append(_Ride(c, r1, ["source", "target"], []))
        elif abs(r1 - r2) == 1:
            going_down = r2 > r1
            c.leave = c.leave or (below if going_down else above, None)
            c.enter = c.enter or (above if going_down else below, None)
            ends = (["source"], ["target"]) if going_down else (["target"], ["source"])
            rides.append(_Ride(c, min(r1, r2), *ends))
        else:
            raise SpecError(f"connector {c.id!r} would jump over a whole row of cards; "
                            "put the two cards in neighbouring rows, or connect them through the card between")
    return rides, direct


def _lanes_needed(rides, count) -> list[int]:
    lanes = [0] * count
    for r in rides:
        lanes[r.gap] += 1
    return lanes


def _ports(diagram, layout, connectors, down) -> dict[tuple[str, str], float]:
    """Share each side of a card among the connectors that end there."""
    side_ends: dict[tuple[str, str], list] = {}
    for order, c in enumerate(connectors):
        for end, card, side, other in (("source", c.source, c.leave, c.target), ("target", c.target, c.enter, c.source)):
            box = layout.cards[other]
            along = box.x + box.w / 2 if side[0] in ("top", "bottom") else box.y + box.h / 2
            side_ends.setdefault((card, side[0]), []).append((along, order, c.id, end, side[1]))
    ports = {}
    for (card, side), ends in side_ends.items():
        box = layout.cards[card]
        flat = side in ("top", "bottom")
        low, high = (box.x, box.right) if flat else (box.y, box.bottom)
        free_low, free_high = low + 24, high - 24
        if side == "top":               # keep clear of a zone title above the card
            for title in layout.zone_titles:
                if title and title.bottom <= box.y and box.y - title.bottom < 40 and title.right + 14 > free_low and title.x < high:
                    free_low = min(title.right + 14, high - 60)
        ends.sort()
        for i, (_, _, key, end, fixed) in enumerate(ends):
            if fixed is not None:
                ports[key, end] = low + (high - low) * fixed
            elif not flat and len(ends) == 1:
                ports[key, end] = (low + high) / 2
            elif free_low == low + 24:
                ports[key, end] = low + (high - low) * (i + 1) / (len(ends) + 1)
            else:
                ports[key, end] = free_low + (free_high - free_low) * (i + 1) / (len(ends) + 1)
    # an end that has its side to itself lines up with the other end, for a straight line
    for c in connectors:
        for end, card, side, other_end in (("source", c.source, c.leave, "target"), ("target", c.target, c.enter, "source")):
            other_side = c.enter if end == "source" else c.leave
            flat = side[0] in ("top", "bottom")
            if side[1] is None and len(side_ends[card, side[0]]) == 1 and flat == (other_side[0] in ("top", "bottom")) and side[0] != other_side[0]:
                box, aim = layout.cards[card], ports[c.id, other_end]
                low, high = (box.x, box.right) if flat else (box.y, box.bottom)
                if low + 24 <= aim <= high - 24:
                    ports[c.id, end] = aim
                    break
    return ports


def _route(diagram, layout, row_of, rides, direct, gap_start, down, count) -> list[int]:
    """Fill in the routes and return how many lanes each space between rows really uses."""
    used = [0] * count
    ports = _ports(diagram, layout, diagram.connectors, down)

    def spot(c, end):
        box = layout.cards[c.source if end == "source" else c.target]
        side = (c.leave if end == "source" else c.enter)[0]
        port = ports[c.id, end]
        return {"top": (port, box.y), "bottom": (port, box.bottom), "left": (box.x, port), "right": (box.right, port)}[side]

    for c in direct:
        a, b = spot(c, "source"), spot(c, "target")
        fixed = c.leave[1] is not None or c.enter[1] is not None
        if not fixed and not down and a[1] != b[1]:
            b = (b[0], a[1])
        layout.routes[c.id] = [a, b] if a[0] == b[0] or a[1] == b[1] else _elbow(a, b, down)
    for gap in sorted({r.gap for r in rides}):
        here = [r for r in rides if r.gap == gap]
        flat = {(r.connector.id, end): (p[1] if down else p[0]) for r in here for end in ("source", "target") for p in [spot(r.connector, end)]}
        bent = [r for r in here if not (r.lower and abs(flat[r.connector.id, "source"] - flat[r.connector.id, "target"]) < 1)]
        _assign_lanes(bent, flat)
        used[gap] = max((r.lane + 1 for r in bent), default=0)
        for r in here:
            a, b = spot(r.connector, "source"), spot(r.connector, "target")
            if r not in bent:
                layout.routes[r.connector.id] = [a, b]
                continue
            lane = gap_start[gap] + LANE * (r.lane + 1)
            if down:
                space = _gap_end(layout, row_of, gap, down) - gap_start[gap]
                lane = gap_start[gap] + space * (r.lane + 1) / (used[gap] + 1)
                layout.routes[r.connector.id] = [a, (lane, a[1]), (lane, b[1]), b]
            else:
                layout.routes[r.connector.id] = [a, (a[0], lane), (b[0], lane), b]
    return used


def _gap_end(layout, row_of, gap, down):
    starts = [box.x if down else box.y for key, box in layout.cards.items() if row_of[key][0] == gap + 1]
    return min(starts) - PAD if starts else (layout.width if down else layout.height)


def _elbow(a: Point, b: Point, down: bool) -> list[Point]:
    if down:
        middle = (a[1] + b[1]) / 2
        return [a, (a[0], middle), (b[0], middle), b]
    middle = (a[0] + b[0]) / 2
    return [a, (middle, a[1]), (middle, b[1]), b]


def _assign_lanes(rides: list[_Ride], at: dict) -> None:
    """Order the lanes so that as few lines as possible cross, then let distant ones share."""
    if not rides:
        return
    span = {}
    for r in rides:
        both = at[r.connector.id, "source"], at[r.connector.id, "target"]
        span[r.connector.id] = min(both), max(both)

    def crossings(order) -> int:
        total = 0
        for i, high in enumerate(order):
            for low in order[i + 1:]:
                a, b = span[high.connector.id], span[low.connector.id]
                total += sum(a[0] < at[low.connector.id, end] < a[1] for end in low.upper)
                total += sum(b[0] < at[high.connector.id, end] < b[1] for end in high.lower)
        return total

    order = min(permutations(rides), key=crossings) if len(rides) <= 6 else tuple(rides)
    for i, ride in enumerate(order):
        mine = span[ride.connector.id]
        below = [o.lane for o in order[:i] if span[o.connector.id][0] - 24 < mine[1] and mine[0] < span[o.connector.id][1] + 24]
        ride.lane = max(below) + 1 if below else 0


def segments(route: list[Point]):
    return list(zip(route, route[1:]))


def length(route) -> float:
    return sum(math.dist(a, b) for a, b in segments(route))


def spot(route, at: float):
    """Position and direction at a distance from the start of a route."""
    left = at
    for a, b in segments(route):
        size = math.dist(a, b)
        if left <= size or (a, b) == (route[-2], route[-1]):
            k = left / size if size else 0
            return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k), ((b[0] - a[0]) / (size or 1), (b[1] - a[1]) / (size or 1))
        left -= size
    return route[-1], (1.0, 0.0)


def cut(route, start: float, end: float):
    """The piece of a route between two distances from its start."""
    out, walked = [spot(route, start)[0]], 0.0
    for a, b in segments(route):
        walked += math.dist(a, b)
        if start < walked < end:
            out.append(b)
    return [*out, spot(route, end)[0]]


def crosses_box(a: Point, b: Point, box: Box) -> bool:
    """Does the axis-aligned or slanted segment a-b pass through the inside of the box?"""
    low, high = 0.0, 1.0
    for p, q, near, far in ((a[0], b[0], box.x, box.right), (a[1], b[1], box.y, box.bottom)):
        if abs(q - p) < 1e-9:
            if not near < p < far:
                return False
            continue
        t1, t2 = sorted(((near - p) / (q - p), (far - p) / (q - p)))
        low, high = max(low, t1), min(high, t2)
    return low < high - 1e-6


def _place_labels(diagram: Diagram, layout: Layout, names: dict[str, float]) -> None:
    taken: list[Box] = [box for box in layout.cards.values()] + [t for t in layout.zone_titles if t]
    edges = [Box(z.x, z.y - 1, z.w, 2) for z in layout.zones] + [Box(z.x, z.bottom - 1, z.w, 2) for z in layout.zones]
    for c in sorted(diagram.connectors, key=lambda c: (len(layout.routes[c.id]), c.id)):
        if not c.label:
            continue
        w, h = names[c.id], LABEL_SIZE
        best = None
        for (a, b) in segments(layout.routes[c.id]):
            level, size = abs(a[1] - b[1]) < 1, math.dist(a, b)
            for u in (.5, .42, .58, .34, .66, .26, .74, .18, .82):
                x, y = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
                spots = ([(x, y - 12, "middle"), (x, y + 12 + h * .74, "middle")] if level else
                         [(x + 12, y + h * .36, "start"), (x - 12, y + h * .36, "end")])
                for rank, (tx, ty, anchor) in enumerate(spots):
                    left = tx - {"middle": w / 2, "end": w}.get(anchor, 0)
                    box = Box(left, ty - h * .86, w, h * 1.1)
                    hits = sum(box.grown(3).meets(other) for other in taken)
                    lines = sum(crosses_box(p, q, box.grown(4)) for key, route in layout.routes.items() for p, q in segments(route))
                    frame = sum(box.grown(2).meets(e) for e in edges)
                    outside = box.x < 8 or box.right > layout.width - 8
                    cost = (hits * 1000 + lines * 400 + outside * 1000 + frame * 60 + rank * 12 + abs(u - .5) * 40
                            + (0 if level else 25) - min(size, 400) * .1)
                    if best is None or cost < best[0]:
                        best = cost, Label(c.label, tx, ty, anchor, box)
        layout.labels[c.id] = best[1]
        taken.append(best[1].box.grown(2))
