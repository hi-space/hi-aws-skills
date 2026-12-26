# Review loop

You cannot watch the film, but you can look at frames. A film is done when a full pass over the current render finds nothing left to fix.

## Loop

1. **Stills while building.** One per beat and one in the middle of every caption:
   `node sims/capture.mjs film --stills 0,6,14,24,32,40,50 --cols 4 --out out/sims/film-review.png`
2. **Open the sheet**, then open at full size at least frame 0, the hero moment and the frame with the smallest text (`out/sims/film-review-frames/`).
3. **Look at the motion.** Scrub a transition in small steps:
   `node sims/capture.mjs film --stills 39.0,39.2,39.4,39.6,39.8,40.0 --cols 6 --out out/sims/film-hit.png`
4. Fix, build, repeat.
5. **Repeat check.** Draw one second twice with another in between. The two must be identical:
   `node sims/capture.mjs film --stills 26,3,26 --out out/sims/film-same.png && cmp out/sims/film-same-frames/00.png out/sims/film-same-frames/02.png && echo same`
   A difference means `render` keeps something from the frame before. That flickers in the video and breaks a render made in parts.
6. **The finished file.** After capture and sound:
   - `node scripts/sheet.mjs --video out/sims/film.mp4 --timeline sims/film/timeline.json` writes one frame per beat, 0.3 s after it, into `out/sheets/`, and prints the second each tile shows. `--from 3 --to 5 --every 0.2` scrubs, bare numbers pick exact seconds.
   - `node scripts/wave.mjs out/sims/film.mp4 --timeline sims/film/timeline.json --lufs -16` draws the waveform with the beats on it and measures loudness.
   - `ffprobe -v error -show_entries stream=codec_type,width,height,r_frame_rate,duration,pix_fmt,color_range,color_space,color_transfer out/sims/film.mp4` shows a video and an audio stream of the same length, and `yuv420p`, `tv`, `bt709`, `iec61966-2-1` for the picture. With other colour values players show it lighter or in other colours.

## Look for

**Explanation**
- The captions, read alone from first to last, say how the thing works and why. Someone new to it can retell the steps; an engineer finds no wrong term.
- For every step the picture shows what goes in, what happens and what comes out. With the captions covered it is still clear which step this is.
- What a caption says is what moves on screen in those seconds.
- What passes between parts is recognisable as what it is, not an anonymous dot.
- Counted numbers match the picture (`node sims/film/check.mjs`, see `simulations.md`), and an example number is marked as one.

**Composition**
- One focal point per frame. If two compete, one waits.
- Nothing collides, above all while one element leaves and another arrives in the same place.
- Nothing important within about 60 px of an edge, and no label on top of the subject.
- Frame 0 is a complete picture.

**Type**
- Nothing is cut off by a mask, a box or the frame.
- Sizes keep to the table in `motion-design.md`, and the text reads when the frame is 640 px wide.
- Text stands still while it is meant to be read. If a tile in the middle of a hold shows it moving, the hold is too short.

**Light**
- No white patches from bloom except at the hero moment, and no black frame.

**Consistency**
- Only palette colours; the accent marks the point of the frame.
- The same thing looks the same every time it appears.

**Sound**
- Every hit sits on a beat line or a hair after it.
- Loudness is within 1 LU of the target and the true peak is −1 dBFS or lower.

## Report

Say what was checked, what was fixed and which picture shows it. A fix counts once it has been rendered again and looked at.
