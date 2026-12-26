# Upstream

concept-motion brings three open-source projects into one plugin, one skill each. Each skill folder keeps its own `UPSTREAM.md` with what was kept, changed and left out, and `LICENSE.upstream` with the original licence.

| Skill | Source | Taken at | Licence |
|---|---|---|---|
| `scene-film` | https://github.com/heygen-com/hyperframes | commit `f2bb82f` (2026-12-25), CLI 0.10.70 | Apache-2.0 |
| `sim-film` | https://github.com/whaleyxbt/claude-motion | commit `6f80380` (2026-11-08) | MIT |
| `explainer-film` | https://github.com/doorlessai/explainer-video | commit `1dbcafc` (2026-12-25) | MIT |

## The same in all three

- A one-line request is enough. The skill decides, builds, and says what it decided.
- 1920x1080, text on screen in the language of the request, Pretendard bundled for Korean, no narration unless asked.
- Sound is synthesised from the film's own timeline.
- The finished mp4 says how its colours are to be read, so every player shows them as they were drawn.
- Numbers come from the user's material or from the picture itself, or are marked as an example.
- No accounts, telemetry, feedback, uploads, paid services or public preview servers.
- A film is made in a folder of its own with pinned packages. The skill folder is never written to.
- Each skill folder works when it is copied or linked alone.

Upstream changes are not merged automatically.
