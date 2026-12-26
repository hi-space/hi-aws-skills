"""What has to be right before a diagram is rendered.

`findings(diagram)` returns errors (rendering stops) and warnings (worth a look).
Nothing here is a matter of taste: every error is something a viewer would see as
a fault, measured with the same font and the same drawing code as the result.
"""
from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from itertools import combinations, product
from statistics import median

from . import aws, glyphs, raster, wording
from .card import EDGE, LINE_SIZE, NAME_SIZE, TERM_SIZE, TEXT_X, face, own_backdrop, picture, piece, ring, rows
from .colors import CANVAS, contrast, rgb
from .film import CAPTION_SIZE, HOLD, LIGHT, READING, Film, Ground
from .layout import CARD_W, MARGIN, SUBTITLE_SIZE, TITLE_SIZE, Box, Layout, arrange, crosses_box, length, segments, spot
from .parts import group, rect
from .scene import Look
from .spec import PLAN, Card, Diagram

MOMENTS = 24                        # how often a loop is looked at for faults inside its picture
GLIMPSE = 1.5                       # seconds; a scene that moves for less than this explains nothing
SEAM = .0002                        # seconds before the end of a loop: too short for real motion to show
REACH = 16                          # pixels between a line and its piece that still look like touching
JUMP_LEVEL, JUMP_AREA = 48, 12      # a pixel changed by more than 48 of 255; more than 12 of them at 320 px width
FOREIGN = re.compile(r"<(script|style|image|foreignObject|use)\b|\bhref\s*=|url\((?!#)|\bon\w+\s*=", re.I)


@dataclass(frozen=True)
class Finding:
    level: str                      # "error" or "warning"
    where: str
    message: str

    def __str__(self) -> str:
        return f"{self.level:<8}{self.where}: {self.message}"


def errors(found: list[Finding]) -> list[Finding]:
    return [f for f in found if f.level == "error"]


def findings(diagram: Diagram, motion: bool = True) -> list[Finding]:
    """All checks. motion=False leaves out the ones that draw pictures and compare them."""
    found = _texts(diagram)
    if errors(found):                # with unreadable text the layout cannot be measured
        return found + _read(diagram)
    layout = arrange(diagram)
    if diagram.canvas:
        found += _placed(diagram, layout)
        if any(f.where == "ground" for f in errors(found)):
            return found + _read(diagram)
    else:
        found += _labels(diagram, layout) + _routes(diagram, layout)
    found += _unnamed(diagram) + _story(diagram, layout)
    for card in diagram.cards.values():
        found += _scene(diagram, card)
    found += _marks(diagram, layout)
    if motion:
        for card in diagram.cards.values():
            for nth in _rounds(card):
                found += _loop(card, nth) + _rim(card, nth)
        if not errors(found):
            film = Film(diagram, layout)
            if _changed(film.frame(film.seconds - SEAM), film.frame(0), 640) > JUMP_AREA * 4:
                found.append(Finding("error", "film", "the last moment does not lead back to the first one"))
    return found + _read(diagram, layout)


# --- words -------------------------------------------------------------------
def _texts(diagram: Diagram) -> list[Finding]:
    found = []

    def fits(where, words, size, weight, room, what) -> None:
        if not words:
            return
        try:
            wide = glyphs.width(words, size, weight)
        except ValueError as error:
            found.append(Finding("error", where, str(error)))
            return
        if wide > room:
            keep = max(1, int(len(words) * room / wide))
            found.append(Finding("error", where, f"{what} is {wide:.0f} px wide and only {room:.0f} px fit; "
                                                 f"shorten it to about {keep} characters: {words!r}"))
    for key, card in diagram.cards.items():
        where = f"card {key}"
        if card.shape != "card":            # its words have no frame; whether they fit is a matter of place
            for words, size, weight in ((card.name, 23, 700), (card.term, 14, 500), *((line, LINE_SIZE, 400) for line in card.line.split("\n"))):
                fits(where, words, size, weight, math.inf, "the text")
            continue
        fits(where, card.name, NAME_SIZE, 700, CARD_W - TEXT_X - EDGE, "the name")
        fits(where, card.term, TERM_SIZE, 500, CARD_W - TEXT_X - EDGE, "the original term")
        fits(where, card.line, LINE_SIZE, 400, CARD_W - 2 * EDGE, "the line")
    for c in diagram.connectors:
        fits(f"connector {c.id}", c.label, 16, 600, 260, "the label")
    for zone in diagram.zones:
        fits(f"zone {zone.id}", zone.name, 20, 700, math.inf, "the name")
    if found:
        return found
    layout = arrange(diagram)
    room = layout.width - 2 * MARGIN
    fits("title", diagram.title, TITLE_SIZE, 700, room, "the title")
    fits("subtitle", diagram.subtitle, SUBTITLE_SIZE, 400, room, "the subtitle")
    for zone, box in zip(diagram.zones, layout.zones):
        fits(f"zone {zone.id}", zone.name, 20, 700, box.w - 48, "the name")
    dots = 26 + (len(diagram.steps) - 1) * 19 + 5 + 18
    for i, step in enumerate(diagram.steps):
        fits(f"step {i + 1}", step.say, CAPTION_SIZE, 600, layout.caption.w - 66 - dots, "the sentence")
    return found


# --- places ------------------------------------------------------------------
def _labels(diagram: Diagram, layout: Layout) -> list[Finding]:
    found = []
    for (a, first), (b, second) in combinations(layout.labels.items(), 2):
        if first.box.meets(second.box):
            found.append(Finding("error", f"connector {a}", f"its label {first.text!r} lies on the label {second.text!r} of {b}"))
    for key, label in layout.labels.items():
        where = f"connector {key}"
        for name, box in layout.cards.items():
            if label.box.meets(box):
                found.append(Finding("error", where, f"its label {label.text!r} lies on the card {name!r}"))
        for zone, title in zip(diagram.zones, layout.zone_titles):
            if title and label.box.meets(title):
                found.append(Finding("error", where, f"its label {label.text!r} lies on the zone name {zone.name!r}"))
        for other, route in layout.routes.items():
            if any(crosses_box(p, q, label.box) for p, q in segments(route)):
                found.append(Finding("error", where, f"its label {label.text!r} is crossed by the line of {other}"))
        if label.box.x < 0 or label.box.right > layout.width:
            found.append(Finding("error", where, f"its label {label.text!r} runs out of the picture"))
    return found


def _unnamed(diagram: Diagram) -> list[Finding]:
    """A line without a source carries its piece, which says what is passed."""
    return [Finding("warning", f"connector {c.id}", "has no label; name what is passed along it, such as a request, a vector or a score")
            for c in diagram.connectors if not c.label and c.source]


def _routes(diagram: Diagram, layout: Layout) -> list[Finding]:
    found = []
    for c in diagram.connectors:
        where, route = f"connector {c.id}", layout.routes[c.id]
        for name, box in layout.cards.items():
            if any(crosses_box(a, b, box.grown(-1)) for a, b in segments(route)):
                found.append(Finding("error", where, f"runs through the card {name!r}; choose other sides with leave= and enter=, or another order of cards"))
        for zone, title in zip(diagram.zones, layout.zone_titles):
            if title and any(crosses_box(a, b, title) for a, b in segments(route)):
                found.append(Finding("error", where, f"runs through the zone name {zone.name!r}; shorten the name, or move the end of the line with leave= or enter="))
    for (a, first), (b, second) in combinations(layout.routes.items(), 2):
        shared = max((_shared(p, q) for p in segments(first) for q in segments(second)), default=0)
        if shared > 8:
            found.append(Finding("error", f"connector {a}", f"runs on top of {b} for {shared:.0f} px; give one of them another side or place"))
    return found


def _shared(one, two) -> float:
    """Length on which two axis-aligned segments lie on each other."""
    for axis in (0, 1):
        level = 1 - axis
        if all(abs(p[level] - one[0][level]) < 1.5 for p in (*one, *two)):
            a, b = sorted((one[0][axis], one[1][axis])), sorted((two[0][axis], two[1][axis]))
            return max(0.0, min(a[1], b[1]) - max(a[0], b[0]))
    return 0.0


# --- placed by hand ----------------------------------------------------------
class _Seen:
    """The pixels of one piece as it stands in the diagram. The empty corners of an open picture are not part of it."""

    def __init__(self, diagram: Diagram, layout: Layout, key: str) -> None:
        card, box, self.scale = diagram.cards[key], layout.cards[key], .5
        still, name = card.scene.still, f"check-{key}"
        drawn = group(piece(card, still, name, nth=card.shown) if card.shape != "card" else face(card, still, name, layout.tall[key], nth=card.shown),
                      box.x, box.y, None if card.shape != "card" else box.w / CARD_W)
        wide, high = layout.width, layout.height
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {wide} {high}">{glyphs.to_outlines(drawn)}</svg>'
        self.alpha = raster.image(svg, round(wide * self.scale)).getchannel("A").point(lambda v: 255 if v > 70 else 0)

    def under(self, box: Box) -> int:
        """How many of its pixels lie in the box."""
        area = [round(v * self.scale) for v in (box.x, box.y, box.right, box.bottom)]
        return self.alpha.crop(area).histogram()[255]

    def meets(self, other: "_Seen") -> int:
        from PIL import ImageChops
        return ImageChops.multiply(self.alpha, other.alpha).histogram()[255]

    def crossed(self, route) -> bool:
        whole, step = length(route), 2
        points = (spot(route, i * step)[0] for i in range(int(whole / step) + 1))
        inside = lambda x, y: 0 <= x < self.alpha.width and 0 <= y < self.alpha.height and self.alpha.getpixel((x, y))
        return sum(bool(inside(int(x * self.scale), int(y * self.scale))) for x, y in points) > 2


def _away(at, box: Box, disc: bool) -> float:
    """Pixels from a place to a piece; 0 inside it."""
    if disc:
        return max(0, math.dist(at, (box.x + box.w / 2, box.y + box.h / 2)) - box.w / 2)
    return math.hypot(max(box.x - at[0], 0, at[0] - box.right), max(box.y - at[1], 0, at[1] - box.bottom))


def _ringed(diagram: Diagram, layout: Layout, key: str, circle: tuple | None, fixed: list) -> list[Finding]:
    """The ring that is drawn round a number while its part is told comes and goes, so the finished picture does not show what it covers."""
    if not circle:
        return []
    x, y, r = circle
    covers = lambda box: math.hypot(max(box.x - x, 0, x - box.right), max(box.y - y, 0, y - box.bottom)) < r
    told = [(f"its own words {said!r}", box) for said, box in rows(diagram.cards[key], layout.names[key])]
    told += [(f"the words of {other!r}", box) for other in layout.names if other != key for _, box in rows(diagram.cards[other], layout.names[other])]
    told += [(f"the label {label.text!r}", label.box) for label in layout.labels.values()] + fixed
    return [Finding("error", f"card {key}", f"the ring round its number lies on {what}; give them more room, or put the words on another side with words=")
            for what in dict.fromkeys(what for what, box in told if covers(box))]


def _placed(diagram: Diagram, layout: Layout) -> list[Finding]:
    """Everything stands where its author put it, so everything is looked at: pieces, words, lines and labels against each other."""
    found, few = [], 6
    say = lambda where, message: found.append(Finding("error", where, message))
    try:
        under = Ground(diagram, layout)
        ground = "".join(draw(under) for _, draw in diagram.ground)
        below = [(words, box) for words, box, opacity in placed_texts(ground) if opacity > .3]
    except Exception as error:              # the ground is the author's own code
        return [Finding("error", "ground", f"fails: {type(error).__name__}: {error}")]
    foreign = FOREIGN.search(ground)
    if foreign:
        say("ground", f"contains {foreign[0].strip()!r}; the picture must stand alone, without scripts, style sheets or links")
    stage, seen = Box(0, 0, layout.width, layout.height).grown(-6), {key: _Seen(diagram, layout, key) for key in diagram.cards}
    fixed = [("the title", box) for box in layout.head] + [("the caption bar", layout.caption)]
    fixed += [(f"the zone name {zone.name!r}", title) for zone, title in zip(diagram.zones, layout.zone_titles) if title]
    inside = lambda box: box.x >= stage.x and box.y >= stage.y and box.right <= stage.right and box.bottom <= stage.bottom

    for key, box in layout.cards.items():
        where = f"card {key}"
        if not inside(box):
            say(where, "runs out of the picture")
        for what, there in fixed:
            if seen[key].under(there) > few:
                say(where, f"lies on {what}")
        for other, there in layout.names.items():
            if seen[key].under(there) > few:
                say(where, f"lies on the words of {other!r}")
    for one, two in combinations(diagram.cards, 2):
        if layout.cards[one].meets(layout.cards[two]) and seen[one].meets(seen[two]) > few:
            say(f"card {one}", f"lies on the picture of {two!r}; move them apart, or make one of them smaller")
    for key, box in layout.names.items():
        where = f"card {key}"
        if not inside(box):
            say(where, "its words run out of the picture; put them on another side with words=, or break the line with \n")
        for what, there in fixed:
            if box.meets(there):
                say(where, f"its words lie on {what}")
    for (one, first), (two, second) in combinations(layout.names.items(), 2):
        if first.meets(second):
            say(f"card {one}", f"its words lie on the words of {two!r}")

    for key, box in layout.names.items():
        found += _ringed(diagram, layout, key, ring(diagram.cards[key], box), fixed)

    for c in diagram.connectors:
        where, route = f"connector {c.id}", layout.routes[c.id]
        if not all(stage.x <= x <= stage.right and stage.y <= y <= stage.bottom for x, y in route):
            say(where, "runs out of the picture")
        off = lambda at, key: _away(at, layout.cards[key], diagram.cards[key].shape == "round")
        if c.source and c.leave is None and off(route[0], c.source) > REACH:
            say(where, f"starts {off(route[0], c.source):.0f} px away from {c.source!r}; begin its points inside the piece, the line is cut at the edge")
        if c.source and c.enter is None and off(route[-1], c.target) > REACH:
            say(where, f"ends {off(route[-1], c.target):.0f} px away from {c.target!r}; end its points inside the piece, the line is cut at the edge")
        for key in diagram.cards:
            if key not in (c.source, c.target) and seen[key].crossed(route):
                say(where, f"runs through the picture of {key!r}; lead it round with points=[...], or bow it with bend=")
        for key, box in layout.names.items():
            if any(crosses_box(a, b, box) for a, b in segments(route)):
                say(where, f"runs through the words of {key!r}; put them on another side with words=")
        for what, there in [*fixed, *((f"the words {words!r} of the ground", box) for words, box in below)]:
            if any(crosses_box(a, b, there) for a, b in segments(route)):
                say(where, f"runs through {what}")
    for key in dict.fromkeys(c.target for c in diagram.connectors if not c.source):
        lines = [c.id for c in diagram.connectors if not c.source and c.target == key]        # a message may go on along a second line
        near = min(_away(spot(way, k)[0], layout.cards[key], diagram.cards[key].shape == "round") for way in map(layout.routes.get, lines) for k in range(0, int(length(way)) + 1, 4))
        if near > REACH:
            say(f"connector {lines[0]}", f"passes {near:.0f} px away from {key!r}, which should ride on it")
    for key, label in layout.labels.items():
        where, its = f"connector {key}", f"its label {label.text!r}"
        if not inside(label.box):
            say(where, f"{its} runs out of the picture")
        for name in diagram.cards:
            if seen[name].under(label.box) > few:
                say(where, f"{its} lies on the picture of {name!r}; put it somewhere else with label_at=(x, y)")
        for name, box in layout.names.items():
            if label.box.meets(box):
                say(where, f"{its} lies on the words of {name!r}; put it somewhere else with label_at=(x, y)")
        for what, there in [*fixed, *((f"the words {words!r} of the ground", box) for words, box in below)]:
            if label.box.meets(there):
                say(where, f"{its} lies on {what}")
        for other, route in layout.routes.items():
            if any(crosses_box(p, q, label.box) for p, q in segments(route)):
                say(where, f"{its} is crossed by the line of {other}; put it somewhere else with label_at=(x, y)")
    for (one, first), (two, second) in combinations(layout.labels.items(), 2):
        if first.box.meets(second.box):
            say(f"connector {one}", f"its label {first.text!r} lies on the label {second.text!r} of {two}")

    for words, box in below:
        if not inside(box):
            say("ground", f"the words {words!r} run out of the picture")
        for key in diagram.cards:
            if seen[key].under(box) > few:
                say("ground", f"the words {words!r} lie under the picture of {key!r}")
        for what, there in [*fixed, *((f"the words of {key!r}", names) for key, names in layout.names.items())]:
            if box.meets(there):
                say("ground", f"the words {words!r} lie on {what}")
    return found


# --- the order of events -----------------------------------------------------
def _story(diagram: Diagram, layout: Layout) -> list[Finding]:
    found, film, lit, before = [], Film(diagram, layout), set(), set()
    leads = {c.id: c.target for c in diagram.connectors}
    drawn = {key for step in diagram.steps for key in step.draw}
    told = {key for step in diagram.steps if not step.final for key in step.light}
    comes = {key: i for i, step in reversed([*enumerate(diagram.steps)]) for key in step.light}
    for key in diagram.cards:
        if key not in told:
            found.append(Finding("error", f"card {key}", "no step lights it; add dict(light=...) for it"))
    for c in diagram.connectors:
        if c.id not in drawn:
            found.append(Finding("error", f"connector {c.id}", "no step draws it; name it in draw=[...] of a step"))
    for i, (step, slot) in enumerate(zip(diagram.steps, film.slots)):
        where = f"step {i + 1}"
        for line in step.draw:
            for end in (film.by_id[line].source, film.by_id[line].target):
                if end and comes[end] > i:
                    found.append(Finding("error", where, f"draws {line!r}, but {end!r} comes only in step {comes[end] + 1}, so the line would hang in the air; "
                                                         f"light {end!r} here too, or draw the line there"))
        for key in () if step.final else step.light:
            if key in lit - before and diagram.cards[key].counted and key not in {leads[line] for line in step.draw}:
                found.append(Finding("warning", where, f"goes back to {key!r}, but no connector leads there from the step before; "
                                                       "add one, or name the one to follow in draw=[...]"))
        lit, before = lit | set(step.light), set(step.light)
        done = max([end for *_, end in slot.draws + slot.runs] + [at + LIGHT for at in slot.lights.values()] + [slot.start])
        if slot.end < done + .3:
            found.append(Finding("error", where, f"{slot.end - slot.start:g} s is too short; its lines and cards need {done - slot.start + .3:.1f} s"))
        elif len(step.say) / (slot.end - slot.start) > READING:
            found.append(Finding("warning", where, f"{len(step.say)} characters in {slot.end - slot.start:g} s are hard to read; "
                                                   f"give it {math.ceil(len(step.say) / READING * 2) / 2:g} s or shorten the sentence"))
        for key in () if step.final else slot.lights:
            moves = slot.stops[key] - slot.lights[key]
            if slot.end < slot.stops[key] + HOLD - .2:
                found.append(Finding("warning", where, f"ends before the scene of {key!r} reaches its best moment; give it "
                                                       f"{math.ceil((slot.stops[key] + HOLD - slot.start) * 2) / 2:g} s, or let the scene make its point sooner (still=)"))
            elif moves < GLIMPSE:
                found.append(Finding("warning", where, f"the scene of {key!r} stops after {moves:.2g} s, too soon to be understood; "
                                                       "choose a later best moment for it (still=)"))
    return found


# --- scenes ------------------------------------------------------------------
def _scene(diagram: Diagram, card: Card) -> list[Finding]:
    where, scene, found = f"card {card.id}", card.scene, []
    key, look, (w, h) = f"{diagram.id}-{card.id}", scene.look, scene.size
    stage, reach = Box(0, 0, w, h).grown(1), max(w, h) / 2 + 1
    outside = lambda box: (max(math.dist((x, y), (w / 2, h / 2)) for x in (box.x, box.right) for y in (box.y, box.bottom)) > reach if card.shape == "round" else
                           box.x < stage.x or box.y < stage.y or box.right > stage.right or box.bottom > stage.bottom)
    seen = set()

    def say(message: str) -> None:
        if message not in seen:
            seen.add(message)
            found.append(Finding("error", where, message))
    for nth, k in product(_rounds(card), range(MOMENTS)):
        t = scene.seconds * k / MOMENTS
        when = f"{t:.2f} s" + (f" of round {nth + 1}" if nth else "")
        try:
            drawn = scene.at(t, look, key, nth)
            texts = placed_texts(drawn)
        except ET.ParseError as error:
            say(f"the scene {scene.name} does not return valid SVG at {when}: {error}")
            break
        except Exception as error:      # the scene is the author's own code
            say(f"the scene {scene.name} fails at {when}: {type(error).__name__}: {error}")
            break
        if k == 0 and drawn != scene.at(t, look, key, nth):
            say(f"the scene {scene.name} draws the same moment differently each time; use no random numbers and no clock")
        foreign = FOREIGN.search(drawn)
        if foreign:
            say(f"the scene {scene.name} contains {foreign[0].strip()!r}; a card must stand alone, without scripts, style sheets or links")
        names = re.findall(r'\bid="([^"]*)"', drawn)
        loose = [name for name in names if not name.startswith(key + "-")]
        if loose:
            say(f"the id {loose[0]!r} in {scene.name} could clash with another card; make it with c.id({loose[0]!r})")
        if len(names) != len(set(names)):
            say(f"the scene {scene.name} uses an id twice; give every window and gradient its own name")
        shown = [(words, box) for words, box, opacity in texts if opacity > .3]
        for words, box in shown:
            if outside(box):
                say(f"the words {words!r} in {scene.name} run out of the picture")
        for (a, first), (b, second) in combinations(shown, 2):
            if first.meets(second):
                say(f"the words {a!r} and {b!r} in {scene.name} lie on each other")
        if '<text' in scene.at(t, Look(look.background, words=False), key, nth):
            say(f"the scene {scene.name} still writes words when c.words is False; a picture without text needs a sign there")
    return found


def _nodes(svg: str):
    """(element, its moves as a matrix, opacity, the frame that cuts it or None) of everything in the picture; the inside of an AWS icon is left out."""
    frames = {}

    def walk(node, m, seen, frame):
        for name, inside in re.findall(r"(\w+)\(([^)]*)\)", node.get("transform", "")):
            v = [float(x) for x in re.split(r"[\s,]+", inside.strip())]
            if name == "translate":
                step = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
            elif name == "scale":
                step = (v[0], 0, 0, v[-1], 0, 0)
            else:
                a = math.radians(v[0])
                step = (math.cos(a), math.sin(a), -math.sin(a), math.cos(a), 0, 0)
            a, b, c, d, e, f = m
            g, h, i, j, k, l = step
            m = (a * g + c * h, b * g + d * h, a * i + c * j, b * i + d * j, a * k + c * l + e, b * k + d * l + f)
        seen *= float(node.get("opacity", 1)) * (float(node.get("fill-opacity", 1)) if node.tag == "text" else 1)
        if node.tag == "clipPath" and len(node) and node[0].tag == "rect":
            area = node[0]
            frames[f"url(#{node.get('id')})"] = _moved(m, float(area.get("x", 0)), float(area.get("y", 0)), float(area.get("width")), float(area.get("height")))
        frame = frames.get(node.get("clip-path"), frame)
        yield node, m, seen, frame
        for child in () if aws.MARK in node.attrib else node:
            yield from walk(child, m, seen, frame)
    yield from walk(ET.fromstring(f"<g>{svg}</g>"), (1, 0, 0, 1, 0, 0), 1.0, None)


def _moved(m, x: float, y: float, w: float, h: float) -> Box:
    """The upright box around a box that was moved by the matrix."""
    a, b, c, d, e, f = m
    xs, ys = zip(*((a * p + c * q + e, b * p + d * q + f) for p in (x, x + w) for q in (y, y + h)))
    return Box(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))


def placed_texts(svg: str) -> list[tuple[str, Box, float]]:
    """(words, box, opacity) of every text in the picture, with the moves of the groups around it."""
    out = []
    for node, m, seen, _ in _nodes(svg):
        if node.tag == "text" and (node.text or "").strip():
            words, left, top, right, bottom = glyphs.text_boxes(ET.tostring(node, encoding="unicode"))[0]
            out.append((words, _moved(m, left, top, right - left, bottom - top), seen))
    return out


# --- AWS icons -----------------------------------------------------------------
def _marks(diagram: Diagram, layout: Layout) -> list[Finding]:
    """AWS lets its icons be used, not changed. What the page does to them is excluded in aws.py; this looks at what the author does."""
    found = []

    def look(where: str, svg: str, scale: float, outside, ground: str, finished: bool) -> None:
        for node, m, seen, frame in _nodes(svg) if aws.MARK in svg else ():
            if aws.MARK not in node.attrib:
                continue
            one = aws.icon(node.get(aws.MARK))
            box, size = _moved(m, 0, 0, one.side, one.side), one.side * m[0] * scale
            faults = {
                "is turned, mirrored or stretched; AWS does not allow that: move it, or change its size as a whole": abs(m[1]) + abs(m[2]) > 1e-6 or m[0] <= 0 or abs(m[0] - m[3]) > 1e-4 * abs(m[0]),
                "is cut off; draw it completely inside the picture": outside(box) or frame is not None and not (
                    box.x >= frame.x - .5 and box.y >= frame.y - .5 and box.right <= frame.right + .5 and box.bottom <= frame.bottom + .5),
                f"is only {size:.0f} px wide in the diagram; make it {aws.SMALLEST} px or larger": 0 < size < aws.SMALLEST - .01,
                "is half transparent in the finished picture; let it stand fully at still=": finished and .01 < seen < .99,
            }
            found.extend(Finding("error", where, f"the AWS icon {one.name} {fault}") for fault, holds in faults.items() if holds)
            if finished and not one.plate and max(contrast(tint, ground) for tint in one.colors) < 1.8:
                found.append(Finding("warning", where, f"the AWS icon {one.name} can hardly be seen on {ground}; take a light page or a light backdrop=, its own colour stays"))
    page = diagram.page
    for card in diagram.cards.values():
        (w, h), scene, box = card.scene.size, card.scene, layout.cards[card.id]
        scale = {"card": box.w / CARD_W * (CARD_W - 4) / w, "round": box.w / max(w, h), "open": box.w / w}[card.shape]
        far = max(w, h) / 2 + .5
        outside = (lambda b: max(math.dist((x, y), (w / 2, h / 2)) for x in (b.x, b.right) for y in (b.y, b.bottom)) > far) if card.shape == "round" else \
            (lambda b: b.x < -.5 or b.y < -.5 or b.right > w + .5 or b.bottom > h + .5)
        ground = own_backdrop(card) or CANVAS
        ground = page.turn(ground) if scene.turns else ground
        try:
            for nth in _rounds(card):
                for t in (scene.still, *(scene.seconds * k / MOMENTS for k in range(MOMENTS))):
                    look(f"card {card.id}", scene.at(t, scene.look, "check", nth), scale, outside, ground, t == scene.still)
        except Exception:                   # reported by _scene with the reason
            continue
    if diagram.ground:
        stage = Box(0, 0, layout.width, layout.height)
        look("ground", "".join(draw(Ground(diagram, layout)) for _, draw in diagram.ground), 1,
             lambda b: b.x < stage.x or b.y < stage.y or b.right > stage.right or b.bottom > stage.bottom, page.canvas, True)
    return list(dict.fromkeys(found))


def _rounds(card: Card) -> range:
    """Every round the film tells of this card, as its scene reads it in c.round."""
    return range(max(1, card.told))


def _stage(card: Card, t: float, nth: int) -> str:
    """The picture on a full ground: what is nearly clear must not count as if it were there."""
    w, h = card.scene.size
    drawn = rect(0, 0, w, h, card.scene.look.background) + picture(card, t, card.scene.look, "check", own_backdrop(card), nth)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}">{glyphs.to_outlines(drawn)}</svg>'


def _changed(one: str, two: str, width: int) -> int:
    """How many pixels differ clearly between two drawings."""
    from PIL import ImageChops
    apart = ImageChops.difference(raster.image(one, width).convert("RGB"), raster.image(two, width).convert("RGB"))
    red, green, blue = apart.split()
    strongest = ImageChops.lighter(ImageChops.lighter(red, green), blue)
    return sum(strongest.histogram()[JUMP_LEVEL + 1:])


def _rim(card: Card, nth: int) -> list[Finding]:
    """Does the edge of a disc cut off a thing? What runs from edge to edge, such as a floor or a full picture, is meant."""
    if card.shape != "round":
        return []
    scene, (w, h), side, which = card.scene, card.scene.size, max(card.scene.size), f" in round {nth + 1}" if nth else ""
    left, top, room, ground = w / 2 - side * .55, h / 2 - side * .55, side * 1.1, own_backdrop(card)
    try:
        drawn = glyphs.to_outlines(rect(left, top, room, room, ground) + scene.at(scene.still, scene.look, "check", nth))
        seen = raster.image(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{left} {top} {room} {room}">{drawn}</svg>', 440).convert("RGB")
    except Exception:                   # reported by _scene with the reason
        return []
    turn, plain = 2 * math.pi / 720, rgb(ground)
    out = [k for k in range(720) if max(abs(a - b) for a, b in zip(seen.getpixel((220 + round(204 * math.cos(k * turn)), 220 + round(204 * math.sin(k * turn)))), plain)) > JUMP_LEVEL]
    pieces: list[list[int]] = []        # [first, last] in half degrees, clockwise from the right; what is less than 40 degrees apart is one thing
    first = next((i for i in range(len(out)) if out[i] - out[i - 1] + (720 if i == 0 else 0) > 80), None)
    for k in [] if first is None else out[first:] + [k + 720 for k in out[:first]]:
        if pieces and k - pieces[-1][1] <= 80:
            pieces[-1][1] = k
        else:
            pieces.append([k, k])
    for a, b in pieces:
        wide, middle = (b - a + 1) / 2, (a + b) / 4 % 360
        if 4 <= wide <= 90 and abs(middle - 90) > 6:        # one line crosses in less; a ground is wider, or lies level at the bottom
            place = ("right", "lower right", "bottom", "lower left", "left", "upper left", "top", "upper right")[round(middle / 45) % 8]
            return [Finding("warning", f"card {card.id}", f"something in {scene.name} is cut off by the edge of the disc ({place}){which}; draw it nearer to the middle")]
    return []


def _loop(card: Card, nth: int) -> list[Finding]:
    """Does the end of the loop lead back to its start, and does nothing leap in between?"""
    where, scene, which = f"card {card.id}", card.scene, f" in round {nth + 1}" if nth else ""
    count = round(scene.seconds * 20)
    try:
        last, *drawn = [_stage(card, t, nth) for t in (scene.seconds - SEAM, *(scene.seconds * k / count for k in range(count)))]
        jump = _changed(last, drawn[0], CARD_W)
        small = [raster.image(picture, CARD_W // 2).convert("RGB") for picture in drawn] if jump <= JUMP_AREA else []
    except Exception:                   # reported by _scene with the reason
        return []
    if not small:
        return [Finding("error", where, f"the loop of {scene.name} jumps{which}: {jump} pixels differ between its end and its start. Let every "
                                        'motion take a whole number of turns in the loop, or mark the scene returns="fades"')]
    from PIL import ImageChops, ImageStat
    moves = [sum(ImageStat.Stat(ImageChops.difference(a, b)).mean) for a, b in zip(small, small[1:] + small[:1])]
    usual = median(moves)
    k = max(range(count), key=moves.__getitem__)
    around = median(moves[(k + d) % count] for d in (-3, -2, -1, 1, 2, 3))
    if moves[k] > 2.5 and moves[k] > 6 * max(around, usual, .05):
        return [Finding("warning", where, f"something in {scene.name} leaps at {scene.seconds * (k + 1) / count:.2f} s{which}; if that is not meant, let it move or fade")]
    return []


# --- what the words say --------------------------------------------------------
def _read(diagram: Diagram, layout: Layout | None = None) -> list[Finding]:
    """The plan, the source of every number, and whether the words say plainly what happens."""
    found = [Finding("warning", "PLAN", f"{key!r} is missing: {what}") for key, what in PLAN.items() if key not in diagram.plan]
    facts = diagram.plan.get("facts", "")
    facts = " ".join(map(str, facts)) if isinstance(facts, (list, tuple)) else str(facts)
    known = set(re.findall(r"\d+(?:[.,]\d+)*", facts))
    for where, rule, words in _shown(diagram, layout):
        for number in re.findall(r"\d+(?:[.,]\d+)*", words):
            if number not in known:
                found.append(Finding("warning", where, f"the number {number} has no source: name it under facts in PLAN, or mark it there as an example"))
        found += [Finding("warning", where, fault) for fault in rule(words)]
    return found


def _shown(diagram: Diagram, layout: Layout | None) -> list[tuple]:
    """(where, the rule for it, words) of everything that can be read on the picture."""
    out = [("title", wording.title, diagram.title), ("subtitle", wording.name, diagram.subtitle)]
    out += [(f"zone {zone.id}", wording.name, zone.name) for zone in diagram.zones]
    for key, card in diagram.cards.items():
        out += [(f"card {key}", wording.name, " ".join(words.split())) for words in (card.name, card.line)]
        out += [(f"card {key}", wording.sentence, words) for words in (card.term, *_said(card))]
    out += [(f"connector {c.id}", wording.name, c.label) for c in diagram.connectors]
    out += [(f"step {i + 1}", wording.sentence, step.say) for i, step in enumerate(diagram.steps)]
    if layout and diagram.ground:
        under = Ground(diagram, layout)
        out += [("ground", wording.sentence, words) for words, *_ in placed_texts("".join(draw(under) for _, draw in diagram.ground))]
    return [one for one in out if one[2]]


def _said(card: Card) -> list[str]:
    """What the scene writes in its loops, without lone digits: those number things, they claim nothing."""
    said = set()
    for nth, k in product(_rounds(card), range(MOMENTS)):
        try:
            said |= {words for words, *_ in placed_texts(card.scene.at(card.scene.seconds * k / MOMENTS, card.scene.look, "check", nth))}
        except Exception:               # reported by _scene with the reason
            return []
    return sorted(words for words in said if not re.fullmatch(r"\d", words.strip()))
