"""Text as outlines taken from the bundled font.

Every output (film, GIF, PNG, SVG) carries text as shapes, so the picture is the
same in a browser, in a slide program and on a machine without Korean fonts.
"""
from __future__ import annotations

import hashlib
import os
import re
import tempfile
from functools import lru_cache
from pathlib import Path
from xml.sax.saxutils import escape, unescape

FONT = Path(__file__).resolve().parents[2] / "assets" / "fonts" / "PretendardVariable.woff2"
TEXT = re.compile(r"<text\b([^>]*)>([^<]*)</text>")
ATTR = re.compile(r'([\w:-]+)="([^"]*)"')


def home() -> Path:
    """Folder for the private environment and the unpacked font."""
    override = os.environ.get("MOTION_DIAGRAM_HOME")
    base = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    return Path(override).expanduser() if override else base / "motion-diagram"


def unpacked_font() -> Path:
    """The bundled woff2 as a TrueType file. Unpacking takes seconds, so it is done once."""
    digest = hashlib.sha256(FONT.read_bytes()).hexdigest()[:12]
    folder = home()
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError:
        folder = Path(tempfile.gettempdir())
    target = folder / f"pretendard-{digest}.ttf"
    if not target.exists():
        from fontTools.ttLib import TTFont
        font = TTFont(FONT, lazy=True)
        font.flavor = None
        handle, pending = tempfile.mkstemp(dir=folder, suffix=".ttf")
        os.close(handle)
        font.save(pending)
        os.replace(pending, target)
    return target


class Face:
    def __init__(self) -> None:
        from fontTools.ttLib import TTFont
        self.font = TTFont(unpacked_font(), lazy=True)
        self.cmap = self.font.getBestCmap()
        self.em = self.font["head"].unitsPerEm
        self.sets: dict[int, object] = {}
        self.pairs = _kerning(self.font)

    def glyphs(self, weight: int):
        if weight not in self.sets:
            self.sets[weight] = self.font.getGlyphSet(location={"wght": weight})
        return self.sets[weight]


@lru_cache(maxsize=1)
def face() -> Face:
    return Face()


def _kerning(font) -> list:
    """Horizontal pair adjustments of the `kern` feature, as lookup callables."""
    if "GPOS" not in font:
        return []
    table = font["GPOS"].table
    wanted = {i for f in table.FeatureList.FeatureRecord if f.FeatureTag == "kern" for i in f.Feature.LookupListIndex}
    return [table.LookupList.Lookup[i].SubTable for i in sorted(wanted)]


@lru_cache(maxsize=4096)
def _kern(left: str, right: str) -> int:
    for tables in face().pairs:
        for table in tables:
            table = getattr(table, "ExtSubTable", table)
            if table.LookupType != 2 or left not in table.Coverage.glyphs:
                continue
            if table.Format == 1:
                records = table.PairSet[table.Coverage.glyphs.index(left)].PairValueRecord
                found = next((r.Value1 for r in records if r.SecondGlyph == right), None)
            else:
                first, second = table.ClassDef1.classDefs.get(left, 0), table.ClassDef2.classDefs.get(right, 0)
                found = table.Class1Record[first].Class2Record[second].Value1
                if not second:
                    continue
            if found is not None:
                return getattr(found, "XAdvance", 0) or 0
    return 0


@lru_cache(maxsize=8192)
def _run(text: str, weight: int) -> tuple[tuple[tuple[str, float], ...], float]:
    """Glyph names with their x position in font units, and the total advance."""
    f = face()
    names, x, out = [f.cmap.get(ord(c)) for c in text], 0.0, []
    glyphs = f.glyphs(weight)
    for i, name in enumerate(names):
        if name is None:
            raise ValueError(f"the bundled font has no glyph for {text[i]!r} in {text!r}; use other characters")
        out.append((name, x))
        x += glyphs[name].width
        if i + 1 < len(names) and names[i + 1] and text[i].isascii() and text[i + 1].isascii():
            x += _kern(name, names[i + 1])
    return tuple(out), x


def width(text: str, size: float, weight: int = 400) -> float:
    return _run(text, int(weight))[1] * size / face().em


@lru_cache(maxsize=4096)
def outline(text: str, size: float, weight: int = 400) -> str:
    """One path for the whole run, starting at x=0 with the baseline at y=0."""
    from fontTools.misc.transform import Transform
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen
    f, scale = face(), size / face().em
    glyphs = f.glyphs(int(weight))
    pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
    for name, x in _run(text, int(weight))[0]:
        glyphs[name].draw(TransformPen(pen, Transform(scale, 0, 0, -scale, x * scale, 0)))
    return pen.getCommands()


def _number(value: str, default: float = 0.0) -> float:
    return float(value) if value else default


def text_boxes(svg: str) -> list[tuple[str, float, float, float, float]]:
    """(text, left, top, right, bottom) of every <text>, before any transform."""
    boxes = []
    for match in TEXT.finditer(svg):
        a = dict(ATTR.findall(match[1]))
        content = unescape(match[2])
        size, weight = _number(a.get("font-size"), 16), int(_number(a.get("font-weight"), 400))
        w = width(content, size, weight)
        x = _number(a.get("x")) - {"middle": w / 2, "end": w}.get(a.get("text-anchor", ""), 0)
        y = _number(a.get("y"))
        boxes.append((content, x, y - size * .84, x + w, y + size * .22))
    return boxes


def to_outlines(svg: str) -> str:
    """Replace every <text> by a path; the words stay in aria-label for screen readers."""
    def replace(match: re.Match) -> str:
        a = dict(ATTR.findall(match[1]))
        content = unescape(match[2])
        if not content.strip():
            return ""
        size, weight = _number(a.pop("font-size", ""), 16), int(_number(a.pop("font-weight", ""), 400))
        x, y, anchor = _number(a.pop("x", "")), _number(a.pop("y", "")), a.pop("text-anchor", "")
        x -= {"middle": .5, "end": 1}.get(anchor, 0) * width(content, size, weight)
        move = f"{a.pop('transform', '')} translate({x:.2f} {y:.2f})".strip()
        rest = "".join(f' {k}="{v}"' for k, v in a.items())
        label = escape(content, {'"': "&quot;"})
        return f'<path aria-label="{label}" transform="{move}"{rest} d="{outline(content, size, weight)}"/>'
    return TEXT.sub(replace, svg)
