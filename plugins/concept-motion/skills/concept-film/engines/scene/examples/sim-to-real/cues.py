"""The sound of "sim to real": every sound belongs to something seen at that second.

    python3 -m sfx cues.py      writes assets/audio/mix.wav

Each time is the moment in the picture plus one frame. The bed is minor while the real robot fails and
opens into major when practice starts, when the policy is plugged in and when the tilted box is lifted.
"""

import math
import random

from sfx.synth import SR, blip, chime, click, envelope, pad, pop, whoosh

DURATION = 40.0
OUT = "assets/audio/mix.wav"
TARGET_LUFS = -15.0

BED = [
    (0.0, [110.0, 164.81, 220.0, 261.63]),  # the real robot fails
    (7.0, [87.31, 130.81, 174.61, 220.0, 261.63]),  # practice begins
    (13.5, [98.0, 146.83, 196.0, 246.94, 293.66]),  # the conditions change
    (22.0, [87.31, 130.81, 174.61, 261.63, 349.23]),  # experience becomes one policy
    (25.0, [130.81, 164.81, 196.0, 261.63, 329.63]),  # it is plugged in and works
    (29.8, [110.0, 164.81, 220.0, 261.63]),  # a tilted box: it fails again
    (33.5, [98.0, 146.83, 196.0, 293.66]),  # that failure is practised
    (35.8, [130.81, 196.0, 261.63, 329.63, 392.0]),  # and lifted
]
VOLUME = [(0, 0.5), (1.0, 1), (5.9, 0.9), (7.4, 1.1), (22, 1.1), (25.2, 1.3), (29.8, 1.1), (30.6, 0.85), (33.5, 1), (36.2, 1.3), (38.6, 1.35), (40, 0)]

# (second, weight 0..1, gain, pan): what lands
LANDS = [
    (1.538, 0.5, 0.25, 0.1),  # the box slips and drops
    (3.258, 0.9, 0.34, 0.0),  # the gripper is pushed into the bench
    (5.368, 0.7, 0.36, 0.5),  # the thrown box hits the cone
    (8.408, 0.2, 0.16, -0.1),
    (9.788, 0.25, 0.16, 0.1),  # practice drops are light
    (17.388, 1.0, 0.30, 0.0),  # the heavy box
    (25.038, 0.6, 0.28, 0.0),  # the policy is docked
    (29.118, 0.3, 0.18, 0.2),
    (31.238, 0.5, 0.25, 0.1),
    (32.238, 0.55, 0.25, 0.2),  # the tilted box is dropped twice
    (34.238, 0.2, 0.16, 0.0),
    (38.338, 0.4, 0.24, 0.1),  # the tilted box is set down
]
# (second, pitch, gain, pan): what snaps into place
SNAPS = [
    (0.438, 1700, 0.13, 0.1),
    (7.138, 1300, 0.14, -0.15),
    (7.398, 1500, 0.14, -0.05),
    (7.658, 1700, 0.14, 0.05),
    (7.918, 1950, 0.14, 0.15),  # the robot is assembled, part by part
    (14.388, 1800, 0.14, 0.0),
    (14.888, 1500, 0.13, 0.0),
    (15.388, 1900, 0.14, 0.0),
    (16.638, 1600, 0.14, 0.0),
    (18.888, 1850, 0.14, 0.0),
    (19.388, 1550, 0.13, 0.0),
    (19.888, 1950, 0.14, 0.0),  # one condition after another
    (25.988, 1400, 0.16, -0.4),
    (26.588, 1650, 0.16, 0.0),
    (27.088, 1900, 0.16, 0.4),  # see, decide, move
    (27.948, 1750, 0.14, 0.1),
    (37.148, 1750, 0.14, 0.1),  # the gripper closes
]
# (second, seconds, from Hz, to Hz, gain, pan): what moves through the air
MOVES = [
    (4.773, 0.55, 400, 1500, 0.26, 0.3),  # the box is thrown
    (5.683, 1.5, 300, 1900, 0.30, 0.0),  # into the monitor
    (10.173, 0.6, 350, 1200, 0.18, 0.0),  # one robot becomes a fleet
    (20.473, 0.6, 1200, 400, 0.18, 0.0),
    (22.783, 1.6, 1700, 320, 0.28, 0.0),  # the policy leaves the screen
    (32.183, 1.3, 320, 1700, 0.24, -0.2),  # the failure goes back in
    (36.123, 0.6, 1300, 420, 0.20, 0.0),
]
POPS = [(15.823, 420, 0.13), (18.073, 480, 0.13), (35.623, 540, 0.13)]


def thud(weight):
    """A box landing: a low body that falls in pitch under a short knock."""
    out, phase, low = [], 0.0, 0.0
    base, tail = 80 - 28 * weight, 0.05 + 0.09 * weight
    for k in range(int(0.5 * SR)):
        t = k / SR
        phase += 2 * math.pi * (base + 60 * math.exp(-t / 0.02)) / SR
        low += 0.14 * (random.uniform(-1, 1) - low)
        out.append(math.sin(phase) * math.exp(-t / tail) + low * math.exp(-t / 0.018) * 1.7)
    return out


def crack():
    """The gripper breaks: four dry snaps and a little ringing metal."""
    out = [0.0] * int(0.45 * SR)
    for at, level in ((0.0, 1.0), (0.023, 0.7), (0.058, 0.45), (0.121, 0.3)):
        for k in range(int(at * SR), len(out)):
            t = k / SR - at
            ring = sum(math.sin(2 * math.pi * f * t) for f in (1730, 2480, 3910)) * math.exp(-t / 0.035) * 0.16
            out[k] += level * (random.uniform(-1, 1) * math.exp(-t / 0.0045) + ring)
    return out


def score(mix, tl):
    mix.put_stereo(0, *pad(tl["duration"], BED, volume=envelope(VOLUME)), gain=0.046)
    for t, weight, gain, pan in LANDS:
        mix.put(t, thud(weight), gain, pan)
    for t, pitch, gain, pan in SNAPS:
        mix.put(t, click(pitch, dur=0.045), gain, pan)
    for t, seconds, low, high, gain, pan in MOVES:
        mix.put(t, whoosh(seconds, low, high, peak=0.55), gain, pan)
    for t, pitch, gain in POPS:
        mix.put(t, pop(pitch, pitch * 1.6), gain, 0.0)

    mix.put(3.313, crack(), 0.24, 0.05)
    for i, note in enumerate((349.23, 440.0, 523.25, 698.46, 880.0)):  # experience gathers
        mix.put(22.463 + 0.11 * i, blip(note, dur=0.6, tau=0.2), 0.06, -0.3 + 0.15 * i)
    mix.put(25.133, chime((523.25, 659.25, 783.99), dur=1.8, tau=0.6), 0.12, 0.0)
    mix.put(38.463, chime((523.25, 783.99, 1046.5), dur=1.5, tau=0.6), 0.13, 0.0)
