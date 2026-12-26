# Upstream

> Until plugin version 1.0.0 this folder was the skill `explainer-film`. In 2.0.0 its `SKILL.md` became `GUIDE.md`, and what is the same for every style moved to the `SKILL.md` of concept-film. The font moved to `../../common/fonts/`. Its own sound code stays in `toolkit/core/audio/`: it comes from another project than `../../common/sfx/`. Where this file says `SKILL.md`, it means both. In 2.1.0 the folder `engines/place` was renamed to `engines/explainer-video`, after its source.

- Source: https://github.com/doorlessai/explainer-video (folders `core`, `styles` and `skills/explainer-video`)
- Forked at: commit 1dbcafc140e554b4c12c551e37104a5e0a74bcdd (2026-12-25, v4.0.0)
- Licence: MIT, full text in `LICENSE.upstream`
- Font: Pretendard 1.3.9 (SIL Open Font License 1.1), unchanged, licence text in `../../common/fonts/Pretendard-OFL.txt`
- three.js 0.170.0 (MIT) and playwright-core 1.65.2 (Apache-2.0) are not copied. A film folder installs them from npm at these exact versions.

Upstream changes are not merged automatically.

## Added

- `SKILL.md` "Plan the film" and `toolkit/film/plan.md`: the eight rows of a technical explanation, decided before any code. The hyperframes and claude-motion engines use the same rows.
- `scripts/new-film.mjs`: makes a self-contained film folder. Upstream wrote films into its own repository.
- `toolkit/film/`: two gears at work, 5 s, as a working start.
- `toolkit/core/runtime/kit.js`: machines from boxes, shafts, bolts, castings and hoses, merged by material, with outlines, keyframes and a box that falls and settles. Taken from the 40 s example and made general. Parts are built from their section or outline and can be sawn open, with hatched faces and a cover that comes off (`turned`, `prism`, `hatch`); `stream` is what runs through them.
- `physical-world.js`: `drawPartName` (a name, its original term and a line to the part), `drawCaptionBand`, `lookFrom` for the camera, `shadowAround` for the place that gets shadows, and a shadow map with four times as many points, so that a wide span is still sharp in a close-up.
- `toolkit/core/runtime/font.js`: text in the canvas, in HTML and in textures uses the bundled font. It is loaded before the first frame, and a film without it stops.
- `toolkit/core/render/stills.mjs` and `images.py`: stills of chosen seconds, contact sheets, posters and looping previews.
- `toolkit/core/env.mjs`: finds the browser, Python and ffmpeg, and says what is missing.
- `toolkit/core/audio/voice.mjs`: the three ways to a voice, none of them by default. Korean and Japanese have default voices.
- `examples/ball-valve/` (22 s): a cutaway made with the kit, from a film that a fresh agent built to test it.
- `examples/sim-to-real/` (40 s) and `examples/sim-to-real-short/` (76 s, both formats): two films made with explainer-video. The technical terms were added as labels, the closing lines say why the robot works in the real place, a label says that the reward changes the policy, the short one says that its scores are an example, and three labels moved out of the way. The machines, the motion, the other captions and the timing are unchanged.
- `toolkit/core/tests/engine.test.mjs`: movement, sound levels, and which voice can reach the network.

## Changed

- `core/render/server.mjs`: it listened on any address it was given, let every website read its answers, compared folders by the start of their name, and returned raw error text. Now it listens on a loopback address only, on a free port, resolves the real path of every file and refuses everything outside the film folder, and says only "not found" or "forbidden".
- `core/render/browser.mjs`: a page that asks the internet for something is blocked and reported. Script and shader errors and missing files stop the film with their text.
- `core/render/render-video.mjs`: colours are converted for HD players and tagged, with the sRGB curve the pictures have, so that the macOS player shows them unchanged too. Before, they were up to 39 of 255 levels off in such a player. A stopped render leaves no broken film.
- `core/render/readcheck.mjs`: checks every format a film is drawn for, and reports the smallest text.
- `core/audio/mix_master.py` became `core/audio/mix.py`: the finished mix is measured and brought to -14 LUFS with peaks under -1.5 dBTP (it came out between -17.5 and -18.3, with peaks above the limit), and it is exactly as long as the film. A voice is brought to one level before it is mixed.
- `core/build-film.mjs`: no voice unless an option asks for one. Before, the narration of a page went to an online voice unless `--no-voice` was given, and when that failed the macOS voice or silence took its place with a warning. Now a voice that fails stops the build, and the result names the voice that speaks.
- `core/audio/tts_align.py`: the macOS voice is the default and the online one needs `--online`; captions keep their punctuation and decimals; a line that does not fit is an error with every voice.
- `core/build-film.mjs`, `core/runtime/stage.js`: the level of the music bed can be set (`bgmGain`, `--bgm-gain`).
- `core/audio/synth_audio.py`: an unknown sound or music name is an error instead of another sound.
- `core/runtime/stage.js`, `cinema.js`, `physical-world.js`: captions of two lines are fully visible, 36 px or larger, and no longer shrink in vertical films; several text options that were ignored work; an unknown world name is an error; a film can declare that it is drawn for one format. `cinema-fx.js`: `computeBeatCamera` no longer crashes.
- `director-playbook.md` became `references/direction.md`, `style-catalog.md` became `references/styles.md`, `dual-aspect-qa.md` became `references/aspects-and-checks.md`, `audio-tts-guide.md` became `references/sound-and-voice.md`. The goal is that a viewer can explain how the thing works; opening tricks, retention goals and "make it look like this channel" are gone from them. `references/runtime.md` is new.
- Comments and descriptions of the kept code are plain English without product, channel or personal names.

## Removed

- 126 of the 132 styles, their gallery, index and catalogue, and `style.json`: many imitate a named channel or a product launch. The six that are left each teach a technique for places and machines.
- `retention-hooks.md`, and the referral links and offers for paid services in the documents.
- The MCP server and its app, the command `explainer-video`, the preview server with the player page, the launch trailer, and the scripts that build upstream's website and readme files.
- `repo-ingest.mjs` and `repo-payload.js`: films about a GitHub repository.
- The adapter for a paid voice service.
- The thumbnail tool: a poster comes from the film itself.

## Kept as-is

- The contract of a film page: a stage, `draw(t)` as a pure function of time, `seekTo(t)`, one page for both formats, capture frame by frame in headless Chrome.
- Safe areas, the lit worlds with their materials, the 2D parts, hand-drawn looks, camera and shader effects.
- The way each sound and each music bed is synthesised.
- The way the text check measures: boxes of all drawn words, their overlap and the frame, and a picture that moves.
- The pages of the six styles, apart from their names and, in two of them, a label that marks values as examples. Their `STYLE.md` files are rewritten.
