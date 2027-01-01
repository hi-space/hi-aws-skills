"""The drawn-explanation guidance is reachable from both runtimes, and its example is valid."""

import re
import subprocess
import sys
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2]
GUIDE = "explain-by-drawing.md"
EXAMPLE = SKILL / "examples" / "lambda-invocation"


class ExplainByDrawingTests(unittest.TestCase):
    def test_planning_and_authoring_point_to_the_guide(self):
        # plan-core.md and executor-base.md are the two files Default and Quick share.
        for rel in ("references/plan-core.md", "references/executor-base.md",
                    "references/strategist.md", "workflows/generate-pptx.md"):
            self.assertIn(GUIDE, (SKILL / rel).read_text(encoding="utf-8"), rel)

    def test_relative_links_resolve(self):
        for doc in (SKILL / "references" / GUIDE, EXAMPLE / "README.md"):
            for target in re.findall(r"\]\(([^)#]+)\)", doc.read_text(encoding="utf-8")):
                self.assertTrue((doc.parent / target).exists(), f"{doc.name}: {target}")

    def test_example_keeps_sources_in_the_notes(self):
        from pptx import Presentation

        for page in sorted((EXAMPLE / "svg_output").glob("*.svg")):
            self.assertNotIn('id="source"', page.read_text(encoding="utf-8"), page.name)
        slides = Presentation(str(EXAMPLE / "lambda-invocation.pptx")).slides
        for number, slide in enumerate(slides, 1):
            notes = slide.notes_slide.notes_text_frame.text
            self.assertIn("[참고: 읽지 않음]", notes, number)
            if number > 1:  # the cover has no outside facts
                self.assertIn("https://", notes.split("[참고: 읽지 않음]")[1], number)

    def test_example_project_validates(self):
        run = subprocess.run(
            [sys.executable, str(SKILL / "scripts" / "project_manager.py"), "validate", str(EXAMPLE)],
            capture_output=True, text=True,
        )
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)


if __name__ == "__main__":
    unittest.main()
