<!-- Modified from HyperFrames v0.10.70 (Apache-2.0) for the hyperframes engine: caption and talking-head parts removed. See ../../UPSTREAM.md. -->

# Vertical film (9:16)

Made at 1080×1920 when the request or the platform says vertical. A landscape film is not squeezed into it but recomposed. For one film in both formats use the explainer-video engine (`SKILL.md`, "Pick the style").

## The platform's own UI

The app draws over the frame. On 1080×1920 every word and the subject stay inside the area TikTok, Instagram Reels and YouTube Shorts all leave clear, the one `check` warns about (`outside_safe_zone`): from 288 to 1248 px down and 120 to 888 px across, narrowing to 780 px below 840 px, where TikTok's buttons widen. Outside it only texture or decoration. For a film made for one platform, `--safe-zone tiktok`, `reels` or `shorts` checks only that one.

## The first second

- Frame 0 is the thumbnail and the hook: the system at work, or one bold line already on screen. Never black, never a logo.
- The viewer decides in about a second whether to stay: the question or the failure arrives in the first beat.
- Many viewers watch muted, so the picture and the lines carry the explanation without sound.

## Layout and pace

- One subject, centred, stacked vertically; side-by-side panels and wide charts are rebuilt as a sequence from top to bottom.
- Type is larger than in landscape (titles about ×1.35); nothing meant to be read under 28 px; about 5 words a line. Cut words, never shrink.
- Shots of 1–2 s, something new every 2–4 s.

Set the size in three places: `data-width` and `data-height` of the root and of every scene host, and the `html, body` size in `index.html`. `stage.js` reads the root.
