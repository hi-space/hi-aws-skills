# Image Tools

> **Design boundary**: keep provider credentials explicit, keep in-pipeline
> acquisition manifest-driven, and treat external image references as authoring
> inputs while delivery writes self-contained SVG previews and native PPTX
> media.

Image tools cover prompt-based AI generation, project-local treatment, and
image inspection. Native formula authoring belongs to the SVG pipeline, not
the image pipeline.

## Legacy standalone `latex_render.py`

This retained standalone utility renders a user-authored
`images/formula_manifest.json` to PNG. Neither Default nor Quick Generate calls
it, and new projects do not create formula manifests or formula images. The
supported generated-deck path authors a native formula marker in SVG and lets
`svg_to_pptx.py` compile its LaTeX payload to editable PowerPoint OMML.

```bash
python3 scripts/latex_render.py <project_path>
python3 scripts/latex_render.py <project_path> --dry-run
```

Use it only for an explicitly requested external raster workflow. It is not a
compatibility fallback for Keynote, WPS, LibreOffice, or another client.

## `image_gen.py`

Unified image generation entry point.

This script is the **Path A** API/proxy executor for generated images. Default
Generate checks `design_spec.md §I / AI Image Acquisition Path` before manifest
mode: only `api` / `auto` permits Path A; a missing or unknown value fails
closed and returns to Step 4 recovery. Quick Generate has no Design Spec: use
the explicit active-context path when supplied, otherwise `auto` selects the
A → B chain defined in
[`image-generator.md`](../../references/image-generator.md) §7 without asking;
exhausted automation triggers Quick's no-AI replan rather than Offline Manual.
In either profile, `host-native` uses the host image tool directly and an
explicit `manual` choice uses the read-only Markdown sidecar.

```bash
python3 scripts/image_gen.py "A modern futuristic workspace"
python3 scripts/image_gen.py "Abstract tech background" --aspect_ratio 16:9 --image_size 4K
python3 scripts/image_gen.py "Concept car" -o projects/demo/images
python3 scripts/image_gen.py --list-backends
```

The only backend is **Amazon Bedrock** (Stability AI Stable Image). Run
`python3 scripts/image_gen.py --list-backends` to confirm the resolved
configuration.

Aspect ratios accepted by the Bedrock backend (its `VALID_ASPECT_RATIOS`;
`--manifest` rejects any other ratio before sending a request):
`1:1 16:9 21:9 2:3 3:2 4:5 5:4 9:16 9:21`.

Configuration sources:

1. Current process environment variables
2. First `.env` found in this order:
   - Current working directory
   - Skill directory (e.g. `~/.agents/skills/aws-ppt-master/.env`)
   - Clone repo root
   - `~/.ppt-master/.env`

Env keys:

| Key | Required | Notes |
| --- | --- | --- |
| `IMAGE_BACKEND` | no | default `bedrock`, the only valid value |
| `AWS_PROFILE` | no | boto3 default credential chain |
| `AWS_REGION` / `AWS_DEFAULT_REGION` | no | default `us-west-2` (serves Core, Ultra, and SD3.5 Large) |
| `BEDROCK_REGION` | no | overrides `AWS_REGION`/`AWS_DEFAULT_REGION` for image generation only; use when a global `AWS_REGION` doesn't serve the Stability models |
| `BEDROCK_IMAGE_MODEL` | no | default `stability.stable-image-core-v1:1`; aliases below |
| `BEDROCK_NEGATIVE_PROMPT` | no | free text |
| `BEDROCK_SEED` | no | integer 0..4294967295; 0 or unset is random |

Model aliases (`BEDROCK_IMAGE_MODEL` or `--model`):

| Alias | Resolves to |
| --- | --- |
| `core` | `stability.stable-image-core-v1:1` (default) |
| `ultra` | `stability.stable-image-ultra-v1:1` |
| `sd3.5-large` | `stability.sd3-5-large-v1:0` |

Example `.env`:

```env
IMAGE_BACKEND=bedrock
AWS_PROFILE=default
AWS_REGION=us-west-2
BEDROCK_IMAGE_MODEL=core
```

Example process environment:

```bash
export AWS_REGION=us-west-2
export BEDROCK_IMAGE_MODEL=ultra
```

Current process environment wins over `.env`. Credentials always come from
the boto3 default chain (`AWS_PROFILE`, static keys, SSO, or an instance
role) — there is no API key to set.

Bedrock backend notes:
- Enable "Model access" for the Stability model in the Bedrock console of
  the target region before first use.
- `image_size` is accepted for CLI parity but ignored: Stability's Stable
  Image models pick their own output resolution per aspect ratio.
- `AccessDeniedException` means Model access is not enabled, the region does
  not serve the model, or the active credentials cannot call
  `bedrock:InvokeModel`.
- `pip install boto3` if the backend reports a missing dependency.

## `image_gen.py --manifest` runner and legacy manifest spellings

Each item is written once in its filename's format, whatever the backend returns (a `.jpg` item as JPEG quality 90, a `.png` item as PNG). Requires Pillow to validate every newly written file and every existing `Generated` row before skipping it, iterates retryable rows with bounded adaptive concurrency, and writes each status atomically; a missing or corrupt file returns to `Failed`, and persistent rate limits end the run as retryable `Failed`. The optional per-item fields `background`, `reference_image`, `gif_frames`, and `gif_frame_ms` need a backend that supports them; the Bedrock backend supports none, so a row that carries one fails on its own (with any queued row that references it) without stopping independent items. Options: `--concurrency` (default `IMAGE_CONCURRENCY` or 3; halves on rate limit, min 1 — in manifest mode a backend returns a rate limit at once instead of retrying it, so the runner's halving and Retry-After pause act on the first throttle; other transient errors keep the backend's own retries), `--image_size`, `--output`/`-o`, `--backend`/`-b`, `--model`/`-m`, `--list-backends`. Interrupting is safe (completed items stay `Generated`); the Markdown sidecar re-renders on completion, or run `--render-md` after an interruption. Configuration: process environment first, then the first `.env` in cwd, the skill directory, the clone root, `~/.ppt-master/.env` — `IMAGE_BACKEND` (optional; default `bedrock`), `IMAGE_CONCURRENCY`, and the Bedrock keys above (never `IMAGE_API_KEY` / `IMAGE_MODEL` / `IMAGE_BASE_URL`); see `.env.example`. The single-image form `image_gen.py "prompt" --filename …` remains for ad-hoc re-rolls.

**Compatibility**: legacy `type` values read as `background` → `hero_page` + no type, `hero` → `hero_page` + Primitive A, `portrait` → `local` + Primitive B, `typography` → `hero_page` + `embedded` + Primitive C; a missing `page_role` is `local`, a missing `text_policy` is `none` (one aggregate warning per manifest); an existing manifest lacking `deck_rendering` or an item lacking `type` replays its assembled `prompt` verbatim without reconstruction; a legacy `deck_style_anchor` or `deck_palette` never overrides `deck_rendering` / `color_scheme`; legacy `page_role: full_page` reads as `hero_page`.

## `slice_images.py`

Slice a contact sheet with `--grid RxC`, optionally naming the outputs with
`--names` or `--prefix` and choosing their directory with `--output`.
All outputs are checked before any slice is written. An output that resolves to
the source sheet or shares its file identity (including a hard link) is rejected;
choose different names, a prefix, or an output directory. Output symlinks,
including dangling links, are also rejected to preserve both the link and its
referent: remove the output symlink or choose a regular output path before
rerunning. Existing ordinary slices are overwritten, so regenerating a sheet
and rerunning the same names refreshes the files used by the image manifest.
Before slicing, 16-bit grayscale is reduced to 8-bit by retaining each sample's
high byte (`0..65535` → `0..255`), before RGB/RGBA conversion. This uses the
encoded bit depth, never the image's observed brightness range. A PNG grayscale
transparent sample is matched at full depth before reducing the color values.
A sheet that already carries transparency (any pixel with alpha below 20, as
a host-native RGBA output does) is cut on its own alpha: `--trim` and `--alpha` use it, `--bg` is
ignored, interior grid dividers that cross content snap within ±25% of one cell
span into the nearest ≥2 px transparent (`alpha < 20`) gutter (row-first with
column-first fallback, leaving clean sheets untouched), and `--strict-alpha`
with `--trim` checks only for content reaching a cell edge without sampling hidden border RGB
or emitting chroma-key rerun advice. Under `--trim`, the final crop box is the
union of the `alpha ≥ 20` content box and the bounding box of `alpha ≥ 6` after
a zero-padded 3×3 morphological opening, retaining 3×3-supported faint glows or
shadows (with original RGBA pixels preserved inside the crop) while discarding
smaller specks; native-transparency detection (`alpha < 20`) and content checks
for gutter snapping, empty cells, and `--strict-alpha` cell-edge isolation
(`alpha ≥ 20`) are unchanged. On keyed sheets, lossy encoding or ringing can drift
the ground off the exact key color; under `--strict-alpha`, when every finding is measured
key noise or drift (each suggesting `--tolerance N`), the tool automatically retries once at
the highest measured tolerance, while content reaching a cell edge still fails.

## `image_treat.py`

Create a non-destructive PNG derivative from one bitmap already prepared under
`<project_path>/images/`. Use this only when a slide needs a baked bitmap effect;
crop, mask, rotation, mirror, opacity, shadow, scrim, outline, and overlap remain
native SVG/PPT treatments. This tool does not perform semantic background
removal: use `slice_images.py --alpha --bg <key> --strict-alpha` for flat-color
keys (a pure red/green/blue key also recovers soft alpha and removes spill from
key-dominant blends — including a light element's edge next to the key — taking
the recovered key channel from the strongest other channel so shadows stay grey,
while an opaque foreground of the key's hue stays untouched; thin dark strokes of
that hue can still fringe, so choose the key by hue absence;
strict alpha diagnoses off-key haze from the four 10% key-only margins, allowing
soft shadows and glows on a clean key; a key-hued ground that is not flat —
a gradient, lighting, or texture painted by the image model — is keyed by
key-channel dominance against a local ground estimate instead of one colour,
with a notice to inspect the cut, as is a flat ground farther from every pure
key than drift explains (the measured `--bg` rerun, or the sheet's own ground
without `--bg`) so shadows cast on it clear — a measured ground within drift
of a pure key keeps pure-key recovery — while a flat ground that merely
differs from the stated key is still rejected with the measured colour to rerun
with), an
already prepared RGBA asset or the active host image editor for a standalone cutout, and
[`image-generator.md`](../../references/image-generator.md) §4.4 only for
registered subject/base layers.

```bash
python3 scripts/image_treat.py projects/demo hero.jpg \
  --output hero_soft.png --brightness 0.9 --contrast 1.1 --blur 12

python3 scripts/image_treat.py projects/demo hero.jpg \
  --output hero_duotone.png --duotone "#14213D" "#FCA311"

python3 scripts/image_treat.py projects/demo title_art.png \
  --output title_art_fit.png --fit 920x228
```

Supported operations are brightness, contrast, desaturation/grayscale,
duotone, Gaussian blur, and `--fit WxH` (downscale to fit inside a pixel
box, aspect ratio and alpha preserved; never upscales). They compose in a
fixed order: brightness → contrast → tone treatment → blur → fit. For a cropped
(cover) placement, pass the size the uncropped image takes when it covers the
slot: a 1776x592 source cropped into a 920x228 slot takes `--fit 920x307`;
`--fit 920x228` would leave 684x228 and force an upscale. Desaturation, grayscale, and duotone are
mutually exclusive. At least one option must produce a real change; animated
sources are rejected rather than reduced to one frame, while a camera
multi-picture JPEG (MPO) contributes its primary frame.
Before treatments, 16-bit grayscale uses the same depth normalization as
[`slice_images.py`](#slice_imagespy), including for a `--fit`-only derivative.

Both input and output are bare filenames directly under `images/`; output must
be a new `.png` file, or a new `.jpg` file when the source is opaque (a
photograph downscaled with `--fit` keeps its weight in check that way; a
source with transparency is refused for `.jpg`). The tool keeps the EXIF-corrected display dimensions,
leaves any alpha mask unchanged, and never overwrites the source or an existing
derivative. If `images/image_sources.json` contains the source filename, the
new record inherits that legal provenance and records `derived_from` plus the
ordered `treatments`. Run `analyze_images.py` after all planned derivatives are
ready so the inventory reflects the files that SVG authoring will consume.

## `image_ocr.py`

OCR helper for the [Image to PPTX](../../workflows/profiles/image-to-pptx.md)
profile. `rapidocr` and `onnxruntime` are optional (about 170 MB with their
OpenCV dependency) and are not installed by `requirements.txt`; `scan` prints
the install command and exits `2` when they are missing.

```bash
pip install rapidocr onnxruntime
python3 scripts/image_ocr.py scan <project_path> images/source-pages/01.png [...] --canvas 1280x720
python3 scripts/image_ocr.py merge-base <project_path> --page 01 --inpainted images/01_inpainted.png \
  --out images/01_base.png [--pad 6]
python3 scripts/image_ocr.py text-layer <project_path> --page 01 --base images/01_base.png \
  --out svg_output/01_cover.svg --font "Microsoft YaHei, Arial" [--title-font "SimSun, Cambria"] \
  [--lang zh-CN] [--page-role cover]
```

`scan` writes `analysis/ocr/<page-stem>.json` per page image and prints one
line per block (`?` marks a block whose lowest line confidence is below 0.9).
Coordinates are canvas pixels: `--canvas` must be the deck canvas, and the
scale is `canvas width / page pixel width`. Lines are merged into one block
when they share a left edge (within 0.6 line heights), a height (within 25%),
an ink color (RGB distance below 64), and a vertical gap of at most 0.9 line
heights; labels, notes, and body copy with different ink therefore stay
separate blocks.

| Block field | Meaning |
|---|---|
| `id` | Stable `tNN` id in reading order; becomes the SVG group id |
| `lines[]` | One entry per OCR line: `text`, `score`, `x`, `y`, `w`, `h` (canvas px). `text-layer` places exactly these line strings |
| `text` | The joined lines, for reading only; editing it changes nothing |
| `font_size` | 0.97 × median of line width ÷ advance units (CJK 1.0 em, capitals 0.68, other letters and digits 0.54, punctuation 0.36) over lines of at least four units, else line height ÷ 1.4 |
| `color` | Mean ink color of the first line (pixels farther than 60% of the maximum distance from the line box's border median) |
| `skip` | Absent by default; set `true` for text that belongs to an image (photo signage, product print, logo lettering) |

`merge-base` composites a text-removed image (from `image_gen.py
--reference-image` or a host's native editor) into the source page: inside
each unskipped OCR line box, grown by `--pad` canvas px and feathered by 2 px,
it takes the inpainted pixels; everywhere else it keeps the source pixels, so
photos, graphics, and rules outside the text boxes stay byte-identical to the
page image. Each `--layer <png>` (repeatable; RGBA or a flat magenta/green
key) adds that layer's opaque area, grown by `--pad`, to the inpainted region,
so objects removed from the base for their own layer do not come back from the
source. When the page image is narrower than the canvas, nothing is merged: the
generated image is written whole at its own resolution, because upscaled
source pixels would be blurrier. Run it after review, because `skip` blocks
keep their source pixels. A rule or shape the inpainting extended into a text
box stays in the merged base; the removal prompt prevents that, not the merge.

With OCR installed, `merge-base` then re-reads the written base: every OCR line
(score at least 0.6, containing a letter, digit, or CJK character) whose center
falls inside a removal box is printed under `Residue:` and the command exits
`3`; the file is still written. Without OCR it prints that the check was
skipped and exits `0`.

**Review contract**: `scan` rewrites the JSON, so run it before review and never after. Correct a misread by editing that line's `lines[].text`
(OCR drops spaces around `+`, `·`, and Latin words and confuses `I` / `l`);
mark image-owned text `skip: true`; keep the line count so line positions
stay registered. `text-layer` then writes one SVG: a full-canvas
`data-pptx-role="background"` image of the text-free base, and one root group
per unskipped block with one `<text>` whose later lines are positioned
`<tspan>` rows. Baselines are `line top + line height / 2 + 0.36 × font size`;
the largest block (and only the first within 85% of it) takes `--title-font`
and the group id `title`. When the stack's first family is monospace (Consolas, Courier, Menlo, `*Mono*`), `text-layer` recomputes each block's size with 0.55 em per non-CJK glyph instead of using `font_size`. Each group's `data-pptx-bounds` spans the estimated
glyph extent plus a 4 px margin, widened rightward to the nearest zone on its
right or to 8 px inside the canvas; remaining overlaps are split at the
midpoint, top/bottom only for genuinely stacked zones and left/right otherwise. The generated page runs through the Quick final checker
like any page; weight, emphasis runs, and alignment other than left-aligned
are not inferred and are added by hand when the source shows them.

## `image_layers.py`

Layer helpers for the [Image to PPTX](../../workflows/profiles/image-to-pptx.md)
profile; Pillow and numpy only.

```bash
python3 scripts/image_layers.py check <project_path> --page-image images/source-pages/01.png \
  --layer images/01_plate.png [--occlusion-mask images/01_occlusion.png] [--ratio 0.8]
python3 scripts/image_layers.py diff-matte <project_path> --page-image images/source-pages/01.png \
  --base images/01_base.png --out images/01_subject.png [--ocr analysis/ocr/01.json] [--threshold 60]
python3 scripts/image_layers.py mono-matte <project_path> --plate images/01_plate_key.png --key "#FF00FF" \
  --box 44.7 25.1 72.1 70.2 --out images/01_logo.png [--fill "#FFFFFF"] [--canvas-width 1280]
```

`check` compares the layer's opaque pixels with the page at the same position,
on a 640-px-wide copy, and at every shift of 5 and 10 px in x and y. It prints
the origin difference, the best shifted difference, and the best offset in page
pixels, then exits `0` (`Registered`) when the origin difference is at most
`--ratio` times the best shifted one, otherwise `3`. Opacity comes from real
alpha whenever any pixel has alpha below 20, regardless of its share of the
image; pixels with alpha above 200 enter the opacity mask shared with
`merge-base`. When no pixel has alpha below 20, flat `#FF00FF` or `#00FF00`
key detection remains active, including near-opaque RGBA inputs such as an
image whose alpha is uniformly 250. When a layer completes parts hidden behind
upper objects in the page, supply `--occlusion-mask`: a grayscale image at the
canonical page dimensions, with nonzero pixels marking those actual occluders
and zero pixels elsewhere. Only originally visible layer pixels are compared,
and shifted samples landing behind an occluder are excluded too. When resizing,
samples whose bicubic kernel support touches an occluder are also excluded,
so thin occluders and their resampling fringes cannot enter the score. Registration
uses the same ratio and shifts; without a mask it compares all opaque pixels
and does not infer occlusion from color differences. A wrong-size mask, no
visible opaque pixels, or no shifted comparison pixels exits `1` with a repair
hint. The mask is comparison evidence only; the complete layer is unchanged,
and the page assembly must still place the occluders above it.

`diff-matte` writes an RGBA layer from the page's own pixels: a pixel is kept
when its RGB distance to the resized base exceeds `--threshold`, outside the
reviewed OCR text boxes when `--ocr` is given; the mask is closed by 3 px and
feathered by 0.8 px. It needs no generator and is registered by construction,
but it is limited to the page's resolution, and it loses parts whose color
matches the background behind them.

`mono-matte` cuts one single-color graphic (a white logo or wordmark) from a
raw flat-key plate, before keying: inside `--box` (canvas px, scaled to the
plate), each low channel (below 128 in the key: G for `#FF00FF`, R and B for
`#00FF00`) has its own key value subtracted and negative differences clipped
to zero. Alpha is the minimum of those differences, normalized so the 99th
percentile is opaque, and every pixel takes `--fill`. Nonzero low-channel keys
such as `#FF40FF` and `#20FF20` therefore leave zero alpha on the key field.
Key color cannot bleed into the
edges, and interior gaps the generator painted with the key become
transparent. It prints the placement box; a key that lacks no channel exits `1`.

## `analyze_images.py`

Analyze objective image-file facts in a project directory before writing the
design spec or authoring SVG.

```bash
python3 scripts/analyze_images.py <project_path>/images
```

The tool does not resolve a canvas or recommend a left/right, top/bottom, or
other slide layout. Its atomic CSV records EXIF-corrected native dimensions and
`AspectRatio`, the objective aspect-ratio category, optional source
`SourceDisplayRatio`, format, actual transparent-pixel presence, usage count,
and bitmap/vector capability facts. The usage count (`Uses` in the table) is
how many source occurrences the import manifest recorded for the asset; it is
not a count of SVG references and does not find unused assets. An empty folder rewrites a header-only
report; unreadable supported files still refresh the report and produce a
non-zero exit.

Use this as the default factual inventory; it does not perform semantic image
understanding or choose composition. Generate planning follows the Strategist's
context-first boundary: source context, captions / alt text / titles, filenames,
user notes, and existing resource records come first. Only an already-selected
provided asset whose focal-safe crop, overlay contrast, or quiet region
remains materially ambiguous may be inspected for that placement; this never
reopens selection or provenance, never bulk-opens the image folder, and never
restores routine readback of AI-generated images.
