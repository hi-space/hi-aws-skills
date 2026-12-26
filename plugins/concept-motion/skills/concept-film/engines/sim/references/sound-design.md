# Sound design

Sound is what makes a film feel produced. The `sfx/` engine synthesises every sound in plain Python: no samples, no licences, no installs, the same output on every run. It reads the same `timeline.json` as the picture, so the two cannot drift apart.

| File | Role |
|---|---|
| `sfx/synth.py` | generators, each returns mono samples at 48 kHz |
| `sfx/mix.py` | `Mix`: places sounds in time, brings the mix to a loudness, writes the WAV |
| `sfx/dsp.py` | filters, oscillators and reverb for longer sound scripts such as `sound.py` in the engine example |
| `sims/<film>/cues.py` | the cue sheet: this film's sound |

```bash
python3 -m sfx --list                 # the generators and what each is for
python3 -m sfx sims/film/cues.py      # writes out/sims/film.wav
```

## A cue sheet

```python
from pathlib import Path
from sfx.synth import blip, chime, envelope, impact, pad, pop, riser, whoosh

HERE = Path(__file__).resolve().parent
TIMELINE = str(HERE / "timeline.json")
OUT = str(HERE.parents[1] / "out" / "sims" / f"{HERE.name}.wav")
TARGET_LUFS = -16.0

def score(mix, tl):
    s = tl["fail"]
    mix.put(s["cap"], whoosh(0.45, 700, 2600, peak=0.4), 0.07, pan=-0.5)
    for i, t in enumerate(s["tries"]):
        mix.put(t, pop(300 + i * 40, 120), 0.2, pan=-0.3)
```

- `mix.put(t, samples, gain, pan)`: `t` comes from `tl`, never a typed number. An offset from a beat is fine.
- Moments that only the simulation knows (every arrival, every failure) come from the simulation. A small `sims/film/events.mjs` imports `sim.js` and prints them as JSON; `score` reads it with `json.loads(subprocess.run(["node", str(HERE / "events.mjs")], capture_output=True, text=True, check=True).stdout)`. Then sound and picture follow the same run.
- `mix.put_stereo(t, left, right, gain)` for stereo sources such as `pad()`.
- `mix.typing(start, end, chars)`: one slightly different keystroke per character.
- Mastering is automatic. The engine clips softly and sets the gain to reach `TARGET_LUFS` with a true peak of −2 dBFS or lower, which leaves room for AAC. A mix of short hits with silence between them cannot reach the target without being crushed; it comes out quieter and the engine says so. Add something sustained (a pad, longer tails) instead of forcing it.

`examples/sim-to-real/cues.py` is a complete cue sheet: 175 sounds with the pad, in D major, resolving on the hero moment.

## What happens on screen, and its sound

| On screen | Generator | Notes |
|---|---|---|
| A line or word appears | `whoosh()`, `blip()` where it lands | short, airy |
| A badge or label pops in | `pop()` | raise the pitch along a sequence |
| Something snaps, grips or toggles | `click()`, `blip()` in key | |
| Something is drawn | `scratch()` | |
| Build-up | `riser()` | ends exactly on the hit; one large one per film |
| Success, arrival | `chime()` | a chord in key |
| Hero moment | `whoosh()` in, `impact()` on the hit | one impact per film |
| Many things at once | a few dozen `blip()`s that get denser | sample the crowd, do not sound every member |
| Under everything | `pad()` with an `envelope()` | duck it just before the hero moment |

Accent, do not narrate: not every motion needs a sound, and drift, grain and rotation stay silent.

## Levels and space

- Hero hits 0.25–0.35, supporting sounds 0.08–0.2, the pad about 0.03 and lower under the hero moment.
- Pan follows the position on screen (−1 left, +1 right).
- One key for the whole film. Pitch rises with progress and resolves on the payoff.
- When a film shows two states, each has its own sound.

## A new generator

A function in `sfx/synth.py` that returns a list of floats at `SR`. Its first docstring line says what it is for, and `--list` shows it. Use the module's `random` for noise so that every run stays the same, and build airy sounds on `bandnoise()`.

## Check

`node scripts/wave.mjs out/sims/film.mp4 --timeline sims/film/timeline.json --lufs -16` draws `out/wave.png`. Each blue line is a beat, and each hit should sit on one or a hair after it. A hit between lines means a typed time or an old WAV.
