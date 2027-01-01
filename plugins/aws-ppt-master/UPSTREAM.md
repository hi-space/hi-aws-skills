# Upstream

- Source: https://github.com/hugohe3/ppt-master (MIT, Copyright (c) 2025-2026 Hugo He)
- Based on: commit 956771fd2206b4ee111d7d2adac6555627f965d8 (skill version 7.0.0 plus two later commits, 2026-12-14)
- First forked at: commit 451c68148e326383651f6319ef6f91dd2932069d (skill version 6.3.2, 2026-09-12); rebased onto the commit above in plugin 2.0.0
- Skill directory renamed `skills/ppt-master` → `skills/aws-ppt-master`; all old `skills/ppt-master` path prefixes in docs rewritten.

## Removed
- Image backends other than Bedrock (bfl, fal, gemini, ideogram, minimax, modelscope, openai, openrouter, qwen, replicate, siliconflow, stability, tencent, volcengine, zhipu)
- Narration / TTS / video: notes_to_audio.py, tts_backends/, narration_sync.py, powerpoint_video.py, video_*.py, stages/generate-audio.md, references/video-design.md
- Stock image search: image_search.py, image_sources/, references/image-searcher.md, references/executor-web-image.md
- gemini_watermark_remover.py and its assets
- attribution_guard.py, prompt_audit.py, update_repo.py, SPONSORS*.md and the integrity gate calls in entry scripts

## Added
- scripts/image_backends/backend_bedrock.py (Stability AI on Amazon Bedrock)
- scripts/pptx_qa_check.py + references/copy-voice.md (ported from jesamkim/oh-my-skills myslide 2.0.0, MIT)
- templates/icons/aws/ (304 AWS service icons from myslide); root attribute data-icon-style=preserve-color added so the embedder keeps colours and aspect
- templates/icons/aws/: stripped decorative Illustrator `id="..."` attributes (root `<svg id="Icons">`, `Icon-Architecture*`, `Rectangle`, ...) from all 304 files to stop duplicate-id collisions when an icon is used twice on one page
- scripts/bake_icon_clips.py (plugin-level tool, `pip install skia-pathops`): flattens a rect `<clipPath>` on a `<g>` into real `<path>` geometry instead of stripping it, for icons where the clip is visually load-bearing (not dead code) but still trips the exporter's "clip-path only on `<image>`" rule and duplicate-id collisions. Used to bake the 38 `agentcore-*` "split" icons that carried a live clip (see task-9-fix-report.md); `--check` renders before/after with cairosvg to verify no visible change

## Changed
- Default typography: `Amazon Ember, Noto Sans KR` (fallback `Noto Sans, Noto Sans KR`) instead of the upstream Windows-stock default. Rule in `SKILL.md` (Repository Compatibility), `references/plan-core.md` §6.2, `references/strategist.md` §g.
- `scripts/svg_to_pptx/drawingml/utils.py`: `PPT_SAFE_FONTS` gains `amazon ember`, `amazon ember display`, `amazon ember mono`, `noto sans`, `noto sans kr`, `noto serif kr` (no font-portability warning from export or `pptx_delivery_check.py`); Korean EA fallback in `_EA_DEFAULTS_BY_LANGUAGE` is `Noto Sans KR` / `Noto Serif KR` instead of `Malgun Gothic` / `Batang`. Tests: `scripts/tests/test_aws_font_defaults.py`.

## Rebase onto 7.0.0 (plugin 2.0.0)

How it was done: every file upstream changed and the fork had not touched was taken as is (160); files both sides changed were three-way merged (36 merged cleanly, 36 by hand); new upstream files were added (140). The sections above still describe the fork's delta; the items below are what changed in that delta.

- Not taken from upstream: `references/ai-image-comparison/` (now WebP), `scripts/tts_backends/backend_openai.py`, and the tests for removed features (`test_image_backend_{gemini,openai,volcengine}.py`, `test_image_gen_gif.py`, `test_local_template_migration.py`, `test_openai_narration.py`, `test_video_sound_mix.py`, `test_animation_motion_contract.py`, `test_edit_native_batch_c.py`).
- Upstream tests kept with narration- or OpenAI-only cases skipped: `test_animation_beat_timing.py`, `test_edit_native_batch_a.py`, `test_image_backend_common.py`, `test_image_gen_manifest.py` (mocked backend label `openai` → `bedrock`).
- `scripts/image_backends/backend_bedrock.py`: passes the exception to `retry_delay(..., exc=exc)`, so a manifest run hands throttling to the runner (upstream's `defer_rate_limits` protocol) and a server Retry-After wins; throttle codes are `ThrottlingException`, `TooManyRequestsException`, `ServiceQuotaExceededException`. Tests added in `test_image_backend_bedrock.py`.
- `scripts/image_gen.py`: the new upstream per-item options (`background`, `reference_image`, `gif_frames`) stay in the code; their error messages no longer name removed backends. The Bedrock backend supports none of them.
- `workflows/profiles/image-to-pptx.md`: the reference-image path is the host's native editing only; `image_gen.py --reference-image` has no backend here.
- Upstream's `scripts/image_ocr.py` and `scripts/image_layers.py` are included (local pixel tools; OCR needs the optional `rapidocr onnxruntime`).
- Prompt files rewritten upstream (`SKILL.md`, `executor-base.md`, `strategist.md`, `plan-core.md`, `generate-pptx.md`, `quick-generate.md`, …) were taken from upstream and the fork's rules re-applied on top: plugin identity and no integrity gate, `copy-voice.md` in the Executor bundle and the notes rules, the `pptx_qa_check.py` layout and copy gate, the Amazon Ember / Noto Sans KR default stack, the explicit reading-mode choice with the `text`-mode detail rules, source-backed citation links, the `aws` icon library, and Bedrock-only image generation. Narration, video, web image search (`web` source, `Sourced` / `Needs-Selection` statuses), sponsors and `update_repo.py` references were removed again.
- `templates/local/` (upstream 6.10.0 personal template library) lives inside the skill directory and is ignored by the repo `.gitignore`; a plugin reinstall replaces it.
- `templates/icons/aws/`: upstream 6.9.0 now gives each embedded icon instance its own internal IDs, so the `id` stripping listed above is no longer what prevents collisions; the files were left as they are.

Known test state after the rebase: 1501 passed, 19 skipped, 5 failed. The 5 are 4 IPv6 loopback cases in `test_local_server_security.py` (failing before the rebase too) and `test_source_resource_links.py::test_docx_body_and_table_links_round_trip_through_commonmark`, which fails the same way on unmodified upstream in this environment.

## Clear-writing rules (plugin 2.0.0)

Fork-only, re-apply after any upstream rebase:

- `references/copy-voice.md` Rule 1b: a title, subtitle, section label, or card label ends in a noun or a number and still states the conclusion. Rule 4e: the source's figures, names, strength, and scope are kept as written, no paraphrase. Both are in the copy pass brief.
- `references/modes/pyramid.md`: one fork note under "Assertion titles" pointing to Rule 1b.
- `scripts/pptx_qa_check.py`: two copy warnings, "title written as a full sentence" and "approximated figure". Tests in `scripts/tests/test_pptx_qa_copy.py` (`TitleFormTests`, `ApproximationTests`).
- 2.0.1: `references/copy-voice.md` no longer tells the writer to replace established loanwords and abbreviations (`오버헤드`, `Pay-per-use`, `TCO`) with a Korean gloss; Rule 4e keeps technical terms as the source and the field use them.

## Drawn icons (plugin 2.1.0)

Fork-only, re-apply after any upstream rebase:

- `scripts/icon_draw.py`, `references/custom-icons.md`, `scripts/tests/test_icon_draw.py`: draw a missing icon in the style of the deck's library. It uses these internals: `shape_boolean._shape_commands`, `_commands_to_pathops`, `_simplify_path`, `_pathops_to_svg_path`, and `embed_icons.extract_paths_from_icon` / `generate_icon_group`.
- One pointer each in `SKILL.md`, `templates/icons/README.md`, `references/plan-core.md`, `references/executor-base.md`, `references/artifact-ownership.md`, `workflows/generate-pptx.md`, `workflows/profiles/quick-generate.md`, and the `[MISSING]` message of `scripts/icon_sync.py`.

## Drawn explanations (plugin 2.2.0)

Fork-only, re-apply after any upstream rebase:

- `references/explain-by-drawing.md`: intent, render-and-look step, and default look for decks that explain how something works. It holds no page templates on purpose.
- `examples/lambda-invocation/`: one deck made with it, kept to show range.
- One pointer each in `references/plan-core.md` §4, `references/strategist.md` §d, `references/executor-base.md`, and `workflows/generate-pptx.md` Step 6. Tests in `scripts/tests/test_explain_by_drawing.py`.

## Sources in the speaker notes (plugin 2.3.0)

Fork-only, re-apply after any upstream rebase:

- A presented deck keeps sources and production notes in the speaker notes, not in a line at the bottom of the slide. The rule and its exceptions are in `references/plan-core.md` §3; the `[참고: 읽지 않음]` / `[Reference: not spoken]` block is in `references/executor-notes.md` §4. Adjusted to match: `executor-base.md` §2.1, `executor-chart.md`, `artifact-ownership.md`, `native-hyperlinks.md`, `image-base.md` §4, `modes/pyramid.md`, `visual-styles/data-journalism.md`, `workflows/edit-native-pptx.md`, `workflows/profiles/quick-generate.md` (turns notes on when there are sources), `workflows/stages/topic-research.md`.
- `scripts/pptx_qa_check.py` `_notes_lines`: stops at that marker. Test in `tests/test_pptx_qa_copy.py`.
- `references/explain-by-drawing.md`: "Telling the parts apart".
