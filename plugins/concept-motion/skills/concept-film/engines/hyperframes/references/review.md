<!-- Modified from HyperFrames v0.10.70 (Apache-2.0) for the hyperframes engine: the explanation is checked first; Studio and storyboard parts removed. See ../UPSTREAM.md. -->

# Review

You wrote the timeline, so you know what happens; the viewer sees it once, at full speed. `check` catches what is broken. This pass catches what is unclear, wrong or weak. For a small edit, run `check`, take stills of the change, look at them, and stop there. For a film, do all of it and write `REVIEW.md`.

## 1. Measure

`node tools/hf.mjs check --json`. Besides errors it warns about craft: a line on screen too briefly to read (`line_unread`), more than 3 s with nothing changing (`dead_stretch`), text under 2.6% of the frame's short side (`text_below_floor`), an empty first frame (`first_frame_empty`), a film over 15 s with no sound (`film_silent`), 0.5 s or more with nothing visible (`blank_span`). Fix it, or keep it on purpose and say why in `REVIEW.md`.

It measures HTML text only. Words painted on a 3D part are a picture to it: it misses letters that are too small, and a label that slides over them. Look at those yourself in a full-size still, where the camera is farthest away; letters that have to be read are at least 28 px high there.

For what it does measure, trust the numbers over your eye: a clipped label or a 0.6 s line looks fine on a contact sheet.

## 2. Look

`node tools/hf.mjs snapshot --review` writes three kinds of sheets: each scene just after it starts and at its middle (`review-beats`), a strip across every cut (`review-seam`), and the same frames at phone width (`review-phone`). A pause between two scenes counts as two cuts, so a film of a minute has about 16 strips. Join them, eight to a picture:

```bash
ffmpeg -nostdin -v error -y -i "<folder>/review-seam-%02d.jpg" -vf "scale=1280:-2,tile=1x8" renders/seams-%d.jpg
```

Add the QA seconds of `SPEC.md` with `--at <t,…> --no-end`, and the moment of the reason as a run of stills (`--range START,END --frames 8`). **Open every image.** A command that ended well is not a picture that explains. Look at the most important still at full size: thin edges, shadows and letters do not show on a sheet.

## 3. Does it explain?

Hold the stills against the plan, row by row, as somebody who has not read it:

| Row | Ask |
|---|---|
| Takeaway | Can it be said from the film alone, with its "because"? |
| Parts | Is every part named on screen, with the term practitioners use, spelled the same each time? |
| Steps | Point at what goes in, what happens inside and what comes out. Is any of the three missing? Is the order that of the real system? Does every cause appear before its effect? |
| What moves | Can you follow one item from the first step to the last, and does it look like what it is? |
| Why | Where is the job without the mechanism? Do both sides get the same input, so that only the mechanism differs? |
| Limit | Is the condition seen, or only mentioned? |
| Example | Would a practitioner recognise the situation? |
| Facts | Take every number and claim on screen, one by one: where does it come from? Does the picture agree with it (counts, order, direction of the arrows)? |

Then describe each still in one sentence as a stranger would. An object you would have to explain ("those bars are GPUs") is a P0.

You know the film too well to be that stranger. If your host has sub-agents, give one the stills in order and the lines on screen, not the plan, and ask it how the thing works and what causes what. What it gets wrong is what the film does not explain.

## 4. Does it look right?

| Question | What it catches |
|---|---|
| Does it read as what it is? | a shape that reads as another object, a material that reads as plastic |
| Does the subject stand out? | subject and ground too close in value, two focal points in one frame |
| Framing and contact | crops, text at the edge, labels over objects, things floating that should touch |
| Timing as a first-time viewer | a read shorter than its words, something that pops on, a jump at a cut, everything moving at once |
| Defaults | what of the BANNED list (`spec.md`) is on screen; add it to the list and fix it |
| The pictures alone | with the words covered, do they still show the steps? |
| The phone sheet | can every line be read at 360 px? |

## 5. Notes and fixes

One line per problem: `t=4.2s · where · problem → exact change · what stays`. Rank them:

- **P0** breaks the explanation or the contract: wrong, missing step, wrong term, unreadable, broken.
- **P1** weakens it: a dead stretch, a reason that passes too fast, a seam that jumps.
- **P2** polish.

Fix every P0 and the P1s worth their time, then take stills of only what you changed and show them, with the rest, to a second reader: the first one has learned the film. A full second pass only when a P0 is still open. Never score the film out of 10: a score finds nothing to fix. A film that feels busy: remove a third of the motion and keep the moves that lead the eye. Copy the folder or commit before you fix, so that a fix that makes things worse can be undone.

## 6. The finished file

After the last render, check the file itself, not the exit code:

```bash
ffprobe -v error -show_entries stream=codec_type,width,height,r_frame_rate,duration,pix_fmt,color_range,color_space,color_transfer -of compact renders/<film>.mp4
node tools/hf.mjs audio renders/<film>.mp4 --json
ffmpeg -v error -y -i renders/<film>.mp4 -vf "fps=1/4,scale=640:-2,tile=4x5" -frames:v 1 renders/sheet.png
```

Size, frame rate and length as planned; the picture `yuv420p`, `tv`, `bt709`, `iec61966-2-1`, or players show it in other colours; sound present and where the picture hits; the sheet (one still every 4 s, up to 80 s) opened and looked at.

## 7. The delivery note

Keep it in `REVIEW.md` and put the short form in your reply:

- what the film explains, in its takeaway line, and the choices made for the person;
- which numbers have which source, and which are examples;
- what was measured, what was looked at, and what was not checked (the sound was measured, not heard);
- the weakest moment, and what you would change with more time;
- the storylines that were not built.
