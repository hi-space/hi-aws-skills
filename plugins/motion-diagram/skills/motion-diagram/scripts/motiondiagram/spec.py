"""Read a diagram description and turn it into checked objects."""
from __future__ import annotations

import importlib.util
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from .colors import Page, color
from .scene import STAGE, Scene

ID = re.compile(r"[a-z][a-z0-9-]*")
PLAN = {                            # what has to be decided before a diagram is drawn
    "takeaway": "one sentence of cause and effect the reader can repeat",
    "parts": "the real components with the names practitioners use",
    "steps": "as many as the mechanism has, in the order the system does them: what goes in, what happens, what comes out",
    "moves": "the data or material passed between the parts",
    "why": "the contrast that proves the reason: the same job without this mechanism",
    "limit": "one condition under which it fails or costs something",
    "example": "a work situation a practitioner would recognise",
    "facts": "every number and claim with its source, or marked as an example",
    "form": "the shape the mechanism itself has, such as a ring, two sides, one picture, an exchange or a row, and why",
    "page": "where the picture will be shown, and the page colour that follows from it",
}
SIDES = ("top", "right", "bottom", "left")
SHAPES, WORDS = ("card", "round", "open"), ("below", "above", "left", "right", "none")
BY_HAND = "needs canvas=(width, height) in DIAGRAM; with it every piece is placed by hand"


class SpecError(ValueError):
    """The description itself is wrong; the message says where and what to write instead."""


@dataclass
class Card:
    id: str
    name: str
    line: str
    color: str
    scene: Scene
    zone: int | None = None
    term: str = ""              # the original technical term, shown small under the name
    number: int = 0             # its place in the story; cards that light up in the same step share it
    told: int = 0               # how many steps tell it; its scene reads in c.round which of them it is
    shown: int = 0              # the round of its finished picture, and of its own files
    counted: bool = True        # False: a piece without a number, such as what goes in or what comes out
    shape: str = "card"         # "card": picture and words in one frame; "round": a disc; "open": the picture alone, without a frame
    at: tuple | None = None     # placed by hand: the middle of the card, or of the picture of a disc or an open piece
    width: float | None = None
    words: str | tuple = "below"        # where the name of a disc or an open piece stands: a side, or the top left corner of the words


@dataclass
class Zone:
    id: str
    name: str
    color: str
    cards: list[str]
    columns: int | None = None
    box: tuple | None = None    # placed by hand: x, y, width, height
    framed: bool = True


@dataclass
class Connector:
    id: str
    source: str | None          # None: the line belongs to its target, which rides on it
    target: str
    label: str = ""
    color: str = "#d4a574"
    leave: tuple | None = None  # (side, share of its length), or (None, (x, y)) for one exact place
    enter: tuple | None = None
    points: list | None = None  # placed by hand: the way itself
    bend: float = 0             # how far it bows to its left, as a share of its length
    smooth: bool = False        # a soft curve through the points
    dashed: bool = False
    label_at: tuple | None = None       # the middle of its label


@dataclass
class Step:
    light: list[str]
    say: str
    seconds: float | None = None
    draw: list[str] = field(default_factory=list)
    badge: str = ""             # a number, "start", "loop" or "done"
    final: bool = False


@dataclass
class Diagram:
    id: str
    title: str
    subtitle: str
    zones: list[Zone]
    cards: dict[str, Card]
    connectors: list[Connector]
    steps: list[Step]
    accent: str
    flow: str = "rows"          # "rows": zones stacked, cards side by side; "columns": the other way round
    card_width: int | None = None
    plan: dict = field(default_factory=dict)
    page: Page = field(default_factory=Page)
    canvas: tuple | None = None         # width and height when everything is placed by hand
    ground: list[tuple[str | None, Callable]] = field(default_factory=list)     # draws what stands under everything; with a card id: comes with that card


def load(path: Path) -> Diagram:
    """Import a diagram file (a Python file that defines DIAGRAM) and check it."""
    path = Path(path).resolve()
    if path.is_dir():
        path = path / "diagram.py"
    if not path.is_file():
        raise SpecError(f"no diagram file at {path}")
    name = "diagram_" + re.sub(r"\W", "_", path.parent.name)
    module_spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(module_spec)
    sys.modules[name] = module
    sys.path.insert(0, str(path.parent))
    try:
        module_spec.loader.exec_module(module)
    finally:
        sys.path.remove(str(path.parent))
    if not isinstance(getattr(module, "DIAGRAM", None), dict):
        raise SpecError(f"{path.name} must define DIAGRAM = dict(title=..., zones=[...], ...)")
    data = dict(module.DIAGRAM)
    data.setdefault("id", re.sub(r"[^a-z0-9]+", "-", path.parent.name.lower()).strip("-") or "diagram")
    return build(data, getattr(module, "PLAN", None))


def _take(data: dict, where: str, allowed: dict) -> dict:
    """Check the keys of one entry: `allowed` maps a name to its default, or to ... when it is required."""
    if not isinstance(data, dict):
        raise SpecError(f"{where} must be a dict, not {type(data).__name__}")
    unknown = sorted(set(data) - set(allowed))
    if unknown:
        raise SpecError(f"{where}: unknown entry {unknown[0]!r}; it may have {', '.join(allowed)}")
    for key, default in allowed.items():
        if default is ... and not data.get(key):
            raise SpecError(f"{where}: {key!r} is missing")
    return {key: data.get(key, default) for key, default in allowed.items()}


def _color(value, where):
    try:
        return color(value)
    except ValueError as error:
        raise SpecError(f"{where}: {error}") from None


def _side(value, where, placed):
    if value is None:
        return None
    if not isinstance(value, str) and not isinstance(value[0], str):
        if not placed:
            raise SpecError(f"{where}: a place (x, y) {BY_HAND}")
        return None, _numbers(value, 2, where, "a place must be (x, y)")
    side, place = (value, None) if isinstance(value, str) else (value[0], float(value[1]))
    if side not in SIDES or (place is not None and not .05 <= place <= .95):
        raise SpecError(f'{where}: write a side such as "bottom", or ("bottom", 0.3) with a place from 0.05 to 0.95')
    return side, place


def _numbers(value, count, where, what):
    try:
        numbers = tuple(float(v) for v in value)
    except (TypeError, ValueError):
        numbers = ()
    if len(numbers) != count:
        raise SpecError(f"{where}: {what}")
    return tuple(int(v) if v.is_integer() else v for v in numbers)


def _one_of(value, allowed, where, name):
    if value not in allowed:
        raise SpecError(f"{where}: {name} must be " + " or ".join(f'"{one}"' for one in allowed))
    return value


def build(data: dict, plan: dict | None = None) -> Diagram:
    top = _take(data, "DIAGRAM", dict(id=..., title=..., subtitle="", page="dark", zones=[], cards=[], connectors=[], steps=[], accent="gold",
                                      still_round="first", flow="rows", card_width=None, canvas=None, ground=None))
    if not ID.fullmatch(top["id"]):
        raise SpecError(f"DIAGRAM: id {top['id']!r} must be small letters, digits and hyphens; it becomes part of file and element names")
    _one_of(top["flow"], ("rows", "columns"), "DIAGRAM", "flow")
    _one_of(top["still_round"], ("first", "last"), "DIAGRAM", "still_round")
    try:
        page = Page(top["page"])
    except ValueError as error:
        raise SpecError(f"page: {error}") from None
    canvas, placed = top["canvas"], top["canvas"] is not None
    if placed:
        canvas = _numbers(canvas, 2, "DIAGRAM", "canvas must be (width, height)")
        if canvas[0] < 480 or canvas[1] < 320:
            raise SpecError("DIAGRAM: a canvas needs to be at least 480 wide and 320 high; title and caption take 190 of the height")
        for key in ("flow", "card_width"):
            if key in data:
                raise SpecError(f"DIAGRAM: {key} belongs to cards in rows; with canvas= every piece has its own place, so take it out")
    elif top["ground"]:
        raise SpecError(f"DIAGRAM: ground {BY_HAND}")
    given = list(top["zones"])
    if top["cards"] and given and not placed:
        raise SpecError("DIAGRAM: put the cards into the zones, or leave zones out")
    zones, cards = [], {}
    for z, entry in enumerate(given):
        where = f"zones[{z}]"
        zone = _take(entry, where, dict(id="", name="", color="gold", cards=[] if placed else ..., columns=None, box=... if placed else None))
        tint = _color(zone["color"], where)
        if zone["box"] and not placed:
            raise SpecError(f"{where}: 'box' {BY_HAND}")
        box = _numbers(zone["box"], 4, where, "box must be (x, y, width, height)") if placed else None
        ids = [_card(one, f"{where}.cards[{i}]", tint, z, cards, placed, top["still_round"]) for i, one in enumerate(zone["cards"])]
        zones.append(Zone(zone["id"] or f"zone-{z + 1}", zone["name"], tint, ids, zone["columns"], box))
    ids = [_card(one, f"cards[{i}]", _color("gold", ""), None if placed else 0, cards, placed, top["still_round"]) for i, one in enumerate(top["cards"])]
    if ids and not placed:
        zones = [Zone("zone-1", "", _color("gold", ""), ids, framed=False)]
    if not cards:
        raise SpecError("DIAGRAM: at least one card is needed")
    ground = _ground(top["ground"], cards)
    connectors = _connectors(top, cards, placed)
    steps = _steps(top, {key: card for key, (card, _) in cards.items()}, connectors, lambda key, where: _known(cards, key, where))
    for card, last in cards.values():
        card.shown = max(0, card.told - 1) if last else 0
    rows = {key: value for key, value in _take(plan or {}, "PLAN", dict.fromkeys(PLAN)).items() if value}
    return Diagram(top["id"], top["title"], top["subtitle"], zones, {key: card for key, (card, _) in cards.items()}, connectors, steps,
                   _color(top["accent"], "DIAGRAM"), top["flow"], top["card_width"], rows, page, canvas, ground)


def _ground(given, cards) -> list[tuple]:
    """One function, or a list of functions and pairs (card id, function)."""
    if given is None:
        return []
    pieces, out = given if isinstance(given, list) else [given], []
    for i, piece in enumerate(pieces):
        where = f"ground[{i}]" if isinstance(given, list) else "DIAGRAM"
        key, draw = piece if isinstance(piece, tuple) and len(piece) == 2 else (None, piece)
        if not callable(draw):
            raise SpecError(f"{where}: ground must be a function that takes g and returns SVG text, or a list of such functions and (card id, function)")
        out.append((key and _known(cards, key, where), draw))
    return out


def _known(cards, card_id, where):
    if card_id not in cards:
        raise SpecError(f"{where}: no card called {card_id!r}; the cards are {', '.join(cards)}")
    return card_id


def _card(given, where, tint, zone, cards, placed, still_round) -> str:
    """Check one card and put it into `cards`, together with whether its finished picture is its last round."""
    card = _take(given, where, dict(id=..., name=..., term="", line="", color=None, scene=..., number=True, still_round=still_round,
                                    at=... if placed else None, width=... if placed else None, shape="card", words="below"))
    if not ID.fullmatch(card["id"]):
        raise SpecError(f"{where}: id {card['id']!r} must be small letters, digits and hyphens; it becomes a file name")
    if card["id"] in cards:
        raise SpecError(f"{where}: the id {card['id']!r} is used twice")
    scene = card["scene"]
    if not isinstance(scene, Scene):
        raise SpecError(f"{where}: scene must be a function marked with @scene(...), or a call such as scenes.meaning_map()")
    _one_of(card["still_round"], ("first", "last"), where, "still_round")
    made = Card(card["id"], card["name"], card["line"], _color(card["color"] or tint, where), scene, zone, card["term"], counted=bool(card["number"]))
    if placed:
        made.shape = _one_of(card["shape"], SHAPES, where, "shape")
        made.at = _numbers(card["at"], 2, where, "at must be (x, y), the middle of the piece")
        made.width, = _numbers((card["width"],), 1, where, "width must be a number")
        made.words = card["words"] if isinstance(card["words"], str) else _numbers(card["words"], 2, where, "words must be a side or the (x, y) of its top left corner")
        if isinstance(made.words, str):
            _one_of(made.words, WORDS, where, "words")
    else:
        for key in ("at", "width", "shape", "words"):
            if key in given:
                raise SpecError(f"{where}: {key!r} {BY_HAND}")
        w, h = scene.size
        if w * STAGE[1] != h * STAGE[0]:
            raise SpecError(f"{where}: a picture {w} wide and {h} high does not fit into a row of cards, where it is {STAGE[0]} by {STAGE[1]}; "
                            "change its size=, or place the cards by hand with canvas=(width, height)")
    cards[card["id"]] = made, card["still_round"] == "last"
    return card["id"]


def _connectors(top, cards, placed) -> list[Connector]:
    connectors = []
    for i, entry in enumerate(top["connectors"]):
        where = f"connectors[{i}]"
        rides = placed and isinstance(entry, dict) and entry.get("points")
        c = _take(entry, where, dict(id="", source=None if rides else ..., target=..., label="", color=None, leave=None, enter=None, dashed=False,
                                     points=None, bend=0, smooth=False, label_at=None))
        for key in ("points", "bend", "smooth", "label_at"):
            if key in entry and not placed:
                raise SpecError(f"{where}: {key!r} {BY_HAND}")
        source, target = c["source"] and _known(cards, c["source"], where), _known(cards, c["target"], where)
        if source == target and not c["points"]:
            raise SpecError(f"{where}: a connector needs two different cards")
        key = c["id"] or (f"{source}-to-{target}" if source else target)
        if key in {other.id for other in connectors}:
            raise SpecError(f"{where}: the connector {key!r} exists already; give one of them its own id")
        points = c["points"] and [_numbers(point, 2, where, "points must be a list of (x, y)") for point in c["points"]]
        if points and len(points) + bool(c["leave"]) + bool(c["enter"]) < 2:
            raise SpecError(f"{where}: points needs a start and an end")
        if c["leave"] and not source and isinstance(c["leave"][0], str):
            raise SpecError(f"{where}: leave names a side of the source, and this line has none; begin its points where it starts")
        if not -1 <= c["bend"] <= 1:
            raise SpecError(f"{where}: bend is a share of the length, from -1 to 1; .2 is a soft bow")
        connectors.append(Connector(key, source, target, c["label"], _color(c["color"] or top["accent"], where), _side(c["leave"], where, placed), _side(c["enter"], where, placed),
                                    points, c["bend"], bool(c["smooth"]), bool(c["dashed"]),
                                    c["label_at"] and _numbers(c["label_at"], 2, where, "label_at must be (x, y), the middle of the label")))
    return connectors


def _steps(top, cards, connectors, known) -> list[Step]:
    given = top["steps"] or [dict(light=key, say=" ".join(card.line.split()) or card.name) for key, card in cards.items()]
    if not any(isinstance(s, dict) and s.get("light") == "all" for s in given):
        given = [*given, dict(light="all", say=top["subtitle"] or top["title"])]
    steps, lit, drawn, before, ends, count = [], set(), set(), set(), {c.id: c.target for c in connectors}, 0
    for i, entry in enumerate(given):
        where = f"steps[{i}]"
        s = _take(entry, where, dict(light=..., say=..., seconds=None, draw=None, badge=""))
        final = s["light"] == "all"
        if final and i != len(given) - 1:
            raise SpecError(f'{where}: light="all" belongs in the last step only')
        light = list(cards) if final else [known(key, where) for key in dict.fromkeys([s["light"]] if isinstance(s["light"], str) else s["light"])]
        lit |= set(light)
        new = [key for key in light if not final and cards[key].counted and not cards[key].number]
        if s["draw"] is not None:
            draw = list(s["draw"])
            wrong = [key for key in draw if key not in ends]
            if wrong:
                raise SpecError(f"{where}: no connector called {wrong[0]!r}; the connectors are {', '.join(sorted(ends))}")
        else:
            draw = [c.id for c in connectors if c.id not in drawn and (final or (c.target in light and c.source in lit | {None}))]
            led = {c.target for c in connectors if c.id in draw} | set(new)
            draw += [c.id for c in connectors if not final and c.id in drawn and c.source in before | set(light) | {None}       # the way back is there already
                     and c.target in light and c.target not in led]
            draw.sort(key=lambda key: 0 if final else light.index(ends[key]))           # the cards of a step follow each other as `light` names them
        drawn |= set(draw)
        count += bool(new)
        for key in new:
            cards[key].number = count
        for key in () if final else light:
            cards[key].told += 1
        numbers = [cards[key].number for key in new or light if cards[key].number]
        badge = s["badge"] or ((str(numbers[0]) if numbers else "start") if not final else
                               "loop" if any(c.id in draw and c.target in lit for c in connectors) else "done")
        before = set(light)
        steps.append(Step(light, s["say"], s["seconds"], draw, badge, final))
    return steps
