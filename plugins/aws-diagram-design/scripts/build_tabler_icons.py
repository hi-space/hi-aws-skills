#!/usr/bin/env python3
"""Pack Tabler outline icons into assets/tabler-outline.json.gz ({name: [tags, inner markup]}).

    python3 scripts/build_tabler_icons.py <tabler icons/outline dir>

brand-* icons are left out: logos come from references/primitive-icons.md or the owner's official file.
"""
import gzip
import json
import re
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "skills/aws-diagram-design/assets/tabler-outline.json.gz"


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    icons = {}
    for path in sorted(Path(sys.argv[1]).glob("*.svg")):
        if path.stem.startswith("brand-"):
            continue
        text = path.read_text(encoding="utf-8")
        tags = re.search(r"tags:\s*\[([^\]]*)\]", text)
        body = re.search(r"<svg[^>]*>(.*)</svg>", text, re.S).group(1)
        icons[path.stem] = [tags.group(1) if tags else "", re.sub(r">\s+<", "><", body.strip())]
    if not icons:
        print("no icons found", file=sys.stderr)
        return 1
    # mtime=0 keeps the file identical when nothing changed
    OUT.write_bytes(gzip.compress(json.dumps(icons, separators=(",", ":")).encode(), 9, mtime=0))
    print(f"{len(icons)} icons -> {OUT} ({OUT.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
