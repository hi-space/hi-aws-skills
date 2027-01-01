> See [`executor-base.md`](./executor-base.md) for the always-loaded Executor core.

# Executor Speaker-notes Branch

Late-stage authority (loaded in the Executor bundle; apply after the final quality check when Speaker Notes is enabled) for generating or validating `notes/total.md`.

**Trigger**: Speaker Notes enabled (Default: `design_spec.md §I`, missing legacy defaults enabled; Quick: agent enabled notes). When disabled, skip this branch and create no `notes/total.md`.

## 1. Complete Speaker-notes Document

Write the whole deck to `notes/total.md` in one batch: `# <number>_<page_title>` per page (`# Slide <number>` valid for pre-roster scripts), separated by `---`. The exporter embeds the body verbatim as speaker notes, so write pure spoken prose only (no bullets, stage tags, labels, or duration lines); the one exception is the reference block (§4) below it. The prose follows [`copy-voice.md`](./copy-voice.md): notes are checked by `pptx_qa_check.py` with the same rules as slide text. Keep one language unless bilingual is confirmed (then keep identical order with a blank line).

**Pre-SVG script branch**: if `notes/total.md` already exists from a supplied final/literal script, validate instead of regenerating. Preserve every word/segment of a final/literal script; agent-authored Quick notes may be repaired only for final-SVG mismatches.

**Length follows content**: typically 2–5 natural sentences (shorter on anchor pages, fuller on dense pages). Never pad, repeat, or drop meaning just to hit a duration target.

## 2. Final-SVG Grounding and Coverage

**Hard rule — final SVG is the visible page authority**: read every finalized `svg_output/<slide>.svg` in order alongside the plan/sources; never draft from the outline alone.

Internally inventory each slide's title/subtitle and every information-bearing direct-root `<g id>` (including structured slots) so every unique claim, evidence, relationship, or qualifier enters the notes (reverse the check for a pre-SVG script: every visible claim must match its script segment, repairing the visual page or plan rather than a literal script):
- Text blocks / comparisons / processes: retain every distinct fact and link; weave short items causally or comparatively.
- Charts / tables / KPIs: speak the takeaway, decisive numbers/trend, comparison basis, implication, and material uncertainty — not every cell or tick.
- Quotes / semantic visuals: keep the key clause and attribution; explain visuals only from SVG + plan/sources, never guessed from pixels.
- Omit static framing (backgrounds, decoration, chrome, page numbers, Master/Layout atoms); say a source aloud only when attribution or uncertainty changes the argument; otherwise it belongs in the reference block (§4).

Flow in intended speaking order (claim → evidence/mechanism → implication/bridge), never vocalizing IDs, coordinates, colors, icons, or "this card shows".

## 3. Reading Mode

| `consumption_mode` | Notes emphasis |
|---|---|
| `text` | Interpret and connect a self-contained page; synthesize every distinct group |
| `balanced` | Link visible claim and evidence, explain trade-offs, bridge forward |
| `presentation` | Carry reasoning, context, and detail intentionally kept off sparse slides |

Put transitions naturally in the opening sentence. Return to Default Step 7.1 or `quick-generate.md` §4 to split and verify coverage.

## 4. Reference Block

Sources and production notes that [`plan-core.md`](./plan-core.md) §3 keeps off the slide go here, at the end of that page's notes: a blank line, the marker line, then one item per line with each URL in full on its own line.

```markdown
첫 실행에서 오류가 나면 Lambda는 1분 뒤에 다시 실행합니다.

[참고: 읽지 않음]
AWS Lambda Developer Guide, How Lambda handles errors and retries with asynchronous invocation, 2026-12-31 확인
https://docs.aws.amazon.com/lambda/latest/dg/invocation-async-error-handling.html
그림에서 실행 시간은 생략했습니다.
```

Write `[참고: 읽지 않음]` in Korean notes and `[Reference: not spoken]` in every other language, exactly. The marker tells a presenter, a recording, or a voice generator where the script ends, and `pptx_qa_check.py` stops applying the prose rules there, because a source title is quoted as published. Nothing the audience has to hear goes below it. A final/literal script stays verbatim; add the block after it. A page with nothing to record has no block.
