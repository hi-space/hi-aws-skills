<!-- Modified from HyperFrames v0.10.70 (Apache-2.0) for the hyperframes engine: only the runtimes this toolkit has; Lottie setup removed. See ../UPSTREAM.md. -->

# Animation runtimes

HyperFrames seeks each frame on its own, so motion must be a function of time, never of the previous frame. The toolkit has GSAP for text and flat shapes, and three.js for the world (`stage.md`).

## GSAP facts that bite

- Register the timeline last. Building inside `document.fonts.ready.then(…)` or another async callback is fine if you register at the end of it; registering first renders blank (`gsap_timeline_registered_before_async_build`).
- Place tweens at absolute seconds (`tl.to(el, {…}, 2.4)`). Set start states in the tween (`fromTo`), not in CSS.
- A `fromTo` shows its from-state from 0 s, not from its position (GSAP's `immediateRender: true`). That hides an entrance, but a later `fromTo` whose from-state is visible (an exit, a white flash) covers everything before it, and only a still shows it: give that tween `immediateRender: false`.
- Measure layout once before building tweens, never inside `onUpdate`.
- Finite repeats only: `repeat: Math.max(0, Math.floor(duration / cycle) - 1)`.
- A scene's timeline cannot reach elements outside its file, and two timelines must not animate the same property of one element.
- Transforms on a `<span>` need `display: inline-block` or `block`.
- Text that must fit a width: `window.__hyperframes.fitTextFontSize(text, { fontFamily, fontWeight, maxWidth })` returns `{ fontSize }`.

## Other runtimes HyperFrames can drive

| Runtime | How it is driven |
|---|---|
| CSS `@keyframes` | found automatically; finite iterations, `animation-fill-mode: both`, `data-start` on the element |
| WAAPI | `element.animate(…, { fill: "both" })` then `pause()`; times are document time, so use `delay` |
| Canvas 2D, SVG by script, three.js | draw from `e.detail.time` in an `hf-seek` listener |

Another library: add its exact version to `package.json`, install it in the film folder, copy the file to `assets/vendor/<name>.min.js` (the `.min.js` name keeps the linter out of it), and load it from there. Never from a CDN: a film renders from its own files.

Charts: drive them from a GSAP tween's `onUpdate`, not the library's own transitions.

## The seek protocol

```html
<script>
  function renderAt(t) {
    /* draw the frame for t seconds from state derived from t alone */
  }
  window.addEventListener("hf-seek", (e) => {
    renderAt(e.detail.time);
    // async work (GPU, image decode): e.detail.waitUntil(promise), called synchronously
  });
  renderAt(0);
</script>
```

No `requestAnimationFrame` loop or timer as the clock. Heavy setup registers a `window.__hf.buildReady["<key>"]` promise (`stage.md` "The contract").
