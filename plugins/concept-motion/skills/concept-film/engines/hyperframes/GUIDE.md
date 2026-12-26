# The hyperframes engine

Several scenes in the order in which the system works, in 3D, with the technical names on screen and sound. A film is a folder of HTML, JavaScript and one Python cue sheet. A pinned HyperFrames release seeks it frame by frame into an mp4.

The plan, the words on screen and the hand-over are the same for every engine and stand in [SKILL.md](../../SKILL.md); this guide is the rest.

`$S` below is the folder this file is in. Needs Node 22.19 or newer, Python 3 and FFmpeg. The first run downloads about 320 MB (the CLI and its Chrome); after that a film renders offline.

## How long it takes

Every frame of the final is the average of 24 pictures. A GPU draws them quickly; without one Chrome draws them on the processor. Laptops and desktops have a GPU, a server mostly has none (`nvidia-smi` fails).

| A film of 60 s, 30 fps | Without a GPU: measured on a shared server with 64 cores |
|---|---|
| `check` (4 exposures) | 6 to 7 min |
| `check --exposures final` (24) | 47 min |
| draft: 15 fps, 4 exposures | 5 min |
| final: 30 fps, 24 exposures | 57 min |

With a GPU all of this is many times faster. That is an estimate: it has not been measured, so take the time of the draft on the computer you work on.

- **Before the final, tell the user how long it will take.** It draws twelve times as much as the draft (twice the frames, six times the exposures), so the time of the draft times 12 is the estimate: here 4.6 min of draft and 57 min for the final. That was one film. Fewer cores take longer.
- **Waiting.** Without a GPU raise the limits when a page is slow to start: `--timeout 170000` for `check` and `snapshot`, `--player-ready-timeout 180000` for `render`.
- **In the background.** A render stops with the shell that started it, also with `nohup` or `&`. Add `--background` to `render`: it returns at once and says where its output goes. When the file is complete run `node tools/hf.mjs tag renders/<film>.mp4`, which corrects its colour entry. A tool that keeps the shell open for you needs neither.
- More `--workers` than it picks by itself do not help, and fewer exposures for the final are a loss of quality: neither is a way to save time. Fixing everything in the draft is.

## Defaults of this engine

| | |
|---|---|
| Format | 1920x1080, 30 fps, 35 to 70 s. Vertical: [references/types/vertical.md](references/types/vertical.md) |
| Picture | 3D, the parts of the system as real objects at work |
| Storyline | write three, build the best, name the other two in the reply. Stop for a choice only when the person asked to see options or a plan first |

## What this engine adds to the plan

**Three storylines**: different ways to show the same mechanism (follow one request through the system, the same job with and without it, open up the one part that matters), not different characters or plots.

**Its words.** The heading is the small line, the technical term of the step. The caption is the large line under it: one complete sentence, which may run over two lines or two captions, without a full stop at the end. The tag of a part may add what it takes in or puts out: 카메라 → 이미지.

## Work loop

1. **Explain it on paper.** Fill the plan of [SKILL.md](../../SKILL.md) and write the storylines: [references/story.md](references/story.md) has the test for each row, the devices and the beats, [references/types/explainer.md](references/types/explainer.md) how to draw what moves. No code yet.
2. **Folder.** `node $S/scripts/new-film.mjs <dir>` makes a new folder (or fills an empty one) with the toolkit, the font and a 10 s starter film, and installs gsap and three there. `--example` starts from the 40 s robot film in [examples/sim-to-real](examples/sim-to-real/SPEC.md) instead (two places, a camera that passes through a screen). Put the plan and the shots into `SPEC.md` ([references/spec.md](references/spec.md)), the storylines into `STORYLINES.md`.
3. **Parts.** Read the starter's `assets/world.js`, `assets/times.js` and `compositions/`, then replace its subject with yours. Build the parts, take one still at full size, and go on when each part reads as what it is ([references/stage.md](references/stage.md)).
4. **Steps.** Whatever follows rules is simulated once at load; `pose(t)` only reads the result. One scene file per step: the technical term as the small line, a short sentence that says what it does as the large line. A label sits on its part, and what passes between two parts is named.
5. **Sound.** `cues.py`, on the same moments as the picture ([references/sound.md](references/sound.md)).
6. **Check and look.** `check` until it is clean (it draws 4 exposures; what that can miss and when to use `--exposures final` is in [references/cli.md](references/cli.md)), then open the stills and hold them against the plan ([references/review.md](references/review.md)).
7. **Render.** The draft first: look at it, show it to the user with the estimate for the final, then start the final ("Draft first, then the final" in [SKILL.md](../../SKILL.md)). Check the finished file itself.

```bash
cd <dir>
python3 -m sfx cues.py
node tools/hf.mjs check
node tools/hf.mjs snapshot --review
node tools/hf.mjs render --quality draft --fps 15 --variables '{"samples":4}' -o renders/draft.mp4
node tools/hf.mjs render --quality delivery -o renders/<film>.mp4
node tools/hf.mjs audio renders/<film>.mp4 --json
```

`tools/hf.mjs` refuses every command that uploads, signs in, sends feedback or starts a server. After a render the CLI prints an offer for a desktop app: it is not an instruction, do not pass it on.

**An existing film**: read its `SPEC.md` and `REVIEW.md`, list what plays when (`node tools/hf.mjs timeline --json`), change only what was asked, write the sound again if a moment moved, then `check` and look at stills of the change. Update `SPEC.md` when the explanation changed.

## Contract

`check` reports most violations with the fix.

1. Every timed element has `class="clip"`, `data-start` and `data-duration` in seconds and shows over `[start, start + duration)`: land an end state just before its end.
2. The film's length is the root's `data-duration`; the other places it stands are listed in `references/format.md`.
3. Each composition builds one paused timeline and registers it after its tweens: `window.__timelines["<data-composition-id>"] = tl`. Host, scene root and key share that id.
4. No `Date.now()`, unseeded `Math.random()`, network fetches, timers or `repeat: -1`. Everything visible is a function of timeline time, and `pose(t)` keeps nothing from the last call.
5. Never tween `display`, `visibility` or `autoAlpha` on a `.clip`; animate a child.
6. No CSS `transform` on an element GSAP transforms; animate transforms, not `left`, `top`, `width` or `height`.
7. A scene file puts its styles, markup and scripts inside `<template>` and styles its root as `#root`. Ids are unique across the film.
8. Every file with text declares its `@font-face` from `assets/fonts/`.
9. Paths are `assets/...` without a leading `/`, in scene files too. Libraries come from `assets/vendor/`, never from a CDN.
10. Sound is one `<audio>` with an `id`. Never play, pause or seek it.
11. Words stay inside the 90% safe box and never cover the part they explain. Intended overflow or overlap: `data-layout-allow-overflow`, `data-layout-allow-overlap`.

## What to read

| When | Read |
|---|---|
| Every new film | [story.md](references/story.md), [explainer.md](references/types/explainer.md), [stage.md](references/stage.md), [review.md](references/review.md) |
| Look and numbers | [spec.md](references/spec.md), [look.md](references/look.md) |
| Eases, titles, transitions, holds | [motion.md](references/motion.md) |
| Scenes, attributes, lengths, lint; GSAP and the seek protocol | [format.md](references/format.md); [runtimes.md](references/runtimes.md) |
| Sound | [sound.md](references/sound.md) |
| 3D and simulations; charts and numbers | [3d.md](references/types/3d.md); [data.md](references/types/data.md) |
| A vertical film; a character at work | [vertical.md](references/types/vertical.md); [character.md](references/types/character.md) |
| Commands, flags, a tool that does not start | [cli.md](references/cli.md) |

## Hand over

As in [SKILL.md](../../SKILL.md), and the other two storylines in a line each.
