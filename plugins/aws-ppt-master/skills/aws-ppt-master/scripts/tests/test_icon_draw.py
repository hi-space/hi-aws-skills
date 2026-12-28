#!/usr/bin/env python3
"""Tests for project-local icons drawn in the style of a bundled library."""

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

try:
    import pathops
except ImportError:
    pathops = None

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import icon_draw  # noqa: E402
from svg_finalize.embed_icons import process_svg_file  # noqa: E402

BOX = {"type": "rect", "x": 4, "y": 4, "width": 16, "height": 16, "rx": 2}


def source(*shapes, family="tabler-outline", **icon):
    entry = {"name": "zz-part", "label": "Part", "searched": ["zzqqx"], "shapes": list(shapes)}
    entry.update(icon)
    return {"family": family, "icons": [entry]}


@unittest.skipIf(pathops is None, "skia-pathops is not installed")
class BuildIconsTests(unittest.TestCase):
    def assertProblem(self, data, text):
        _, errors, _ = icon_draw.build_icons(data)
        self.assertTrue(any(text in error for error in errors), errors)

    def assertClean(self, data):
        built, errors, warnings = icon_draw.build_icons(data)
        self.assertEqual((errors, warnings), ([], []))
        return built["zz-part"]

    def test_outline_accepts_open_lines(self):
        svg = self.assertClean(source(
            BOX, {"type": "line", "x1": 8, "y1": 12, "x2": 16, "y2": 12}, {"type": "path", "d": "M12 8v8"},
        ))
        self.assertIn('stroke-width="2"', svg)
        ET.fromstring(svg)

    def test_line_width_counts_toward_live_area(self):
        self.assertProblem(source({"type": "circle", "cx": 12, "cy": 12, "r": 9.5}), "live area")
        self.assertClean(source({"type": "circle", "cx": 12, "cy": 12, "r": 9}))

    def test_curve_extent_is_checked_not_only_its_end_points(self):
        self.assertProblem(source({"type": "path", "d": "M4 6C4 -6 20 -6 20 6"}), "live area")

    def test_filled_bar_becomes_area_and_cut_removes_it(self):
        svg = self.assertClean(source(
            BOX, {"type": "line", "x1": 8, "y1": 12, "x2": 16, "y2": 12, "bar": 2, "cut": True},
            family="tabler-filled",
        ))
        self.assertNotIn("stroke", svg)
        self.assertEqual(svg.count("M "), 2)

    def test_filled_line_needs_bar(self):
        self.assertProblem(
            source({"type": "line", "x1": 4, "y1": 4, "x2": 9, "y2": 9}, family="chunk-filled"), "bar width")

    def test_duotone_back_keeps_tint(self):
        svg = self.assertClean(source({**BOX, "back": True}, BOX, family="phosphor-duotone"))
        self.assertIn('fill="currentColor" stroke="none" opacity="0.2"', svg)

    def test_colour_is_rejected(self):
        self.assertProblem(source({**BOX, "fill": "#FF9900"}), "unsupported keys fill")

    def test_bundled_and_aws_names_are_rejected(self):
        self.assertProblem(source(BOX, name="home"), "already bundled")
        self.assertProblem(source(BOX, name="aws-lambda"), "never drawn")

    def test_search_is_required_and_hits_are_reported(self):
        self.assertProblem(source(BOX, searched=[]), "searched")
        _, errors, warnings = icon_draw.build_icons(source(BOX, searched=["mail"]))
        self.assertEqual(errors, [])
        self.assertTrue(any("tabler-outline/mail" in text for text in warnings), warnings)

    def test_closed_opening_warns(self):
        small = {"type": "rect", "x": 10, "y": 10, "width": 3, "height": 3}
        _, _, warnings = icon_draw.build_icons(source(small))
        self.assertTrue(any("closes the opening" in text for text in warnings), warnings)
        self.assertClean(source({**small, "solid": True}))

    def test_malformed_input_reports_instead_of_raising(self):
        for data in ([], {}, {"family": "tabler-outline", "icons": ["x"]}, source("x"),
                     source({**BOX, "width": "wide"}), source({"type": "path", "d": "M"}),
                     source({"type": "circle", "cx": 12, "cy": 12, "r": None})):
            with self.subTest(data=data):
                self.assertTrue(icon_draw.build_icons(data)[1])


@unittest.skipIf(pathops is None, "skia-pathops is not installed")
class CommandTests(unittest.TestCase):
    def run_main(self, data, *options):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        project = Path(temp.name)
        custom = project / "icons" / "custom"
        custom.mkdir(parents=True)
        (custom / "icons.json").write_text(json.dumps(data), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return project, icon_draw.main([str(project), *options])

    def test_written_icon_embeds_with_slide_colour(self):
        project, code = self.run_main(source(BOX))
        self.assertEqual(code, 0)
        self.assertTrue((project / "analysis" / "custom_icons_preview.svg").is_file())
        page = project / "page.svg"
        page.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg"><use data-icon="custom/zz-part" x="0" y="0" '
            'width="48" height="48" fill="#FF9900" stroke-width="2"/></svg>', encoding="utf-8")
        self.assertEqual(process_svg_file(page, project / "icons"), 1)
        self.assertIn('stroke="#FF9900"', page.read_text(encoding="utf-8"))

    def test_errors_and_check_write_nothing(self):
        for data, options, expected in ((source({**BOX, "x": 0}), (), 1), (source(BOX), ("--check",), 0)):
            project, code = self.run_main(data, *options)
            self.assertEqual(code, expected)
            self.assertEqual(list(project.rglob("*.svg")), [])


if __name__ == "__main__":
    unittest.main()
