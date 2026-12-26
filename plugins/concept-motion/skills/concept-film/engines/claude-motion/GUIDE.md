# The claude-motion engine

One continuous scene in which a system does its real job while the camera moves around it. The scene is a web page whose `render(t)` is a pure function of time. It is captured frame by frame to video, and the same page also plays offline as one HTML file.

The plan, the words on screen and the hand-over are the same for every engine and stand in [SKILL.md](../../SKILL.md); this guide is the rest.

`$S` below is the folder this file is in. Needs Node 20 or later, Python 3, ffmpeg and a Chromium (`npx playwright install chromium`, or `$CHROMIUM`).

**How long it takes.** Stills and checks take seconds, also without a GPU: seven stills took 12 s on a shared server. The capture is the long part. There 3 s of film (180 frames of the robot example) took 73 s in one piece and 33 s in three parts at the same time, so a film of 60 s is an estimate of 25 min, or 11 min in three parts ("Long renders" in [references/simulations.md](references/simulations.md)). With a GPU the 54.5 s robot film took about 100 s in three parts on a laptop. First capture a draft (`--size 960x540 --fps 30`), show it to the user, and tell them the estimate for the final: the capture prints its pace.

## Defaults of this engine

| | |
|---|---|
| Format | 1920x1080, 60 fps, 40 to 60 s |
| Numbers | counted from what moves on screen and recounted by a small check; the other sources as in SKILL.md |
| AI models, companies, products | drawn as what they do in this film; colours come from the subject or from the user's brand |
| Engine | the `sims/` page. Remotion only when the user asks for it: [references/remotion.md](references/remotion.md) |

## What this engine adds to the plan

`sims/<film>/plan.md` comes with two empty tables: the eight rows of [SKILL.md](../../SKILL.md), and the one below. Fill them in before any code and before opening an example: a plan written next to a finished film turns into that film. "Why" is here what on screen proves the reason. Note the source of every term and claim in `plan.md` now, not after the render.

**How it is shown** (this film's own answers)

| Part | Decide |
|---|---|
| Subject and place | the system's own object doing its real job, somewhere that job is done |
| Hero moment | the one change everything builds up to |
| Camera | one path without cuts, and what each move lets the viewer see |
| Ending | what the last frame says that the first could not |
| Captions | each has the step's technical name as a small label, a short heading that is a noun phrase, and one or two sentences: what happens, and how or why. Where they stand and how they look belongs to this film |
| Palette | from the subject or the user's brand |

**Its captions** are one or two complete sentences with their full stops.

**Devices, only when the subject asks for one.** None is required, and a film rarely needs more than two.

| Device | Fits when |
|---|---|
| two states in one frame, split or joined by a seam | the point is the difference between them |
| many copies at once | the number itself is the explanation |
| a number the viewer can count along with | a claim about rate or amount has to be believed |
| time slows or stops | too much happens in one instant to follow |
| drawing on the scene itself: paths, ranges, predictions | the mechanism is invisible |
| back to the opening frame | the same view now means something else |

**Not a copy.** Compare the plan with the examples, and with the last film made for this user: subject, place, palette, caption layout, transitions, hero moment, ending. If two or more are the same, change the plan. A topic close to an example (robots, simulation, training) needs this most: choose another machine in another place.

## Build it

1. **Folder.** `node $S/scripts/new-film.mjs <dir>` copies the toolkit and an empty stage into `<dir>` as `sims/film/` and installs pinned packages there. The examples are for technique: look up the one you need in "What to take from the examples" in [references/simulations.md](references/simulations.md) and read that part. Start from a whole example (`--from sim-to-real`, `engine`, `crawlers` or `dossier`) only when the user asks for that film or a variation of it.
2. **Timeline.** Every beat is a named second in `sims/film/timeline.json`. Picture and sound both read it.
3. **Subject.** Model it first and look at one still at full size until it is recognisable and well lit.
4. **Motion.** Anything that moves by its own rules is simulated once when the page loads; `render(t)` only reads the result. The rules live in `sims/film/sim.js`, and `sims/film/check.mjs` recounts what the captions claim. Contract, check, kit and techniques: [references/simulations.md](references/simulations.md). Easing, timing, type and colour in numbers: [references/motion-design.md](references/motion-design.md).
5. **Review.** Stills at every beat, look, fix, repeat: [references/review-loop.md](references/review-loop.md).
6. **Sound.** A cue sheet `sims/film/cues.py` on the same timeline: [references/sound-design.md](references/sound-design.md).
7. **Capture**, add the sound, check the finished file.

```bash
cd <dir>
node sims/build.mjs film
node sims/capture.mjs film --stills 0,6,14,24,32,40,50 --cols 4 --out out/sims/film-review.png
python3 -m sfx sims/film/cues.py                                            # out/sims/film.wav
node sims/capture.mjs film --crf 17 --out out/sims/film-silent.mp4
ffmpeg -y -i out/sims/film-silent.mp4 -i out/sims/film.wav -map 0:v -map 1:a \
  -c:v copy -c:a aac -b:a 256k -movflags +faststart -shortest out/sims/film.mp4
node scripts/sheet.mjs --video out/sims/film.mp4 --timeline sims/film/timeline.json
node scripts/wave.mjs out/sims/film.mp4 --timeline sims/film/timeline.json --lufs -16
```

A long capture finishes sooner in parts that run at the same time: "Long renders" in [references/simulations.md](references/simulations.md).

## Finished when

- The captions, read alone from first to last, explain how the thing works and why, and every technical term in them is right.
- `node sims/film/check.mjs` passes for every number and comparison taken from the simulation.
- Next to the examples it is clearly another film: "Not a copy" still holds for the finished frames.
- Frame 0 is already a complete picture.
- Each caption stays at least 5 s and says what is moving at that moment.
- At 1920x1080 a heading is 72 px or larger, a sentence 34, a label 28, a source or "example" line 24.
- The same second drawn twice gives the same picture (the repeat check in the review loop).
- The finished mp4 has been probed (size, fps, length, sound) and every contact sheet of it has been opened and looked at.

## Hand over

- `out/sims/film.mp4`, `sims/dist/film.html` (the same film without sound, plays offline and loops), and one still for a cover.
- A smaller copy when it will be mailed or put in slides: `ffmpeg -i film.mp4 -c:v libx264 -crf 26 -c:a copy film-small.mp4` brings about 75 MB down to 23 MB.
- In a few lines what [SKILL.md](../../SKILL.md) asks for.
