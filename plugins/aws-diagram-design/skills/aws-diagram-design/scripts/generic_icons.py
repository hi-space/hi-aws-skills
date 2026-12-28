#!/usr/bin/env python3
"""Generic (non-AWS) line icons: look one up, or draw one the catalogue lacks.

    python3 generic_icons.py search mail envelope          # names in the catalogue and in Tabler outline
    python3 generic_icons.py svg mail                      # paste-ready 24x24 snippet, currentColor, 1.5px line
    python3 generic_icons.py svg robot-gripper --file custom-icons.json
    python3 generic_icons.py draw custom-icons.json        # check drawn icons and render a preview PNG

Lookup order: references/primitive-icons.md, then drawn icons, then assets/tabler-outline.json.gz.
Format and drawing rules: references/custom-icons.md. AWS services never come from here; use the official icons.
Standard library only (the preview PNG uses finalize.py's Playwright Chromium).

path_points() and arc_points() are from sergiobanhos/generate-icons, MIT License, Copyright (c) 2026 Sergio Banhos.
"""
from __future__ import annotations

import argparse
import functools
import gzip
import html
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import finalize  # noqa: E402

SKILL = Path(__file__).resolve().parents[1]
CATALOGUE = SKILL / "references/primitive-icons.md"
TABLER = SKILL / "assets/tabler-outline.json.gz"

LINE = 1.5
LOW, HIGH, TOL = 2.0, 22.0, 0.06  # painted area, line width included
MIN_OPENING = 1.5
MAX_SHAPES = 6
SVG_OPEN = (f'<svg aria-hidden="true" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="{LINE}" stroke-linecap="round" stroke-linejoin="round">')
SHAPES = {
    "path": ("d",),
    "rect": ("x", "y", "width", "height"),
    "circle": ("cx", "cy", "r"),
    "ellipse": ("cx", "cy", "rx", "ry"),
    "line": ("x1", "y1", "x2", "y2"),
    "polyline": ("points",),
    "polygon": ("points",),
}
NAME_RE = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
AWS_NAME_RE = re.compile(r"(?:aws|amazon)(?:-|$)")
NUM_RE = re.compile(r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?")
CMD_RE = re.compile(r"[MmLlHhVvCcSsQqTtAaZz]|" + NUM_RE.pattern)
ARGC = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7, "Z": 0}


# ---- lookup -----------------------------------------------------------------------------------

@functools.lru_cache(maxsize=None)
def catalogue() -> dict[str, str]:
    text = CATALOGUE.read_text(encoding="utf-8")
    return {m[1]: m[2] for m in re.finditer(r"^### (\S+)\n.*?```svg\n(.*?)\n```", text, flags=re.S | re.M)}


@functools.lru_cache(maxsize=None)
def tabler() -> dict[str, list[str]]:
    return json.loads(gzip.decompress(TABLER.read_bytes()))


def lookup(name: str, drawn: dict[str, str] | None = None) -> str:
    """Full <svg> snippet for a generic icon name; KeyError when no source has it."""
    if name in catalogue():
        return catalogue()[name]
    if drawn and name in drawn:
        return drawn[name]
    if name in tabler():
        return f"{SVG_OPEN}{tabler()[name][1]}</svg>"
    raise KeyError(f"unknown generic icon '{name}'. Try `python3 {Path(__file__).name} search <word>`; "
                   "if nothing fits, draw it (references/custom-icons.md)")


def search(words: list[str], limit: int = 12) -> list[str]:
    """Names matching every word: catalogue first, then Tabler by name, then by tag."""
    words = [w for word in words for w in re.split(r"[\s,_-]+", word.lower()) if w]
    if not words:
        return []
    ranked = [(0, len(name), name) for name in catalogue() if all(w in name for w in words)]
    for name, (tags, _) in tabler().items():
        if name in catalogue():
            continue
        parts = name.split("-")
        tag_list = [tag.strip().strip("\"'").lower() for tag in tags.split(",")]
        if all(w in parts for w in words):
            ranked.append((1, len(name), name))
        elif all(w in name or w in tag_list for w in words):
            ranked.append((2, len(name), name))
    return [name for _, _, name in sorted(ranked)[:limit]]


# ---- geometry (ported, see module docstring) ----------------------------------------------------

def path_points(d, steps=24):
    """Sample a path's outline (curves and arcs included) into points."""
    toks = CMD_RE.findall(d)
    pts, i = [], 0
    x = y = sx = sy = 0.0
    cmd = None
    last_ctrl = None
    prev = None
    while i < len(toks):
        t = toks[i]
        if re.match(r"[A-Za-z]", t):
            cmd = t
            i += 1
            if cmd in "Zz":
                x, y = sx, sy
                pts.append((x, y))
                prev, last_ctrl = "Z", None
                continue
        elif cmd is None:
            raise ValueError("path data must start with a command")
        up = cmd.upper()
        n = ARGC[up]
        # the 4th/5th arc args are flags that may be glued: "a1 1 0 01 2 2"
        args = []
        while len(args) < n:
            if i >= len(toks):
                raise ValueError("path data ends in the middle of %s" % cmd)
            tok = toks[i]
            if re.match(r"[A-Za-z]", tok):
                raise ValueError("not enough numbers for %s" % cmd)
            if up == "A" and len(args) in (3, 4) and len(tok) > 1 and tok[0] in "01" and not tok.startswith(("0.", "1.")):
                args.append(float(tok[0]))
                toks[i] = tok[1:]
                continue
            args.append(float(tok))
            i += 1
        rel = cmd.islower()
        ox, oy = (x, y) if rel else (0.0, 0.0)
        if up == "M":
            x, y = ox + args[0], oy + args[1]
            sx, sy = x, y
            pts.append((x, y))
            cmd = "l" if rel else "L"
            last_ctrl = None
        elif up == "L":
            x, y = ox + args[0], oy + args[1]
            pts.append((x, y))
            last_ctrl = None
        elif up == "H":
            x = (x if rel else 0) + args[0]
            pts.append((x, y))
            last_ctrl = None
        elif up == "V":
            y = (y if rel else 0) + args[0]
            pts.append((x, y))
            last_ctrl = None
        elif up in "CS":
            if up == "C":
                c1 = (ox + args[0], oy + args[1])
                c2 = (ox + args[2], oy + args[3])
                e = (ox + args[4], oy + args[5])
            else:
                c1 = (2 * x - last_ctrl[0], 2 * y - last_ctrl[1]) if prev in ("C", "S") and last_ctrl else (x, y)
                c2 = (ox + args[0], oy + args[1])
                e = (ox + args[2], oy + args[3])
            for k in range(1, steps + 1):
                tt = k / steps
                mt = 1 - tt
                pts.append((mt ** 3 * x + 3 * mt * mt * tt * c1[0] + 3 * mt * tt * tt * c2[0] + tt ** 3 * e[0],
                            mt ** 3 * y + 3 * mt * mt * tt * c1[1] + 3 * mt * tt * tt * c2[1] + tt ** 3 * e[1]))
            last_ctrl = c2
            x, y = e
        elif up in "QT":
            if up == "Q":
                c = (ox + args[0], oy + args[1])
                e = (ox + args[2], oy + args[3])
            else:
                c = (2 * x - last_ctrl[0], 2 * y - last_ctrl[1]) if prev in ("Q", "T") and last_ctrl else (x, y)
                e = (ox + args[0], oy + args[1])
            for k in range(1, steps + 1):
                tt = k / steps
                mt = 1 - tt
                pts.append((mt * mt * x + 2 * mt * tt * c[0] + tt * tt * e[0], mt * mt * y + 2 * mt * tt * c[1] + tt * tt * e[1]))
            last_ctrl = c
            x, y = e
        elif up == "A":
            rx, ry, rot, large, sweep = args[0], args[1], args[2], int(args[3]), int(args[4])
            ex, ey = ox + args[5], oy + args[6]
            pts += arc_points(x, y, rx, ry, rot, large, sweep, ex, ey, steps)
            x, y = ex, ey
            last_ctrl = None
        prev = up
    return pts


def arc_points(x1, y1, rx, ry, rot, large, sweep, x2, y2, steps):
    if rx == 0 or ry == 0 or (x1 == x2 and y1 == y2):
        return [(x2, y2)]
    rx, ry = abs(rx), abs(ry)
    phi = math.radians(rot)
    cp, sp = math.cos(phi), math.sin(phi)
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    x1p, y1p = cp * dx + sp * dy, -sp * dx + cp * dy
    lam = (x1p ** 2) / (rx ** 2) + (y1p ** 2) / (ry ** 2)
    if lam > 1:
        rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
    num = rx * rx * ry * ry - rx * rx * y1p * y1p - ry * ry * x1p * x1p
    den = rx * rx * y1p * y1p + ry * ry * x1p * x1p
    co = math.sqrt(max(0, num / den)) if den else 0
    if large == sweep:
        co = -co
    cxp, cyp = co * rx * y1p / ry, -co * ry * x1p / rx
    cx = cp * cxp - sp * cyp + (x1 + x2) / 2
    cy = sp * cxp + cp * cyp + (y1 + y2) / 2

    def ang(ux, uy, vx, vy):
        a = math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)
        return a

    t1 = ang(1, 0, (x1p - cxp) / rx, (y1p - cyp) / ry)
    dt = ang((x1p - cxp) / rx, (y1p - cyp) / ry, (-x1p - cxp) / rx, (-y1p - cyp) / ry)
    if not sweep and dt > 0:
        dt -= 2 * math.pi
    elif sweep and dt < 0:
        dt += 2 * math.pi
    out = []
    for k in range(1, steps + 1):
        t = t1 + dt * k / steps
        out.append((cx + rx * math.cos(t) * cp - ry * math.sin(t) * sp, cy + rx * math.cos(t) * sp + ry * math.sin(t) * cp))
    return out


def painted_box(shape: dict) -> tuple[float, float, float, float]:
    """Bounds of what the shape paints, line width included."""
    kind = shape["type"]
    v = {k: float(shape[k]) for k in SHAPES[kind] if k not in ("d", "points")}
    if kind == "rect":
        box = (v["x"], v["y"], v["x"] + v["width"], v["y"] + v["height"])
    elif kind in ("circle", "ellipse"):
        rx, ry = (v["r"], v["r"]) if kind == "circle" else (v["rx"], v["ry"])
        box = (v["cx"] - rx, v["cy"] - ry, v["cx"] + rx, v["cy"] + ry)
    else:
        if kind == "line":
            points = [(v["x1"], v["y1"]), (v["x2"], v["y2"])]
        elif kind == "path":
            points = path_points(shape["d"])
        else:
            numbers = [float(n) for n in NUM_RE.findall(shape["points"])]
            points = list(zip(numbers[0::2], numbers[1::2]))
        if len(points) < 2:
            raise ValueError("needs at least two points")
        xs, ys = zip(*points)
        box = (min(xs), min(ys), max(xs), max(ys))
    half = 0 if shape.get("solid") else LINE / 2
    return box[0] - half, box[1] - half, box[2] + half, box[3] + half


# ---- drawn icons --------------------------------------------------------------------------------

def _shape_problems(shape: object) -> list[str]:
    if not isinstance(shape, dict) or shape.get("type") not in SHAPES:
        return [f"type must be one of {', '.join(SHAPES)}"]
    kind = shape["type"]
    missing = [k for k in SHAPES[kind] if k not in shape]
    if missing:
        return [f"{kind} needs {', '.join(missing)}"]
    allowed = {"type", "solid", *SHAPES[kind], *(("rx", "ry") if kind == "rect" else ())}
    extra = sorted(set(shape) - allowed)
    if extra:
        return [f"unsupported keys {', '.join(extra)} (colour comes from the diagram, not the icon)"]
    try:
        box = painted_box(shape)
    except (ValueError, TypeError, AttributeError, IndexError, ZeroDivisionError) as exc:
        return [f"cannot read geometry ({exc})"]
    if min(box) < LOW - TOL or max(box) > HIGH + TOL:
        shown = ", ".join(f"{n:.2f}" for n in box)
        return [f"painted area ({shown}) leaves {LOW:g}..{HIGH:g}, line width included"]
    return []


def _closed_opening(shape: dict) -> bool:
    if shape.get("solid") or shape["type"] not in ("rect", "circle", "ellipse"):
        return False
    x0, y0, x1, y1 = painted_box(shape)
    return min(x1 - x0, y1 - y0) - 2 * LINE < MIN_OPENING


def build(source: object) -> tuple[dict[str, str], list[str], list[str]]:
    """({name: svg}, errors, warnings) for a parsed custom-icons.json."""
    icons = source.get("icons") if isinstance(source, dict) else None
    if not isinstance(icons, list) or not icons:
        return {}, ["icons must be a non-empty list"], []
    if source.get("family", "tabler-outline") != "tabler-outline":
        return {}, ["only the tabler-outline family fits a diagram; leave family out"], []
    built, errors, warnings = {}, [], []
    for position, icon in enumerate(icons):
        if not isinstance(icon, dict):
            errors.append(f"icon {position}: must be an object")
            continue
        name, problems = icon.get("name"), []
        if not isinstance(name, str) or not NAME_RE.fullmatch(name):
            problems.append("name must be kebab-case, starting with a letter")
        elif name in built:
            problems.append("duplicate name")
        elif AWS_NAME_RE.match(name):
            problems.append("AWS marks are never drawn; use the official icon")
        elif name in catalogue() or name in tabler():
            problems.append("this icon already exists; use it by name")
        if not isinstance(icon.get("label"), str) or not icon["label"].strip():
            problems.append("label is required")
        words = icon.get("searched")
        if not isinstance(words, list) or not words or not all(isinstance(w, str) and w.strip() for w in words):
            problems.append("searched must list the English words tried in search")
        else:
            hits = sorted({hit for word in words for hit in search([word], 5)})
            if hits:
                warnings.append(f"{name}: existing icons match: {', '.join(hits)}; draw only if none fits")
        shapes = icon.get("shapes")
        if not isinstance(shapes, list) or not shapes:
            problems.append("shapes must be a non-empty list")
        else:
            problems += [f"shape {i}: {text}" for i, shape in enumerate(shapes) for text in _shape_problems(shape)]
            if len(shapes) > MAX_SHAPES:
                warnings.append(f"{name}: {len(shapes)} shapes; more than {MAX_SHAPES} usually blurs at 16px")
        errors += [f"{name or f'icon {position}'}: {text}" for text in problems]
        if problems:
            continue
        warnings += [f"{name}: shape {i}: the line closes the opening; enlarge it or set solid"
                     for i, shape in enumerate(shapes) if _closed_opening(shape)]
        body = ""
        for shape in shapes:
            attrs = "".join(f' {k}="{html.escape(str(v))}"' for k, v in shape.items() if k not in ("type", "solid"))
            paint = ' fill="currentColor" stroke="none"' if shape.get("solid") else ""
            body += f"<{shape['type']}{attrs}{paint} />"
        built[name] = f"{SVG_OPEN}{body}</svg>"
    return built, errors, warnings


def load(path: str | Path) -> dict[str, str]:
    """Checked icons from a custom-icons.json; ValueError lists every error."""
    built, errors, _ = build(json.loads(Path(path).read_text(encoding="utf-8")))
    if errors:
        raise ValueError(f"{path}: " + "; ".join(errors))
    return built


def place(svg: str, x: float, y: float, size: float, color: str) -> str:
    """Position an icon snippet in a diagram."""
    svg = re.sub(r"<title>.*?</title>", "", svg)
    svg = svg.replace("<svg ", f'<svg x="{x}" y="{y}" style="color:{color}" ', 1)
    return re.sub(r'width="24" height="24"', f'width="{size}" height="{size}"', svg, count=1)


def preview(icons: dict[str, str]) -> str:
    """Drawn icons at diagram sizes, above catalogue icons at 32px."""
    ink, row = "#232F3E", 88
    height = row * (len(icons) + 1) + 16
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="560" height="{height}" viewBox="0 0 560 {height}">',
           '<rect width="100%" height="100%" fill="#FFFFFF"/>']
    text = f'font-family="Arial, sans-serif" font-size="13" fill="{ink}"'
    for i, (name, svg) in enumerate(icons.items()):
        middle, x = 8 + row * i + row / 2, 200
        out.append(f'<text x="16" y="{middle + 4}" {text}>{name}</text>')
        for size in (64, 32, 24, 16):
            out.append(place(svg, x, middle - size / 2, size, ink))
            x += size + 32
    middle = 8 + row * len(icons) + row / 2
    out.append(f'<text x="16" y="{middle + 4}" {text}>catalogue</text>')
    for i, name in enumerate(("user", "server", "laptop", "robot", "cloud", "container")):
        out.append(place(lookup(name), 200 + i * 56, middle - 16, 32, ink))
    return "\n".join(out + ["</svg>"]) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    p = sub.add_parser("search"); p.add_argument("words", nargs="+")
    p = sub.add_parser("svg"); p.add_argument("name"); p.add_argument("--file", type=Path)
    p = sub.add_parser("draw"); p.add_argument("file", type=Path)
    args = ap.parse_args(argv)
    try:
        if args.command == "search":
            names = search(args.words)
            print("\n".join(names) if names else "no match; try a synonym or the concrete object")
            return 0 if names else 1
        if args.command == "svg":
            print(lookup(args.name, load(args.file) if args.file else None))
            return 0
        icons, errors, warnings = build(json.loads(args.file.read_text(encoding="utf-8")))
    except (KeyError, ValueError, OSError) as exc:
        print(f"ERROR {exc.args[0] if isinstance(exc, KeyError) else exc}", file=sys.stderr)
        return 1
    for text in warnings:
        print(f"WARN {text}", file=sys.stderr)
    for text in errors:
        print(f"ERROR {text}", file=sys.stderr)
    if errors:
        return 1
    png = args.file.with_name(args.file.stem + "-preview.png")
    if finalize.render_png(preview(icons), png, 2):
        print(f"{len(icons)} icon(s) OK. Look at {png} before using them")
    else:
        print(f"{len(icons)} icon(s) OK, but no preview could be rendered; check them in the diagram")
    return 0


if __name__ == "__main__":
    sys.exit(main())
