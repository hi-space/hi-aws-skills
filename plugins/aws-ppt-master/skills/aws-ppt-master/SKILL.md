---
name: aws-ppt-master
description: >
  AI-driven presentation workflow for generating natively editable PPTX decks
  and slides, reconstructing page visuals, creating reusable Brand/Style/Layout/Deck
  workspaces, filling native PPTX templates, and enhancing finished PPTX files,
  with AI images generated on Amazon Bedrock (Stability AI) and a layout plus
  Korean copy-voice QA gate before delivery. Use when the user asks to create,
  generate, reconstruct, regenerate, beautify, redesign, template, fill, or
  enhance a presentation, PPT, PPTX, slide deck, or courseware — including adding
  speaker notes or animation — or says 발표자료, 슬라이드 만들어, PPT 만들어,
  AWS 기술 발표, or mentions aws-ppt-master or ppt-master.
license: MIT
metadata:
  version: "2.3.0"
  base: "ppt-master 7.0.0 at commit 956771fd (https://github.com/hugohe3/ppt-master, MIT, Hugo He)"
  source: "https://github.com/hi-space/hi-aws-skills"
---

# AWS PPT Master Skill

AWS PPT Master is a routed presentation workflow. This entry owns global execution discipline and route entry only; the selected route owns its procedure.

## Mandatory Load Order

**Hard rule — paths before commands**: retain the host-provided absolute directory containing this file as `SKILL_DIR`. Per tool call, expand `${SKILL_DIR}` and replace any `skills/aws-ppt-master/` prefix with it. Never `cd`, rely on CWD, or assume a repo checkout. If unavailable, ask; never guess.

1. Read this file.
2. Read [`workflows/routing.md`](workflows/routing.md) via `${SKILL_DIR}/workflows/routing.md`.
3. Select exactly one top-level route and active profile from `routing.md`.
4. Read only that runtime authority and its triggered supporting files.

| Selected route / profile | Runtime authority |
|---|---|
| Generate PPTX — Image to PPTX | [`workflows/profiles/image-to-pptx.md`](workflows/profiles/image-to-pptx.md) (vision host, always Quick) |
| Generate PPTX — Beautify | [`workflows/profiles/beautify-pptx.md`](workflows/profiles/beautify-pptx.md) (explicit Quick → Quick; else Default) |
| Generate PPTX — ordinary Default | [`workflows/generate-pptx.md`](workflows/generate-pptx.md) |
| Generate PPTX — ordinary explicit Quick | [`workflows/profiles/quick-generate.md`](workflows/profiles/quick-generate.md) |
| Create Template | [`workflows/create-template.md`](workflows/create-template.md) |
| Edit Native PPTX | [`workflows/edit-native-pptx.md`](workflows/edit-native-pptx.md) |

**Hard rule — selected authority only**: never load a second top-level route or both Default and Quick runtimes. Image to PPTX and Beautify are mutually exclusive.

## Authored Expression Range

**Reference** — Native PowerPoint capabilities owned by PPT Master (syntax and boundaries live in the route and Executor references):

- **Text** — Editable `<text>` frames; mixed non-positional `<tspan>` runs (independent fill, alpha, weight, size, italic, underline, strike, tracking, `baseline-shift="super|sub"`, inline `dx`); solid text outlines; gradient and single-image picture/texture text fills (`data-pptx-text-image-fill`); native bullets (`· • ● ▪ ■ ◆ ◇ ◦ ‣`); `xml:space="preserve"`; rotated text; text outer shadow or glow.
- **Shapes, Drawing & Reuse** — Native primitives (`rect`, `roundRect`, `ellipse`, `line`); **187 Office presets** and unconnected native connectors (`preset_shape_svg.py` with `deg`/`%` adjustments, center `--rotate`, solid/gradient/pattern fill, solid/gradient/dash stroke, open-stroke markers, filter, `--as-clip-path`); **6 Boolean operations** (`shape_boolean_svg.py`: `union`/`combine`/`fragment`/`intersect`/`subtract`/`partition` on closed geometry or LTR glyph cutouts, plus `--as-clip-path`); freeform `<path>`/`<polygon>`/`<polyline>`; static same-document `<use>`/`<symbol>` reuse.
- **Images & Pixel Derivatives** — Fit/fill/stretch (`meet`/`slice`/`none`, all 9 alignments), image opacity, shadow/glow, single-contour shape clipping (`<clipPath>`), addressable multi-window nested crops, transparent AI illustration/icon/lettering sheets (`slice_images.py`), registered RGBA layers, and deterministic pre-authoring pixel derivatives via `image_treat.py` (`--brightness`, `--contrast`, `--desaturate`, `--grayscale`, `--duotone`, `--blur`, `--fit`).
- **Fills, Lines & Effects** — Solid/channel-alpha paint, linear and focal radial gradients, **54 DrawingML preset patterns** (`data-pptx-pattern` with fg/bg alpha), flat `p:bg` native background promotion, **10 preset/system dashes** plus custom dashes, caps/joins/`stroke-miterlimit`, `vector-effect="non-scaling-stroke"`, **5 native line-end markers** (`triangle`/`stealth`/`arrow`/`diamond`/`oval`), and native outer shadow or glow filters.
- **Icons** — **12,331 bundled vector icons** across 6 libraries (`chunk-filled`, `tabler-filled`, `tabler-outline` stroke-width `1.5|2|3`, `phosphor-duotone`, `simple-icons` real brand marks, `aws` service marks) searched by meaning via `icon_sync.py search` and synced before drawing, plus custom multi-color `preserve-color` SVGs and icons drawn in the chosen library's style for concepts it lacks (`icon_draw.py`, [`custom-icons.md`](references/custom-icons.md)).
- **Native Tables & Charts** — Visual SVG fallbacks plus opt-in PowerPoint-native editable objects (`--native-charts-and-tables`): `ppt-master.semantic-table.v2` (merges, per-side borders, rich paragraphs/runs, opacity, banding) and **22 Classic + ChartEx chart types** with embedded Excel workbooks (combo secondary axes, per-point labels/colors, hierarchy levels, waterfall subtotals, companion text).
- **Formulas & Hyperlinks** — Always-native editable Office Math (OMML) from Microsoft 365 LaTeX and `mhchem` chemistry (inline `<tspan data-pptx-inline-formula>` or block `<g data-pptx-replace-with="formula">`); whole-object and inline click hyperlinks (`<a href>` external URIs and `#slide-N` jumps).
- **Playback, Motion & Structure** — Speaker notes (`notes/`), **48 native slide transitions** (including deterministic `morph` pairing), **203 object animation presets** (entrance, emphasis, motion path, exit; multi-beat `effects[]`; `trigger_shape` click-to-reveal), auto-advance/kiosk looping, synced sound cues (`sound_sync.py`), and explicit `flat` vs `structured` (`p:sldMaster`/`p:sldLayout`/`p:ph`) or round-trip `Edit Native PPTX` packaging.

## Vocabulary (Disambiguated Terms)

| Term | Meaning |
|---|---|
| **Reference** vs **`(binding)`** | A Reference is a starting sketch the executing role adapts freely without upstream repair; `(binding)` requires literal adherence. |
| **`Relationships` / Topology decision** | §IX `Relationships` names semantic units and source-stated `order` / `link` / `parent` / `membership` / `contrast` / `overlap` (or `none`). Topology decision (`topology=yes\|no`) decides whether geometry must carry them — unrelated to `pptx_structure.mode`. |
| **`pptx_structure.mode`** | `flat` (all objects Slide-local) or `structured` (Master/Layout/slot packaging); never information structure. |
| **`Composition` / `Image pattern` / `Layout`** | `Composition` = §IX macro-composition Reference; `Image pattern` = optional §VIII image hint; `Layout` = PowerPoint Layout under a Master or the Layout template kind. |
| **Carrier / `data-pptx-carrier`** | Carrier = what a page unit sits in (device, image, native shape); `data-pptx-carrier` = structured-slot XML attribute. The **carrier receipt** (`[CARRIERS]`) is the checker's per-page summary. |
| **Sheet / slice / plate** | Sheet = multi-element generated image on transparent/chroma ground; slice = one cut element; plate = full-canvas registered layer of disjoint objects. |
| **Mode** | Always qualified: communication `mode`, reading mode (`consumption_mode`), `generation_mode` (`continuous`/`split`), `pptx_structure.mode`, `replication_mode`. |

## Global Execution Discipline

1. **Serial execution** — follow the selected authority's steps in order; completed non-blocking steps continue directly.
2. **Blocking means stop** — wait for explicit user confirmation at every `⛔ BLOCKING` gate; never decide on the user's behalf.
3. **No cross-phase bundling or speculative execution** — verify every prerequisite before entry; do not prepare later-phase artifacts early.
4. **Deterministic routing** — do not ask a route-choice question when `routing.md` resolves the request; if a prerequisite is missing, state it and stop.
5. **Act at the owning layer** — fix faults at the shallowest owning layer (page SVG, Plan artifact, or source artifact) and resume from the route's declared pointer; never silently downgrade a required artifact.

## Global Communication Rules

- Match the user's and source's language unless overridden. Localize UI labels, role banners, and completion reports to the user's chat language; keep exact enum IDs/field names and English `design_spec.md` headings/field names.
- Before switching roles, read the role reference and output:

```markdown
## [Role Switch: <Role Name>]
📖 Reading role definition: references/<filename>.md
📋 Current task: <brief description>
```

## Repository Compatibility

- Workflow/skill package only — do not create `.worktrees/`, `tests/`, or branch workflows by default; package runtime files never depend on repo-level docs.
- On Windows, if `python3` is unavailable, rerun with `python`.
- AI image generation uses Amazon Bedrock only (`scripts/image_gen.py`, backend `bedrock`). Configure AWS credentials and `AWS_REGION` before Path A; see `scripts/docs/image.md`.
- Default typography is `Amazon Ember` (Latin) paired with `Noto Sans KR` (Korean/CJK); when Amazon Ember is not available on the delivery target, the stack falls back to `Noto Sans, Noto Sans KR`. A user- or template-fixed stack always wins. Owner: `references/plan-core.md` §6.2.
- On-slide text and speaker notes follow [`references/copy-voice.md`](references/copy-voice.md); `scripts/pptx_qa_check.py` gates the exported PPTX on layout and copy voice before delivery.
