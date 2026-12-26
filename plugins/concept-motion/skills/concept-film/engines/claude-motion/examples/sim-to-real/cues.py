"""Sound for this film. Every time comes from the timeline.json next to it.

    python3 -m sfx sims/<film>/cues.py      writes out/sims/<film>.wav

The virtual world is glassy (blips, clicks); the real one is warmer and lower.
Key: D major, resolving on the hit where the skill reaches the real robot.
"""

from pathlib import Path

from sfx.synth import blip, chime, click, envelope, impact, pad, pop, riser, whoosh

HERE = Path(__file__).resolve().parent
TIMELINE = str(HERE / "timeline.json")
OUT = str(HERE.parents[1] / "out" / "sims" / f"{HERE.name}.wav")
TARGET_LUFS = -16.0

OPEN = [146.83, 220.0, 293.66, 369.99]
VIRT = [123.47, 185.0, 293.66, 369.99, 554.37]
CROWD = [98.0, 196.0, 293.66, 369.99, 493.88]
WAIT = [110.0, 220.0, 293.66, 329.63, 493.88]
REAL = [146.83, 220.0, 293.66, 369.99, 440.0, 659.25]
STEPS = [293.66, 369.99, 440.0, 554.37, 587.33, 739.99, 880.0]


def score(mix, tl):
    a, b, f, c, v, m, w, e = (tl[k] for k in ("intro", "build", "fail", "crowd", "vary", "move", "work", "end"))
    dur, put = tl["duration"], mix.put
    vol = envelope([(0, 0.5), (0.8, 1), (c["pull"], 0.9), (c["wide"], 1.25), (m["drop"], 1.1), (m["hit"] - 0.1, 0.35),
                    (m["hit"] + 0.8, 1.3), (dur - 1.8, 1.1), (dur, 0)])
    mix.put_stereo(0, *pad(dur, [(0, OPEN), (a["sweep"], VIRT), (c["pull"], CROWD), (v["dive"], VIRT), (m["gather"], WAIT), (m["hit"], REAL)], volume=vol, detune=0.0, tremolo=0.11), gain=0.028)

    def job(t0, d, ok, warm, gain=1.0, grab_pan=-0.35):
        """Servo hum, grip click and drop of one pick. Phases match robot.js."""
        base = 0.72 if warm else 1.0
        put(t0 + 0.02 * d, whoosh(0.2 * d, 320 * base, 760 * base, peak=0.5, q=2.2), 0.07 * gain, -0.2)
        put(t0 + 0.42 * d, click(1500 * base), 0.2 * gain, grab_pan)
        if ok:
            put(t0 + 0.5 * d, whoosh(0.26 * d, 360 * base, 820 * base, peak=0.5, q=2.2), 0.07 * gain, 0.1)
            put(t0 + 0.885 * d, pop(260 * base, 110 * base, 0.18), 0.32 * gain, 0.4)

    for cap in (b, f, c, v, m, w):
        put(cap["cap"], whoosh(0.45, 700, 2600, peak=0.4), 0.07, -0.5)

    # opening: one object crosses the seam
    job(a["pick"], a["pickDur"], True, True)
    put(a["sweep"], whoosh(a["sweepEnd"] - a["sweep"], 400, 3000, peak=0.6), 0.2, 0.3)

    # an identical world
    put(b["scan"], riser(b["scanEnd"] - b["scan"], 300, 1800), 0.07, 0.2)
    put(b["joints"], pop(880, 520), 0.16, 0.4)
    put(b["cubeLand"], pop(300, 120, 0.2), 0.36, -0.2)
    put(b["cubeLand"] + 0.34, pop(280, 120), 0.18, -0.2)
    put(b["cubeLand"] + 0.68, pop(260, 120), 0.08, -0.2)

    # trying and failing
    for i, (t0, d) in enumerate(zip(f["tries"], f["durs"])):
        win = i == len(f["tries"]) - 1
        job(t0, d, win, False, 1.0 if d > 1 else 0.55)
        if not win:
            t = t0 + d * (0.68 if i % 2 else 0.5)
            put(t, blip(185.0, 0.3, 0.09), 0.2 if d > 1 else 0.12, 0.1)
            if i % 2:
                put(t + 0.03, pop(240, 110), 0.22 if d > 1 else 0.12, 0.0)
    put(f["success"], chime([587.33, 739.99, 880.0, 1174.66], 1.8, 0.6), 0.2, 0.2)

    # the crowd appears in a widening ring, then succeeds more and more often
    put(c["pull"], whoosh(c["wide"] - c["pull"], 250, 1500, peak=0.45), 0.14)
    span = c["spawnEnd"] - c["spawn"]
    for i in range(26):
        k = (i / 26) ** 0.8
        put(c["spawn"] + span * k, pop(500 + 700 * k, 300 + 400 * k, 0.1), 0.09 * (1 - 0.5 * k), ((i * 7) % 11) / 5.5 - 1)
    t, i = c["wide"], 0
    while t < v["dive"]:
        k = (t - c["wide"]) / (v["dive"] - c["wide"])
        put(t, blip(STEPS[(i * 3) % 7] * (2 if i % 3 else 1), 0.3, 0.09), 0.03 + 0.05 * k, ((i * 5) % 9) / 4.5 - 1)
        t += 0.4 - 0.29 * k
        i += 1

    # conditions change
    put(v["dive"], whoosh(v["low"] - v["dive"], 1600, 300, peak=0.5), 0.14)
    for i in range(12):
        put(v["change"] + i * 0.42, click(900 + (i * 5 % 7) * 260), 0.09, ((i * 4) % 7) / 3.5 - 1)
        put(v["change"] + 0.2 + i * 0.42, blip(STEPS[(i * 2) % 7], 0.35, 0.1), 0.05 + 0.004 * i, ((i * 3) % 7) / 3.5 - 1)

    # everything learned gathers, drops into the robot, and the world turns real
    n = 34
    for i in range(n):
        k = i / n
        put(m["gather"] + (m["gatherEnd"] - m["gather"]) * k, blip(STEPS[i % 7] * 2, 0.35, 0.1), 0.025 + 0.045 * k, (1 - k) * (((i * 5) % 9) / 4.5 - 1))
    put(m["gather"] + 0.6, riser(m["hit"] - m["gather"] - 0.6), 0.16)
    put(m["hit"], impact(), 0.34)
    put(m["hit"], chime([293.66, 440.0, 587.33, 739.99, 1174.66], 2.8, 1.1), 0.24)
    put(m["hit"] + 0.02, whoosh(m["open"] - m["hit"], 3800, 300, peak=0.2, q=0.6), 0.16)

    # at work
    for i, t0 in enumerate(w["picks"]):
        job(t0, w["dur"], True, True, 1.15)
        put(t0 + 0.9 * w["dur"], blip(STEPS[i * 2], 0.6, 0.2), 0.12, 0.35)

    # both worlds again
    put(e["sweep"], whoosh(e["sweepEnd"] - e["sweep"], 2600, 500, peak=0.6), 0.18, -0.4)
    put(e["line1"], blip(293.66, 0.7, 0.25), 0.14, -0.4)
    put(e["line2"], blip(440.0, 0.7, 0.25), 0.14, 0.4)
    job(e["pick"], e["pickDur"], True, True)
    put(e["pick"] + 0.89 * e["pickDur"], chime([587.33, 880.0, 1174.66], 1.6, 0.6), 0.12, 0.2)
