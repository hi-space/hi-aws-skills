"""The sound of the starter film: every sound belongs to something seen at that second.

    python3 -m sfx cues.py      writes assets/audio/mix.wav

Moments come from assets/times.js, so the sound moves with the picture. A sound is placed one frame
after its picture (AFTER): light arrives first, and a sound that comes early feels wrong.
"""

import math
import random

from sfx.synth import SR, blip, click, envelope, pad, whoosh

TIMELINE = "assets/times.js"
OUT = "assets/audio/mix.wav"
TARGET_LUFS = -15.0
AFTER = 1 / 30

# The bed moves with the story: open, then narrow and uneasy, then open again one step higher.
OPEN = [110.0, 164.81, 220.0, 277.18]
TIGHT = [103.83, 155.56, 207.65, 246.94]
WIDE = [110.0, 164.81, 220.0, 329.63, 440.0]


def stamp(low):
    """The press: a short push of low sound under a dry tap. low changes a little, so no two are the same."""
    out, phase = [], 0.0
    for k in range(int(0.22 * SR)):
        t = k / SR
        phase += 2 * math.pi * (low + 70 * math.exp(-t / 0.018)) / SR
        out.append(math.sin(phase) * math.exp(-t / 0.055) + random.uniform(-1, 1) * math.exp(-t / 0.004) * 0.35)
    return out


def score(mix, tl):
    end, (jam, clear), second = tl["duration"], tl["jam"], tl["secondPress"]
    volume = envelope([(0, 0.5), (0.8, 1), (jam, 1), (jam + 0.8, 0.8), (second, 0.8), (clear + 0.6, 1.25), (end - 1.0, 1.25), (end, 0)])
    mix.put_stereo(0, *pad(end, [(0, OPEN), (jam, TIGHT), (second + 0.4, WIDE)], volume=volume), gain=0.030)

    for k, (at, lane) in enumerate(tl["presses"]):
        pan = 0.25 if lane else 0.05
        mix.put(at + AFTER, stamp(88 + 9 * (k % 3)), 0.30, pan)
        mix.put(at + AFTER, click(1500 + 160 * (k % 4), dur=0.04), 0.09, pan)

    # The lamp turns red: two low notes. The second press rises: air, then it lands.
    mix.put(jam + AFTER, blip(196.0, dur=0.5, tau=0.16), 0.12, 0.05)
    mix.put(jam + AFTER + 0.16, blip(185.0, dur=0.6, tau=0.2), 0.12, 0.05)
    mix.put(second, whoosh(0.6, 240, 1500, peak=0.55), 0.20, 0.2)
    mix.put(second + 0.52, stamp(62), 0.42, 0.2)
    for i, note in enumerate((440.0, 554.37, 659.25)):
        mix.put(clear + AFTER + i * 0.09, blip(note, dur=0.7, tau=0.24), 0.10, -0.1 + 0.15 * i)
