<!-- Modified from HyperFrames v0.10.70 (Apache-2.0) for the hyperframes engine: the registry line is removed. See ../../UPSTREAM.md. -->

# Numbers and charts

## One number at a time

- A number is earned by the scene before it, then made physical: a count that becomes a stack, a share that becomes a part of a crowd.
- The number is the biggest thing on screen. Tabular figures (`font-variant-numeric: tabular-nums`) so a count-up does not jitter; a count-up runs 1.2–1.6 s, then holds.
- Real data only, from the source, rounded the same way everywhere, with a small source line on screen. One data module drives every figure in the film.

## Charts as pictures

- Build a chart in reading order: the frame and axis, a reference line, then the data drawing in, then one note on the point that matters. Write on the mark; no legends.
- Highlight one series, grey the rest. A chart has one thing to say, and the caption says it; the heading names the quantity and its unit.
- The same object carries across beats: a bar becomes the ground of the next scene, a line becomes the road the camera follows.
- The camera can dive into the one value that matters, then the rest falls away.
- Drive a chart from a GSAP tween's `onUpdate`, never from a library's own transitions (`../runtimes.md`).

## What to avoid

A grid of KPI cards; a dashboard; a pie chart; every number counting up at once; numbers with no source.
