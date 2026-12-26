"""Sound for this film. Every time comes from the timeline.json next to it.

    python3 -m sfx sims/<film>/cues.py      writes out/sims/<film>.wav
"""

from pathlib import Path

from sfx.synth import envelope, pad, pop, whoosh

HERE = Path(__file__).resolve().parent
TIMELINE = str(HERE / "timeline.json")
OUT = str(HERE.parents[1] / "out" / "sims" / f"{HERE.name}.wav")
TARGET_LUFS = -16.0


def score(mix, tl):
    dur, first = tl["duration"], tl["open"]
    fade = envelope([(0, 0), (0.6, 1), (dur - 1.2, 1), (dur, 0)])
    mix.put_stereo(0, *pad(dur, [(0, [146.83, 220.0, 293.66])], volume=fade), gain=0.03)
    mix.put(first["move"], whoosh(first["arrive"] - first["move"], 300, 1200), 0.1)
    mix.put(first["arrive"], pop(260, 110), 0.25)
