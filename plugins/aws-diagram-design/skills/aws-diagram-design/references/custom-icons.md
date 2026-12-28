# Custom Icons

How to get an icon for a node that is **not** an AWS service: look it up, and draw it only when no catalogue has it.

## 1. Look it up

```bash
python3 <skill>/scripts/generic_icons.py search mail        # a word, a synonym, or the concrete object
python3 <skill>/scripts/generic_icons.py svg mail           # paste-ready snippet for hand-written SVG
```

This covers [primitive-icons.md](primitive-icons.md) plus 4,760 Tabler outline icons in the same 24×24, 1.5px line style. In a Python spec, pass the name directly: `icon="mail"`.

Draw a new icon only when nothing fits **and** the box needs a picture. A node with a clear name and no icon is fine.

Never draw:

- **AWS services or resources**: use [primitive-aws-icons.md](primitive-aws-icons.md). With no official icon, leave the icon out.
- **Company or product logos**: use the brand icons in `primitive-icons.md` or the official file from the owner; otherwise the name as text.
- A copy of another icon package's paths.

## 2. Write `custom-icons.json` next to the spec or the SVG

```json
{
  "icons": [
    {
      "name": "robot-gripper",
      "label": "Robot gripper",
      "searched": ["gripper", "claw"],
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

Shape types: `path`, `rect`, `circle`, `ellipse`, `line`, `polyline`, `polygon`, with their SVG attributes. `"solid": true` fills a small detail instead of outlining it. No colours, no transforms. The file format matches aws-ppt-master's `tabler-outline` family, so an icon drawn for a deck works here too.

Rules:

- Grid 24; keep coordinates within 3 to 21, so the line stays inside 2 to 22.
- Two or three meaningful parts, at most six shapes; whole or half units.
- 2 clear units between lines. A small outlined box closes up; make it `solid`.
- Front or side view, no perspective, no letters. Same part, same drawing in every icon.

## 3. Check and look

```bash
python3 <skill>/scripts/generic_icons.py draw custom-icons.json
```

It reports errors by shape and renders `custom-icons-preview.png` at 64, 32, 24, and 16px above catalogue icons. **Open the image.** Someone who has not read the label should recognize the object at 32px, and the line weight and size should match the catalogue row. After two failed redraws, drop the icon.

## 4. Use it

- Python spec: `awsdiag.load_icons(pathlib.Path(__file__).with_name("custom-icons.json"))`, then `icon="robot-gripper"`.
- Hand-written SVG: `generic_icons.py svg robot-gripper --file custom-icons.json`, placed like any icon in `primitive-icons.md`.

Tell the user which icons were drawn.
