"""SVG to pixels, and pixels to mp4 and gif.

Text is already outlined, so no font is looked up here. The rasteriser is resvg
(a small wheel, no browser and no system library); rsvg-convert is used when the
wheel is missing. ffmpeg does the encoding.
"""
from __future__ import annotations

import io
import os
import shutil
import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Iterable

WORKERS = max(1, min(4, os.cpu_count() or 1))

# The pictures are RGB with the sRGB curve, players expect limited range and the BT.709 matrix. Convert, and say so in
# the file, or every player guesses. The macOS player shows a film tagged with the BT.709 curve lighter than it was drawn.
TO_VIDEO = ("pad=ceil(iw/2)*2:ceil(ih/2)*2,scale=out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p,"
            "setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=iec61966-2-1")


class ToolMissing(RuntimeError):
    """A program or package is not installed; the message says how to get it."""


def png(svg: str, width: int | None = None) -> bytes:
    """One SVG document as PNG bytes; transparent where nothing is drawn."""
    try:
        import resvg_py
    except ImportError:
        resvg_py = None
    if resvg_py is not None:
        return bytes(resvg_py.svg_to_bytes(svg_string=svg, width=width, skip_system_fonts=True))
    if shutil.which("rsvg-convert"):
        size = ["-w", str(width)] if width else []
        done = subprocess.run(["rsvg-convert", "-f", "png", *size], input=svg.encode(), capture_output=True, timeout=120)
        if done.returncode == 0:
            return done.stdout
        raise RuntimeError("rsvg-convert could not draw the picture: " + done.stderr.decode(errors="replace").strip()[:300])
    raise ToolMissing("no rasteriser: run `motion_diagram.py setup`")


def image(svg: str, width: int | None = None):
    from PIL import Image
    return Image.open(io.BytesIO(png(svg, width))).convert("RGBA")


def ffmpeg() -> str:
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        raise ToolMissing("no ffmpeg: install it, or run `motion_diagram.py setup`") from None


def _encode(arguments: list[str]) -> None:
    done = subprocess.run([ffmpeg(), "-nostdin", "-v", "error", "-y", *arguments], capture_output=True, text=True)
    if done.returncode:
        raise RuntimeError("ffmpeg failed: " + done.stderr.strip()[-400:])


def _draw(job: tuple[str, int | None, str, str | None, float | None]) -> None:
    svg, width, target, matte, cut = job
    data = png(svg, width)
    if matte is not None:
        data = flatten(data, matte, cut)
    Path(target).write_bytes(data)


def flatten(data: bytes, matte: str, cut: float | None = None) -> bytes:
    """Blend a see-through picture onto `matte`. With `cut`, pixels less visible than that become clear again:
    GIF knows only seen or unseen, so soft edges have to be mixed with the colour of the page."""
    from PIL import Image
    picture = Image.open(io.BytesIO(data)).convert("RGBA")
    alpha = picture.getchannel("A")
    flat = Image.alpha_composite(Image.new("RGBA", picture.size, matte), picture).convert("RGB")
    if cut is not None:
        flat.putalpha(alpha.point(lambda v: 255 if v > cut * 255 else 0))
    out = io.BytesIO()
    flat.save(out, "PNG", compress_level=1)
    return out.getvalue()


def draw_frames(frames: Iterable[str], folder: Path, width: int | None = None, matte: str | None = None,
                cut: float | None = None, workers: int = WORKERS) -> int:
    """Write frame-00000.png, frame-00001.png, ... and return how many there are."""
    folder.mkdir(parents=True, exist_ok=True)
    jobs = ((svg, width, str(folder / f"frame-{i:05d}.png"), matte, cut) for i, svg in enumerate(frames))
    count = 0
    if workers == 1:
        for job in jobs:
            _draw(job)
            count += 1
        return count
    with ProcessPoolExecutor(workers) as pool:
        waiting = []
        for job in jobs:                # keep the queue short, so frames are not all held in memory
            waiting.append(pool.submit(_draw, job))
            count += 1
            if len(waiting) >= workers * 4:
                waiting.pop(0).result()
        for one in waiting:
            one.result()
    return count


def to_mp4(folder: Path, fps: float, target: Path) -> None:
    _encode(["-framerate", f"{fps:g}", "-i", str(folder / "frame-%05d.png"), "-c:v", "libx264", "-crf", "16", "-preset", "medium",
             "-threads", "4", "-vf", TO_VIDEO, "-movflags", "+faststart", str(target)])


def to_gif(folder: Path, fps: float, target: Path, width: int | None = None, keep_every: int = 1, clear: bool = False) -> None:
    """Two passes: collect the best 256 colours, then write. `clear` keeps one-bit transparency in every frame."""
    shrink = f"scale={width}:-1:flags=lanczos," if width else ""
    thin = f"select='not(mod(n\\,{keep_every}))',setpts=N/({fps / keep_every:g})/TB," if keep_every > 1 else ""
    rate, palette = fps / keep_every, folder / "palette.png"
    source = ["-framerate", f"{fps:g}", "-i", str(folder / "frame-%05d.png")]
    _encode([*source, "-vf", f"{thin}{shrink}palettegen=max_colors=256:stats_mode=full:reserve_transparent=1", "-update", "1", str(palette)])
    use = "paletteuse=dither=none:diff_mode=rectangle" + (":alpha_threshold=128" if clear else "")
    _encode([*source, "-i", str(palette), "-lavfi", f"[0:v]{thin}{shrink}null[v];[v][1:v]{use}", "-r", f"{rate:g}",
             *(["-gifflags", "-transdiff"] if clear else []), "-loop", "0", str(target)])


def clear_around(target: Path, first: bytes, cut: float = .5) -> None:
    """Make the pixels outside a card see-through in an opaque GIF, for a quarter of the usual size.

    ffmpeg redraws every frame in full as soon as one pixel is clear. What lies outside a card never
    changes, so it is enough to clear it in the first frame: later frames leave it alone.
    `first` is the first drawing as a PNG with its real transparency.
    """
    from PIL import Image
    data = bytearray(target.read_bytes())
    start, end, timing = _first_picture(data)
    outside = Image.open(io.BytesIO(first)).convert("RGBA").getchannel("A").point(lambda v: 255 if v <= cut * 255 else 0)
    with Image.open(io.BytesIO(data)) as gif:
        picture = gif.copy()                        # the first frame, as colour numbers
    unused = [i for i, count in enumerate(picture.histogram()[:256]) if not count]
    if timing is None or picture.mode != "P" or picture.size != outside.size or not unused:
        raise RuntimeError("this GIF cannot be given clear corners; choose a colour with --background instead")
    picture.paste(unused[-1], mask=outside)
    picture.info.clear()
    single = io.BytesIO()
    picture.save(single, "GIF", optimize=False, interlace=0)
    a, b, _ = _first_picture(single.getvalue())
    data[timing + 3] |= 1                           # "this frame has a clear colour" ...
    data[timing + 6] = unused[-1]                   # ... and its number
    target.write_bytes(data[:start] + single.getvalue()[a:b] + data[end:])


def _first_picture(data: bytes) -> tuple[int, int, int | None]:
    """Where the first image block of a GIF starts and ends, and where its timing block is."""
    at, timing = 13 + (3 << (data[10] & 7) + 1 if data[10] & 128 else 0), None

    def skip(at: int) -> int:                       # a chain of blocks, each led by its length
        while data[at]:
            at += data[at] + 1
        return at + 1
    while data[at] == 0x21:
        if data[at + 1] == 0xF9:
            timing = at
        at = skip(at + 2)
    start, flags = at, data[at + 9]
    at += 10 + (3 << (flags & 7) + 1 if flags & 128 else 0)
    return start, skip(at + 1), timing


def gif_rate(fps: float) -> float:
    """GIF counts time in hundredths of a second; return the nearest rate it can really play."""
    return 100 / max(2, round(100 / fps))
