# Example: AWS Lambda의 호출과 실행

Eight pages made with [`explain-by-drawing.md`](../../references/explain-by-drawing.md), kept to show range. **Do not copy these drawings.** Each one came from its own content, and other content needs a new drawing.

![All pages](preview.png)

| Page | What it should make clear | Why it is drawn this way |
|---|---|---|
| 1 | The deck is about something that starts in the real world | A real scene, which page 3 picks up again |
| 2 | Who does the work differs between three ways of invoking | The same two ends three times, so only the coloured part, Lambda's share, changes. The same kind of information sits at the same height |
| 3 | One photo travels from a camera to storage, and one return path is a trap | The line starts inside the scene. The trap is drawn as the path it would take, with its explanation on it |
| 4 | Waiting time between attempts grows while the caller is long gone | Time is to scale, so the second gap is visibly twice the first. A thin line separates the settings from the timeline |
| 5 | Three different limits can end a batch | Containers with countable messages. Few, many, and large are visible without reading |
| 6 | One environment is a sealed cell among many, and things inside it are shared | One cell of the fleet is enlarged |
| 7 | SnapStart moves Init before the first call and copies its result, including IDs | The coloured bars leave the right side, and the same ID appears on every copy. A thin line separates the two methods |
| 8 | Eight times the memory cost about the same here | Width is memory, height is duration, so area is cost and the areas can be compared. Who published the values, and when, stays on the chart, because the prices and the kind of function decide whether they apply |

The audience is developers who will configure these functions, so parameter names, ranges, defaults, and conditions stand beside the part they control.

Sources, links, and remarks about the drawings are in the speaker notes of each page (`notes/total.md`), below `[참고: 읽지 않음]`; none are at the bottom of a slide. The scene images were rendered for this example from simple 3D shapes and carry the plugin's MIT license. Icons: Tabler (MIT) and AWS Architecture Icons.

`lambda-invocation.pptx` is the export. `svg_output/`, `notes/total.md` and `spec_lock.md` are its sources.
