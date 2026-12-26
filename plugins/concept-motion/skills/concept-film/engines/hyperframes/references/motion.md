<!-- Modified from HyperFrames v0.10.70 (Apache-2.0) for the hyperframes engine: registry, music and footage parts removed. See ../UPSTREAM.md. -->

# Motion

## Motion craft

HyperFrames measured these on its own films, frame by frame. They are defaults: a reference the person gave wins for its own beat.

- **Moves**: a fast move takes 0.3–0.6 s. One move is one tween. The 3D stage blurs motion by itself (`stage.md`). For fast 2D movers, `data-motion-blur="on"` on the composition root smears them along their path.
- **Arrive slow, leave clean**: long-tailed ease-outs on arrivals; landing takes longer than leaving. An exit is one smooth motion, never slide, stop, then leave. Entrances that are too snappy read as glitches.
- **Ease by role**: an arrival lands on a long tail (`expo.out`, `power4.out`), a camera move eases both ways (`power2.inOut`, `inOut3` in `kit.js`), a zoom through or an exit accelerates (`power3.in`). The same `power2.out` at 0.5 s on everything is the flat default that makes a film feel generated. Linear only for rotation, progress and constant speed that is the point: a belt, a clock, a stream of packets.
- **Machines and data move differently**: a machine starts and stops smoothly (`smooth`), a falling thing accelerates and bounces, a signal travels at constant speed.
- **Springs** are named by damping ratio: 1.0 never bounces, 0.7–0.85 reads calm, 0.4–0.6 playful. Position and size may bounce; opacity and colour never do. `back.out(1.4)` is the nearest built-in; `outBack` in `kit.js` for 3D.
- **Exits** are 40–50% shorter than their entrances. **Overlap**: the next element starts when the previous is 30–50% done; fully sequential looks robotic, all at once looks cheap. **Stagger**: words 60–120 ms, list items 40–80 ms.
- **Cuts**: cut at the fastest frame of a move, with matching direction and speed on both sides.
- **Headings and captions**: once landed they are dead still; the motion moves to the next element, the camera or the world behind. Vary the entrance within a film, never a fade and slide-up for each:
  - per word: `blur(8px)` → 0 and opacity 0 → 1 in 0.13–0.2 s, 0.07–0.08 s apart, no translate (the starter film does this);
  - per word from light grey to ink, 0.07–0.1 s apart, no position change;
  - a wipe along the line (`clip-path: inset`) for the heading;
  - one word of the sentence rolling through options, about 0.2 s a roll, while the rest holds (the example film's `randomize.html`).
- **Holds**: a line the viewer must read holds about 0.5 s plus 0.3 s a word, the film's last line at least 2 s. Then exit with a fade of 0.13–0.25 s, or with the scene's move.
- **Caption size**: 4–11% of the frame height, one or two lines. One word in the accent colour, which carries meaning.
- **Rhythm**: contrast speeds. The step that carries the reason holds one framing for 5–10 s while it works; the shots around it are shorter. Hold 0.3–0.75 s before the moment the cause takes effect, which plays at normal speed.
- **Continuous motion that works**: the system doing its job, an item travelling, a 3D world the camera moves through, a slow orbit (3–5° a second).
- **Defaults that look generated**: breathing, floating or pulsing loops standing in for motion; text that keeps sliding or scaling after it lands; a slow creeping zoom late in a scene; every scene entering the same way; every element fading and sliding up.

## Transitions with a cause

Use 2–4 kinds in a film, each caused by something on screen. Hard cuts belong inside a scene; places never crossfade into each other.

| Transition | How it is built |
|---|---|
| Into the part | the camera tracks to the part (0.6 s), then dives through it in 0.35–0.7 s with a strong ease-in; its inside is the next place |
| Out of the screen | what was made inside a monitor or a chip comes out at the same place and size in the outer world, and lands |
| Object becomes the place | a card or tile grows past the frame in 0.65 s, ease-in-out; the new content appears while it still grows |
| Morph | one container widens into the next (a token into a row of numbers) in 0.2–0.4 s, `power3.out` |
| Carry across | the result shrinks 1 → 0.6 and lands inside the next part as that part builds around it |
| Colour flood | the hero object stays while the whole ground changes colour in about 0.4 s, `power2.inOut` |
| Whip | a horizontal or vertical smear of 0.13–0.3 s; the arriving element lands blurred and sharpens in about 0.13 s |
| Blur swap on one stage | out: opacity → 0 with about 8 px blur in 0.13–0.2 s; in: blur → 0 in 0.13 s; the ground never cuts |

| The person says | Change |
|---|---|
| "too fast" | slow every zoom and pan to 0.7× of its speed, hold lines longer, nothing else |
| "speed this up" | shorten transport between parts first; the step that carries the reason keeps its time |
| "the titles move" | land them, then hold them dead still until they leave |
| "it feels like slides" | enter the next scene through an object on screen |

## The right mechanism

| Request | Mechanism |
|---|---|
| Zoom, pan or reframe in 3D | camera keyframes in `pose(t)` (`keys` in `kit.js`), never a CSS scale of the canvas |
| Zoom or pan in 2D | tween `scale` and `x`/`y` on a wrapper inside the clip; chain the states on one timeline |
| Crop or mask reveal | tween `clip-path` on an inner wrapper |
| Hold or freeze | hold a finished scene; mark a deliberate hold with `data-hold` |

## Seeing motion

The whole-film pass is `review.md`. For one move:

- `node tools/hf.mjs snapshot --range 2,4 --frames 8` samples one stretch; `--composition <id>` one scene; `--at <t,…>` exact moments; `--zoom '#id'` a sharp crop.
- `node tools/hf.mjs keyframes --json --selector '#id'` lists an element's keyframes; `keyframes --shot motion.png --selector '#id'` draws its samples along its path (`--layout strip` for motion in place, `--from`/`--to` for one stretch).
- Against a reference: `snapshot --at <t,…> --against ref.mp4` writes a side-by-side sheet.
- State intent instead of eyeballing it: a `<name>.motion.json` next to the composition makes `check` verify it, as errors (`motion_appears_late`, `motion_out_of_order`, `motion_off_frame`, `motion_frozen`):

```json
{
  "assertions": [
    { "kind": "appearsBy", "selector": "#headline", "bySec": 0.5 },
    { "kind": "before", "a": "#headline", "b": "#answer" },
    { "kind": "staysInFrame", "selector": ".card" }
  ]
}
```

## Common faults

| Symptom | Usual cause |
|---|---|
| Blank or frozen scene | timeline registered before an async build finished, `visibility` tweened on a `.clip`, or a host id that differs from its scene's timeline key |
| Stutter, or two renders that differ | layout measured in `onUpdate`, `requestAnimationFrame` or clock time; `pose(t)` that keeps state from the last call; two timelines on one property |
| Jump at a cut | outgoing and incoming states differ at the seam: take a still just before and after it |
| Layer left over after a seek back | a nested layer gets its first `visibility` tween late; show and hide nested layers with `autoAlpha` |
| Ease looks off at a handoff | speeds do not match across the seam: mirror the ease (`power3.in` out, `power3.out` in) |
