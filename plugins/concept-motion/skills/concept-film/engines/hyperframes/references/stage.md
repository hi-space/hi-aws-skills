<!-- Based on path-tracing.md of HyperFrames v0.10.70 (Apache-2.0), rewritten for the hyperframes engine's own stage: averaged exposures instead of a path tracer. See ../UPSTREAM.md. -->

# The 3D stage

`assets/stage.js` draws one three.js world into `<canvas id="world">` behind the scenes. Every frame is the average of several exposures. Each exposure moves the sun, the sky light, the pixel grid and the clock a little, so soft shadows, shaded corners, clean edges and motion blur all come out of one average.

```js
// assets/world.js
import * as T from "./vendor/three.min.js";
import { mount } from "./stage.js";
import { V, keys, lerp, matte, mesh, paint, part, rbox, merge, seg, smooth } from "./kit.js";

mount((env) => {
  const scene = new T.Scene(), camera = new T.PerspectiveCamera(30, 16 / 9, 0.1, 100);
  scene.background = new T.Color("#ccd6d8");
  // build everything once
  const anchors = { gate: V(0, 2, 0) };
  function pose(t) { /* put everything where it is at t seconds; read nothing but t */ }
  return { scene, camera, pose, anchors, light: { extent: 11 } };
});
```

| Returned | Meaning |
|---|---|
| `scene`, `camera` | three.js objects. Aim the camera inside `pose` |
| `pose(t)` | places everything for second `t`. Called several times per frame, in any order, on several workers |
| `light` | optional: `dir` (towards the sun), `color`, `power`, `soft` (width of the sun, 0.13), `sky`, `skyColor`, `center` and `extent` (shadows reach this far around `center`; larger is coarser) |
| `anchors` | named points of the world for labels; may move inside `pose` |

**Labels** are written in `index.html`, inside `#labels`. The stage puts each one `data-dx`, `data-dy` pixels from its anchor and draws the leader line:

```html
<div class="tag" data-anchor="gate" data-from="1" data-to="3" data-dx="240" data-dy="-60">프레스(Press)</div>
```

A label with a line is for a part that stands still. A part that travels carries its name painted on it:

```js
const name = texture(900, 300, (c, w, h) => {
  c.fillStyle = "#fff"; c.fillRect(0, 0, w, h);
  c.fillStyle = "#1c2426"; c.font = '800 120px "Pretendard"'; c.textAlign = "center";
  c.fillText("요청(Request)", w / 2, h * 0.64);
});
mesh(carrier, new T.PlaneGeometry(1.5, 0.5), matte({ map: name }), 0, 0.45, 0.51);
```

The font is in the page before the world is built, so nothing has to wait for it.

**`assets/kit.js`** has the helpers: time (`seg`, `lerp`, `clamp`, `keys`), eases (`smooth` for machines, `inOut3` for cameras, `out3` for arrivals, `outBack`), `hash(i)` for repeatable chance, shapes (`rbox`, `cyl`, `part`, `merge`), materials (`matte`, `paint`), `mesh`, `texture` and `Copies` for hundreds of copies in one draw call.

## How many exposures

| `samples` | Use |
|---|---|
| 4 | drafts: timing and framing are right, shadows are stepped |
| 24 (default) | stills for review and the final film |
| 48 | when a fast part still shows separate ghosts |

Set it for one command with `--exposures 4` (`check`, `snapshot`) or `--variables '{"samples":4}'` (`render`), or change the default in `index.html`. `check` uses 4 by itself. Time grows in proportion. If a frame is slow, first look for a shape with far too many triangles and for hundreds of separate meshes that `merge` or `Copies` could join.

## Two places in one film

`mount` draws one world. For two places with a camera that passes through a screen between them, `examples/sim-to-real/assets/render.js` draws the inner world into a texture and shows it on the monitor of the outer one. Start from that film (`new-film.mjs <dir> --example`) when the storyline needs it.

## The contract

- Setup is one `window.__hf.buildReady["<key>"]` promise: build the scene, `await renderer.compileAsync(scene, camera)`, then draw one throwaway frame and read one pixel back. The first frame a renderer draws can differ from later ones, and the read makes the GPU finish it inside setup.
- Draw only inside the `hf-seek` listener and register the work synchronously: `e.detail.waitUntil(promise)`. Queue each seek behind the previous one. Never start a loop.
- Everything visible is a function of `e.detail.time`. A repeated seek to the time already on the canvas does no work.
- Build the world under a seeded `Math.random`, then restore it. three.js takes object ids from it, and without a seed every page load (every render worker) can sort and draw differently.
- Keep the set of lights and material features fixed over time. A change that alters a shader starts a compile inside a seek.

`stage.js` does all of this. Keep to it when you write a renderer of your own.

## The frozen clock

During a render `Date.now()` and `performance.now()` return the current seek time and do not move between seeks (0 until the first seek), `requestAnimationFrame` callbacks wait until a seek, and the first seek waits for every `buildReady` promise. So setup that awaits an animation frame, or waits for the clock to advance, never finishes. Await the library's own promise instead (`renderer.compileAsync`, `document.fonts.ready`), and never wait with `scheduler.yield()`: a loop that yields until a compile finishes starves the timer inside `compileAsync`, and the page hangs.

## Check it

- Take one moment, an earlier one, then the first again in one run: `node tools/hf.mjs snapshot --at 4,0,4 --no-end`. The two stills at 4 s must be the same file, byte for byte. If not, something in `pose` remembers the last call.
- A thrown error in `pose` or a missing anchor shows up in `check` under runtime errors.
- Without a hardware GPU Chrome draws WebGL in software, many times slower. `GUIDE.md` has the times. Work with 2–4 samples there and raise the wait (`--timeout 170000` for `check` and `snapshot`, `--player-ready-timeout 180000` for `render`).

## Another three.js addon

Add a line to `ADDONS` in `tools/vendor.mjs`, then run `npm ci --ignore-scripts --no-audit --no-fund && node tools/vendor.mjs` in the film folder. Film code imports everything from `./vendor/three.min.js`.
