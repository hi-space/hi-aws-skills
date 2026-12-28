#!/usr/bin/env python3
"""
PPT Master - Custom Icon Drawing (fork addition)

Turn shape descriptions written by the main agent into project-local icons that
match the deck's icon library, for concepts the bundled libraries do not cover.
Reads `<project>/icons/custom/icons.json`, checks it, writes one
`<project>/icons/custom/<name>.svg` per icon and a preview sheet that shows the
new icons beside the library icons the deck already uses.

Usage:
    python3 scripts/icon_draw.py <project_path> [--check]

Options:
    --check     Validate only; write nothing.

Dependencies:
    skia-pathops (geometry), cairosvg (PNG preview; without it only the SVG
    preview is written).

See references/custom-icons.md. The drawing rules and the tone-instead-of-colour
source format follow sergiobanhos/generate-icons (MIT).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape, quoteattr

from console_encoding import configure_utf8_stdio
from icon_sync import _GLOBAL_ICONS_DIR, search_icons
from svg_finalize.embed_icons import extract_paths_from_icon, generate_icon_group
from svg_to_pptx import shape_boolean
from svg_to_pptx.drawingml.paths import normalize_path_commands, parse_svg_path, svg_path_to_absolute

configure_utf8_stdio()


@dataclass(frozen=True)
class Family:
    """Construction rules that make a drawing sit beside one bundled library."""

    grid: int
    margin: float  # nothing, stroke included, may come closer to the edge
    stroke: float  # 0 for filled families
    min_bar: float = 0
    duotone: bool = False


FAMILIES = {
    "tabler-outline": Family(grid=24, margin=2, stroke=2),
    "tabler-filled": Family(grid=24, margin=2, stroke=0, min_bar=1.8),
    "chunk-filled": Family(grid=16, margin=0, stroke=0, min_bar=1.8),
    # Phosphor's 16-unit line on its 256 grid is 1.5 units on a 24 grid.
    "phosphor-duotone": Family(grid=24, margin=1.5, stroke=1.5, duotone=True),
}
SHAPES = {
    "path": ("d",),
    "rect": ("x", "y", "width", "height"),
    "circle": ("cx", "cy", "r"),
    "ellipse": ("cx", "cy", "rx", "ry"),
    "line": ("x1", "y1", "x2", "y2"),
    "polyline": ("points",),
    "polygon": ("points",),
}
OPTIONAL_GEOMETRY = {"rect": ("rx", "ry")}
MODIFIERS = {"solid", "back", "bar", "cut"}
NAME_RE = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
AWS_NAME_RE = re.compile(r"(?:aws|amazon)(?:-|$)")
MAX_SHAPES = 6
TOLERANCE = 0.06
MIN_OPENING = 1.5
PREVIEW_SIZES = (96, 48, 24, 16)


def _geometry(shape: dict[str, Any]) -> dict[str, str]:
    kind = shape["type"]
    names = (*SHAPES[kind], *OPTIONAL_GEOMETRY.get(kind, ()))
    return {name: str(shape[name]) for name in names if name in shape}


def _to_path(shape: dict[str, Any], stroke: float, pathops: Any) -> Any:
    """Return the painted area of one shape, expanding its line when stroked."""
    kind, data = shape["type"], None
    if kind == "path":
        data = shape["d"]
    elif kind == "line":
        data = f"M {shape['x1']} {shape['y1']} L {shape['x2']} {shape['y2']}"
    elif kind in ("polyline", "polygon"):
        data = f"M {shape['points']}" + (" Z" if kind == "polygon" else "")
    if data is None:
        commands = shape_boolean._shape_commands(ET.Element(kind, _geometry(shape)))
    else:
        # The Boolean helpers reject open contours; a line icon is made of them.
        commands = svg_path_to_absolute(parse_svg_path(data))
    commands = normalize_path_commands(commands)
    path = shape_boolean._commands_to_pathops(commands, pathops)
    if stroke:
        path.stroke(stroke, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
        path.convertConicsToQuads(0.01)
        path = shape_boolean._simplify_path(path, pathops)
    return path


def _merge_filled(paths: list[tuple[Any, bool]], pathops: Any) -> Any:
    """Paint shapes in order; a cut shape removes what is already there."""
    result = pathops.Path()
    for path, is_cut in paths:
        operation = pathops.PathOp.DIFFERENCE if is_cut else pathops.PathOp.UNION
        result = pathops.op(result, path, operation, fix_winding=True)
    return result


def _check_shape(shape: Any, family: Family) -> list[str]:
    if not isinstance(shape, dict):
        return ["must be an object"]
    kind = shape.get("type")
    if kind not in SHAPES:
        return [f"unknown type {kind!r}; use one of {', '.join(SHAPES)}"]
    errors = []
    missing = [name for name in SHAPES[kind] if name not in shape]
    if missing:
        errors.append(f"{kind} needs {', '.join(missing)}")
    allowed = {"type", *SHAPES[kind], *OPTIONAL_GEOMETRY.get(kind, ()), *MODIFIERS}
    extra = sorted(set(shape) - allowed)
    if extra:
        errors.append(f"unsupported keys {', '.join(extra)} (colour is set on the slide, not here)")
    if family.stroke:
        if "bar" in shape or "cut" in shape:
            errors.append("bar and cut belong to filled families")
        if shape.get("back") and not family.duotone:
            errors.append("back belongs to phosphor-duotone")
    else:
        if shape.get("solid") or shape.get("back"):
            errors.append("solid and back belong to line families")
        bar = shape.get("bar")
        if bar is not None and (
            isinstance(bar, bool) or not isinstance(bar, (int, float)) or bar < family.min_bar
        ):
            errors.append(f"bar must be a number of at least {family.min_bar}")
        if kind in ("line", "polyline") and bar is None:
            errors.append(f"{kind} has no area in a filled family; give it a bar width")
    return errors


def _closed_opening(shape: dict[str, Any], stroke: float) -> bool:
    """Whether an outlined box or circle is so small that its line fills it."""
    if shape.get("solid") or shape.get("back"):
        return False
    sizes = {
        "rect": ("width", "height"), "circle": ("r", "r"), "ellipse": ("rx", "ry"),
    }.get(shape["type"])
    if sizes is None:
        return False
    scale = 1 if shape["type"] == "rect" else 2
    return min(float(shape[name]) for name in sizes) * scale - stroke < MIN_OPENING


def _render_icon(icon: dict[str, Any], family: Family, pathops: Any) -> tuple[str, list[str]]:
    """Return (svg, errors) for one icon whose shapes passed the schema check."""
    errors: list[str] = []
    painted: list[tuple[Any, bool]] = []
    elements: list[str] = []
    low, high = family.margin - TOLERANCE, family.grid - family.margin + TOLERANCE
    for index, shape in enumerate(icon["shapes"]):
        filled = bool(shape.get("solid") or shape.get("back"))
        stroke = shape.get("bar", 0) if not family.stroke else (0 if filled else family.stroke)
        try:
            path = _to_path(shape, stroke, pathops)
            bounds = path.bounds
        except (ValueError, TypeError, RuntimeError, ArithmeticError, pathops.PathOpsError) as exc:
            errors.append(f"shape {index}: cannot read geometry ({exc})")
            continue
        if not shape.get("cut") and (min(bounds[:2]) < low or max(bounds[2:]) > high):
            box = ", ".join(f"{value:.2f}" for value in bounds)
            errors.append(
                f"shape {index}: painted area ({box}) leaves the live area "
                f"{family.margin:g}..{family.grid - family.margin:g}, line width included"
            )
        painted.append((path, bool(shape.get("cut"))))
        if family.stroke:
            paint = ""
            if filled:
                paint = ' fill="currentColor" stroke="none"'
                if shape.get("back"):
                    paint += ' opacity="0.2"'
            attrs = "".join(f" {k}={quoteattr(v)}" for k, v in _geometry(shape).items())
            elements.append(f"  <{shape['type']}{attrs}{paint} />")
    if errors:
        return "", errors
    if family.stroke:
        paint = (
            f'fill="none" stroke="currentColor" stroke-width="{family.stroke:g}" '
            'stroke-linecap="round" stroke-linejoin="round"'
        )
    else:
        merged = _merge_filled(painted, pathops)
        data = shape_boolean._pathops_to_svg_path(merged, pathops)
        if not data:
            return "", ["the cuts remove the whole icon"]
        elements = [f'  <path d="{data}" />']
        paint = 'fill="currentColor"'
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{family.grid}" height="{family.grid}" '
        f'viewBox="0 0 {family.grid} {family.grid}" {paint}>\n'
        f"  <title>{escape(icon['label'])}</title>\n" + "\n".join(elements) + "\n</svg>\n"
    )
    return svg, []


def build_icons(source: Any) -> tuple[dict[str, str], list[str], list[str]]:
    """Return ({name: svg}, errors, warnings) for a parsed icons.json."""
    if not isinstance(source, dict) or source.get("family") not in FAMILIES:
        return {}, [f"family must be one of {', '.join(FAMILIES)}"], []
    icons = source.get("icons")
    if not isinstance(icons, list) or not icons:
        return {}, ["icons must be a non-empty list"], []
    library = source["family"]
    family = FAMILIES[library]
    pathops = shape_boolean._load_pathops()
    built: dict[str, str] = {}
    errors: list[str] = []
    warnings: list[str] = []
    seen: set[str] = set()
    for position, icon in enumerate(icons):
        if not isinstance(icon, dict):
            errors.append(f"icon {position}: must be an object")
            continue
        name = icon.get("name")
        problems: list[str] = []
        if not isinstance(name, str) or not NAME_RE.fullmatch(name):
            problems.append("name must be kebab-case, starting with a letter")
        elif name in seen:
            problems.append("duplicate name")
        elif AWS_NAME_RE.match(name):
            problems.append("AWS marks are never drawn; use the official aws/ icon")
        elif (_GLOBAL_ICONS_DIR / library / f"{name}.svg").is_file():
            problems.append(f"already bundled; sync {library}/{name} instead")
        elif (_GLOBAL_ICONS_DIR / "simple-icons" / f"{name}.svg").is_file():
            warnings.append(f"{name}: same name as a brand mark in simple-icons; never redraw a logo")
        seen.add(str(name))
        if not isinstance(icon.get("label"), str) or not icon["label"].strip():
            problems.append("label is required")
        terms = icon.get("searched")
        if not isinstance(terms, list) or not terms or not all(
            isinstance(term, str) and term.strip() for term in terms
        ):
            problems.append("searched must list the English words tried in icon_sync.py search")
        else:
            hits = {hit for term in terms for hit, _ in search_icons([term], library=library, limit=5)}
            if hits:
                warnings.append(f"{name}: the library already offers {', '.join(sorted(hits))}; draw only if none fits")
        shapes = icon.get("shapes")
        if not isinstance(shapes, list) or not shapes:
            problems.append("shapes must be a non-empty list")
        else:
            for index, shape in enumerate(shapes):
                problems += [f"shape {index}: {text}" for text in _check_shape(shape, family)]
            if len(shapes) > MAX_SHAPES:
                warnings.append(f"{name}: {len(shapes)} shapes; more than {MAX_SHAPES} usually blurs at small sizes")
        if not problems:
            svg, problems = _render_icon(icon, family, pathops)
            built[name] = svg
            if family.stroke and not problems:
                warnings += [
                    f"{name}: shape {index}: the line closes the opening; enlarge it or set solid"
                    for index, shape in enumerate(shapes) if _closed_opening(shape, family.stroke)
                ]
        errors += [f"{name or f'icon {position}'}: {text}" for text in problems]
    return built, errors, warnings


def _placed(path: Path, x: float, y: float, size: float, color: str, stroke: float) -> str:
    """Place an icon through the real embedder, so the preview is what exports."""
    elements, style, base = extract_paths_from_icon(path, color)
    attrs: dict[str, str | float] = {
        "icon": path.stem, "x": x, "y": y, "width": size, "height": size, "fill": color,
    }
    if stroke:
        attrs["stroke-width"] = f"{stroke:g}"
    return generate_icon_group(attrs, elements, style, base)


def render_preview(icon_paths: list[Path], neighbours: list[Path], library: str) -> str:
    """Draw new icons at four sizes, light and dark, above their library neighbours."""
    stroke = FAMILIES[library].stroke
    row, left = 120, 200
    width = 800
    neighbour_top = 30 + row * len(icon_paths)
    height = neighbour_top + (110 if neighbours else 0)
    ink, light = "#232F3E", "#FFFFFF"
    font = 'font-family="sans-serif" font-size="13"'
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        f'<rect width="{width}" height="{height}" fill="{light}"/>',
        f'<rect x="500" width="300" height="{neighbour_top - 10}" fill="{ink}"/>',
    ]
    for index, path in enumerate(icon_paths):
        middle = 20 + row * index + row / 2
        parts.append(f'<text x="16" y="{middle + 4}" {font} fill="{ink}">{escape(path.stem)}</text>')
        for start, color in ((left, ink), (520, light)):
            x = start
            for size in PREVIEW_SIZES:
                parts.append(_placed(path, x, middle - size / 2, size, color, stroke))
                x += size + 24
    if neighbours:
        parts.append(f'<text x="16" y="{neighbour_top + 52}" {font} fill="{ink}">{escape(library)}</text>')
        # The library ships Phosphor as filled outlines, so no line width applies.
        library_stroke = stroke if library == "tabler-outline" else 0
        for index, path in enumerate(neighbours):
            parts.append(_placed(path, left + index * 72, neighbour_top + 24, 48, ink, library_stroke))
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def _neighbours(project: Path, library: str) -> list[Path]:
    chosen = sorted((project / "icons" / library).glob("*.svg"))[:8]
    if chosen:
        return chosen
    defaults = ("home", "house", "user", "clock", "calendar", "lock", "bell")
    candidates = (_GLOBAL_ICONS_DIR / library / f"{name}.svg" for name in defaults)
    return [path for path in candidates if path.is_file()]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build project-local icons from icons/custom/icons.json.")
    parser.add_argument("project_path", type=Path)
    parser.add_argument("--check", action="store_true", help="validate only; write nothing")
    args = parser.parse_args(argv)
    custom = args.project_path / "icons" / "custom"
    source_path = custom / "icons.json"
    try:
        source = json.loads(source_path.read_text(encoding="utf-8"))
        built, errors, warnings = build_icons(source)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"[ERROR] {source_path}: {exc}", file=sys.stderr)
        return 1
    for text in warnings:
        print(f"[WARN] {text}", file=sys.stderr)
    for text in errors:
        print(f"[ERROR] {text}", file=sys.stderr)
    if errors:
        print("Nothing written. Fix icons.json and run again.", file=sys.stderr)
        return 1
    if args.check:
        print(f"[OK] {len(built)} icon(s) valid")
        return 0

    paths = []
    for name, svg in built.items():
        path = custom / f"{name}.svg"
        path.write_text(svg, encoding="utf-8")
        paths.append(path)
    library = source["family"]
    stroke = FAMILIES[library].stroke
    stroke_attr = f' stroke-width="{stroke:g}"' if stroke else ""
    for name in built:
        print(f'<use data-icon="custom/{name}" x="" y="" width="48" height="48" fill="#HEX"{stroke_attr}/>')

    preview = args.project_path / "analysis" / "custom_icons_preview.svg"
    preview.parent.mkdir(exist_ok=True)
    preview.write_text(render_preview(paths, _neighbours(args.project_path, library), library), encoding="utf-8")
    try:
        import cairosvg
    except (ImportError, OSError):
        print(f"[OK] {len(paths)} icon(s). cairosvg is not available; open {preview} in a browser", file=sys.stderr)
        return 0
    png = preview.with_suffix(".png")
    cairosvg.svg2png(url=str(preview), write_to=str(png), scale=2)
    print(f"[OK] {len(paths)} icon(s). Look at {png} before using them", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
