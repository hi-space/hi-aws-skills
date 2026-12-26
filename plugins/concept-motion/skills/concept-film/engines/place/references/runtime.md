# The film page

A film is one `index.html`, with as many `.js` files beside it as you like. It loads its modules from the film folder by absolute paths: `/core/runtime/...`, `/node_modules/three/...`, `/assets/...`. The import map in the starter is needed, because three's own add-ons import `three` by name.

```js
import { ExplainerStage } from "/core/runtime/stage.js";
import { createPhysicalWorld, drawPhysicalCaption } from "/core/runtime/physical-world.js";
import { dress, Kit, THREE, V } from "/core/runtime/kit.js"; // V(x, y, z) is a point, new THREE.Vector3(x, y, z)

const stage = new ExplainerStage({ id: "pump", duration: 30, bgm: "minimal_pad", events: [{ t: 4.2, sfx: "click" }] });
const world = createPhysicalWorld("sunlit-concrete", { shadowSpan: 9, fov: 30 });
// build the machine once, here

stage.start((t) => {
  // set every position from t, place the camera, then draw
  world.lookFrom(V(0, 2, 0), 25, 12, 18);
  world.renderToStage(stage);
  drawPhysicalCaption(stage, "...", world.preset);
});
```

Rules

1. `draw(t)` is a pure function of `t`. The renderer asks for frames in any order. Nothing may be added up from frame to frame: no `x += v`, no clocks, no `Math.random()`. Use `createRng(seed)` and `noise2D(x, y, seed)`.
2. What follows rules step by step (a simulation, a queue, a learning curve) is computed once when the page loads and stored by time. `draw` only reads it.
3. Geometry, materials and textures are made once, before `stage.start`. In `draw` only positions, visibility and colours change.
4. Everything comes from the film folder. Requests to the internet are blocked and reported.
5. Text goes through `stage.drawText` or a function that uses it. Only then can `readcheck` see it.

## `stage.js`

`new ExplainerStage(options)`

| Option | |
|---|---|
| `id`, `title`, `duration`, `fps` | `fps` is 30 when left out |
| `lang` | taken from `<html lang>`; chooses the voice |
| `aspects` | `["16:9"]` for a film drawn for one format; both when left out |
| `events` | `[{ t, sfx, gain, pan }]`, see [sound-and-voice.md](sound-and-voice.md) |
| `bgm`, `bgmGain` | music bed, or `"none"`, and how loud it is (0.28 when left out) |
| `captions` | `[{ start, end, text }]` for `drawCaptions` and `drawStyledCaptions` |
| `narration` | a text, or `[{ at, text }]`. Read aloud only when the build asks for a voice |
| `chapters` | `[{ title, start, end }]` for `drawChapterRail` |

`stage.W`, `stage.H`, `stage.isPortrait`, `stage.safe` (`left`, `right`, `top`, `bottom`, `w`, `h`), `stage.ctx` (the 2D canvas over the picture).

| Method | |
|---|---|
| `drawText(text, x, y, { size, weight, color, align, baseline, alpha, letterSpacing, maxWidth, strokeColor, strokeWidth, shadowBlur, shadowColor, role, decorative })` | returns `{ width, height }`. `maxWidth` makes the text smaller, never narrower. `role: "stamp"` allows overlap, `decorative: true` takes it out of the check |
| `drawParagraph(text, x, y, maxWidth, lineHeight, options)` | wraps at spaces |
| `drawChip(label, x, y, options)` | a label with a rounded background |
| `drawCaptions(t)` | the captions in a dark box |
| `captionLines(text, maxWidth)` | one or two lines of about equal width; set `ctx.font` first |
| `drawChapterRail(t)` | progress by chapter on the lower edge |
| `useCamera({ x, y, zoom, rotate, shake, t }, draw)` | a camera for 2D drawings |

`FONT` is the font stack with the bundled Pretendard; use it for `ctx.font`, CSS and text in textures. It is loaded before your code runs. HTML elements go into `stage.domLayer`; give them `data-rc="label"` so the check sees them.

## `physical-world.js`: a lit place

`createPhysicalWorld(name, { fov, exposure, fogDensity, shadowSpan, floor, floorColor, floorY })`. Names: `gallery-daylight`, `sunlit-concrete`, `stratosphere-noon`, `desert-monument`, `sunset-ocean`, `noir-maquette`. It returns `scene`, `camera`, `sun`, `hemi`, `rim`, `floor`, `renderer`, `canvas`, `preset` (colours, among them `inkPrimary`, `inkSecondary`, `accent`), and

- `lookFrom(vector3, turn, lift, distance)` places the camera and looks at the point: `turn` degrees round it (0 the front, 90 the right), `lift` degrees above it. For a camera move take turn, lift, distance and the coordinates of the point from `keys`. With `camera.position` and `camera.lookAt` instead, call `camera.updateMatrixWorld()` before anything is projected.
- `renderToStage(stage)` paints the background and the 3D picture. Place the camera first.
- `projectWorldToStage(stage, vector3)` gives `{ x, y, visible }` on the canvas. For a point on a moving part: `part.localToWorld(V(0, 1, 0))`.
- `shadowAround(vector3, span)` gives shadows to what lies within `span` of a point; what stands outside has none. `shadowSpan` (14) is the span round the origin when it is never called. 15 is still sharp in a close-up of a part, so one call before `stage.start` serves most films. For a hall and a detail in one film change the span at a cut: while it shrinks, shadows are cut off along a straight line. `sun.position` is the direction to the sun, seen from the origin; it is kept.

`PhysicalMaterials`: `paper(color)`, `stone(color)`, `brushedMetal(color, metalness, roughness)`, `glass(color, opacity)`, `matteCeramic(color)`. `getProceduralGrainTexture("paper" | "concrete" | "brushed", seed)` for materials of your own. A metal shows what stands round it, and round it are mostly a pale sky and floor: with a metalness over 0.8 a large part looks flat and white. 0.55 to 0.7 and a darker colour keep its shape.

`drawPartName(stage, world, vector3, { name, term, x, y, align, size, termSize, color, alpha })`: a name, the original term under it, and a line that ends in a dot on the part. With `align: "left"` the line leaves on the left of the text, with `"right"` on its right, with `"center"` below or above it. `y` is the line the name stands on (40 px high); the term stands 47 px lower.

`drawPhysicalCaption(stage, text, preset, { y, size, isLight })`, one or two lines without a box. In a close-up the machine lies behind it: draw `drawCaptionBand(stage, preset, { opacity, height })` before it, in every shot of the film, so that it does not come and go. In 16:9 the caption stands at y 944 and the band begins at y 850 (portrait: 1636 and 1520), so names and parts that must be seen stay above that.

`drawMonumentType(stage, { text, subtext, x, y, size, color })`, one large word or number. `drawPaperTearOverlay(ctx, w, h, progress, drawCoverFn)`, a flat page that tears open onto the world.

Two places in one film are two calls. For a split screen draw each into its own area: `ctx.clip()`, then `ctx.drawImage(world.canvas, ...)`, as `examples/sim-to-real` does.

The same place a second time, as a round window on the part that matters:

```js
world.renderToStage(stage);
const from = world.projectWorldToStage(stage, point);   // where the line to the window starts: ask before the camera moves
camera.position.set(1, 2, 4); camera.lookAt(0, 2, 0); camera.updateMatrixWorld();
world.renderer.render(scene, camera);
ctx.save();
ctx.beginPath(); ctx.arc(x, y, r, 0, TAU);
ctx.fillStyle = world.preset.bgBottom; ctx.fill(); ctx.clip();
ctx.drawImage(world.canvas, (stage.W - stage.H) / 2, 0, stage.H, stage.H, x - r, y - r, 2 * r, 2 * r); // 16:9
ctx.restore();
```

Names of the large picture are drawn before this too, or the camera is put back first.

## `kit.js`: machines from parts

```js
const arm = new Kit()
  .cyl("body", 0, 0.3, 0, 0.5, 0.6)              // slot, middle x, y, z, radius, height, axis "y", top radius, sides
  .box("dark", 0, 0.05, 0, 1.4, 0.1, 1.4, 0.03)  // slot, middle x, y, z, width, height, depth, corner radius, turns round x, y, z
  .bolts("steel", 0, 0.62, 0, 0.4, 8)            // slot, middle x, y, z, circle radius, number, axis "y", head radius 0.028, head height
  .bake();
const solid = dress(arm, { body: enamel, dark, steel }, scene);
const twin = dress(arm, { body: shade, dark: shade, steel: shade, edge: outline(stage, "#61DC7A") }, scene);
```

- `box`, `cyl` (`sides` 6 for a hexagon), `ring`, `tube` (hose or pipe through points), `bolts`, `casting` (tapered arm between two joints), `add(slot, geometry, x, y, z, rx, ry, rz)` for any other three.js geometry. Angles are in radians. `bake()` joins the parts of one slot into one mesh.
- `turned(slot, section, { axis, open, by, lid, x, y, z })` for everything round: shaft, housing, bearing ring, piston, ball. `section` is half of the cut drawing, a closed list of `[radius, place along the axis]`.
- `prism(slot, outline, { holes, axis, from, to, open, lid, x, y, z })` for what has one outline over its whole length: nut, key, plate with holes, channel, box housing, gear. Points across the axis: `[x, y]` for `"z"`, `[z, y]` for `"x"`, `[x, z]` for `"y"`.
- `arc(x, y, radius, from, to, n)` gives points on a circle, angles in degrees, for both: a fillet or a ball in a section, a round hole or a hexagon (`n` 6) in an outline. Sides that meet at less than 32 degrees come out as one smooth curve.
- `dress(baked, materials, parent)` returns a group to move. A slot without a material is left out, so one kit gives a solid version, a wireframe twin, and a version with the cover off.
- `keys(t, [[0, [x, y]], [1.5, [x, y]]])` gives eased values between keyframes.
- `fall(tau, from, velocity, yaw, size)` drops a box, lets it bounce once and rest on a face. `support(pitch, yaw, roll, size)` is the height of a turned box's centre above the floor.

**Cutaway.** Build the part from its section and saw it open. The wall has its real thickness and the sawn face is solid:

```js
const wall = [[1, -3], [1, 2.6], [0.3, 2.6], [0.3, 3], [1.3, 3], [1.3, -3.4], [0, -3.4], [0, -3]]; // closed on the left, a hole for the rod on the right
const materials = { body: enamel, bodyCut: hatch("#9DB9D6") };                                      // the sawn faces go into the slot "bodyCut"
const barrel = dress(new Kit().turned("body", wall, { axis: "x", open: "z" }).bake(), materials, scene);           // the back half stays
const cover = dress(new Kit().turned("body", wall, { axis: "x", open: "z", lid: true }).bake(), materials, scene); // the front half: move it away
```

- `open` is the side that is sawn out (`"z"`, `"-z"`, `"x"` ...), `by` its angle: 180 for a half, 90 for a quarter. A `prism` opens by half; open towards an end of its axis, that end is the sawn face, as for a gear seen from the front.
- `hatch(color, { line, flip, size })` draws the lines of a technical drawing. Give the part next to it `flip: true`. The lines run on between pieces that share a slot, so a casting made of two turned pieces and a hexagon looks like one.
- Shafts, balls and bolts inside stay whole, as in a drawing. A hole across the axis is not cut out: the whole part that goes through it covers the place.
- A part that turns inside the cut would take its own cut along. Turn the whole part, and put the sawn one in its place while it stands still.
- `stream(length, width, colour, { arrows })` is what runs through the channel, water, oil, air or current: a strip with streaks and arrows along x, a hair behind the sawn faces (`position.z = -0.012`). In `draw`: `water.run(distance, from, to, show)`, with the part of the length that is filled and the size of the arrows from 0 to 1. The distance is the speed added up once, before `stage.start`. `arrow(length, width)` is a single one, for a force. `streaks(colour)` is the texture alone, for a jet or a tank.
- A plane that cuts through everything and can move is `material.clippingPlanes` with `renderer.localClippingEnabled = true`, `section()` in `styles/exploded-view`; it leaves the cut parts hollow, so it suits thin plates and shells.

`examples/ball-valve` uses all of this in 22 s: a housing that opens, a ball that turns in it, water that follows.

## `motion.js`

`clamp`, `lerp`, `invLerp`, `remap`, `smoothstep(a, b, t)`, `smootherstep(a, b, t)`, `Easing.easeOutCubic` and others, `spring(seconds, { stiffness, damping })` from 0 to 1, `stagger(t, index, start)`, `springStagger`, `sceneWindow(t, start, end)` with `alpha`, `p` and `localT`, `createRng(seed)`, `noise2D(x, y, seed)` from -1 to 1, `withAlpha(color, a)`, `lerpColor(a, b, u)`, `formatNumber`, `formatCompact`, `TAU`.

## The other modules

| Module | |
|---|---|
| `three-helpers.js` | `createThreeStage(stage, options)`: a 3D layer under the canvas with studio light, for objects without a place. `build3DLaptop()` and `build3DPhone()`: `updateScreen((ctx, w, h) => ...)` draws their screens |
| `cinema.js` | `resolveScene(t, scenes)`; `drawCutTransition(stage, t, cuts, "flash" \| "shutter" \| "glitch" \| "iris" \| "paper")`; `drawStyledCaptions(stage, t, cues, look)` with ten looks; `drawCinemaAtmosphere(stage, t, { vignette, letterbox, grain })` |
| `cinema-fx.js` | `computeBeatCamera(t, cuts)` for `useCamera`; `drawEnergyConduit(ctx, points, t)`: a pipe with packets; `drawImpactFlash`, `drawSpotlightBackdrop`, `drawBokehDust`, `drawLiquidGlassCard` |
| `primitives.js` | 2D parts for a chart or a map beside the machine: `drawLineChart`, `drawBarChart`, `drawDonutChart`, `drawFlowEdge`, `drawIsoPrism`, `drawWorldMap`, `drawRouteArc`, `drawMapPin`, `drawWindowChrome`, `drawStamp`, `drawHighlighter`, `drawCard`, paper and grid backgrounds |
| `sketch-fx.js` | hand-drawn look: `drawChalkStroke`, `drawMarkerStroke`, `drawSketchCircle`, `drawSketchCharacter`, `drawWatercolorWash`, `drawPaperCutout`, `drawPolaroidCard`, `drawRedYarn`, `drawHalftoneDots` |
| `shaders.js` | `createShaderBackdrop(stage, glsl, { c1, c2, c3 })`: `glsl` holds `void main()`. It uses the same layer as `createThreeStage`, so one of them for each film |

Points are `[x, y]` in `cinema-fx.js` and `sketch-fx.js`, and `{ x, y }` in `primitives.js`. Each function's options are in its comment and first lines.
