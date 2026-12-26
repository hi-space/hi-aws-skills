# Third-party licenses

## HyperFrames
- https://github.com/heygen-com/hyperframes — Apache License 2.0, Copyright 2026 HeyGen, Inc.
- `skills/concept-film/engines/hyperframes` contains modified copies of parts of it. The licence text is `skills/concept-film/engines/hyperframes/LICENSE.upstream`; what changed is listed in `skills/concept-film/engines/hyperframes/UPSTREAM.md`.

## claude-motion
- https://github.com/whaleyxbt/claude-motion — MIT License, Copyright (c) 2026 whaleyxbt.
- `skills/concept-film/engines/claude-motion` is a modified copy. The licence text is `skills/concept-film/engines/claude-motion/LICENSE.upstream`; what changed is listed in `skills/concept-film/engines/claude-motion/UPSTREAM.md`.
- The sound engine in `skills/concept-film/common/sfx/`, which the hyperframes and claude-motion engines share, is a modified copy from the same project, with the licence text next to it.

## explainer-video
- https://github.com/doorlessai/explainer-video — MIT License, Copyright (c) 2026 Crazy Mei.
- `skills/concept-film/engines/explainer-video` contains modified copies of parts of it. The licence text is `skills/concept-film/engines/explainer-video/LICENSE.upstream`; what changed is listed in `skills/concept-film/engines/explainer-video/UPSTREAM.md`.

## Pretendard
- https://github.com/orioncactus/pretendard v1.3.9 — SIL Open Font License 1.1, Copyright (c) 2021 Kil Hyung-jin.
- `PretendardVariable.woff2` is bundled unchanged in `skills/concept-film/common/fonts/`, with the licence text next to it.

## Installed on demand, not bundled
These are downloaded by npm into a film's own folder and keep their own licences.
- three.js and esbuild: MIT. Playwright and the HyperFrames CLI: Apache-2.0. Inter, JetBrains Mono and Instrument Serif (Fontsource): SIL OFL 1.1.
- GSAP, for the hyperframes engine: GSAP's own standard licence, not an open-source one. Use is free, also commercially. It may not go into a tool that lets people build animations visually without code and competes with Webflow (https://gsap.com/standard-license).
- Remotion, only when the user asks for the Remotion path of the claude-motion engine. It is not open source: free for individuals, for-profit organisations with up to three employees, non-profits and non-commercial evaluation; everyone else needs a company licence (https://www.remotion.dev/license).
