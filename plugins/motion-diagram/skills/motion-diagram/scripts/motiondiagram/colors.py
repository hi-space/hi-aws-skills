"""Colour names, the tokens every part of the diagram is drawn with, and the page it stands on."""
from __future__ import annotations

import re

NAMES = {
    "gold": "#d4a574", "sky": "#38bdf8", "violet": "#a78bfa", "mint": "#6ee7b7",
    "rose": "#f87171", "amber": "#fbbf24", "green": "#7cc592", "grey": "#94a3b8",
    "white": "#ffffff", "black": "#000000",
}
CANVAS, PANEL, BAR = "#0a0a0a", "#111111", "#14110e"
INK, SUB, OFF = "#f5f0eb", "#c2b6a6", "#4a4036"
DARK_INK, DARK_SUB = "#1d1a16", "#5b5247"       # the same two on a light background
OWN = frozenset({"#e8c49a", "#b98350", "#6f4a28", "#e2b98a", "#efe8df", "#a99b8b", "#5c5146", "#14100c"})       # skin, cardboard, the body of a robot
_VALUES = re.compile(r'(?<==")(?:#[0-9a-fA-F]{6}|#[0-9a-fA-F]{3}|white|black)(?=")')


def color(value: str) -> str:
    """Return a six-digit hex colour for a palette name or a hex value."""
    text = str(value).strip().lower()
    if text in NAMES:
        return NAMES[text]
    if re.fullmatch(r"#[0-9a-f]{3}", text):
        return "#" + "".join(c * 2 for c in text[1:])
    if re.fullmatch(r"#[0-9a-f]{6}", text):
        return text
    raise ValueError(f"unknown colour {value!r}; use {', '.join(NAMES)} or #rrggbb")


def rgb(value: str) -> tuple[int, int, int]:
    text = color(value)
    return int(text[1:3], 16), int(text[3:5], 16), int(text[5:7], 16)


def mix(under: str, over: str, amount: float) -> str:
    """Blend `over` onto `under`; amount 0 keeps `under`, 1 gives `over`."""
    a, b = rgb(under), rgb(over)
    return "#" + "".join(f"{round(x + (y - x) * amount):02x}" for x, y in zip(a, b))


def _linear(value: str) -> list[float]:
    return [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in (c / 255 for c in rgb(value))]


def _luminance(value: str) -> float:
    return sum(v * w for v, w in zip(_linear(value), (.2126, .7152, .0722)))


def is_light(value: str) -> bool:
    return _luminance(value) > .32


def contrast(one: str, two: str) -> float:
    """1 for equal colours up to 21 for black on white; small words need 4.5."""
    low, high = sorted((_luminance(one), _luminance(two)))
    return (high + .05) / (low + .05)


# --- the page ----------------------------------------------------------------
def _oklab(value: str) -> tuple[float, float, float]:
    """Lightness as the eye sees it, and two numbers for the hue. Equal steps look equal."""
    r, g, b = _linear(value)
    l, m, s = ((x * r + y * g + z * b) ** (1 / 3) for x, y, z in (
        (.4122214708, .5363325363, .0514459929), (.2119034982, .6806995451, .1073969566), (.0883024619, .2817188376, .6299787005)))
    return (.2104542553 * l + .7936177850 * m - .0040720468 * s, 1.9779984951 * l - 2.4285922050 * m + .4505937099 * s,
            .0259040371 * l + .7827717662 * m - .8086757660 * s)


def _hex(lightness: float, a: float, b: float) -> str:
    """Back to a hex colour; one a screen cannot show becomes less colourful until it can."""
    for k in range(26):
        u, v = a * (1 - k / 25), b * (1 - k / 25)
        l, m, s = ((lightness + x * u + y * v) ** 3 for x, y in ((.3963377774, .2158037573), (-.1055613458, -.0638541728), (-.0894841775, -1.2914855480)))
        out = [4.0767416621 * l - 3.3077115913 * m + .2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - .3413193965 * s,
               -.0041960863 * l - .7034186147 * m + 1.7076147010 * s]
        if all(-.002 <= c <= 1.002 for c in out):
            break
    return "#" + "".join(f"{round(255 * (12.92 * c if c <= .0031308 else 1.055 * c ** (1 / 2.4) - .055)):02x}" for c in (min(1, max(0, c)) for c in out))


def _between(x: float) -> float:
    return min(1.0, max(0.0, x))


class Page:
    """The colour everything stands on, "dark", "light" or any other, and what it does to the colours of the drawing.

    Everything is drawn in the colours of the dark page. `paint` turns them in the finished
    SVG text. On another dark page only the dark fills move toward its colour. On a light
    page dark fills become pale tints, and bright lines and words become deep ones, each in
    its own hue. Things that have a colour of their own keep it.
    """

    def __init__(self, value: str = "dark") -> None:
        self.canvas = {"dark": CANVAS, "light": "#ffffff"}.get(str(value).strip().lower()) or color(value)
        self._here, self._there = _oklab(CANVAS), _oklab(self.canvas)
        self.light = self._there[0] > .6
        self._turned = {CANVAS: self.canvas, **({PANEL: mix(self.canvas, "#ffffff", .7)} if self.light else {})}
        if contrast(self.turn(SUB), self.canvas) < 4.5:
            raise ValueError(f"{self.canvas} is neither light nor dark enough; words on it would be hard to read")

    def __eq__(self, other) -> bool:
        return isinstance(other, Page) and self.canvas == other.canvas

    def __hash__(self) -> int:
        return hash(self.canvas)

    def turn(self, value: str) -> str:
        """What a colour of the dark page becomes here."""
        value = color(value)
        if self.canvas == CANVAS or value in OWN:
            return value
        if value not in self._turned:
            self._turned[value] = self._work_out(value)
        return self._turned[value]

    def _work_out(self, value: str) -> str:
        (dark, da, db), (page, pa, pb), (light, a, b) = self._here, self._there, _oklab(value)
        fill = _between((.5 - light) / .3)              # 1 for the dark fills behind things, 0 for lines, signs and words
        if not self.light:
            return _hex(light + (page - dark) * fill, a + (pa - da) * fill, b + (pb - db) * fill)
        turned = page - (light - dark) * .92 * page
        strong = _between(((a * a + b * b) ** .5 - .03) / .06) if light > .45 else 0        # a strong colour keeps its strength instead of going nearly black
        deep = turned + (.55 - turned) * strong
        return _hex(deep, a * (1 + .5 * fill) + pa * fill, b * (1 + .5 * fill) + pb * fill)

    def paint(self, svg: str) -> str:
        """The same drawing in the colours of this page."""
        return svg if self.canvas == CANVAS else _VALUES.sub(lambda found: self.turn(found[0]), svg)


DARK = Page()
