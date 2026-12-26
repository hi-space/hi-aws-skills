#!/usr/bin/env python3
"""Pack the official AWS Architecture Icons into the one file the motion-diagram skill carries.

    python3 scripts/pack_aws_icons.py FOLDER

For maintainers, when AWS publishes a new release. FOLDER holds service/, resource/, group/ and category/ with the
SVG files of the official package, as aws-diagram-design's build_aws_icons.py sorts them. Every file goes in as it is.
Icons that are not in the official package are left out: the traced Amazon Bedrock AgentCore resource icons.
The skill itself never reads FOLDER.
"""
import gzip
import json
import sys
from pathlib import Path

RELEASE = "07312026"
TRACED = "Res_Amazon-Bedrock-AgentCore_"
TARGET = Path(__file__).resolve().parents[1] / "skills" / "motion-diagram" / "assets" / "aws-icons" / "aws-icons.json.gz"


def pack(folder: Path) -> bytes:
    files = [f for kind in ("service", "resource", "group", "category") for f in sorted((folder / kind).rglob("*.svg")) if not f.name.startswith(TRACED)]
    if not files:
        raise SystemExit(f"no icons in {folder}; it needs service/, resource/, group/ and category/")
    icons = {f.relative_to(folder).as_posix()[:-4]: f.read_text(encoding="utf-8") for f in files}
    text = json.dumps({"release": RELEASE, "icons": icons}, ensure_ascii=False, separators=(",", ":"))
    return gzip.compress(text.encode(), 9, mtime=0)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    data = pack(Path(sys.argv[1]))
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_bytes(data)
    print(f"{len(data) / 1e6:.2f} MB  {TARGET}")
