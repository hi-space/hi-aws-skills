"""A scene is a small looping picture: a function of time that returns SVG text."""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Callable

from .colors import CANVAS, DARK_INK, DARK_SUB, INK, SUB, Page, color, is_light

FADE_IN, FADE_OUT = .35, .45
STAGE = (320, 160)


@dataclass(frozen=True)
class Scene:
    draw: Callable
    seconds: float          # length of one loop
    still: float            # the moment that explains the card best when nothing moves
    backdrop: str | None    # colour behind the picture; None: whatever it stands on
    returns: str = "loops"  # "loops": the last moment already equals the first; "fades": the engine fades it out and in
    name: str = "scene"
    size: tuple = STAGE     # width and height of the stage it is drawn on
    keep: bool = False      # True: a light page does not turn its colours

    @property
    def look(self) -> "Look":
        """The words and colours it is drawn with in the diagram."""
        return Look(self.backdrop or CANVAS)

    @property
    def turns(self) -> bool:
        """Do its colours follow the page? A picture that brings a light backdrop, or is to be kept, stays as it was drawn."""
        return not (self.keep or self.backdrop and is_light(self.backdrop))

    def painted(self, svg: str, page: Page) -> str:
        return page.paint(svg) if self.turns else svg

    def at(self, t: float, look: "Look", key: str, nth: int = 0) -> str:
        """The picture at `t` seconds, without its backdrop. `nth` counts how often the film has told the card before."""
        c = Context(t % self.seconds, self.seconds, look, key, nth, self.size)
        drawn = self.draw(c)
        stage, actors, front = (*drawn, "")[:3] if isinstance(drawn, tuple) else ("", drawn, "")
        if self.returns == "fades":
            shown = min(c.t / FADE_IN, (self.seconds - c.t) / FADE_OUT, 1.0)
            shown = shown * shown * (3 - 2 * shown)
            actors = f'<g opacity="{shown:.3f}">{actors}</g>'
        return stage + actors + front

    def but(self, **changes) -> "Scene":
        """The same scene with another length, still moment, backdrop or stage."""
        return replace(self, **changes)


def scene(seconds: float, still: float | None = None, backdrop: str | None = "#101418", returns: str = "loops", size: tuple = STAGE, keep: bool = False):
    """Turn a drawing function into a scene.

    @scene(seconds=4, still=3, backdrop=SIM)
    def patrol(c):
        return grid_floor(126) + robot(...)

    Return one string, or (what stays, what acts), or (what stays, what acts, what
    stays in front). With returns="fades" only what acts fades out at the end and in
    again at the start.
    """
    def wrap(draw):
        length = float(seconds)
        moment = length / 2 if still is None else float(still)
        if length <= 0 or not 0 <= moment < length:
            raise ValueError(f"scene {draw.__name__}: seconds must be positive and still must lie inside the loop")
        if returns not in ("loops", "fades"):
            raise ValueError(f'scene {draw.__name__}: returns must be "loops" or "fades"')
        if returns == "fades" and not FADE_IN <= moment <= length - FADE_OUT:
            raise ValueError(f"scene {draw.__name__}: still={moment:g} falls inside the fade; keep it between {FADE_IN} and {length - FADE_OUT:g}")
        if len(size) != 2 or min(size) <= 0:
            raise ValueError(f"scene {draw.__name__}: size must be (width, height)")
        return Scene(draw, length, moment, color(backdrop) if backdrop else None, returns, draw.__name__, tuple(size), keep)
    return wrap


@dataclass(frozen=True)
class Look:
    """How the picture is presented: tokens follow the background, words can be left out."""
    background: str = CANVAS
    words: bool = True

    @property
    def ink(self) -> str:
        return DARK_INK if is_light(self.background) else INK

    @property
    def sub(self) -> str:
        return DARK_SUB if is_light(self.background) else SUB


class Context:
    """What a scene function receives as `c`."""

    def __init__(self, t: float, seconds: float, look: Look, key: str, nth: int = 0, size: tuple = STAGE) -> None:
        self.t = t                      # seconds since the loop started
        self.u = t / seconds            # the same as a fraction, 0 to 1
        self.round = nth                # 0 the first time the film tells this card, 1 when a later step goes back to it, then 2 and so on
        self.seconds = seconds
        self.words = look.words         # False: draw signs instead of words
        self.ink, self.sub, self.background = look.ink, look.sub, look.background
        self.key = key
        self.w, self.h = size           # the stage it draws on

    def id(self, name: str) -> str:
        """A name for a clip path or gradient that no other card uses."""
        return f"{self.key}-{name}"

    def turn(self, rounds: int = 1, shift: float = 0.0) -> float:
        """0 to 1, `rounds` whole times per loop, so it always closes cleanly."""
        return (self.u * int(rounds) + shift) % 1

    def wave(self, rounds: int = 1, shift: float = 0.0) -> float:
        """A soft pulse between 0 and 1, `rounds` whole times per loop."""
        return .5 + .5 * math.sin(2 * math.pi * (self.u * int(rounds) + shift))

    def swing(self, rounds: int = 1, shift: float = 0.0) -> float:
        """Back and forth between -1 and 1, `rounds` whole times per loop."""
        return math.sin(2 * math.pi * (self.u * int(rounds) + shift))
