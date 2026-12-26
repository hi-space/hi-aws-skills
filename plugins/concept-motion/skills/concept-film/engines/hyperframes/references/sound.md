<!-- Rewritten for the hyperframes engine from sound.md of HyperFrames v0.10.70 (Apache-2.0): sound is synthesised from a cue sheet instead of fetched. See ../UPSTREAM.md. -->

# Sound

Sound is half of how a film feels, and a viewer notices a silent one before any frame. Here it is synthesised on this computer from a cue sheet, `cues.py`, into one file, `assets/audio/mix.wav`. Python 3 standard library only: no account, no download, no licence to clear.

```bash
python3 -m sfx cues.py     # writes assets/audio/mix.wav and prints loudness and true peak
python3 -m sfx --list      # the sound generators and what each is for
```

Run it again after every change of timing. A 10 s film takes about 3 s, a 40 s film about 20 s.

## The cue sheet

```python
from sfx.synth import click, envelope, pad, whoosh

TIMELINE = "assets/times.js"   # the moments the picture uses too; or DURATION = 40.0
TARGET_LUFS = -15.0

def score(mix, tl):
    mix.put_stereo(0, *pad(tl["duration"], [(0, [110.0, 164.81, 220.0]), (6, [130.81, 196.0, 261.63])]), gain=0.03)
    mix.put(1.30, click(1700), 0.14, pan=0.1)
    mix.put(4.77, whoosh(0.55, 400, 1500), 0.26)
```

Keep the moments in one file that picture and sound both read (`assets/times.js` in the starter film): move a moment there and both follow. A sound the engine lacks is a small function in `cues.py`; the starter's `stamp()` and the example's `thud()` and `crack()` show how.

## Rules

- **Every sound has a cause on screen**: something lands, snaps, starts, passes or breaks. Few and exact; too many read as a template.
- **One frame after its picture** (1/30 s). Light arrives before sound, and an early sound feels wrong sooner than a late one.
- **The sound of the thing**: a box is a low thud, a gripper a dry click, a packet a light tick. Weight lowers the pitch and lengthens the tail.
- **Never the same take twice in a row**: vary the pitch by a few percent and the pan with the position on screen.
- **The bed acts out the explanation**: narrow or minor while the job fails without the mechanism, open when the mechanism works. Change the chord at the change of step, not on a grid.
- **One big moment**: a riser into an impact, or a chime, once in the film, where the cause takes effect.
- A bed with most of its energy under 150 Hz plays as nothing on a phone speaker. Give the chord a note above 200 Hz.

| Sound | Only on |
|---|---|
| `click`, `blip` | a part snapping into place, a check passing, a step starting |
| `pop` | a label or a number landing |
| `whoosh` | the camera or a large object moving fast |
| `impact`, or a thud of your own | something heavy landing |
| `riser` into `impact` | the moment the reason is seen, once |
| `chime` | the result, once |

## Levels

The mix is finished to −15 LUFS with the true peak under −2 dBFS, so it stays under −1 dBTP after AAC. The printed `drive` says how hard the limiter worked: up to about 2 is clean. Above that the hits are too loud against the bed; lower them or raise the bed.

After the render, measure the file: `node tools/hf.mjs audio renders/<film>.mp4 --json` shows that sound is there, where it hits (`onsets.events`) and how loud it is. Its peak is that of the wave, and a very low thud wins there without sounding loud. This lists the loudest seconds as the ear weighs them (LUFS, second):

```bash
ffmpeg -nostdin -v error -i renders/<film>.mp4 -vn -af "ebur128=metadata=1,ametadata=print:key=lavfi.r128.M:file=-" -f null - | awk -F'[:=]' '/pts_time/{t=$NF} /r128.M/{print $NF, t}' | sort -rn | head -3
```

The first line should be the one big moment. Say in the delivery note that the sound was measured, not heard.

## When the request asks for something else

- **Silence** (a loop on a slide, a muted feed): remove the `<audio>` from `index.html`.
- **Their own music or recorded voice**: put the file in `assets/audio/`, add a second `<audio>` with its own `id`, and lower the bed (`data-volume="0.5"` on `#mix`). With a voice, time each step to the word that names it.
- **A synthetic voice**: this skill does not make one. Say so and offer the film with on-screen text.
