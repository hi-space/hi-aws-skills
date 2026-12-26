"""CLI: render a cue sheet, or list the available generators.

Changed for scene-film: a cue sheet sets DURATION, or TIMELINE to a .json file or a .js file that
exports one plain JSON object; the defaults follow a scene-film folder.
"""

import argparse
import importlib.util
import inspect
import json
import sys

from . import synth
from .mix import Mix


def list_generators():
    for name, fn in inspect.getmembers(synth, inspect.isfunction):
        if fn.__module__ != synth.__name__ or name.startswith("_"):
            continue
        doc = (fn.__doc__ or "").strip().splitlines()[0] if fn.__doc__ else ""
        print(f"{name}{inspect.signature(fn)}\n    {doc}")


def load_cues(path):
    spec = importlib.util.spec_from_file_location("cues", path)
    cues = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cues)
    if not hasattr(cues, "score"):
        sys.exit(f"{path} needs a score(mix, tl) function")
    return cues


def load_timeline(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if path.endswith(".js"):
        start, end = text.find("export default {"), text.rfind("}")
        if start < 0 or end < 0:
            sys.exit(f"{path} needs `export default {{ … }}` with a plain JSON object")
        text = text[text.index("{", start) : end + 1]
    try:
        return json.loads(text)
    except json.JSONDecodeError as error:
        sys.exit(f"{path} is not plain JSON: {error}")


def main():
    ap = argparse.ArgumentParser(prog="python3 -m sfx", description="Render a cue sheet to a finished WAV.")
    ap.add_argument("cues", nargs="?", help="cue sheet: a .py file with score(mix, tl)")
    ap.add_argument("--timeline", help="timeline file (default: the cue sheet's TIMELINE; not needed when it sets DURATION)")
    ap.add_argument("--out", help="output WAV (default: the cue sheet's OUT, else assets/audio/mix.wav)")
    ap.add_argument("--list", action="store_true", help="list sound generators and exit")
    args = ap.parse_args()

    if args.list:
        list_generators()
        return
    if not args.cues:
        ap.error("pass a cue sheet, or --list")

    cues = load_cues(args.cues)
    timeline = args.timeline or getattr(cues, "TIMELINE", None)
    out = args.out or getattr(cues, "OUT", "assets/audio/mix.wav")
    tl = load_timeline(timeline) if timeline else {"duration": getattr(cues, "DURATION", None)}
    if not tl.get("duration"):
        sys.exit(f"{args.cues} needs DURATION, or a TIMELINE file with a duration")

    mix = Mix(tl["duration"], seed=getattr(cues, "SEED", 11))
    cues.score(mix, tl)
    stats = mix.finish(target_lufs=getattr(cues, "TARGET_LUFS", -14.0))
    mix.write(out)
    print(
        f"wrote {out}: {tl['duration']}s, {mix.count} sounds, "
        f"{stats['lufs']:.1f} LUFS, true peak {stats['peak_db']:.1f} dBFS, drive {stats['drive']}"
    )


if __name__ == "__main__":
    main()
