# Six films to borrow from

Each folder in `styles/` of a film folder is a finished 24 s film for both aspects, with a `STYLE.md` that names its technique and the seconds to look at. Open the one that has your problem, read how it is solved, and build your own machine with it. Do not keep its subject.

| Style | Open it when the film needs |
|---|---|
| `machine-cutaway` | a machine at work, one part followed, a transparent shell with a solid cut face, parts pulled apart, liquid that pushes |
| `exploded-view` | layers of a device lifted apart, several flows through them (coolant, air, data, heat), names in columns |
| `industrial-flow` | one material followed through a plant, input and output shown first and last, a close-up inside |
| `intuitive-physics` | something invisible as arrows and spheres (current, voltage, field), a section through a chip, the same view before and after |
| `monolith-world` | one large place seen by many cameras, scale, weights and cables that move together |
| `transformer-interior` | software or a model as solid objects, one example followed from input to output, values from a formula |

The examples are longer and show more.

| Film | Open it when the film needs |
|---|---|
| `ball-valve` | a part sawn open with solid, hatched faces, a housing that comes off, a part that turns inside, a liquid that is held back and then runs, the same section before and after |
| `sim-to-real` | a real and a virtual version of one place, a split screen at the same pose, a robot arm, conveyors, boxes that fall and settle, a loop with the active step lit |
| `sim-to-real-short` | both aspects from one page, captions that can be read aloud, hundreds of copies at once, attempts with a score |

```bash
node core/render/stills.mjs machine-cutaway --at 2,6,9,14,21 --cols 5 --sheet out/style.jpg
node $S/scripts/new-film.mjs <dir> --from sim-to-real
```
