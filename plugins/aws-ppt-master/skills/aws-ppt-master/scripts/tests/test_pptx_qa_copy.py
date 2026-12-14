#!/usr/bin/env python3
"""Offline tests for qa_validate.py's ai_copy check. Needs python-pptx only.

Run: python3 test_ai_copy.py

The font cases exist because a substring test for monospace ("mono" in name)
silently matched "Monotype Corsiva" and skipped a decorative-serif paragraph
that carried a banned em dash. That is a false negative disabling a critical
check, so the heuristic is token-based and pinned here.

Kept in step with the html-slide sibling's test_check_copy.py: the two
checkers share their pattern set, so a case added there usually belongs here.
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pptx_qa_check as qv  # noqa: E402

from pptx import Presentation  # noqa: E402
from pptx.util import Inches, Pt  # noqa: E402


# ── font heuristic (no file needed) ────────────────────────────────────

class _Run:
    def __init__(self, name):
        self.font = type("F", (), {"name": name})()


class _Para:
    def __init__(self, names):
        self.runs = [_Run(n) for n in names]


FONT_CASES = [
    # (font name, is_mono)
    ("Monotype Corsiva", False),   # the substring trap
    ("Monotype", False),
    ("Monotype Sorts", False),
    ("Times New Roman", False),
    ("Amazon Ember", False),
    ("나눔고딕", False),
    ("Consolas", True),
    ("Courier New", True),
    ("Courier", True),
    ("SF Mono", True),
    ("JetBrains Mono", True),
    ("Roboto Mono", True),
    ("Cascadia Mono", True),
    ("DejaVu Sans Mono", True),
    ("Fira-Code", True),           # separator normalisation
    ("Source_Code_Pro", True),
    ("Lucida Console", True),
    ("Andale Mono", True),
    ("SFMono-Regular", True),
    ("Cascadia Code", True),
    (None, False),                 # inherited face: check as prose (safe side)
    ("", False),
]


# ── end-to-end copy cases ──────────────────────────────────────────────

# (label, text, font, expected level)
COPY_CASES = [
    ("em dash", "유휴 리소스 비용 — 피크 기준으로 산정", None, "critical"),
    ("en dash", "2026년 1월 – 6월", None, "critical"),
    ("meta ko", "왜 중요한가", None, "critical"),
    ("meta en", "Why this matters", None, "critical"),
    ("meta title-case", "Key Takeaway", None, "critical"),
    ("meta once not twice", "핵심 시사점", None, "critical"),
    ("soft bare", "시사점", None, "warning"),
    ("contrast bare", "기술이 아니라 방식을 바꿉니다", None, "warning"),
    ("contrast 단순히", "단순히 비용 절감이 아니라 체질 개선입니다", None, "warning"),
    ("contrast en", "Not just faster, but fundamentally different", None, "warning"),
    ("narration", "이는 운영 효율이 개선된다는 것을 의미합니다", None, "warning"),
    ("spaced hyphen", "연간 절감 - 24억 원", None, "warning"),
    ("nav label", "무엇을 했는가", None, "clean"),
    ("nav label 2", "지금의 문제", None, "clean"),
    ("compounds", "cloud-native, m5.xlarge, 24-7, on-premises", None, "clean"),
    ("tilde range", "2026년 1~6월 실적입니다", None, "clean"),
    ("plain claim", "반기 클라우드 비용을 18% 절감했습니다", None, "clean"),
    ("conditional 아니라면", "대상이 아니라면 건너뛰셔도 됩니다", None, "clean"),
    ("concessive 아니라도", "전문가가 아니라도 쓸 수 있습니다", None, "clean"),
    ("reason 아니라서", "담당자가 아니라서 답변이 어렵습니다", None, "clean"),
    ("quotative 아니라고", "문제가 아니라고 들었습니다", None, "clean"),
    ("additive 뿐만 아니라", "비용뿐만 아니라 속도도 좋아졌습니다", None, "clean"),
    ("meta 무엇을 의미하나", "무엇을 의미하나", None, "critical"),
    ("meta 무엇을 뜻하는가", "무엇을 뜻하는가", None, "critical"),
    # code in a monospace face is not copy
    ("code arithmetic", "budget = total - spent", "Consolas", "clean"),
    ("code shell", "npm run build -- --watch", "Courier New", "clean"),
    # ... but the same string in a prose face is checked
    ("prose separator", "연간 절감 - 24억 원", "Amazon Ember", "warning"),
    # and the substring trap must not buy an exemption
    ("serif em dash", "운영 비용 — 피크 기준", "Monotype Corsiva", "critical"),
]


def build_deck(cases):
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.33), Inches(7.5)
    layout = prs.slide_layouts[6] if len(prs.slide_layouts) > 6 else prs.slide_layouts[0]
    for _, text, font, _ in cases:
        s = prs.slides.add_slide(layout)
        tb = s.shapes.add_textbox(Inches(1), Inches(1), Inches(11), Inches(1.2))
        para = tb.text_frame.paragraphs[0]
        run = para.add_run()
        run.text = text
        run.font.size = Pt(18)
        if font:
            run.font.name = font
    return prs


def collect_failures():
    failures = []

    for name, expected in FONT_CASES:
        got = qv._is_mono_run(_Run(name))
        if got != expected:
            failures.append(f"font {name!r}: expected is_mono={expected}, got {got}")

    # Mixed-run paragraph: only the monospace RUN is dropped, and the prose runs
    # around it are still checked. Skipping the whole paragraph was a real bypass
    # of the build-failing dash check, found in independent review: styling one
    # inline identifier in a code face would have taken the em dash with it.
    mixed = _Para([None, "Consolas", None])
    mixed.runs[0].text = "배포 주기는 "
    mixed.runs[1].text = "m5.xlarge"
    mixed.runs[2].text = " 기준 — 하루 단위입니다"
    prose = "".join(r.text for r in mixed.runs if not qv._is_mono_run(r))
    if "—" not in prose:
        failures.append("mixed-run paragraph lost its prose em dash "
                        "(whole-paragraph skip regression)")
    if "m5.xlarge" in prose:
        failures.append("mixed-run paragraph kept its monospace run")
    if "".join(r.text for r in _Para([]).runs):
        failures.append("empty paragraph should yield no text")

    prs = build_deck(COPY_CASES)
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "t.pptx"
        prs.save(path)
        issues = qv.check_ai_copy(qv.Presentation(str(path)))

    by_slide = {}
    for i in issues:
        if i.slide_num == 0:
            continue
        by_slide.setdefault(i.slide_num, set()).add(i.level)

    for n, (label, _, _, expected) in enumerate(COPY_CASES, 1):
        levels = by_slide.get(n, set())
        got = ("critical" if "critical" in levels
               else "warning" if "warning" in levels else "clean")
        if got != expected:
            failures.append(f"copy {label!r}: expected {expected}, got {got}")

    # '핵심 시사점' must not double-report as critical + soft warning
    crit_slide = next(n for n, (l, _, _, _) in enumerate(COPY_CASES, 1)
                      if l == "meta once not twice")
    if "warning" in by_slide.get(crit_slide, set()):
        failures.append("'핵심 시사점' reported both critical and warning "
                        "(soft marker should be suppressed)")

    return failures


# ── Rule 1b: title form, Rule 4e: approximated figures ─────────────────

# (label, title text, title pt, body text, expect a title warning)
TITLE_CASES = [
    ("sentence title 니다", "유휴 GPU를 줄여 월 2,200만원이 남습니다", 32, "배치 작업을 야간으로 옮김", True),
    ("sentence title 했다", "네 가지 방법으로 비용을 낮췄다", 32, "스팟 인스턴스 전환", True),
    ("sentence title 요", "작은 서비스부터 옮겨 보세요", 32, "첫 대상: 알림 서비스", True),
    ("noun title", "유휴 GPU 감축으로 월 2,200만원 절감", 32, "배치 작업을 야간으로 옮겼습니다", False),
    ("noun ending in 요", "GPU 증설 필요", 32, "현재 사용률 92%", False),
    ("noun ending in 다 lookalike", "수요 예측 개요", 32, "분기별 수요 변화", False),
    ("number title", "수동 재실행 0회", 32, "전환 후 3개월 기준", False),
    ("english sentence", "We cut idle GPU time from 18% to 7%.", 32, "Batch jobs moved to nights", True),
    ("english noun phrase", "Idle GPU time down from 18% to 7%", 32, "Batch jobs moved to nights", False),
    # body sentences are not titles: the large line decides
    ("sentence body only", "월 2,200만원 절감", 32, "배치 작업을 야간으로 옮겼습니다", False),
    # below the title size floor nothing is treated as a title
    ("small heading", "비용을 낮췄습니다", 20, "스팟 전환", False),
]

APPROX_CASES = [
    ("약 N", "응답 시간을 약 40% 줄였습니다", True),
    ("N여 개", "40여 개 서비스를 옮겼습니다", True),
    ("N 정도", "전환에 3주 정도 걸렸습니다", True),
    ("절반 가까이", "장애 건수가 절반 가까이 줄었습니다", True),
    ("exact figure", "응답 시간을 38% 줄였습니다", False),
    ("약속 is not 약", "약속한 일정에 3개 서비스를 옮겼습니다", False),
    ("정도 as a noun", "영향 정도를 3단계로 나눴습니다", False),
]


def _two_box_deck(cases):
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.33), Inches(7.5)
    layout = prs.slide_layouts[6] if len(prs.slide_layouts) > 6 else prs.slide_layouts[0]
    for _, title, pt, body, _ in cases:
        s = prs.slides.add_slide(layout)
        for text, size, top in ((title, pt, 0.6), (body, 16, 2.4)):
            run = s.shapes.add_textbox(Inches(1), Inches(top), Inches(11), Inches(1.2)) \
                .text_frame.paragraphs[0].add_run()
            run.text = text
            run.font.size = Pt(size)
    return prs


def _issues_by_slide(prs):
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "t.pptx"
        prs.save(path)
        issues = qv.check_ai_copy(qv.Presentation(str(path)))
    by = {}
    for i in issues:
        by.setdefault(i.slide_num, []).append(i.message)
    return by


class TitleFormTests(unittest.TestCase):
    def test_sentence_titles_warn_and_noun_titles_pass(self) -> None:
        by = _issues_by_slide(_two_box_deck(TITLE_CASES))
        for n, (label, _, _, _, expected) in enumerate(TITLE_CASES, 1):
            with self.subTest(label):
                got = any("title written as a full sentence" in m for m in by.get(n, []))
                self.assertEqual(got, expected)

    def test_single_line_slide_has_no_title(self) -> None:
        prs = build_deck([("lone", "반기 클라우드 비용을 18% 절감했습니다", None, "clean")])
        self.assertEqual(_issues_by_slide(prs), {})


class GroupedTextTests(unittest.TestCase):
    """svg_to_pptx puts slide text inside group shapes; the check must read it."""

    def _grouped(self, title, body):
        prs = Presentation()
        layout = prs.slide_layouts[6] if len(prs.slide_layouts) > 6 else prs.slide_layouts[0]
        s = prs.slides.add_slide(layout)
        inner = s.shapes.add_group_shape().shapes.add_group_shape()
        for text, size, top in ((title, 28, 0.5), (body, 16, 2.0), ("91.0%", 54, 3.5)):
            run = inner.shapes.add_textbox(Inches(1), Inches(top), Inches(8), Inches(1)) \
                .text_frame.paragraphs[0].add_run()
            run.text = text
            run.font.size = Pt(size)
        return prs

    def test_banned_copy_inside_nested_groups_is_found(self) -> None:
        by = _issues_by_slide(self._grouped("배포 주기 단축", "배포 주기는 하루 — 승인은 자동입니다"))
        self.assertTrue(any("dash" in m.lower() for m in by.get(1, [])), by)

    def test_title_is_found_beside_a_larger_kpi_figure(self) -> None:
        by = _issues_by_slide(self._grouped("인식 정확도가 91.0%로 올랐습니다", "평가 200건 기준"))
        self.assertTrue(any("title written as a full sentence" in m for m in by.get(1, [])), by)


class ApproximationTests(unittest.TestCase):
    def test_approximated_figures_warn(self) -> None:
        prs = build_deck([(label, text, None, "") for label, text, _ in APPROX_CASES])
        by = _issues_by_slide(prs)
        for n, (label, _, expected) in enumerate(APPROX_CASES, 1):
            with self.subTest(label):
                got = any("approximated figure" in m for m in by.get(n, []))
                self.assertEqual(got, expected)


class CopyVoiceTests(unittest.TestCase):
    def test_all_cases(self) -> None:
        failures = collect_failures()
        self.assertEqual(failures, [], "\n".join(failures))


if __name__ == "__main__":
    unittest.main()
