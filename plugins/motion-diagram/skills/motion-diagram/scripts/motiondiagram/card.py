"""One piece of the diagram, drawn on its own at (0, 0). The film and the single files both use this.

A card has picture and words in one frame. A disc and an open piece are a picture
with their words beside it, both placed by hand.
"""
from __future__ import annotations

from . import glyphs
from .colors import CANVAS, DARK, INK, PANEL, SUB, Page, mix
from .layout import CARD_H, CARD_W, PICTURE_H, TERM_H, Box
from .parts import circle, group, n, path, rect, text
from .scene import Look
from .spec import Card

NAME_SIZE, TERM_SIZE, LINE_SIZE = 22, 13, 16.5
NAME_Y, TERM_Y, LINE_Y, EDGE = 197, 213, 230, 16
TEXT_X = 51                         # where the name starts when a number stands before it
PIECE_NAME, PIECE_TERM, NUMBER_ROOM = 23, 14, 34        # the same for a disc or an open piece
RING, RING_LINE, RING_ROOM = 17, 2.4, 5         # the ring round the number of an open piece while it is told, and how much lower a term stands that would lie under it


# --- sizes -------------------------------------------------------------------
def _picture_height(card: Card) -> float:
    """Height of the picture on a card CARD_W wide."""
    w, h = card.scene.size
    return CARD_W * h / w


def card_height(card: Card) -> float:
    return _picture_height(card) + CARD_H - PICTURE_H + (TERM_H if card.term else 0)


def piece_size(card: Card) -> tuple[float, float]:
    """Width and height of a piece that is placed by hand, without the words of a disc or an open piece."""
    w, h = card.scene.size
    return card.width, {"card": card_height(card) * card.width / CARD_W, "round": card.width, "open": card.width * h / w}[card.shape]


def _rows(card: Card, number: bool = True) -> list[tuple]:
    """The words of a disc or an open piece: (base line, words, size, weight, colour, room before them)."""
    out, y = [(20, card.name, PIECE_NAME, 700, INK, NUMBER_ROOM if number and card.counted else 0)], 20
    if card.term:
        y += 19 + (RING_ROOM if _under_ring(card, out[0][5]) else 0)
        out.append((y, card.term, PIECE_TERM, 500, mix(card.color, INK, .35), 0 if card.words in ("below", "above") else out[0][5]))
    for i, words in enumerate(card.line.split("\n") if card.line else ()):
        y += 23 if i else 26
        out.append((y, words, LINE_SIZE, 400, SUB, 0))
    return out


def _under_ring(card: Card, before: float) -> bool:
    """Would the ring lie on the first letters of the term? It does when the words are centred and the term is not much shorter than number and name."""
    if card.shape != "open" or not before or card.words not in ("below", "above"):
        return False
    name, term = before + glyphs.width(card.name, PIECE_NAME, 700), glyphs.width(card.term, PIECE_TERM, 500)
    return (name - term) / 2 < 13 + RING + RING_LINE / 2


def ring(card: Card, box: Box) -> tuple[float, float, float] | None:
    """Middle and outer radius of the ring round the number, for an open piece whose words stand in `box`."""
    if card.shape != "open" or not card.counted:
        return None
    x = box.x + (box.w - NUMBER_ROOM - glyphs.width(card.name, PIECE_NAME, 700)) / 2 if card.words in ("below", "above") else box.x
    return x + 13, box.y + 12, RING + RING_LINE / 2


def rows(card: Card, box: Box) -> list[tuple[str, Box]]:
    """Every line of words of a disc or an open piece with the room it takes, as `words` draws them."""
    out, centred = [], card.words in ("below", "above")
    for y, said, size, weight, _, before in _rows(card):
        wide = glyphs.width(said, size, weight)
        out.append((said, Box(box.x + before + ((box.w - before - wide) / 2 if centred else 0), box.y + y - size * .82, wide, size * 1.02)))
    return out


def words_size(card: Card, number: bool = True) -> tuple[float, float]:
    rows = _rows(card, number)
    return max(before + glyphs.width(words, size, weight) for _, words, size, weight, _, before in rows), rows[-1][0] + 6


# --- drawing -----------------------------------------------------------------
def own_backdrop(card: Card) -> str | None:
    """What lies behind the picture; a disc is never empty, or the lines below would be seen through it."""
    return card.scene.backdrop or (PANEL if card.shape == "round" else None)


def picture(card: Card, t: float, look: Look, key: str, backdrop: str | None = None, nth: int = 0, page: Page = DARK) -> str:
    """The scene inside its own frame; what runs over the frame is cut off."""
    (w, h), clip = card.scene.size, f"{key}-picture"
    if card.shape == "round":
        frame, back = circle(w / 2, h / 2, max(w, h) / 2), circle(w / 2, h / 2, max(w, h) / 2, backdrop) if backdrop else ""
    else:
        soft = 8 * w / card.width if card.shape == "open" and backdrop else 0
        frame, back = f'<rect width="{n(w)}" height="{n(h)}"' + (f' rx="{n(soft)}"' if soft else "") + "/>", rect(0, 0, w, h, backdrop) if backdrop else ""
    drawn = f'<clipPath id="{clip}">{frame}</clipPath><g clip-path="url(#{clip})">{back}{card.scene.at(t, look, key, nth)}</g>'
    return card.scene.painted(drawn, page)


def _telling(card: Card, t: float, key: str, back: str | None, rest: float, nth: int, cover: int, page: Page) -> str:
    """The best moment of the scene, in round `cover`, over the moment `t` of round `nth`: rest 0 shows `t` alone, 1 hides it."""
    look = card.scene.look
    shown = picture(card, t, look, key, back, nth, page) if rest < 1 else ""
    if rest > 0:
        if shown and not back:              # nothing covers what lies below, so it has to fade
            shown = group(shown, opacity=1 - rest)
        shown += group(picture(card, card.scene.still, look, key + "-best", back, cover, page), opacity=rest)
    return shown


def face(card: Card, t: float, key: str, height: float = CARD_H, number: bool = True, rest: float = 0, nth: int = 0, cover: int = 0, page: Page = DARK) -> str:
    """The whole card, fully lit: picture, number, name (with its original term) and one plain line."""
    c, (w, h), room = card.color, card.scene.size, _picture_height(card)
    down = room - PICTURE_H
    tall, number = height > CARD_H + down, number and card.counted
    shown = _telling(card, t, key, card.scene.backdrop, rest, nth, cover, page)
    under = [rect(0, 0, CARD_W, height, PANEL, 6), f'<g transform="translate(2 2) scale({n((CARD_W - 4) / w)} {n((room - 2) / h)})">']
    out = ["</g>", path(f"M1 {n(room)}H{CARD_W - 1}", c, 1, round=False, stroke_opacity=.5),
           rect(0, 0, CARD_W, height, "none", 6, stroke=c, sw=1.5)]
    if number:
        out.append(circle(29, 189 + down, 13, c) + text(29, 195 + down, card.number, 17, CANVAS, 700))
    left = TEXT_X if number else EDGE
    lifted = 4 if tall and card.term else 0
    out.append(text(left, NAME_Y + down - lifted, card.name, NAME_SIZE, INK, 700, "start"))
    if card.term:
        out.append(text(left, TERM_Y + down - 1, card.term, TERM_SIZE, mix(c, INK, .35), 500, "start"))
    if card.line:
        out.append(text(EDGE, LINE_Y + down + (TERM_H if tall else 0), card.line, LINE_SIZE, SUB, 400, "start"))
    return page.paint("".join(under)) + shown + page.paint("".join(out))


def piece(card: Card, t: float, key: str, rest: float = 0, nth: int = 0, cover: int = 0, page: Page = DARK) -> str:
    """The picture of a disc or an open piece, as wide as it is in the diagram."""
    (w, h), (wide, high) = card.scene.size, piece_size(card)
    k = wide / max(w, h) if card.shape == "round" else wide / w
    out = group(_telling(card, t, key, own_backdrop(card), rest, nth, cover, page), (wide - w * k) / 2, (high - h * k) / 2, k)
    return out + (page.paint(circle(wide / 2, wide / 2, wide / 2, stroke=card.color, sw=2.4)) if card.shape == "round" else "")


def words(card: Card, box: Box, number: bool = True, glow: float = 0, page: Page = DARK) -> str:
    """Number, name, term and line of a disc or an open piece, in the room the layout gave them."""
    out, centred = [], card.words in ("below", "above")
    for y, words, size, weight, tint, before in _rows(card, number):
        x = box.x + (box.w - before - glyphs.width(words, size, weight)) / 2 if centred else box.x
        if before and words == card.name:
            out.append(circle(x + 13, box.y + y - 8, 13, card.color) + text(x + 13, box.y + y - 2, card.number, 17, CANVAS, 700))
            if glow > 0:
                out.append(circle(x + 13, box.y + y - 8, RING, stroke=card.color, sw=RING_LINE, stroke_opacity=round(glow, 3)))
        out.append(text(x + before, box.y + y, words, size, tint, weight, "start"))
    return page.paint("".join(out))
