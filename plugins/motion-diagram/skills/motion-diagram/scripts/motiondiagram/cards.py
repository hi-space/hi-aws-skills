"""Every card as a file of its own: a moving GIF, a moving SVG and a PNG still.

A card is drawn again for each file. Nothing is cut out of the finished diagram, so
a card can lose its words, its frame or its background and still be sharp.
"""
from __future__ import annotations

import math
import tempfile
from dataclasses import dataclass, replace
from pathlib import Path

from . import glyphs, raster, smil
from .card import card_height, face, own_backdrop, picture, piece, piece_size, words
from .colors import CANVAS, Page
from .layout import CARD_W, Box
from .parts import group, n, rect
from .placed import words_box
from .scene import Look
from .spec import Card, Diagram, SpecError

FORMATS = ("gif", "svg", "png")
EDGE = .75                          # half of the frame line lies outside the card
AROUND = 14                         # free space round a disc or an open piece and its words
SVG_RATE = 20                       # drawings per second the moving SVG is built from
FAINT = .09                         # the faintest thing a see-through GIF still shows
STILL_SCALE = 2                     # a PNG is drawn larger than the moving files, so it stays sharp in print and on slides


@dataclass(frozen=True)
class Style:
    picture_only: bool = False      # the scene alone: no words, no frame
    number: bool = True             # the step number in its circle
    background: str | None = None   # None: as designed; "transparent"; or a colour
    page: str | None = None         # colour of the page it is drawn for; the diagram's own when left out
    width: int = 640

    def checked(self) -> "Style":
        for name, value in (("background", self.background), ("page", self.page)):
            if value not in (None, "transparent" if name == "background" else None):
                try:
                    Page(value)
                except ValueError as error:
                    raise SpecError(f"--{name}: {error}") from None
        if not 80 <= self.width <= 4000:
            raise SpecError("--width: choose a width between 80 and 4000 pixels")
        return self

    def on(self, diagram: Diagram) -> Page:
        """The page the card is drawn for."""
        if self.page:
            return Page(self.page)
        if self.background not in (None, "transparent"):
            return Page(self.background)
        return Page("light") if self.picture_only and self.background == "transparent" else diagram.page

    def behind(self, diagram: Diagram, card: Card) -> str | None:
        """The colour laid under the drawing, or None when it is see-through there."""
        if self.background is not None:
            return None if self.background == "transparent" else Page(self.background).canvas
        if card.shape == "card" or self.picture_only and card.shape == "round":
            return None                                 # its own frame is all that is seen
        return self.on(diagram).canvas                  # it stands on the page itself, and its words can be read only there

    def clear(self, diagram: Diagram, card: Card) -> bool:
        """Is any pixel of the result see-through?"""
        filled = self.background is None and self.picture_only and card.shape == "card" and card.scene.backdrop
        return self.behind(diagram, card) is None and not filled


def in_order(diagram: Diagram, only: list[str] | None = None) -> list[Card]:
    """The cards in the order of the story, or just the ones asked for. Those without a number come last."""
    unknown = [key for key in only or [] if key not in diagram.cards]
    if unknown:
        raise SpecError(f"no card called {unknown[0]!r}; the cards are {', '.join(diagram.cards)}")
    chosen = [card for key, card in diagram.cards.items() if not only or key in only]
    return sorted(chosen, key=lambda card: card.number or math.inf)


def file_name(card: Card, kind: str) -> str:
    return (f"{card.number:02d}-" if card.number else "") + f"{card.id}.{kind}"


def _tall(diagram: Diagram, card: Card) -> float:
    """Height of a card; in rows all have the same."""
    named = any(other.term for other in diagram.cards.values()) if not diagram.canvas else card.term
    return card_height(replace(card, term="x" if named else ""))


def _beside(card: Card) -> Card:
    """Words that stand somewhere else in the diagram come below the picture in a file of its own."""
    return card if isinstance(card.words, str) else replace(card, words="below")


def _frame(diagram: Diagram, card: Card, style: Style) -> Box:
    """What the file shows, measured from the top left corner of the picture."""
    if card.shape == "card":
        return Box(0, 0, *card.scene.size) if style.picture_only else Box(-EDGE, -EDGE, CARD_W + 2 * EDGE, _tall(diagram, card) + 2 * EDGE)
    around = Box(0, 0, *piece_size(card))
    if style.picture_only:
        return around.grown(1.2) if card.shape == "round" else around
    if card.words != "none":
        told = words_box(_beside(card), around, style.number)
        left, top = min(around.x, told.x), min(around.y, told.y)
        around = Box(left, top, max(around.right, told.right) - left, max(around.bottom, told.bottom) - top)
    return around.grown(AROUND)


def drawing(diagram: Diagram, card: Card, style: Style, t: float, nth: int | None = None) -> str:
    """The card at one moment of its own loop, with outlined text and without the <svg> around it; in round `nth`, or in the one its files show."""
    nth = card.shown if nth is None else nth
    key, page, behind = f"{diagram.id}-{card.id}", style.on(diagram), style.behind(diagram, card)
    room = _frame(diagram, card, style)
    under = rect(room.x, room.y, room.w, room.h, behind) if behind else ""
    if style.picture_only:
        drawn = _alone(card, t, key + "-bare", page, None if style.background else own_backdrop(card), nth)
        if card.shape != "card":
            wide, high = piece_size(card)
            k = wide / (max(card.scene.size) if card.shape == "round" else card.scene.size[0])
            drawn = group(drawn, (wide - card.scene.size[0] * k) / 2, (high - card.scene.size[1] * k) / 2, k)
    elif card.shape == "card":
        drawn = face(card, t, key, _tall(diagram, card), style.number, nth=nth, page=page)
    else:
        drawn = piece(card, t, key, nth=nth, page=page)
        if card.words != "none":
            drawn += words(_beside(card), words_box(_beside(card), Box(0, 0, *piece_size(card)), style.number), style.number, page=page)
    return glyphs.to_outlines(under + drawn)


def _alone(card: Card, t: float, key: str, page: Page, backdrop: str | None, nth: int) -> str:
    """The picture without words. One whose colours do not follow the page still needs lines that can be seen on it."""
    stands_on = card.scene.backdrop or CANVAS if card.scene.turns or backdrop else page.canvas
    return picture(card, t, Look(stands_on, words=False), key, backdrop, nth, page)


def head(diagram: Diagram, card: Card, style: Style) -> str:
    """The opening tag with a view box, and the description a screen reader gives."""
    room = _frame(diagram, card, style)
    tall = style.width * room.h / room.w
    told = glyphs.escape(card.name + (f" ({card.term})" if card.term else ""))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" role="img" viewBox="{n(room.x)} {n(room.y)} {n(room.w)} {n(room.h)}" '
            f'width="{style.width}" height="{n(float(round(tall, 1)))}"><title>{told}</title><desc>{glyphs.escape(" ".join(card.line.split()))}</desc>')


def moments(card: Card, rate: float) -> list[float]:
    """Evenly spaced moments of one whole loop; the first one is the card's best still."""
    count = max(2, round(card.scene.seconds * rate))
    return [(card.scene.still + i * card.scene.seconds / count) % card.scene.seconds for i in range(count)]


def still(diagram: Diagram, card: Card, style: Style) -> str:
    return head(diagram, card, style) + drawing(diagram, card, style, card.scene.still) + "</svg>"


def moving(diagram: Diagram, card: Card, style: Style) -> str:
    frames = [drawing(diagram, card, style, t) for t in moments(card, SVG_RATE)]
    return smil.moving(frames, card.scene.seconds, head(diagram, card, style))


def write_gif(diagram: Diagram, card: Card, style: Style, target: Path, rate: float, workers: int) -> None:
    rate = raster.gif_rate(rate)
    top = head(diagram, card, style)
    frames = (top + drawing(diagram, card, style, t) + "</svg>" for t in moments(card, rate))
    clear = style.clear(diagram, card)
    bare = clear and (style.picture_only or card.shape != "card")       # clear pixels move from frame to frame
    with tempfile.TemporaryDirectory(prefix="motion-diagram-") as folder:
        raster.draw_frames(frames, Path(folder), style.width, style.on(diagram).canvas if clear else None, FAINT if bare else None, workers)
        raster.to_gif(Path(folder), rate, target, clear=bare)
    if clear and not bare:                              # only the corners around the card are clear
        raster.clear_around(target, raster.png(still(diagram, card, style), style.width))


def export(diagram: Diagram, folder: Path, only: list[str] | None = None, formats=FORMATS, style: Style = Style(),
           rate: float = 20, still_svg: bool = False, workers: int = raster.WORKERS) -> list[Path]:
    """Write the cards and return the files, in the order of the story."""
    wrong = [kind for kind in formats if kind not in FORMATS]
    if wrong:
        raise SpecError(f"--formats: {wrong[0]!r} is not one of {', '.join(FORMATS)}")
    style, chosen, made = style.checked(), in_order(diagram, only), []
    folder.mkdir(parents=True, exist_ok=True)
    for card in chosen:
        for kind in formats:
            target = folder / file_name(card, kind)
            if kind == "svg":
                target.write_text(still(diagram, card, style) if still_svg else moving(diagram, card, style), encoding="utf-8")
            elif kind == "png":
                target.write_bytes(raster.png(still(diagram, card, style), style.width * STILL_SCALE))
            else:
                write_gif(diagram, card, style, target, rate, workers)
            made.append(target)
    return made
