#!/usr/bin/env python3
"""Command line of the motion-diagram skill.

    motion_diagram.py setup                       once: private Python environment
    motion_diagram.py check  DIAGRAM              look for faults before rendering
    motion_diagram.py render DIAGRAM -o OUT       whole diagram: mp4, gif, moving svg, still svg, png
    motion_diagram.py cards  DIAGRAM -o OUT       every card as its own gif, svg, png
    motion_diagram.py frame  DIAGRAM --at 12.5    one moment as a PNG
    motion_diagram.py sheet  DIAGRAM              many moments on one PNG
    motion_diagram.py parts  [NAME ...]           the building blocks and ready scenes with their arguments
    motion_diagram.py icons  WORD ...             the official AWS icons whose name holds these words

DIAGRAM is a Python file that defines DIAGRAM (or the folder that holds its
diagram.py). It runs when it is read, so only open files you trust.
No command listens on a port. Only `setup` uses the network, to install packages.
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True          # the skill folder may be read-only or shared

FILM_FORMATS = ("mp4", "gif", "moving-svg", "svg", "png")
NEEDED = {"fontTools": "fonttools", "brotli": "brotli", "PIL": "pillow"}
OLDEST = (3, 10)


# --- the private environment -------------------------------------------------
def private_python() -> Path:
    from motiondiagram.glyphs import home
    folder = home() / "venv"
    return folder / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def missing() -> list[str]:
    absent = [package for module, package in NEEDED.items() if importlib.util.find_spec(module) is None]
    if importlib.util.find_spec("resvg_py") is None and not shutil.which("rsvg-convert"):
        absent.append("resvg_py")
    return absent


def enter_environment() -> None:
    """Run this command again inside the private environment when packages are missing here."""
    absent, python = missing(), private_python()
    if not absent:
        return
    if python.exists() and Path(sys.prefix).resolve() != python.parent.parent.resolve():
        done = subprocess.run([str(python), str(Path(__file__).resolve()), *sys.argv[1:]])
        raise SystemExit(done.returncode)
    raise SystemExit(f"missing: {', '.join(absent)}. Run this once:\n  python3 {Path(__file__).resolve()} setup")


def suitable_python() -> str:
    if sys.version_info >= OLDEST:
        return sys.executable
    for minor in range(14, OLDEST[1] - 1, -1):
        found = shutil.which(f"python3.{minor}")
        if found:
            return found
    raise SystemExit(f"Python {OLDEST[0]}.{OLDEST[1]} or later is needed; this is {sys.version.split()[0]}")


def setup(_: argparse.Namespace) -> int:
    python = private_python()
    folder = python.parent.parent
    if not python.exists():
        folder.parent.mkdir(parents=True, exist_ok=True)
        print(f"making a private environment in {folder}")
        subprocess.run([suitable_python(), "-m", "venv", str(folder)], check=True)
    wanted = ["-r", str(HERE / "requirements.txt")]
    if not shutil.which("ffmpeg"):
        wanted += ["imageio-ffmpeg>=0.5,<1"]
    subprocess.run([str(python), "-m", "pip", "install", "--quiet", "--disable-pip-version-check", *wanted], check=True)
    print("unpacking the font (once, a few seconds)")
    subprocess.run([str(python), "-c", f"import sys; sys.path.insert(0, {str(HERE)!r}); sys.dont_write_bytecode = True; "
                    "from motiondiagram import glyphs; glyphs.unpacked_font()"], check=True)
    return subprocess.run([str(python), str(Path(__file__).resolve()), "doctor"]).returncode


def doctor(_: argparse.Namespace) -> int:
    from motiondiagram import glyphs, raster
    absent = missing()
    print(f"python      {sys.version.split()[0]} ({sys.executable})")
    print(f"packages    {'missing: ' + ', '.join(absent) if absent else 'complete'}")
    engine = "resvg" if importlib.util.find_spec("resvg_py") else "rsvg-convert" if shutil.which("rsvg-convert") else "missing"
    print(f"rasteriser  {engine}")
    try:
        film = raster.ffmpeg()
    except raster.ToolMissing:
        film = "missing"
    print(f"ffmpeg      {film}")
    print(f"font        {glyphs.FONT.name}, bundled")
    if absent or "missing" in (engine, film):
        print(f"not ready; run: python3 {Path(__file__).resolve()} setup")
        return 1
    print("ready")
    return 0


# --- commands ----------------------------------------------------------------
def opened(options) -> object:
    from motiondiagram.colors import Page
    from motiondiagram.spec import SpecError, load
    diagram = load(options.diagram)
    if options.command != "cards" and getattr(options, "page", None):
        try:
            diagram.page = Page(options.page)
        except ValueError as error:
            raise SpecError(f"--page: {error}") from None
    return diagram


def inspected(options, diagram=None, motion: bool = True):
    """Load and check; stop on errors unless --force was given."""
    from motiondiagram import checks
    diagram = diagram or opened(options)
    found = checks.findings(diagram, motion)
    for one in found:
        print(one)
    faults = checks.errors(found)
    if faults and not getattr(options, "force", False):
        raise SystemExit(f"{len(faults)} error{'s' * (len(faults) > 1)}; nothing was written")
    return diagram, found


def tell(path: Path, note: str = "") -> None:
    size = path.stat().st_size
    print((f"{size / 1e6:8.2f} MB  {path}" if size >= 1e6 else f"{size / 1e3:8.0f} KB  {path}") + (f"   ({note})" if note else ""))


def check(options) -> int:
    from motiondiagram import checks
    _, found = inspected(argparse.Namespace(**{**vars(options), "force": True}))
    faults = len(checks.errors(found))
    print(f"{faults} errors, {len(found) - faults} warnings")
    return 1 if faults else 0


def split(value: str) -> list[str]:
    return [part.strip() for part in value.split(",") if part.strip()]


def render(options) -> int:
    from motiondiagram import raster
    from motiondiagram.film import Film
    kinds = split(options.formats)
    wrong = [kind for kind in kinds if kind not in FILM_FORMATS]
    if wrong:
        raise SystemExit(f"--formats: {wrong[0]!r} is not one of {', '.join(FILM_FORMATS)}")
    diagram, _ = inspected(options)
    film, begun = Film(diagram), time.time()
    folder = Path(options.output or Path("out") / diagram.id)
    folder.mkdir(parents=True, exist_ok=True)
    target = lambda kind: folder / f"{diagram.id}.{kind}"
    if "svg" in kinds:
        target("svg").write_text(film.finished(), encoding="utf-8")
        tell(target("svg"), "the finished diagram, does not move" + ("" if "moving-svg" in kinds else "; the one that moves is --formats moving-svg"))
    if "png" in kinds:
        target("png").write_bytes(raster.png(film.finished(), round(film.layout.width * 2)))
        tell(target("png"))
    if "moving-svg" in kinds:
        path = folder / f"{diagram.id}-moving.svg"
        path.write_text(film.moving(), encoding="utf-8")
        tell(path, "the whole film, moves in a browser")
    if "mp4" in kinds or "gif" in kinds:
        count = round(film.seconds * options.fps)
        width = options.width or round(film.layout.width)
        with tempfile.TemporaryDirectory(prefix="motion-diagram-") as space:
            frames = Path(space)
            print(f"{film.seconds:g} s, {count} frames, {width} px wide")
            raster.draw_frames((film.frame(i * film.seconds / count) for i in range(count)), frames, width, workers=options.workers)
            if "mp4" in kinds:
                raster.to_mp4(frames, options.fps, target("mp4"))
                tell(target("mp4"))
            if "gif" in kinds:
                every = max(1, round(options.fps / options.gif_fps))
                raster.to_gif(frames, options.fps, target("gif"), min(width, options.gif_width), every)
                tell(target("gif"))
    print(f"{time.time() - begun:.0f} s")
    return 0


def cards(options) -> int:
    from motiondiagram import cards as files
    diagram = opened(options)
    files.in_order(diagram, split(options.only))        # an unknown id is told before the slower checks
    diagram, _ = inspected(options, diagram)
    style = files.Style(options.picture_only, not options.no_number, options.background, options.page, options.width)
    folder, begun = Path(options.output or Path("out") / diagram.id / "cards"), time.time()
    for path in files.export(diagram, folder, split(options.only), split(options.formats), style, options.fps, options.still_svg, options.workers):
        tell(path)
    print(f"{time.time() - begun:.0f} s")
    return 0


def frame(options) -> int:
    from motiondiagram import cards as files, raster
    from motiondiagram.film import Film
    diagram = opened(options)
    if options.card:
        card = files.in_order(diagram, [options.card])[0]
        style = files.Style()
        drawn = files.head(diagram, card, style) + files.drawing(diagram, card, style, options.at) + "</svg>"
    else:
        drawn = Film(diagram).frame(options.at)
    target = Path(options.output or f"{options.card or diagram.id}-{options.at:g}s.png")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raster.png(drawn, options.width))
    tell(target)
    return 0


def sheet(options) -> int:
    """Moments side by side with their time, to look a film or a scene over in one picture."""
    from motiondiagram import cards as files, glyphs, raster
    from motiondiagram.film import Film
    from PIL import Image
    diagram = opened(options)
    if options.card:
        card, style = files.in_order(diagram, [options.card])[0], files.Style(width=options.width)
        seconds, looks, rounds = card.scene.seconds, [], max(1, card.told)
        draw = lambda t, nth: files.head(diagram, card, style) + files.drawing(diagram, card, style, t, nth) + "</svg>"
    else:
        film = Film(diagram)
        seconds, rounds, draw = film.seconds, 1, lambda t, nth: film.frame(t)
        looks = [0.0] + [t for slot in film.slots for t in ((slot.start + slot.end) / 2, slot.end - .5)]
    begin = 0.0 if options.start is None else options.start
    end = seconds if options.end is None else options.end
    if not looks or (options.count, options.start, options.end) != (None, None, None):
        count = options.count or 12
        looks = [begin + (end - begin) * k / count for k in range(count)]
    pictures = [(f"{t:.2f} s" + (f", round {nth + 1}" if nth else ""), raster.image(draw(t, nth), options.width).convert("RGBA")) for nth in range(rounds) for t in looks]
    w, h, gap, note = *pictures[0][1].size, 12, 22
    rows = -(-len(pictures) // options.columns)
    page = Image.new("RGBA", (options.columns * (w + gap) + gap, rows * (h + gap + note) + gap), "#6b6b6b")
    for k, (when, picture) in enumerate(pictures):
        x, y = gap + k % options.columns * (w + gap), gap + k // options.columns * (h + gap + note)
        page.alpha_composite(picture, (x, y))
        words = glyphs.to_outlines(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {note}"><text x="0" y="16" font-size="15" fill="#ffffff">{when}</text></svg>')
        page.alpha_composite(raster.image(words, w), (x, y + h))
    target = Path(options.output or f"{options.card or diagram.id}-sheet.png")
    target.parent.mkdir(parents=True, exist_ok=True)
    page.convert("RGB").save(target)
    print(f"{len(pictures)} moments of {seconds:g} s")
    tell(target)
    return 0


def parts(options) -> int:
    """Read from the code itself, so what is shown is what can be called."""
    import inspect
    from motiondiagram import parts as blocks, scenes
    from motiondiagram.colors import NAMES
    tints, told = {value: name.upper() for name, value in NAMES.items()}, {}

    def argument(given) -> str:
        shown = given.default
        shown = "" if shown is given.empty else "=" + (tints.get(shown) if isinstance(shown, str) and shown in tints else repr(shown))
        return ("**" if given.kind is given.VAR_KEYWORD else "") + given.name + shown
    for module, before in ((blocks, "p."), (scenes, "scenes.")):
        for name, work in vars(module).items():
            if inspect.isfunction(work) and not name.startswith("_") and work.__module__ in (module.__name__, "motiondiagram.colors"):
                note = (work.__doc__ or "").strip().splitlines()[:1]
                told[name] = f"{before}{name}({', '.join(map(argument, inspect.signature(work).parameters.values()))})  {''.join(note)}"
    wrong = [name for name in options.names if name not in told]
    if wrong:
        raise SystemExit(f"no part called {wrong[0]!r}; there are {', '.join(told)}")
    print("\n".join(told[name] for name in options.names or told))
    return 0


def icons(options) -> int:
    """Names only: the picture is always the one AWS drew."""
    from motiondiagram import aws
    found = aws.listed(options.words)
    if not found:
        raise SystemExit(f"no official AWS icon has {' '.join(options.words)!r} in its name; try one word of it. Without an icon, give the part a name and no icon")
    for kind, name in found:
        print(f"{kind:<9} {name}")
    return 0


def parser() -> argparse.ArgumentParser:
    top = argparse.ArgumentParser(prog="motion_diagram.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = top.add_subparsers(dest="command", required=True, metavar="COMMAND")

    def command(name, work, told, diagram=True):
        one = commands.add_parser(name, help=told, description=told, formatter_class=argparse.ArgumentDefaultsHelpFormatter)
        one.set_defaults(work=work)
        if diagram:
            one.add_argument("diagram", type=Path, help="diagram file, or the folder that holds diagram.py")
        return one
    command("setup", setup, "install the private environment (network: package index only)", False)
    command("doctor", doctor, "show what is installed", False)
    page = dict(metavar="COLOUR", help="draw on another page: light, dark or any colour; the page of the diagram file when left out")
    command("check", check, "look for overlapping labels, clipped words, cards that never light, loops that jump").add_argument("--page", **page)
    workers = dict(type=int, default=None, help="parallel drawing processes (at most 4 by default)")

    one = command("render", render, "write the whole diagram as mp4, gif, moving svg, still svg and png")
    one.add_argument("-o", "--output", help="folder; out/<diagram id> when left out")
    one.add_argument("--formats", default=",".join(FILM_FORMATS), help="any of these; svg is the finished diagram, still")
    one.add_argument("--fps", type=float, default=25, help="pictures per second of the mp4")
    one.add_argument("--width", type=int, help="width of the mp4 in pixels; the designed width when left out")
    one.add_argument("--page", **page)
    one.add_argument("--gif-width", type=int, default=960, help="width of the gif in pixels")
    one.add_argument("--gif-fps", type=float, default=12.5, help="pictures per second of the gif")
    one.add_argument("--force", action="store_true", help="render in spite of errors")
    one.add_argument("--workers", **workers)

    one = command("cards", cards, "write every card as its own gif, svg and png, named in story order")
    one.add_argument("-o", "--output", help="folder; out/<diagram id>/cards when left out")
    one.add_argument("--only", default="", metavar="ID,ID", help="just these cards")
    one.add_argument("--formats", default="gif,svg,png", help="any of gif,svg,png")
    one.add_argument("--width", type=int, default=640, help="width of gif and svg in pixels; a png is twice as wide")
    one.add_argument("--fps", type=float, default=20, help="pictures per second of the gif")
    one.add_argument("--picture-only", action="store_true", help="the scene alone, without words and frame")
    one.add_argument("--no-number", action="store_true", help="leave out the step number")
    one.add_argument("--background", metavar="COLOUR", help="colour behind the drawing, or transparent")
    one.add_argument("--page", metavar="COLOUR", help="draw for a page of this colour; the page of the diagram file when left out, white for a transparent picture alone")
    one.add_argument("--still-svg", action="store_true", help="write svg files that do not move")
    one.add_argument("--force", action="store_true", help="write in spite of errors")
    one.add_argument("--workers", **workers)

    one = command("frame", frame, "write one moment of the film, or of one card, as a png")
    one.add_argument("--at", type=float, default=0.0, metavar="SECONDS", help="moment")
    one.add_argument("--card", metavar="ID", help="a card instead of the whole diagram")
    one.add_argument("--page", **page)
    one.add_argument("--width", type=int, default=1280, help="width in pixels")
    one.add_argument("-o", "--output", help="png file")

    one = command("sheet", sheet, "write many moments on one png")
    one.add_argument("--card", metavar="ID", help="a card instead of the whole diagram")
    one.add_argument("--page", **page)
    one.add_argument("--count", type=int, help="how many moments, evenly spread; when left out two for every step, or twelve for every round of a card")
    one.add_argument("--columns", type=int, default=4, help="moments per row")
    one.add_argument("--start", type=float, metavar="SECONDS", help="first moment")
    one.add_argument("--end", type=float, metavar="SECONDS", help="last moment (not included)")
    one.add_argument("--width", type=int, default=480, help="width of one moment in pixels")
    one.add_argument("-o", "--output", help="png file")

    one = command("parts", parts, "list the building blocks and ready scenes with their arguments", False)
    one.add_argument("names", nargs="*", metavar="NAME", help="just these")
    one = command("icons", icons, "list the official AWS icons whose name holds these words, such as lambda or \"ec2 instance\"", False)
    one.add_argument("words", nargs="+", metavar="WORD", help="part of a name, or a short name such as s3")
    return top


def main() -> int:
    options = parser().parse_args()
    if options.command == "doctor" and missing() and not private_python().exists():
        return doctor(options)
    if options.command != "setup":
        enter_environment()
    if getattr(options, "workers", 0) is None:
        from motiondiagram.raster import WORKERS
        options.workers = WORKERS
    from motiondiagram.aws import UnknownIcon
    from motiondiagram.raster import ToolMissing
    from motiondiagram.spec import SpecError
    try:
        return options.work(options)
    except (SpecError, ToolMissing, UnknownIcon) as error:
        print(f"error   {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
