# The explainer-video engine

An explanation set where the thing really works: a machine in its place, opened while it runs, its parts named, the material followed through it. The film is a web page, three.js for the place and the machine and a canvas for the words. The same page is drawn horizontal or vertical.

The plan, the words on screen and the hand-over are the same for every engine and stand in [SKILL.md](../../SKILL.md); this guide is the rest.

`$S` below is the folder this file is in. Needs Node 20 or newer, Python 3 with numpy, scipy and Pillow, ffmpeg, and Chrome, Chromium, Brave or Edge. `new-film.mjs` says what is missing.

**How long it takes.** Stills and the text check take seconds, also without a GPU: the check of a 22 s film took 11 s on a shared server. The final build draws about two frames a second there (measured on 3 s of the valve film), so 45 s of film at 30 fps is an estimate of 12 min; with a GPU it is faster, not measured here. First build the draft (`--scale 0.5`), show it to the user, and tell them the estimate for the final: the build prints how much time is left.

## Defaults of this engine

| | |
|---|---|
| Format | 1920x1080, 30 fps, 24 to 60 s. Vertical (1080x1920) from the same page when it is asked for |
| Picture | the real place and the real machine in 3D |

## What this engine adds to the plan

After the eight rows of [SKILL.md](../../SKILL.md), decide how it is shown:

| Part | Decide |
|---|---|
| Place | where this really happens, in which light. Software and services get the hardware they run on, or solid objects that carry their real names |
| What is opened | the machine that does the work: whole first, then cut, transparent or pulled apart for the step that needs it, then closed again |
| Drive | one value that moves everything linked to it (a stroke, a lift, an angle), with the real geometry |
| Colour | one for each quantity, one for failure, one for the part the film is about, the same in every shot |
| Camera | from the whole to the part that matters and back; still while something is read or compared |
| Captions | one for each step: what happens, and how or why |

**Its captions** are one or two complete sentences, with a full stop only between them.

Both tables and the shot list go into `film/plan.md`. The template is [toolkit/film/plan.md](toolkit/film/plan.md), a filled one is [examples/sim-to-real/plan.md](examples/sim-to-real/plan.md).

## Build it

1. **Folder.** `node $S/scripts/new-film.mjs <dir>` copies the engine, the font, six demos in `styles/` and a small working film (two gears, 5 s), and installs pinned packages there. `--from ball-valve` starts from a 22 s cutaway (a valve sawn open, its ball turning, water running through), `--from sim-to-real` from the 40 s robot film (two places, split screen), `--from sim-to-real-short` from the 76 s one (both formats). After `--from`, write a new plan from the template.
2. **Machine.** Open the demo that has your problem ([references/styles.md](references/styles.md)), then model the subject with `Kit` ([references/runtime.md](references/runtime.md)); what has to be seen from inside is built from its section with `turned` and `prism`. Take one still at full size. Go on when it is recognisable without a label.
3. **Light and camera.** One world, one sun, a camera path from the whole to the part and back: [references/direction.md](references/direction.md).
4. **Motion.** Compute everything linked from the one drive value. Whatever follows rules (a fall, a queue, a learning curve) is computed once when the page loads.
5. **Names and captions.** Each name beside its part with a line to it (`drawPartName`), each caption on the step it explains.
6. **Look.** Stills in every shot, open them, fix, repeat. Then the text check. A vertical film is composed again, not cropped: [references/aspects-and-checks.md](references/aspects-and-checks.md).
7. **Sound.** One event for each thing that is seen to happen, at the time the motion gives: [references/sound-and-voice.md](references/sound-and-voice.md).
8. **Build**, and check the finished file itself.

```bash
cd <dir>
node core/render/stills.mjs film --sheet out/sheet.jpg                # eight moments; your own: --at 3,7.5
node core/render/stills.mjs film --at 7.5 --scale 1 --out out/full    # one at full size, to judge small text and edges
node core/render/readcheck.mjs film                                   # text, errors and missing files, every format
node core/build-film.mjs film --scale 0.5 --out out/draft.mp4         # timing and sound
node core/build-film.mjs film --out out/film.mp4 --poster out/poster.jpg --poster-time 7.5
node core/build-film.mjs film --aspect 9:16 --out out/film-9x16.mp4   # when a vertical one is wanted
```

**An existing film**: read its `film/plan.md`, change only what was asked, look at stills of the change, run the text check, build again. Update the plan when the explanation changed.

**Voice**: only when the user asks. `--voice-file` (a recording) and `--local-voice` (the macOS voice) stay on this computer. `--online-voice` sends the narration text to Microsoft's speech service: tell the user that, and use it only after they agree.

## Rules for the page

1. `draw(t)` depends on `t` alone: no clock, no `Math.random()`, nothing carried over from the frame before.
2. Words go through `stage.drawText` or a function built on it, inside `stage.safe`. The text check sees nothing else.
3. Every file comes from the film folder. Requests to the internet are blocked and fail the check.
4. Place the camera and update its matrices before projecting a name on to the picture.
5. Meshes, materials and textures are made once, outside `draw`.

## Finished when

- The captions, read alone from first to last, explain how the thing works and why, and every technical term in them is right. The takeaway is on screen.
- The picture without captions (`film?nocap=1`) still shows what causes what, and the part that does the work is open to view in the step that explains it.
- Every name points at its part, and no text covers the thing it explains.
- At 1920x1080 a heading is 72 px or larger, a name 40, a caption 36, a source or "example" line 28. In vertical 80, 40, 42 and 36.
- `readcheck` passes in every format that is delivered.
- The finished mp4 has been probed (size, fps, length, sound), and frames of it and its waveform have been opened and looked at.

## Hand over

As in [SKILL.md](../../SKILL.md), and the path of the poster, and which voice speaks, when there is one.
