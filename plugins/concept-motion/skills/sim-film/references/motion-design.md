# Motion design in numbers

Sizes, timing and reading holds are limits. Palette, layout and story devices are not set here: they belong to each film. The robot film is named only to show one way a rule was met. The numbers hold for both engines; where a helper exists in only one, it says so.

## 1. Time lives in the timeline

- Every beat is a named second in the film's `timeline.json`, grouped by scene. The picture and the cue sheet read the same file, which is what keeps them together.
- No start time is typed into code. An offset from a beat (`fail.exit + 0.05`) is fine.
- To retime, edit the timeline and render the sound again.
- Everything is a function of time: no CSS transitions, no `Math.random()`, no `Date`. They flicker or drift when frames are captured.

## 2. Easing

| Use | Curve | `sims/` | Remotion |
|---|---|---|---|
| arriving, revealing | `bezier(0.16, 1, 0.3, 1)` | `easeOutExpo`, `easeOutCubic` | `easeOut` |
| leaving, quickly | `bezier(0.6, 0, 0.9, 0.35)` | `x ** 2.4` | `easeIn` |
| moving between two states | `bezier(0.65, 0, 0.35, 1)` | `easeInOutCubic`, `smooth` | `easeInOut` |
| a value that lands | `bezier(0.55, 0, 0.2, 1.12)` | `easeOutBack` | `Easing.bezier(...)` |

Linear is for motion that never starts or stops: rotation, drift, grain, a ticking hand.

Tween with `prog(t, t0, t1, ease)`. Derive one animation from another value (a caption from a slider's position, a glow from a success rate) instead of giving it a clock of its own.

## 3. Springs

For things that feel physical. Type and cameras use the curves above. In Remotion: `sp(frame, startSec, config)`. In `sims/` use `easeOutBack` or a damped sine.

| Feel | damping / stiffness / mass | Used for |
|---|---|---|
| normal settle | 14 / 140 / 0.8 | most things entering |
| heavy, calm | 15–20 / 140–240 / 0.6–1 | large panels, a rewind |
| notch | 12 / 190 / 0.75 | a control snapping to a step |
| pop | 9–11 / 200–230 / 0.7 | callouts, badges, success marks |
| elastic | 8 / 200 | the hero moment, once |

## 4. Timing

- **Stagger:** words about 0.09 s apart, list items 0.2–0.25 s, dots 0.06 s.
- **A line of text appears** in about 0.8 s, sliding up out of a clip with a slight tilt.
- **Leaving takes half as long as arriving:** 0.35–0.55 s against 0.7–1.25 s.
- **Scenes overlap.** The next one starts before the last has fully left. A hard gap reads as loading.
- **Typing:** about 0.035 s per character; the caret blinks at about 2.4 Hz.
- **Reading holds.** After a text has settled it holds 1 s for a short phrase, plus about 0.25 s for each word beyond three, and 2 s or more for the last line. A caption with a heading and a sentence needs 5 s or more in total. When in doubt, hold longer and animate less.

## 5. Type

Sizes at 1920x1080. The robot film uses these; treat them as the smallest allowed.

| | Size | Weight | Line height | Letter spacing |
|---|---|---|---|---|
| Heading | 72–84 px | 800 | 1.16 | −0.035em |
| Sentence | 34 px | 500 | 1.5 | −0.02em |
| Label on an object | 28–30 px | 700 | 1.2 | −0.02em |
| Source, "example" line | 24 px | 500 | 1.4 | 0 |

- Korean is set in Pretendard with `word-break: keep-all`. Break a heading by meaning, not by width.
- Latin display type at 138 px on a 1080 px canvas wants tight tracking (−0.02em) and line height 1.
- At most three families in one film.
- One stressed word per line, by colour or weight. Korean has no italic.
- Check: shrink a frame to 640 px wide, the size of a video in a slide or a feed. The heading and the sentence must still read.

## 6. Colour

- The palette lives in one object (`P` in `worlds.js`, `C` in Remotion's `lib.ts`), and no new hex value appears anywhere else.
- One accent, and it means something: the thing that changed, the answer, success. If everything has the accent, nothing does.
- Light follows state, not time: something glows because it succeeded, not because it is its turn.
- When a film shows two states, a viewer can tell them apart by colour alone.
- Start from the subject's own colours or the user's brand.

## 7. Nothing stands dead still

- A faint grain, a slow drift, a breathing highlight, a ticking hand. In a 3D scene the camera itself keeps moving a little.

## 8. Continuity

- Objects stay and change role instead of being cut away. That is what makes a film feel designed rather than assembled.
- Every transition is caused by something on screen. No generic wipes.
- Speed is real: take a trail or a squash from the difference between two moments, not from a guess.
- One hero moment. Build up to it and do not spend it early.

## 9. What goes wrong

- Everything fades in at once, or everything lasts equally long.
- Something that starts or stops moves at constant speed.
- Text moves while it should be read.
- Two focal points in one frame.
- Something important within about 60 px of the edge.
- Frame 0 is empty or black. It is what a player and a feed show before the film starts.
