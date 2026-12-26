"""The whole diagram as a function of time.

Frame 0 is the finished diagram, so any program that shows only one picture shows a
complete one. It leaves at once, and only the title stays. Then the diagram is built
up: each part comes in its own step, with its words, the line that leads to it, the
zone it stands in and its piece of the ground. Nothing is seen of a part before its
step. The last frame is the finished diagram once more, so the film repeats without
a jump.

Only the card that is being explained moves. Its scene starts as the card comes, runs
to its best moment and stops there; after that the card is a still picture. When a
later step goes back to the card, its scene runs again as the next round. In the last
step nothing moves but the pulses along the connectors.
"""
from __future__ import annotations

import math
from bisect import bisect_right
from dataclasses import dataclass
from functools import lru_cache

from . import glyphs, smil
from .card import face, piece, words
from .colors import BAR, CANVAS, INK, NAMES, OFF, SUB, mix
from .layout import (CARD_W, LABEL_SIZE, LABEL_WEIGHT, MARGIN, SUBTITLE_SIZE, TITLE_SIZE, ZONE_SIZE, Layout, arrange, cut, length, spot)
from .parts import circle, clamp, ease, group, loop_arrow, n, path, points, rect, text
from .scene import Scene
from .spec import Connector, Diagram

CLEARS, RESET = .3, .5              # the finished picture the film begins with is gone, and the first step begins
LIGHT, GLOW_OUT, REST = .6, .4, 1.4
OPENS, SETTLES = .25, .4            # a still picture gives way to the scene, and to that of the finished diagram in the last step
HOLD = .5                           # seconds a scene stands at its best moment before the next step
READING = 10.0                      # characters a viewer reads per second next to a moving picture
CAPTION_IN, CAPTION_OUT = .35, .25
PULSE = 2.0                         # seconds one pulse needs, start to end
HEAD, HALF = 17.0, 6.2              # arrow head: length and half its width
CAPTION_SIZE = 23


@dataclass(frozen=True)
class Slot:
    start: float
    end: float
    draws: tuple                    # (connector id, from, to) in seconds of the film
    runs: tuple                     # the same for pulses along connectors that are there already
    lights: dict                    # card id -> moment its scene begins; the first time, the card comes then
    stops: dict                     # card id -> moment its scene comes to rest


def draw_time(route) -> float:
    return clamp(length(route) / 700, .7, 1.0)


def running(scene: Scene, room: float) -> float:
    """Seconds a scene moves: up to its best moment, and round again as often as there is room."""
    return scene.still + max(0, math.floor((room - scene.still) / scene.seconds + 1e-9)) * scene.seconds


def timeline(diagram: Diagram, layout: Layout) -> list[Slot]:
    """The steps in seconds."""
    slots, now, lit, there = [], 0.0, set(), set()
    targets = {c.id: c.target for c in diagram.connectors}
    for i, step in enumerate(diagram.steps):
        begin = now + (RESET if i == 0 else 0)
        cursor, draws, runs, ready = begin, [], [], {}
        for key in step.draw:
            took = draw_time(layout.routes[key])
            (runs if key in there else draws).append((key, cursor, cursor + took))
            ready.setdefault(targets[key], cursor + took)
            cursor += took * .8
        lights = {key: ready.get(key, begin) for key in step.light if not (step.final and key in lit)}
        lit |= set(step.light)
        there |= set(step.draw)
        done = max([end for *_, end in draws + runs] + [at + LIGHT for at in lights.values()] + [begin])
        told = [at - now + diagram.cards[key].scene.still + HOLD for key, at in lights.items()]
        needed = max(5.0 if step.final else 3.0, done - now + REST, len(step.say) / READING, *([] if step.final else told))
        end = now + (step.seconds or math.ceil(needed * 2) / 2)
        stops = {key: at + running(diagram.cards[key].scene, end - HOLD - at) for key, at in lights.items()}
        slots.append(Slot(now, end, tuple(draws), tuple(runs), lights, stops))
        now = end
    return slots


class Film:
    def __init__(self, diagram: Diagram, layout: Layout | None = None) -> None:
        self.diagram = diagram
        self.layout = layout or arrange(diagram)
        self.slots = timeline(diagram, self.layout)
        self.seconds = self.slots[-1].end
        self.tellings = {key: [(slot.lights[key], slot.stops[key]) for slot in self.slots if key in slot.lights] for key in diagram.cards}
        self.starts = {key: times[0][0] for key, times in self.tellings.items() if times}
        self.settled = max([self.slots[-1].start] + [end for slot in self.slots for *_, end in slot.draws] +
                           [at + LIGHT for at in self.starts.values()])
        self.drawn = {key: (start, end) for slot in self.slots for key, start, end in slot.draws}
        self.by_id = {c.id: c for c in diagram.connectors}
        self.opens = {key: slot.start or RESET for slot in reversed(self.slots) for key in slot.lights}         # the step a card comes in begins

    # --- state at a moment ---------------------------------------------------
    def there(self, start: float, t: float) -> float:
        """How much is seen of a thing that comes at `start`: 0 before it, 1 soon after. The finished picture at the very beginning shows everything."""
        return max(ease((t - start) / LIGHT), 1 - ease(t / CLEARS))

    def lit(self, key: str, t: float) -> float:
        """0: the card is not there yet; 1: it is fully there."""
        return self.there(self.starts.get(key, math.inf), t)

    def glow(self, key: str, t: float) -> float:
        for slot in self.slots:
            if key in slot.lights and slot.start <= t < slot.end and not self.diagram.steps[self.slots.index(slot)].final:
                return ease((t - slot.lights[key]) / LIGHT) * ease((slot.end - t) / GLOW_OUT)
        return 0.0

    def line_progress(self, key: str, t: float) -> tuple[float, float]:
        """(how much of the connector is drawn, how visible it is)."""
        if t < RESET:
            return 1.0, 1 - ease(t / CLEARS)
        start, end = self.drawn.get(key, (math.inf, math.inf))
        return ease((t - start) / (end - start)) if t > start else 0.0, 1.0

    def shows(self, key: str, t: float) -> tuple[float, int, float, int]:
        """(moment of the scene, its round, how far a best moment lies over it, the round of that one).

        A still picture is a best moment that covers the scene completely."""
        card, last = self.diagram.cards[key], self.slots[-1].start
        still, told = card.scene.still, [telling for telling in self.tellings[key] if telling[0] <= t]
        if not told:                                # it is seen only in the finished picture the film begins with
            return still, card.shown, 1.0, card.shown
        nth, (begin, stop) = len(told) - 1, told[-1]
        if t < stop:                                # it is explained; the picture it showed before gives way
            return t - begin, nth, 1 - ease((t - begin) / OPENS) if nth else 0.0, max(0, nth - 1)
        if t < last or nth == card.shown:           # it rests where it stopped
            return still, nth, 1.0, nth
        return still, nth, ease((t - max(last, stop)) / SETTLES), card.shown      # the last step belongs to the finished picture

    def step_at(self, t: float) -> int:
        return next((i for i, slot in enumerate(self.slots) if t < slot.end), len(self.slots) - 1)

    # --- drawing -------------------------------------------------------------
    def frame(self, t: float) -> str:
        """The film at `t` seconds as one SVG document with outlined text."""
        return self._document(self.body(t))

    def body(self, t: float) -> str:
        t %= self.seconds
        paint, by_hand = self.diagram.page.paint, self.diagram.canvas
        body = []
        for start, drawn in self._ground():
            seen = self.there(start, t)
            if start == 0 or seen > 0:
                body.append(drawn if start == 0 else group(drawn, opacity=seen))
        for c in self.diagram.connectors:
            progress, seen = self.line_progress(c.id, t)
            if progress > 0 and seen > 0:
                body.append(paint(self._connector(c, progress, seen)))
        if by_hand:                     # a piece may ride on its line, so a pulse passes behind it
            body.append(paint(self._pulses(t)))
        for key in self.diagram.cards:
            lit = self.lit(key, t)
            if lit > 0:
                body.append(self._card(key, self.shows(key, t), lit, self.glow(key, t)))
        body += [paint(self._label(c, self.line_progress(c.id, t))) for c in self.diagram.connectors if c.label]
        if not by_hand:
            body.append(paint(self._pulses(t)))
        i = self.step_at(t)
        slot = self.slots[i]
        seen = ease((slot.end - t) / CAPTION_OUT) if i < len(self.slots) - 1 else 1.0
        if t < RESET:                   # the last sentence leaves while the first one arrives
            body.append(self._caption(len(self.slots) - 1, 1 - ease(t / RESET * 2), bar=True))
            body.append(self._caption(0, ease(t / RESET * 2 - 1), bar=False))
        else:
            body.append(self._caption(i, min(1.0 if i == 0 else ease((t - slot.start) / CAPTION_IN), seen), bar=True))
        return "".join(body)

    def moving(self, rate: float = 20) -> str:
        """The whole film as one SVG that moves by itself. It rests on the finished diagram."""
        count = max(1, round(self.seconds * rate))
        drawings = [glyphs.to_outlines(self.body(i * self.seconds / count)) for i in range(count)]
        return smil.moving(drawings, self.seconds, self._head() + self._words())

    def finished(self) -> str:
        """The still diagram: frame 0, with a description for screen readers."""
        return self._document(self._words() + self.body(0))

    def describe(self) -> str:
        told = [(f"{card.number}. " if card.number else "") + card.name + (f": {' '.join(card.line.split())}" if card.line else "")
                for card in sorted(self.diagram.cards.values(), key=lambda c: c.number or math.inf)]
        links = [f"{self.diagram.cards[c.source].name} -> {self.diagram.cards[c.target].name}" + (f" ({c.label})" if c.label else "")
                 for c in self.diagram.connectors if c.source]
        return " / ".join(told + links)

    def _words(self) -> str:
        return f"<title>{glyphs.escape(self.diagram.title)}</title><desc>{glyphs.escape(self.describe())}</desc>"

    def _head(self) -> str:
        w, h = n(self.layout.width), n(self.layout.height)
        return f'<svg xmlns="http://www.w3.org/2000/svg" role="img" viewBox="0 0 {w} {h}" width="{w}" height="{h}">'

    def _document(self, body: str) -> str:
        return self._head() + glyphs.to_outlines(body) + "</svg>"

    @lru_cache(maxsize=1)
    def _ground(self) -> list[tuple[float, str]]:
        """(moment it comes, drawing) of what stands under the parts; 0: it is always there, as page and title are."""
        d, area = self.diagram, self.layout
        out = [(0.0, rect(0, 0, area.width, area.height, CANVAS) + text(MARGIN, 56, d.title, TITLE_SIZE, INK, 700, "start"))]
        if d.subtitle:
            out.append((0.0, text(MARGIN, 86, d.subtitle, SUBTITLE_SIZE, SUB, 400, "start")))
        for zone, box, title in zip(d.zones, area.zones, area.zone_titles):
            inside = zone.cards or [key for key, card in area.cards.items() if box.x <= card.x + card.w / 2 <= box.right and box.y <= card.y + card.h / 2 <= box.bottom]
            drawn = rect(box.x, box.y, box.w, box.h, mix("#050606", zone.color, .075), 12, stroke=zone.color, sw=1.2,
                         stroke_dasharray="6 4", stroke_opacity=.6) if zone.framed else ""
            if title:
                drawn += text(title.x, title.bottom - 2, zone.name, ZONE_SIZE, zone.color, 700, "start")
            out.append((min((self.opens[key] for key in inside if key in self.opens), default=0.0), drawn))
        under = Ground(d, area)
        out += [(self.opens.get(key, 0.0) if key else 0.0, draw(under)) for key, draw in d.ground]
        return [(start, glyphs.to_outlines(d.page.paint(drawn))) for start, drawn in out]

    def _card(self, key: str, shown: tuple, lit: float, glow: float) -> str:
        card, box, page = self.diagram.cards[key], self.layout.cards[key], self.diagram.page
        moment, nth, rest, cover = shown
        name, light = f"{self.diagram.id}-all-{key}", ((9, .14), (5, .28), (2.6, 1))
        if card.shape != "card":
            out = [piece(card, moment, name, rest, nth, cover, page)]
            if glow > 0 and card.shape == "round":
                r = box.w / 2
                out += [page.paint(circle(r, r, r, stroke=card.color, sw=w, stroke_opacity=round(a * glow, 3))) for w, a in light]
            told = words(card, self.layout.names[key], glow=glow if card.shape == "open" else 0, page=page) if key in self.layout.names else ""
            return group(group("".join(out), box.x, box.y) + told, opacity=lit)
        tall, k = self.layout.tall[key], box.w / CARD_W
        out = [face(card, moment, name, tall, rest=rest, nth=nth, cover=cover, page=page)]
        if glow > 0:
            for w, a in light:
                out.append(page.paint(rect(0, 0, CARD_W, tall, "none", 6, stroke=card.color, sw=w, stroke_opacity=round(a * glow, 3))))
        return group("".join(out), box.x, box.y, k, opacity=lit)

    def _connector(self, c: Connector, progress: float, seen: float) -> str:
        route = self.layout.routes[c.id]
        total = length(route)
        tip = clamp(progress) * total
        if tip < 1:
            return ""
        head = min(HEAD, tip)
        shaft = cut(route, 0, max(.01, tip - head + 1))
        (x, y), (dx, dy) = spot(route, tip - .5)
        size = head / HEAD
        a, b = (x - dx * head - dy * HALF * size, y - dy * head + dx * HALF * size), (x - dx * head + dy * HALF * size, y - dy * head - dx * HALF * size)
        fade = None if seen >= 1 else round(seen, 3)
        return (path(points(shaft), c.color, 1.9, round=False, stroke_linejoin="round", stroke_opacity=fade, stroke_dasharray="8 6" if c.dashed else None)
                + path(points([(x, y), a, b]) + "Z", fill=c.color, fill_opacity=fade))

    def _label(self, c: Connector, state: tuple[float, float]) -> str:
        progress, seen = state
        shown = ease((progress - .35) / .45) * seen
        if shown <= 0:
            return ""
        place = self.layout.labels[c.id]
        drawn = text(place.x, place.y, place.text, LABEL_SIZE, INK, LABEL_WEIGHT, place.anchor)
        return drawn if shown >= 1 else drawn.replace("<text ", f'<text fill-opacity="{shown:.3f}" ', 1)

    def pulse_window(self) -> tuple[float, int]:
        """(start, rounds) of the pulses that run once everything is lit; they end exactly with the film."""
        rounds = max(1, int((self.seconds - self.settled) / PULSE))
        return self.seconds - rounds * PULSE, rounds

    def _pulses(self, t: float) -> str:
        """In a next round a pulse runs along each line that leads on; at the end pulses run along all of them."""
        out = [self._pulse(self.by_id[key], (t - start) / (end - start), 1.5) for slot in self.slots for key, start, end in slot.runs if start < t < end]
        start, _ = self.pulse_window()
        if t >= start >= self.settled - 1e-6:
            out += [self._pulse(c, (t - start) / PULSE % 1) for c in self.diagram.connectors]
        return "".join(out)

    def _pulse(self, c: Connector, u: float, size: float = 1.0) -> str:
        route = self.layout.routes[c.id]
        total = length(route) - HEAD
        at = ease(u) * .5 * total + u * .5 * total
        seen = min(1.0, u * 7, (1 - u) * 7)
        if seen <= .01:
            return ""
        (x, y), _ = spot(route, at)
        bright = mix(c.color, "#ffffff", .45)
        trail, r = cut(route, max(0, at - 34 * size), max(.02, at)), 7 * size
        return (path(points(trail), bright, 3 * size, stroke_opacity=round(seen * .75, 3))
                + path(f"M{x:.2f} {y - r:.2f}L{x + r:.2f} {y:.2f}L{x:.2f} {y + r:.2f}L{x - r:.2f} {y:.2f}Z", CANVAS, 1.4, bright,
                       fill_opacity=round(seen, 3), stroke_opacity=round(seen, 3)))

    def _caption(self, i: int, seen: float, bar: bool) -> str:
        box, accent, step = self.layout.caption, self.diagram.accent, self.diagram.steps[i]
        x, y, count = box.x, box.y + box.h / 2, len(self.slots)
        out = [rect(box.x, box.y, box.w, box.h, BAR, 10, stroke=accent, sw=1, stroke_opacity=.45)] if bar else []
        if step.badge == "loop":
            mark = loop_arrow(x + 36, y, 9.5, -20, 285, NAMES["rose"], 2.8)
        elif step.badge == "done":
            mark = circle(x + 36, y, 15, accent) + path(f"M{n(x + 29)} {n(y)}l5 5.5l9 -11", CANVAS, 3)
        elif step.badge == "start":
            mark = circle(x + 36, y, 15, accent) + path(f"M{n(x + 32)} {n(y - 6)}l9.5 6l-9.5 6Z", CANVAS, 2, CANVAS)
        else:
            mark = circle(x + 36, y, 15, accent) + text(x + 36, y + 6.5, step.badge, 18, CANVAS, 700)
        words = mark + text(x + 66, y + 8, step.say, CAPTION_SIZE, INK, 600, "start")
        out.append(words if seen >= 1 else f'<g opacity="{clamp(seen):.3f}">{words}</g>' if seen > 0 else "")
        if bar or seen > 0:
            for k in range(count):
                out.append(circle(box.right - 26 - (count - 1 - k) * 19, y, 5 if k == i else 3.4, accent if k <= i else OFF))
        return self.diagram.page.paint("".join(out))


class Ground:
    """What a ground function receives as `g`: the size of the canvas, the tokens for words on it, and where the pieces stand."""

    def __init__(self, diagram: Diagram, layout: Layout) -> None:
        self.width, self.height = layout.width, layout.height
        self.ink, self.sub, self.background = INK, SUB, CANVAS
        self.box, self.words, self.key = layout.cards, True, f"{diagram.id}-ground"

    def id(self, name: str) -> str:
        """A name for a clip path or gradient that nothing else uses."""
        return f"{self.key}-{name}"
