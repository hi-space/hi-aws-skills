# Custom Icons

Draw a project-local icon when the deck's icon library has no picture for a concept the slide needs. Applies to icon option **B** (one bundled library); the new icon must look like one more file of that library.

## 1. When to draw

1. Search first: `icon_sync.py search <word> --library <lib>` with the English name, one synonym, and the concrete object that stands for it.
2. A bundled icon that a reader would recognize as the concept wins, even if you could draw a closer one.
3. Draw only when nothing fits **and** the page's idea needs the picture. Text, a number, or a native shape is often the better carrier.

Never draw:

- **AWS services, resources, or AgentCore components**: use `aws/<name>`, or copy the official file from `aws-diagram-design` (`assets/aws-icons/`). If no official icon exists, use the name as text.
- **Company, product, or social marks**: use `simple-icons/<name>` or the logo file the user supplied.
- A copy of another icon package's paths. Match its construction; write your own geometry.

Typical real gaps are domain objects: robot gripper, wire harness, pallet, wafer, lidar.

## 2. Write `icons/custom/icons.json`

```json
{
  "family": "tabler-outline",
  "icons": [
    {
      "name": "robot-gripper",
      "label": "Robot gripper",
      "searched": ["gripper", "claw", "robot-arm"],
      "shapes": [
        { "type": "path", "d": "M12 3v4" },
        { "type": "rect", "x": 7, "y": 7, "width": 10, "height": 4, "rx": 1 },
        { "type": "path", "d": "M8 11l-3 4l3 5" },
        { "type": "path", "d": "M16 11l3 4l-3 5" },
        { "type": "rect", "x": 10, "y": 15, "width": 4, "height": 4, "rx": 1, "solid": true }
      ]
    }
  ]
}
```

`family` is the deck's primary library. `searched` lists the words you tried; the script repeats the search and shows what it finds. One file holds every custom icon of the deck.

| `family` | Grid | Live area | Line | Construction |
|---|---|---|---|---|
| `tabler-outline` | 24 | 2 to 22 | 2, round | Lines only; small dots `solid` |
| `tabler-filled` | 24 | 2 to 22 | none | Solid masses, details cut out |
| `chunk-filled` | 16 | 0 to 16 | none | Heavy solid masses, square corners (`rx` 0) |
| `phosphor-duotone` | 24 | 1.5 to 22.5 | 1.5, round | Lines over one 20% `back` shape |

Shape types: `path` (`d`), `rect` (`x y width height`, optional `rx ry`), `circle`, `ellipse`, `line`, `polyline`, `polygon`. No colours and no transforms. Later shapes paint over earlier ones.

| Key | Families | Effect |
|---|---|---|
| `"solid": true` | line | Filled instead of outlined |
| `"back": true` | `phosphor-duotone` | The 20% tint; repeat the main outline's own geometry, so the tint fills it exactly |
| `"bar": 2.4` | filled | Paints the shape as a round-ended line of this width (at least 1.8) |
| `"cut": true` | filled | Removes this shape from what is already painted |

## 3. Drawing rules

- **Size**: the line width counts toward the live area. In `tabler-outline`, coordinates stay within 3 to 21. A circle spans the whole live area; a square object is about 2 units smaller so both look equally large.
- **Few parts**: two or three meaningful parts, at most six shapes. Give the identifying part the most room.
- **Open gaps**: 2 clear units between lines, at least 1.5 for holes. A small box outlined with a 2-unit line closes up; make it `solid`.
- **Alignment**: whole or half units; diagonals at 45° where the object allows it.
- **View**: front or side view, no perspective, no text or letters.
- **One picture per concept** across the deck, and the same part drawn the same way in every icon.

## 4. Build and look

```bash
python3 ${SKILL_DIR}/scripts/icon_draw.py <project_path>
```

Errors write nothing. On success it writes `icons/custom/<name>.svg`, prints the `<use>` line for each icon, and renders `analysis/custom_icons_preview.png`: each new icon at 96, 48, 24, and 16 px on light and dark, above the library icons the deck already uses.

⛔ **Open the preview image.** The script checks geometry, not meaning. Confirm for each icon:

1. Someone who has not read the label could name the object at 48 px.
2. Line weight, corners, and size match the library row.
3. Nothing merges into a blob at the size the slide uses.

Redraw and rerun until all three hold. After two failed redraws, drop the icon and let text carry the concept.

## 5. Use it

`data-icon="custom/<name>"` with `fill="#HEX"`, like any library icon; it is recolourable and exports as native shapes. Set `stroke-width` to the deck's locked value for `tabler-outline` and to `1.5` for `phosphor-duotone`. Add `custom/<name>` to the icon inventory in `design_spec.md` §VI and `spec_lock.md`. Tell the user in the final report which icons were drawn.
