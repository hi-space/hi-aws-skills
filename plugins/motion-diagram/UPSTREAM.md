# Upstream

- Starting point: https://github.com/yizhiyanhua-ai/fireworks-tech-graph, MIT, commit `8a6972b` (2026-11-26).
- This plugin is not a copy of it. It started from a diagram that was made with that skill: numbered cards in two zones, a small moving scene in every card, connectors that draw themselves, one caption per step. The other forms were added later. The colours of the dark page follow its style 8, "dark luxury" (`references/style-8-dark-luxury.md`).
- The generator, the parts, the checks and the documents are new. No upstream file is included.

## Different from upstream

| | fireworks-tech-graph | motion-diagram |
|---|---|---|
| Form | 14 kinds of still diagram in 12 styles; a finished SVG can get moving connectors | moving scenes that appear one after another in the order in which the system works, placed as the subject asks: a ring, two sides, one picture, an exchange, cards in rows, or a shape of its own; on a page of any colour |
| Written as | SVG by hand or from JSON templates | one Python file: parts, connectors, steps, and a drawing function per scene |
| Moving output | gif of the whole diagram | gif, mp4 and moving svg of the whole diagram, and gif, svg and png of every part alone |
| Korean text | depends on the fonts of the computer | Pretendard is bundled and drawn as outlines, so it looks the same everywhere |
| Draw.io, Excalidraw, HTML, Git diffs | yes | no; use `aws-drawio-diagram` or `aws-diagram-design` for those |

Upstream changes are not merged automatically.
