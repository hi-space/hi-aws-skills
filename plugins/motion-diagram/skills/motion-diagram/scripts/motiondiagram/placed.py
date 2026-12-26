"""Where everything goes when it is placed by hand, on a canvas=(width, height).

Every piece has the middle and the width its author gives it. What is worked out here:
the height, the room for the words of a disc or an open piece, the way of every line from
edge to edge, and a free place for its label.
"""
from __future__ import annotations

import math

from . import glyphs
from .card import card_height, piece_size, words_size
from .layout import (CAPTION_H, LABEL_SIZE, LABEL_WEIGHT, MARGIN, PAD, SUBTITLE_SIZE, TITLE_SIZE, Box, Label, Layout, Point, crosses_box, cut, length,
                     segments, spot, title_box)
from .spec import Card, Connector, Diagram, SpecError

AIR = 7                             # between a line and the piece it leads to
APART = 14                          # between a picture and its words
LABEL_AIR = (12, 18, 26)            # between a line and its label


def place(diagram: Diagram) -> Layout:
    wide, high = diagram.canvas
    cards, names, tall = {}, {}, {}
    for key, card in diagram.cards.items():
        w, h = piece_size(card)
        cards[key] = Box(card.at[0] - w / 2, card.at[1] - h / 2, w, h)
        tall[key] = card_height(card)
        if card.shape != "card" and card.words != "none":
            names[key] = words_box(card, cards[key])
    zones = [Box(*zone.box) for zone in diagram.zones]
    titles = [title_box(box.x + PAD, box.y + 10, zone.name) if zone.name else None for zone, box in zip(diagram.zones, zones)]
    head = [Box(MARGIN, 56 - TITLE_SIZE * .86, glyphs.width(diagram.title, TITLE_SIZE, 700), TITLE_SIZE * 1.1)]
    if diagram.subtitle:
        head.append(Box(MARGIN, 86 - SUBTITLE_SIZE * .86, glyphs.width(diagram.subtitle, SUBTITLE_SIZE, 400), SUBTITLE_SIZE * 1.1))
    result = Layout(wide, high, cards, zones, titles, Box(MARGIN, high - 16 - CAPTION_H, wide - 2 * MARGIN, CAPTION_H), tall, names=names, head=head)
    for c in diagram.connectors:
        result.routes[c.id] = _way(c, diagram, cards)
    _labels(diagram, result)
    return result


def words_box(card: Card, picture: Box, number: bool = True) -> Box:
    """The room for the words of a disc or an open piece, beside its picture or where its author puts them."""
    w, h = words_size(card, number)
    if not isinstance(card.words, str):
        return Box(*card.words, w, h)
    x, y = picture.x + picture.w / 2, picture.y + picture.h / 2
    return {"below": Box(x - w / 2, picture.bottom + APART, w, h), "above": Box(x - w / 2, picture.y - APART - h, w, h),
            "left": Box(picture.x - APART - w, y - h / 2, w, h), "right": Box(picture.right + APART, y - h / 2, w, h)}[card.words]


# --- lines -------------------------------------------------------------------
def _way(c: Connector, diagram: Diagram, cards: dict[str, Box]) -> list[Point]:
    """From edge to edge. A line without a source runs exactly where its points say, and its target rides on it."""
    begins, ends = (side[1] if side and side[0] is None else None for side in (c.leave, c.enter))         # exact places, not edges
    start = begins or c.source and (c.leave or not c.points) and _end(diagram.cards[c.source], cards[c.source], c.leave)
    end = ends or (c.enter or not c.points) and _end(diagram.cards[c.target], cards[c.target], c.enter)
    if c.points:
        way = [*([start] if start else []), *c.points, *([end] if end else [])]
        way = _soft(way) if c.smooth else way
        if c.source is None:
            return way
    else:
        way = _bow(start, end, c.bend) if c.bend else [start, end]
    whole = length(way)
    first = 0 if begins else _leaves(way, diagram.cards[c.source], cards[c.source])
    last = whole if ends else whole - _leaves(way[::-1], diagram.cards[c.target], cards[c.target])
    if last - first < 24:
        raise SpecError(f"connector {c.id!r} has no room: its two pieces stand {max(0, last - first):.0f} px apart; move them, or give the line points=[...]")
    return cut(way, first, last)


def _end(card: Card, box: Box, side: tuple | None) -> Point:
    """The middle of a piece, or a place on one of its sides."""
    x, y = box.x + box.w / 2, box.y + box.h / 2
    if side is None:
        return x, y
    name, share = side[0], .5 if side[1] is None else side[1]
    flat = name in ("top", "bottom")
    along = (box.w if flat else box.h) * (share - .5)
    out = box.h / 2 if flat else box.w / 2
    if card.shape == "round":
        out = math.sqrt(max(0, out * out - along * along))
    return (x + along, y + (out if name == "bottom" else -out)) if flat else (x + (out if name == "right" else -out), y + along)


def _inside(card: Card, box: Box, at: Point) -> bool:
    if card.shape == "round":
        return math.dist(at, (box.x + box.w / 2, box.y + box.h / 2)) < box.w / 2 + AIR
    return box.x - AIR < at[0] < box.right + AIR and box.y - AIR < at[1] < box.bottom + AIR


def _leaves(way: list[Point], card: Card, box: Box) -> float:
    """How far along the way the piece it starts in is left behind."""
    whole, at = length(way), 0.0
    while at < whole and _inside(card, box, spot(way, at)[0]):
        at += 1
    return min(at, whole)


def _bow(a: Point, b: Point, bend: float) -> list[Point]:
    """A curve that bows to the left of its way by `bend` of its length."""
    mx, my = (a[0] + b[0]) / 2 + 2 * bend * (b[1] - a[1]), (a[1] + b[1]) / 2 - 2 * bend * (b[0] - a[0])
    return [((1 - u) ** 2 * a[0] + 2 * u * (1 - u) * mx + u * u * b[0], (1 - u) ** 2 * a[1] + 2 * u * (1 - u) * my + u * u * b[1]) for u in (i / 40 for i in range(41))]


def _soft(points: list[Point]) -> list[Point]:
    """One smooth curve through all the points."""
    grown = [points[0], *points, points[-1]]
    out = [points[0]]
    for before, a, b, after in zip(grown, grown[1:], grown[2:], grown[3:]):
        for i in range(1, 17):
            u = i / 16
            out.append(tuple(.5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (3 * p1 - p0 - 3 * p2 + p3) * u ** 3)
                             for p0, p1, p2, p3 in zip(before, a, b, after)))
    return out


# --- labels ------------------------------------------------------------------
def _labels(diagram: Diagram, layout: Layout) -> None:
    """Beside the line, where nothing else stands; or where its author puts it."""
    taken = [*layout.cards.values(), *layout.names.values(), *(t for t in layout.zone_titles if t), *layout.head, layout.caption]
    edges = [Box(z.x, y - 1, z.w, 2) for z in layout.zones for y in (z.y, z.bottom)] + [Box(x - 1, z.y, 2, z.h) for z in layout.zones for x in (z.x, z.right)]
    asked = [c for c in diagram.connectors if c.label and c.label_at]
    for c in asked + [c for c in diagram.connectors if c.label and not c.label_at]:
        w, h = glyphs.width(c.label, LABEL_SIZE, LABEL_WEIGHT), LABEL_SIZE
        if c.label_at:
            x, y = c.label_at
            layout.labels[c.id] = Label(c.label, x, y + h * .31, "middle", Box(x - w / 2, y - h * .55, w, h * 1.1))
            taken.append(layout.labels[c.id].box.grown(2))
            continue
        way, best = layout.routes[c.id], None
        for u in (.5, .42, .58, .34, .66, .26, .74, .18, .82):
            (x, y), (dx, dy) = spot(way, length(way) * u)
            for rank, (nx, ny) in enumerate(((dy, -dx), (-dy, dx)) if dx >= 0 else ((-dy, dx), (dy, -dx))):       # above comes first
                for air in LABEL_AIR:
                    anchor = "middle" if abs(nx) < .35 else "start" if nx > 0 else "end"
                    tx, middle = x + nx * air, y + ny * (air + h * .4)
                    box = Box(tx - {"middle": w / 2, "end": w}.get(anchor, 0), middle - h * .55, w, h * 1.1)
                    cost = (sum(box.grown(3).meets(other) for other in taken) * 1000 + sum(box.grown(2).meets(edge) for edge in edges) * 60
                            + sum(any(crosses_box(p, q, box.grown(4)) for p, q in segments(other)) for other in layout.routes.values()) * 400
                            + (box.x < 8 or box.right > layout.width - 8) * 1000 + rank * 12 + abs(u - .5) * 60 + air)
                    if best is None or cost < best[0]:
                        best = cost, Label(c.label, tx, middle + h * .31, anchor, box)
        layout.labels[c.id] = best[1]
        taken.append(best[1].box.grown(2))
