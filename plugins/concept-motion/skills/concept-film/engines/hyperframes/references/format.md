<!-- Modified from HyperFrames v0.10.70 (Apache-2.0) for the hyperframes engine: Studio, footage and hosted parts removed; fonts and lengths rewritten for this toolkit. See ../UPSTREAM.md. -->

# Film format

The detail behind the contract in `../GUIDE.md`.

## Shape of a film folder

| File | Holds |
|---|---|
| `index.html` | the root: length, variables, the 3D canvas, labels, one host per scene, the sound |
| `compositions/<scene>.html` | the words and flat graphics of one scene, inside `<template>` |
| `assets/world.js` | the 3D world and `pose(t)` (`stage.md`) |
| `assets/times.js` | the moments picture and sound share |
| `cues.py` | the sound (`sound.md`) |
| `SPEC.md`, `STORYLINES.md`, `REVIEW.md` | the plan, the options, the review |
| `assets/vendor/`, `assets/audio/`, `renders/`, `.hyperframes/` | written by tools, ignored by git |

```html
<!-- index.html: a scene host inside the root -->
<div id="works" data-composition-id="works" data-composition-src="compositions/works.html"
     data-start="0" data-duration="2.9" data-track-index="1" data-track-kind="graphics"
     data-width="1920" data-height="1080" style="z-index: 3"></div>
```

```html
<!-- compositions/works.html: everything inside <template> -->
<template>
  <style>
    @font-face { font-family: "Pretendard"; font-weight: 45 920; src: url("assets/fonts/PretendardVariable.woff2") format("woff2"); }
    #root { position: absolute; inset: 0; font-family: "Pretendard"; color: var(--ink); }
  </style>
  <div id="root" data-composition-id="works" data-width="1920" data-height="1080">
    <div id="works-text" class="clip" data-start="0" data-duration="2.9" data-track-index="1">
      <div id="works-line">…</div>
    </div>
  </div>
  <script>
    (() => {
      const tl = gsap.timeline({ paused: true });
      tl.fromTo("#works-line", { opacity: 0, filter: "blur(8px)" }, { opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power4.out" }, 0.15);
      window.__timelines["works"] = tl;
    })();
  </script>
</template>
```

- Give the host, the scene root and the timeline key the same id. A host id that differs from its scene's makes each render wait 45 s per scene, then show static frames. Styles and scripts outside `<template>` are dropped.
- Size the scene root with `inset: 0`, never hard-coded pixels.
- Keep ids unique across the assembled page: prefix them with the scene. A scene's timeline cannot reach elements outside its file.
- Use `fromTo`, not `from`, inside a scene: the host re-seeks the scene each time it shows, and `from` records its start state once, so it drifts on seek-back.
- For a line that draws itself with `pathLength="100"`, hide it in CSS (`stroke-dasharray: 100 120; stroke-dashoffset: 110`) and draw it with `tl.to(path, { strokeDashoffset: 0, autoRound: false })`.
- Never `add()` a scene's timeline to the root's; the runtime drives each scene itself, and nesting seeks it twice.

## Attributes

| Attribute | Meaning |
|---|---|
| `data-start`, `data-duration` | seconds, local to the file that declares the element |
| `data-track-index` | a lane for the timeline listing; clips that never overlap share one. Paint order is CSS `z-index` |
| `data-composition-src`, `data-variable-values` | mount a scene file; variable values for this mount (a JSON object) |
| `data-volume`, `data-fade-in`, `data-fade-out` | gain of an `<audio>` (1 = 0 dB) and edge fades |
| `data-media-start` | offset into the source file of a media element |
| `data-hold` | while this element shows, stillness is deliberate |
| `data-hidden` | hidden in every output; reversible |

## Timing

- A clip shows over `[start, start + duration)`: an end state landing exactly on its end is never rendered.
- A scene's clock starts at 0 at its host's `data-start`. The world's clock is the film's clock.
- A host's `data-duration` is the scene's slot: a shorter scene timeline holds its last frame.
- Only a composition's root timeline is paused; timelines nested inside it are not. Never `tl.play()`.
- `data-start="intro + 0.5"` starts after `intro` ends (spaces required). A typo or a missing id silently resolves to 0, so take a still of what you time this way.
- `node tools/hf.mjs timeline --json` lists every clip with its absolute start and end: read it instead of opening every file.

## Changing the length or the order

The length stands in these places; change them together: `data-duration` of the root, of `#world` and of `#mix`; the last scene host; the empty tween in the root script; `duration` in `assets/times.js` (or `DURATION` in `cues.py`). To move a moment, change it in `assets/times.js`, then the camera keys in `world.js`, the scene hosts and the `data-from`/`data-to` of the labels around it. Then write the sound again and run `check`.

## Variables

- Declared as an array of `{id, type, label, default}` on `<html>`. Types: `string`, `number`, `color`, `boolean`, `enum`.
- Bind without script: `data-var-text="id"`, `var(--id)` in CSS; for logic, `window.__hyperframes.getVariables()` once at the start.
- `render --variables '{"accent":"#0a6"}'` changes them for one render. Variables cannot change the length.

## Fonts

Every file that shows text declares its font with `@font-face` and a file from `assets/fonts/`. Pretendard is there (weights 45–920, Hangul and Latin). A family used by name without a file is fetched from Google Fonts by the CLI, or drawn with whatever this computer has; neither belongs in a film that must render the same everywhere.

## Intended overflow and overlap

Lines that replace each other in one place go on top of each other in a grid: `.swap { display: grid; } .swap > div { grid-area: 1 / 1; }`. With `position: absolute` they hang outside their box, and `check` reports `escaped_container`.

`check` measures boxes at sampled times; `overflow: hidden` does not silence a finding. Use the narrowest opt-out:

| Attribute | Silences |
|---|---|
| `data-layout-allow-overflow` | overflow on the element and everything in it: keep it on the smallest decorative wrapper (the 3D canvas has it) |
| `data-layout-allow-overlap` | deliberate text layering, on that block only |
| `data-layout-allow-occlusion` | an element meant to cover text |
| `data-layout-ignore` | a decorative element that is never audited |

## Lint errors you will meet first

| Rule | Fix |
|---|---|
| `font_family_without_font_face` | add the `@font-face` to that file |
| `gsap_css_transform_conflict` | set the start inside the tween (`fromTo`) instead of a CSS `transform` |
| `gsap_animates_clip_element` | animate a child of the `.clip`, or its `opacity` |
| `media_missing_id` | give every `<audio>` an `id` |
| `audio_src_not_found` | write the sound first: `python3 -m sfx cues.py` |
| `gsap_timeline_registered_before_async_build` | register the timeline at the end of the async callback |
| `standalone_composition_wrapped_in_template` | only scene files use `<template>` |
| `subcomposition_root_styled_by_class` | style a scene's root as `#root` |
| `clip_ends_past_root_duration` | raise the root's `data-duration` |
| `sweep_static` | nothing changed on screen: the seek does not drive the page, or the motion ends early |
| `missing_data_no_timeline` | a root or host has no timeline: register one, or every render waits 45 s |
