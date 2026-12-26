# The Remotion path

Remotion renders React components to video. Use it when the user asks for Remotion, or wants flat motion graphics in which type and interface elements carry the piece and accepts its licence. Simulations and 3D stay in `sims/`.

## Licence first

Remotion is not open source. Using it is free for individuals, for-profit organisations with up to three employees, non-profits, and evaluation that is not yet commercial. Everyone else needs a company licence. The terms are on remotion.dev/license; check them again before relying on this summary, and tell the user before the first render. The rest of this skill does not depend on Remotion.

## Set up

```bash
node $S/scripts/new-film.mjs <dir> --remotion     # adds src/, timeline.json, sfx/cues/effort.py and Remotion's packages (about 460 MB)
```

| Command | Does |
|---|---|
| `npm run draft` | half-size render of the example, `out/draft.mp4` |
| `npm run still -- out/still.png --frame=222` | one full-size frame |
| `npm run build` | sound, render and mux, `out/effort.mp4` |
| `npm run cover` | the 2000x800 still |
| `npm run studio` | live preview in a browser |
| `npm run typecheck` | TypeScript check |
| `node scripts/remotion.mjs render <Id> out/<name>-silent.mp4` | any composition |

Start Remotion only through these. `scripts/remotion.mjs` keeps its render and preview servers on `127.0.0.1`; started directly, they listen on every network interface, and anyone on the same network can read the project while they run.

## Make a film

1. Write every beat into a timeline JSON of its own.
2. Register a `<Composition>` in `src/Root.tsx`; put its scenes in their own folder under `src/`.
3. Reuse `src/components/` (`Mask`, `Roll`, `Grain`, `Background`, `WobbleFilter`, `Mark`) and the helpers in `src/lib.ts` (`prog`, `band`, `sp`, easings).
4. Give the film its own palette and fonts in one place, as `C` and `F` in `src/lib.ts` do.
5. Everything is a function of `useCurrentFrame()`.
6. Review with `npm run sheet` and the checklist in `review-loop.md`. Sound: a cue sheet `sfx/cues/<name>.py`, then `python3 -m sfx sfx/cues/<name>.py`.

`EffortVideo` (22 s, 1080x1080) is a finished piece to read and take apart: the same prompt at low and high effort, a sketch that becomes a polished screen, five result dots that merge into an opening iris. `Mark`, a ring with one opening and a dot, is a neutral placeholder. Put the user's own logo there if they have one.
