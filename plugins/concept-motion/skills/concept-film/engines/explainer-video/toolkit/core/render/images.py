#!/usr/bin/env python3
"""
concept-film, explainer-video engine · core/render/images.py
Image work for the renderer: frame statistics, posters, looping previews and contact sheets (NumPy and Pillow).
"""

import json
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def fit(image, width):
    image = image.convert("RGB")
    if width and image.width != width:
        image = image.resize((width, round(image.height * width / image.width)), Image.Resampling.LANCZOS)
    return image


def stats(*paths):
    """How much detail each frame has, and how much the picture changes between them."""
    frames = [np.asarray(Image.open(p).convert("L"), dtype=np.float32) for p in paths]
    changes = [float(np.abs(b - a).mean()) for a, b in zip(frames, frames[1:])]
    print(json.dumps({"minStd": min(float(f.std()) for f in frames), "maxDiff": max(changes, default=0.0)}))


def poster(source, out, width):
    fit(Image.open(source), int(width)).save(out, quality=88)


def loop(out, fps, width, *paths):
    frames = [fit(Image.open(p), int(width)) for p in paths]
    options = {"duration": max(20, round(1000 / float(fps))), "loop": 0, "quality": 78, "method": 3}
    frames[0].save(out, format="WEBP", save_all=True, append_images=frames[1:], **options)


def sheet(out, columns, width, *labelled):
    """One picture with every still and its time: `labelled` alternates label, path."""
    labels, paths = labelled[::2], labelled[1::2]
    cells = [fit(Image.open(p), int(width)) for p in paths]
    columns, bar, gap = min(int(columns), len(cells)), 30, 6
    cell_w, cell_h = cells[0].width + gap, cells[0].height + bar + gap
    page = Image.new("RGB", (columns * cell_w + gap, -(-len(cells) // columns) * cell_h + gap), "#15171c")
    draw, font = ImageDraw.Draw(page), ImageFont.load_default(20)
    for i, (label, cell) in enumerate(zip(labels, cells)):
        x, y = gap + (i % columns) * cell_w, gap + (i // columns) * cell_h
        page.paste(cell, (x, y + bar))
        draw.text((x + 4, y + 3), label, fill="#f2f3f5", font=font)
    page.save(out, quality=88)


if __name__ == "__main__":
    {"stats": stats, "poster": poster, "loop": loop, "sheet": sheet}[sys.argv[1]](*sys.argv[2:])
