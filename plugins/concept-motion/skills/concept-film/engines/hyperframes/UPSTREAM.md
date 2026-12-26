# Upstream

> Until plugin version 1.0.0 this folder was the skill `scene-film`. In 2.0.0 its `SKILL.md` became `GUIDE.md`, and what is the same for every style moved to the `SKILL.md` of concept-film. The font and the sound engine moved to `../../common/`, one copy for all engines. Where this file says `SKILL.md`, it means both. In 2.1.0 the folder `engines/scene` was renamed to `engines/hyperframes`, after its source.

- Source: https://github.com/heygen-com/hyperframes (HeyGen, Inc.), folders `skills/hyperframes` and `skills/hyperframes-cli`
- Forked at: commit f2bb82f406e30f74bb3c27c8ccd3cbf57d8093a7 (2026-12-25), CLI release 0.10.70
- Licence: Apache License 2.0, full text in `LICENSE.upstream`. The upstream repository has no NOTICE file. Every changed file says so in its first line.
- The CLI itself is not copied. `tools/hf.mjs` runs `hyperframes@0.10.70` from the public npm registry.
- Sound engine: https://github.com/whaleyxbt/claude-motion, folder `sfx/`, commit 6f80380b91858dad66524a5b34e027dad656d538 (2026-11-08), MIT, licence text in `../../common/sfx/LICENSE`.
- Font: Pretendard 1.3.9 (SIL Open Font License 1.1), unchanged, licence text in `../../common/fonts/Pretendard-OFL.txt`.

Upstream changes are not merged automatically.

## Added

- `SKILL.md` "The plan" and `toolkit/common/SPEC.md`: the eight rows of a technical explanation, decided before any code. The claude-motion and explainer-video engines use the same rows.
- `references/types/explainer.md` "What moves, drawn as what it is": what to draw for services, queues, retrieval, training, inference, robots and other technical subjects.
- `scripts/new-film.mjs`: starts a film folder with the toolkit, the font and pinned libraries.
- `scripts/hf.mjs` (copied into a film as `tools/hf.mjs`): runs the pinned CLI with usage data and update checks off, picks a suitable Node, refuses commands that upload, sign in, send feedback, call outside services or start a server, and corrects the colour curve named in a finished mp4.
- `toolkit/common/assets/stage.js` and `kit.js`: a three.js stage that averages several exposures per frame for soft shadows, clean edges and motion blur, with labels that stay on 3D objects. Taken from the renderer of the example film and made general.
- `toolkit/common/tools/vendor.mjs`: copies gsap and three.js from the film's own `node_modules` into `assets/vendor/`.
- `toolkit/starter/`: a 10 s film about throughput, a bottleneck and parallel processing, as a working start.
- `examples/sim-to-real/`: the source of a 40 s film made with HyperFrames, in the form a film folder has. It shipped with library music, recorded effects and another font; here the sound is synthesised and the font is Pretendard. Its small labels gained the original terms, the camera and motor labels say what passes (an image, a joint angle), and three lines now name the reward, the limit and the cause. The 3D scene is unchanged.

## Changed

- `SKILL.md`: rewritten. The plan comes first; the desktop app, usage notes, hosted commands and Studio editing are gone; the contract keeps the rules this toolkit needs.
- `references/story.md`: planning a launch film became planning a technical explanation. Section 2 asked for three different films, each with its own world, and chose between them with this rule: "Pick a storyline for its story: the one a stranger would follow and remember, with people or a situation they know, ahead of the most striking picture." Now the three storylines are three ways to show one mechanism, and the choice is the one in which the viewer sees the cause produce the effect. The spine "One viewer doing one real task, from the moment they need it to the result" became one real item followed through the system. The tables of devices and beats are written for systems. Brand, end card and paid voices are removed.
- `references/types/explainer.md`: the section "Ground it first" is replaced by "Start from the job". It read: "Start where the viewer already is: a person, a place or a situation they know, and a question they would ask about it ("why does the astronaut come home younger than her twin?"). The abstract device (a light clock, a graph, a field) enters inside that situation, as the thing that answers the question, and the film returns to the person at the end with the answer. A film that opens on the device alone is a diagram, not an explainer."
- `references/types/3d.md`: 3D is the default instead of something a film has to earn; light and materials describe this stage.
- `references/spec.md`: the plan is the first half of `SPEC.md`; the template is a file of its own.
- `references/sound.md`: rewritten. Upstream fetches music and effects and forbids sound made in code; here a cue sheet synthesises both. The rules on cause, timing, repetition and levels are kept.
- `references/path-tracing.md` became `references/stage.md`: the contract and the frozen clock are kept, the path tracer is replaced by averaged exposures.
- `references/review.md`: a section that holds the stills against the plan comes before the visual one.
- `references/format.md`, `look.md`, `motion.md`, `runtimes.md`, `types/data.md`, `types/vertical.md`, `types/character.md`: shortened to what a film folder of this toolkit uses.
- `references/cli.md`: condensed from the `hyperframes-cli` skill to eleven commands.
- `../../common/sfx/`, shared with the claude-motion engine since 2.0.0: `__main__.py` reads the moments of a film from a `.js` file or from `DURATION` in the cue sheet and writes to `assets/audio/mix.wav`; `mix.py` calls its last step `finish()`; `__init__.py` has a new description. `synth.py` and `loudness.py` are unchanged.

## Removed

- Usage notes, telemetry, feedback, plan usage, accounts, HeyGen voices and avatars, cloud, Lambda and Cloud Run rendering, sharing and publishing: this plugin sends nothing anywhere.
- The preview server, Studio, the desktop app and their offers, project memory and history commands: the result is a file, and stills show the work in between.
- The skills `figma`, `slideshow`, `remotion-to-hyperframes`, `media-use`, `hyperframes-registry`, `reverse-any-video`, `style-sampling` and the installation and update notes: not part of making a technical film from a request.
- The slide-deck frame presets: looks for decks, and most of their fonts have to be fetched.
- `captions.md`, `overlays.md`, `storyboard.md`, `storyboard-format.md`, `film.md`, `types/launch.md`, `types/music.md`: talking heads, footage, websites, pull requests, promotion and music videos.
- Sound files from stock libraries (their licence does not allow passing the files on) and generated music.
- GSAP is not in this repository: its licence is free of charge but not an open-source one. A film folder installs it from npm.
- The example cues of the sound engine: not used here. `dsp.py` is in the shared copy because the claude-motion engine needs it.

## Kept as-is

- The render contract and the seek protocol.
- The craft numbers: reading times, eases by role, springs by damping ratio, title entrances, transitions with a cause.
- The list of defaults that make a film look generated, and the way to turn adjectives into numbers.
- P0, P1 and P2 notes, and the rule that a film is never scored.
