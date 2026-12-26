<!-- Modified from HyperFrames v0.10.70 (Apache-2.0) for the hyperframes engine: presets, website capture and Figma are removed. See ../UPSTREAM.md. -->

# The look

Left alone, the same brief comes out with the same look run after run, and banning that look only moves it to the next default. Outside input breaks it, in this order: the project's design file, a real brand, a reference the person gave you, the subject's own world. Settle it before the first scene, as numbers in the LOOK line of `SPEC.md`.

## The project's design file

Read the first of `frame.md`, `design.md`, `DESIGN.md` at the project root that exists; ignore the rest.

- **Its values are fixed**: colours, typography, spacing, components. Quote hex values, families and weights exactly; never round or invent them.
- **Its prose is intent**: what the look is for, what to do and what not to do.
- **Brand, not layout**: type sizes, spacing, border weight and decoration are yours to scale for video. A 1 px border or a 6% shadow from a web page vanishes on screen.

## From a brand

Take palette and type from the images, slides or documents the person attached. A brand font needs its file: ask for it and put it in `assets/fonts/` with an `@font-face`. Without the file, use Pretendard and say so. Draw a product as what it does in this film; do not redraw its logo.

## From a reference

A reference film or image gives its grammar, never its content: shot lengths, how titles enter and leave, the transitions, the roles of the colours, the scale and weight of the type. Put it next to yours (`node tools/hf.mjs snapshot --at <t,…> --against ref.mp4`) and write the grammar down, marking what you measured apart from what you guessed.

## From the subject

With none of these, the look comes from the subject itself: its materials, the place it works in, the light there. A warehouse robot gives orange paint, concrete and cardboard; a compiler gives paper tape, line numbers and a page being rewritten. Give each place its own ground colour, so the viewer knows where they are without reading. Every part of the LOOK line is a number (hex, px, %), the ground and the hero come from a material rather than from effects, and the BANNED line keeps it off the defaults.

## Video facts

- Full-screen linear gradients on dark grounds show bands under H.264; use a solid fill, a texture or a wide radial gradient.
- An accent at 5% opacity disappears in compression: 15–25% for atmosphere, full strength for the focal element.
- White text on a mid-tone wall fails the contrast check before it looks wrong. `check` names a colour that passes.

## Colours in one place

Declare the palette as variables on the root `<html>` and use them everywhere, so a change of brand is a change in one line:

```html
<html data-composition-variables='[
  {"id":"ink","type":"color","label":"Text","default":"#1c2426"},
  {"id":"accent","type":"color","label":"Accent","default":"#b83a05"}
]'>
```

Reference them as `var(--accent)`. In `world.js` read them with `window.__hyperframes.getVariables()`.
