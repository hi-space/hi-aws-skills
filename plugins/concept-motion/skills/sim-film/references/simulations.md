# Simulations

- [How it works](#how-it-works)
- [Commands](#commands)
- [The page contract](#the-page-contract)
- [Check what the film claims](#check-what-the-film-claims)
- [Kit](#kit)
- [What to take from the examples](#what-to-take-from-the-examples)
- [Format](#format)
- [Long renders](#long-renders)
- [Rules learned from these films](#rules-learned-from-these-films)

## How it works

1. A film is one HTML page: `sims/<film>/main.js`, bundled to `sims/dist/<film>.html` with three.js, fonts and CSS inside it. It works offline.
2. Its `render(t)` is a pure function of time. Heavy work (agents, paths, collisions) is simulated once when the page loads, so any frame can be drawn on demand.
3. `capture.mjs` opens the page in headless Chromium from a local file, steps `render(t)` frame by frame and pipes the pictures to ffmpeg. The video is exact at any size, however slow a frame is to draw. Nothing listens on a port and nothing is fetched.

Opened in a browser, the page plays live and loops: space pauses, ←/→ seek 2 s, r restarts, f fullscreen.

## Commands

Run them inside the film folder made by `new-film.mjs`.

```bash
node sims/build.mjs film                  # one film; without a name, all of them

# review sheet: one frame per listed second. Full-size frames land in out/sims/film-review-frames/
node sims/capture.mjs film --stills 0,4,8,12,16,20 --cols 3 --out out/sims/film-review.png
node sims/capture.mjs film --still 12.5   # one full-size PNG

# try a camera position without building again: x, y, z, target x, y, z, field of view
echo '{"look": [5.2, 2.6, 6.4, 0, 0.5, 0, 34]}' > look.json
node sims/capture.mjs film --config look.json --still 12.5 --out out/sims/look.png

# quick look at the motion, then the real thing
node sims/capture.mjs film --size 960x540 --fps 30 --out out/sims/film-draft.mp4
node sims/capture.mjs film --crf 17 --out out/sims/film-silent.mp4
```

| Flag | Meaning |
|---|---|
| `--size 1920x1080` | layout in CSS px (default) |
| `--dpr 1` | output pixels per CSS px: `--size 1080x1350 --dpr 1.3333` gives 1440x1800 |
| `--fps 60`, `--crf 16` | frame rate and quality (lower is better and larger) |
| `--from`, `--to` | part of the film, in seconds |
| `--config post.json` | merged over the film's `DEFAULTS` |
| `--music track.mp3` | mix in a track the user supplies. `beats.py` finds tempo, bars and the drop, places the window so that the drop lands about 40 % in, and hands the beat map to the film as `cfg.beats` |
| `--music-start 0 --no-sync` | use the audio as it is, for a sound bed made for this film |
| `--lufs -21` | loudness of audio added with `--music` |

Sound from a cue sheet is already mastered: add it with the plain ffmpeg line in SKILL.md, not with `--music`, which would level it again.

A config passed with `--config` is trusted input and may contain HTML. From a URL the page only accepts `title`, `accent`, `seed`, `theme`, `duration` and `nodirector`; `?config=` is ignored. `npm run test:sims` checks that.

## The page contract

```js
import {runSim} from '../kit/runtime.js';
import TL from './timeline.json';

const DEFAULTS = {duration: TL.duration, fps: TL.fps, watermark: '', hud: {enabled: false}, director: {enabled: false}};

runSim(DEFAULTS, async ({cfg, canvas, capture}) => {
  // build the scene; precompute anything stateful into arrays
  return {
    render(t) { /* draw second t from scratch */ return {}; },
    resize() {},
  };
});
```

- `render(t)` is pure: random numbers come from `rng(seed)` at load or `hash(n)`, never `Math.random`; no `Date`; nothing carried from one frame to the next. Capture calls it at arbitrary times, and parts rendered separately must join.
- Text on screen is ordinary HTML in `#app`, sized in `calc(N * 100vh / 1080)` so that one unit is one pixel at 1920x1080.
- Text that comes from outside the film (a user's file, a page) goes in with `textContent` or `esc()` from `kit/util.js`.
- `cfg.beats` (with `--music`) holds `beats`, `downbeats`, `kicks` and `drop` in seconds from the start. Put the big moments on them.
- In `timeline.json` every number is a moment in seconds, except keys that end in `Dur` (lengths) and in `Rate` (factors, such as `slowRate` for slow motion). The sheet and waveform tools rely on that.

## Check what the film claims

A number counted from the run changes whenever a rule or a moment changes, and so does every "grows", "first" and "never" in a caption. Keep the rules in a file of their own and let a second one recount them.

```js
// sims/film/sim.js: the rules. No three.js and no page in here, so Node can run it too.
import {rng} from '../kit/util.js';

/** Requests reach one server faster than it can answer. */
export const simulate = (tl) => {
  const r = rng(7);
  const requests = [];
  let free = 0; // when the server has finished the one before
  for (let t = tl.queue.flood; t < tl.duration; t += 0.2 + 0.2 * r()) {
    const start = Math.max(t, free);
    free = start + 0.5;
    requests.push({t, start, done: free});
  }
  return requests;
};
export const waiting = (requests, t) => requests.filter((q) => q.t <= t && q.start > t).length;
```

```js
// sims/film/check.mjs: recounts what captions and labels say, and fails when one is wrong.
import fs from 'node:fs';
import {simulate, waiting} from './sim.js';

const tl = JSON.parse(fs.readFileSync(new URL('./timeline.json', import.meta.url), 'utf8'));
const requests = simulate(tl);
let wrong = 0;
const claim = (text, holds, value) => {
  if (!holds) wrong++;
  console.log(`${holds ? 'ok   ' : 'WRONG'} ${text}: ${value}`);
};

const [from, to] = [waiting(requests, tl.queue.cap), waiting(requests, tl.queue.exit)];
claim('"the line grows"', to > from + 5, `${from}, then ${to} waiting`);
claim('"every answer takes half a second"', requests.every((q) => Math.abs(q.done - q.start - 0.5) < 0.01), '0.5 s');
process.exit(wrong ? 1 : 0);
```

`main.js` imports the same `sim.js`. Run `node sims/film/check.mjs` after every change to the rules or the timeline, one line for each number and each comparison on screen. Things that must not happen belong there too: two cards in the same place, a request that is never answered.

## Kit

| File | Gives you |
|---|---|
| `kit/runtime.js` | start-up, config merge, live loop, `window.SIM` for capture |
| `kit/util.js` | `through` (a camera path that does not stop at its keys), `prog`, `keyed`, `smooth`, `easeOutExpo`, `easeOutBack`, `easeInOutCubic`, `rng`, `hash`, `esc` |
| `kit/stage3d.js` | three.js renderer with bloom, camera, screen position of a 3D point |
| `kit/hud.js`, `kit/director.js` | an instrument frame and automatic camera cuts; every example turns both off |

## What to take from the examples

A technique, not a film: subject, place, colours, caption layout and story come from the plan.

| Technique | Where |
|---|---|
| Two worlds from one camera, joined by a moving seam or an opening circle | `sim-to-real/main.js`: the `mix` shader pass draws both renders |
| The same pose in both worlds | `sim-to-real/robot.js`: `pose()` writes the matrices both worlds use |
| 441 robots, each with its own attempts decided at load | `sim-to-real/main.js`: `robots`, `drawCrowd` |
| A rate counted from what is on screen | `sim-to-real/main.js`: `rateAt`. The learning curve behind it (`skill`) is scripted, so the film says what the number counts and nobody may quote it as a benchmark |
| Captions that change from light to dark exactly where the worlds change | `sim-to-real/main.js`: `words` and the clipped `.layer.day` |
| Labels that follow a 3D point | `sim-to-real/main.js`: `project` and `tag` |
| Legs that find their own footing on real page text | `crawlers/main.js`: words are measured, feet hit-test them |
| Agents steered to a target by a set second; threads from the scene to a panel | `dossier/main.js` |
| Cutaway, labelled flows, fly-through, exploded view | `engine/main.js`; its sound is a script of its own, `sound.py` |

Everything in the examples is invented: no real people, brands or domains. The figures in the `engine` captions are rounded textbook values.

## Format

`sim-to-real` is laid out for 1920x1080. `engine`, `crawlers` and `dossier` are laid out for 1080x1350: capture them with `--size 1080x1350`. At 1920x1080 they fill only the middle of the frame, so take their techniques, not their layout, into a wide film.

## Long renders

`render(t)` is pure, so a film can be captured in parts at the same time and joined without a seam. Cut at whole seconds and use the same `--crf` for all parts.

```bash
node sims/capture.mjs film --from 0  --to 18   --crf 17 --out out/sims/film-1.mp4 &
node sims/capture.mjs film --from 18 --to 36   --crf 17 --out out/sims/film-2.mp4 &
node sims/capture.mjs film --from 36 --to 54.5 --crf 17 --out out/sims/film-3.mp4 &
wait
printf "file '%s'\n" film-1.mp4 film-2.mp4 film-3.mp4 > out/sims/parts.txt
ffmpeg -y -f concat -safe 0 -i out/sims/parts.txt -c copy -movflags +faststart out/sims/film-silent.mp4
ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames -of csv=p=0 out/sims/film-silent.mp4
```

The frame count must equal length times fps. The 54.5 s robot film (3,270 frames) took about 100 s this way on a 14-core laptop. Three parts are enough: they share one GPU.

## Rules learned from these films

- Follow the camera path with stills between its keys, not only at them: it can pass through a wall or behind a post halfway.
- `kit/style.css` already styles `.cap`, `.title`, `.row`, `.sub` and `.ann`. Give the film's own elements other class names.
- Bloom eats detail. Keep glowing and additive layers under about 1.0 and raise them only for the hero moment.
- Glossy metal under a low sun gives white streaks. On large surfaces use roughness 0.45 or more and `envMapIntensity` around 0.5.
- One hero object beats a crowd. Parts that hide it move out of the way or fade.
- Chapters, one line of caption per step and labels with real numbers turn a simulation into an explanation.
- A camera that goes through the object is worth more than ten orbits.
- One NaN pixel turns the whole frame black through bloom: clamp the base of every `pow()` in a shader.
- A wide dark gradient shows bands in 8-bit video. A faint grain layer hides them.
