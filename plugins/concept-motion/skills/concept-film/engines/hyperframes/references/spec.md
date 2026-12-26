<!-- Modified from HyperFrames v0.10.70 (Apache-2.0) for the hyperframes engine: the plan comes first and the template is a file of its own. See ../UPSTREAM.md. -->

# The spec

`SPEC.md` in the film folder has two halves. The first is the plan: what the film explains (`story.md` §1). The second is the film: how it looks, moves and sounds. The second serves the first. A look that turns the parts of the system into abstract shapes has failed, however striking the frame.

Adjectives are where the default look lives. Given "premium, modern, clean", a model fills every gap with its own defaults, and they look the same every time: a dark void, a glow, small type floating in the middle, everything fading in. Every adjective you turn into a number is a decision taken back from those defaults. Write a number wherever you would have written an adjective, build from the file, check against it, and change it when a review changes the film.

## The lines of the second half

| Line | Holds |
|---|---|
| OUTPUT, TIME | size, fps, seconds and frames |
| LOOK | ground (hex, material), ink, one accent and where it may appear; type sizes in px, weight, tracking; light and depth |
| OBJECTS | every part from the plan, with the material and details that make it read without a label: a mirror is silvered glass with a bright edge and a mount, not a bar |
| MOTION | eases by role (arrive, move, exit, camera); durations and staggers in frames |
| SHOTS | one line per shot: seconds, the step, what is seen going in, inside and coming out, the words with their window, the sound, how it hands over |
| SOUND | the bed and where it changes, which actions make a sound |
| BANNED | the defaults below, plus anything this film must not become |
| QA | the seconds to look at, and the part or step each must show |

## Turning words into numbers

| The word | Becomes |
|---|---|
| premium | a material with numbers: satin paper with 2% grain, an object on a seamless sweep with a soft contact shadow |
| modern | a camera and a type system: a 30-frame push on one ease, a display face at 9% of the frame height with −2% tracking |
| clean | a grid and a ration: 96 px margins, the accent on one word per shot |
| dynamic | one hero move per shot, a new layout every 2–4 s |
| playful | springs at damping 0.45–0.6 on position and scale, never on opacity or colour |
| cinematic | a lens and a light: a 35 mm framing, a key from the upper left, 6% vignette |

## Composition numbers

- The hero of a shot fills at least 40% of the frame's height or width. A small object in the middle of an empty frame is never a shot; push in, crop, or give it a place.
- One hero move per shot. Secondary moves travel 50–70% as far, start 100–200 ms after it, and everything else holds still.
- Every shot moves the explanation: what it shows causes the next one. Lines read as cause and effect ("so …", "because …").
- Something new every 2–4 s across the film.
- Text meant to be read: at least 28 px at 1080 (2.6% of the short side), held 0.5 s plus 0.3 s a word. Too many words: cut words, never shrink type.

## BANNED by default

These are where generated video lands when nothing else is decided. Each is banned unless the person's own material uses it, and then only as they use it:

- a black or dark navy void as the ground, with small elements floating in its middle;
- glow, bloom, neon, lens flares, glowing orbs and rings; floating particles as decoration;
- purple or blue gradients, mesh gradients, glass cards;
- a cream or off-white paper ground with a serif display, italic accent words, numbered "01 / 02" labels, small monospace caps labels, pill-shaped chips and buttons;
- everything centred; everything fading in at once; every element fading and sliding up;
- text that moves while it is read or keeps drifting after it lands;
- corner labels, frame borders, corner brackets, HUD readouts as decoration;
- three cards in a row, KPI grids, a title over a dimmed screenshot;
- a logo docked in a corner;
- numbers without a source.

After the first render, name every default it used anyway, from this list or not, add each to the film's BANNED line, and fix them.

## A look built from a medium

A look holds together when it is the rules of one medium, not a palette. A risograph look, for example, is five parts and nothing else: **paper**, one flat colour with a fibre noise; **ink A**, every word that must be read and every structural line; **ink B**, one accent with one focus per frame; **overprint**, a third colour where the inks overlap, the B plate 3 px off register; **halftone**, every gradient as dots. Motion comes from the same medium: the frame is printed plate by plate, not faded in. Write any look this way: its parts, what each may carry, and how the medium itself moves.
