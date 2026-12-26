# Upstream

concept-motion brings three open-source projects into one skill, `concept-film`, as three separate engines. Each engine is named after its source. Its folder under `skills/concept-film/engines/` keeps an `UPSTREAM.md` with what was kept, changed and left out, and `LICENSE.upstream` with the original licence.

| Engine | Source | Taken at | Licence |
|---|---|---|---|
| `hyperframes` (2.0.0: `scene`, 1.0.0: skill `scene-film`) | https://github.com/heygen-com/hyperframes | commit `f2bb82f` (2026-12-25), CLI 0.10.70 | Apache-2.0 |
| `claude-motion` (2.0.0: `sim`, 1.0.0: skill `sim-film`) | https://github.com/whaleyxbt/claude-motion | commit `6f80380` (2026-11-08) | MIT |
| `explainer-video` (2.0.0: `place`, 1.0.0: skill `explainer-film`) | https://github.com/doorlessai/explainer-video | commit `1dbcafc` (2026-12-25) | MIT |

## The same in all three

- A one-line request is enough. The skill decides, builds, and says what it decided.
- 1920x1080, text on screen in the language of the request, Pretendard bundled for Korean, no narration unless asked.
- Sound is synthesised from the film's own timeline.
- The finished mp4 says how its colours are to be read, so every player shows them as they were drawn.
- Numbers come from the user's material or from the picture itself, or are marked as an example.
- No accounts, telemetry, feedback, uploads, paid services or public preview servers.
- A film is made in a folder of its own with pinned packages. The skill folder is never written to.
- The skill folder works when it is copied or linked alone.

Only the font and the sound engine of `hyperframes` and `claude-motion` are shared, in `common/`. The rendering engines and the sound code of `explainer-video` stay apart: their sources are built differently.

Upstream changes are not merged automatically.
