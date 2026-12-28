# SVG Icon Library

**12,331 SVG icons** across six libraries. Default Strategist or the Quick main agent chooses at most one primary stylistic library; the brand-mark libraries `simple-icons` (real brand logos) and `aws` (AWS service marks) may be prepared alongside it or alone and are never a Confirm UI choice. Licenses and notices: [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md).

| Library | Style & Weight | Count | viewBox | Prefix |
|---|---|---:|---|---|
| `chunk-filled` | Heavy solid 16px silhouettes | 641 | `0 0 16 16` | `chunk-filled/` |
| `tabler-filled` | Medium rounded solid bezier forms | 1,055 | `0 0 24 24` | `tabler-filled/` |
| `tabler-outline` | Light stroke line art (default `stroke-width` 2; best on screen) | 5,138 | `0 0 24 24` | `tabler-outline/` |
| `phosphor-duotone` | Medium layered full + 20% backplate | 1,518 | `0 0 256 256` | `phosphor-duotone/` |
| `simple-icons` | Single-color **brand logos** (colored via `fill`) | 3,675 | `0 0 24 24` | `simple-icons/` |
| `aws` | **AWS service marks** — official Architecture Icon Deck style (coloured category square + white glyph) for 248 services, plus 56 Amazon Bedrock AgentCore component variants (`agentcore-<part>-<blue\|cyan\|purple\|teal>-<light\|dark>`), colours fixed | 304 | `0 0 80 80` (AgentCore variants vary) | `aws/` |

`aws` is a brand-mark library like `simple-icons`: it accompanies one stylistic library and never replaces it. Every file carries `data-icon-style="preserve-color"`, so the embedder keeps its own fixed colours and natural (sometimes non-square) viewBox at embed time; `fill` on `<use data-icon="aws/...">` is ignored — do not recolour AWS marks. On dark backgrounds use the `-dark` AgentCore variants instead. For the full official set (800+ icons) copy files from the sibling plugin `aws-diagram-design` (`assets/aws-icons/`) into `<project>/icons/custom/`.

## Syncing into `<project>/icons/`

Sync chosen icons before SVG authoring (preview, checker, and export resolve only `<project>/icons/`):

```bash
python3 skills/aws-ppt-master/scripts/icon_sync.py <project_path> tabler-outline/home tabler-outline/bulb simple-icons/github
```

Missing names or mixing the four stylistic libraries exit non-zero (`simple-icons` and `aws` may coexist).
- **Drawn icons**: when the chosen library has no picture for a needed concept, draw one in its style with `icon_draw.py` ([custom-icons.md](../../references/custom-icons.md)); never for AWS or brand marks.
- **Custom icons**: place `.svg` files in `<project>/icons/<lib>/` (e.g. `custom/`) and use `data-icon="<lib>/<name>"`. Add `data-icon-style="preserve-color"` on multi-color SVGs so `<use fill>` does not recolor them; size `<use>` to match its viewBox aspect ratio and keep `clip-path` off its groups.
- **Imported vectors**: `create-template` reserves `icons/imported/` (`data-icon="imported/<name>"`); never duplicate under `templates/`.

## Authoring Syntax

```xml
<use data-icon="chunk-filled/home" x="100" y="200" width="48" height="48" fill="#0076A8"/>
<use data-icon="phosphor-duotone/house" x="100" y="200" width="48" height="48" fill="#0076A8"/>
<use data-icon="simple-icons/github" x="100" y="200" width="48" height="48" fill="#181717"/>
<use data-icon="aws/lambda" x="100" y="200" width="48" height="48"/>
<use data-icon="aws/lambda" x="100" y="200" width="48" height="48"/>
```

Always write complete case-sensitive `library/name` (bundled names are lowercase; bare names or unsynced paths fail). Typical size: 32–48 px on a 1280-wide canvas (scale with width). `finalize_svg.py` embeds placeholders automatically.

## Searching and Style Rules

Search on demand inside the chosen library (or `simple-icons` for real brands) — `icon_sync.py search` scans source filenames, Tabler `category`/`tags`, and Simple Icons `<title>` directly without any index file:

```bash
python3 skills/aws-ppt-master/scripts/icon_sync.py search idea --library tabler-outline --limit 15
python3 skills/aws-ppt-master/scripts/icon_sync.py search github --library simple-icons
```

- **Hard rule — prefer drawable objects when keywords miss**: try concrete object nouns as search examples (for instance `bulb`, `target`, `alert`, `chart`), while `tabler-outline` / `tabler-filled` also match upstream Tabler concept `tags` (such as `idea` or `growth`, though tag coverage differs between outline and filled sets). Basenames are library-specific (`alert-*` in tabler vs `warning-*` in phosphor; `arrow-trend-*` in chunk vs `trending-*` in tabler). Never load a full index or switch stylistic libraries on a miss; re-pick inside the chosen library, let another carrier carry the concept, or, for a concept that needs its own picture, draw it ([custom-icons.md](../../references/custom-icons.md)).
- **No default library**: pick from the deck's visual weight. **At most one primary stylistic library per selection** (this governs catalog selection, not combining existing project files under `icons/`). **`simple-icons`** is solely for real company/product/service marks, never generic decoration.
