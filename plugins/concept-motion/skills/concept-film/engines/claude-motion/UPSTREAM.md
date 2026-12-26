# Where the claude-motion engine comes from

> Until plugin version 1.0.0 this folder was the skill `sim-film`. In 2.0.0 its `SKILL.md` became `GUIDE.md`, and what is the same for every style moved to the `SKILL.md` of concept-film. The font and the sound engine moved to `../../common/`, one copy for all engines. Where this file says `SKILL.md`, it means both. In 2.1.0 the folder `engines/sim` was renamed to `engines/claude-motion`, after its source.

- Source: https://github.com/whaleyxbt/claude-motion (MIT, licence text in `LICENSE.upstream`)
- Taken at: commit `6f80380` (2026-11-08)
- This copy is maintained here. Upstream changes are not merged automatically.

## Kept

- The page-to-video pipeline: `sims/` (kit, `build.mjs`, `capture.mjs`, `beats.py`) and its security tests.
- The sound engine, now in `../../common/sfx/`; since 2.0.0 it also reads the cue sheets of the hyperframes engine (a `.js` timeline, or only `DURATION`).
- The contact sheet and waveform scripts.
- The three web examples: `engine`, `crawlers`, `dossier`.
- The Remotion part (`src/`, its timeline, cue sheet and commands), now in `toolkit-remotion/` and installed only on request.
- The motion, sound and review rules with their numbers.

## Added

- `examples/sim-to-real/`: a finished film to take techniques from, and its cue sheet.
- `starter/`: the empty stage and the plan a new film starts from.
- `scripts/new-film.mjs`: makes a self-contained film folder with pinned packages. The skill folder is never written to.
- `toolkit/sims/browser.mjs`: uses a Chromium that is already installed.
- Pretendard for Korean text, embedded only when a film contains Hangul.
- `scripts/remotion.mjs` and `scripts/loopback-only.cjs`: Remotion's local servers listened on every network interface; here they stay on `127.0.0.1`.
- Defaults for a one-line request, the film plan, the repeat check, and a check that recounts what the captions claim.

## Changed

- `Spark`, the Claude icon drawn in the Remotion part, is replaced by `Mark`, a neutral ring with a dot. The coral and cream palette is replaced by a neutral blue one, in the picture and in the waveform script.
- Default size 1920x1080 instead of 1080x1350; default watermark empty instead of the author's handle.
- On macOS capture uses the GPU through Metal.
- The mp4 has the colours of the page. Before, the frames went in unconverted and the file did not say how to read them, so players showed other colours. The Remotion part says it too.
- The contact sheet picks the newest film, explains a missing timeline and prints the second of every tile. Both review scripts ignore keys that hold a length or a factor instead of a moment.
- The engine's sound script writes to the folder of the film it belongs to.
- `AGENTS.md`, the four upstream skills and the `sims` readme are rewritten as `SKILL.md` and `references/`.

## Left out

- `media/`: rendered previews that show the Claude icon.
- `.mcp.json.example` and the paid voice service it configures.
- Links to posts on X, `CLAUDE.md`, issue and release files.
