"""Find the packages the generator needs.

They come from this Python when it has them, else from the private environment made
by `motion_diagram.py setup`, if that was made with the same Python version.
Without them only the tests that read files run; the others say why they are skipped.
"""
import importlib
import sys
from pathlib import Path

import pytest

sys.dont_write_bytecode = True
SKILL = Path(__file__).resolve().parents[1] / "skills" / "motion-diagram"
sys.path.insert(0, str(SKILL / "scripts"))

import motion_diagram as tool                       # noqa: E402

if tool.missing():
    from motiondiagram.glyphs import home
    version = f"python{sys.version_info.major}.{sys.version_info.minor}"
    for folder in (home() / "venv" / "lib" / version / "site-packages", home() / "venv" / "Lib" / "site-packages"):
        if folder.is_dir():
            sys.path.append(str(folder))
    importlib.invalidate_caches()


def pytest_collection_modifyitems(items):
    absent = tool.missing()
    if absent:
        why = pytest.mark.skip(reason=f"missing {', '.join(absent)}; run: python3 skills/motion-diagram/scripts/motion_diagram.py setup")
        for item in items:
            if "draws" in item.keywords:
                item.add_marker(why)


def pytest_configure(config):
    config.addinivalue_line("markers", "draws: needs the packages installed by setup")
