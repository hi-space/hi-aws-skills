"""Documents and manifests. These tests need no packages."""
import json
import re
import shlex
from pathlib import Path

import motion_diagram as tool
from motiondiagram.spec import PLAN

PLUGIN = Path(__file__).resolve().parents[1]
SKILL = PLUGIN / "skills" / "motion-diagram"
SKILL_MD = (SKILL / "SKILL.md").read_text(encoding="utf-8")
DOCS = [SKILL / "SKILL.md", *sorted((SKILL / "references").glob("*.md"))]
TEXTS = [f for f in SKILL.rglob("*") if f.suffix in (".md", ".py", ".txt") and "fonts" not in f.parts and "__pycache__" not in f.parts]


def test_manifests_agree():
    general = json.loads((PLUGIN / "plugin.json").read_text(encoding="utf-8"))
    claude = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    general.pop("$schema")
    assert general == claude
    assert general["name"] == PLUGIN.name == SKILL.name
    assert general["description"].startswith("Use when") and len(general["description"]) <= 1024


def test_frontmatter():
    head = re.match(r"---\n(.*?)\n---\n", SKILL_MD, re.S)[1]
    entries = dict(line.split(": ", 1) for line in head.splitlines())
    assert set(entries) == {"name", "description"}
    assert entries["name"] == SKILL.name
    told = entries["description"]
    assert told.startswith("Use when") and len(told) <= 1024
    assert "Korean triggers - " in told and "움직이는 구조도" in told and "각 칸 GIF" in told
    for other in ("aws-diagram-design", "aws-drawio-diagram", "svg-figure", "concept-motion"):
        assert other in told


def test_the_plan_has_every_row():
    keys = re.findall(r"^\|[^|]+\|[^|]+\| `(\w+)` \|$", SKILL_MD, re.M)
    assert keys == list(PLAN)
    for row in ("Takeaway", "Parts", "Steps", "What moves", "Why", "Limit", "Example", "Facts", "Form", "Page"):
        assert f"\n| {row} |" in SKILL_MD


def test_every_example_stands_for_a_form():
    """The table of forms in SKILL.md names each example once, and the reference tells how each of them is placed."""
    names = sorted(f.parent.name for f in (SKILL / "examples").glob("*/diagram.py"))
    table = re.findall(r"^\|[^|]+\|[^|]+\| `examples/([\w-]+)/diagram\.py` \|$", SKILL_MD, re.M)
    forms = (SKILL / "references" / "forms.md").read_text(encoding="utf-8")
    assert sorted(table) == names and all(f"examples/{name}/diagram.py" in forms for name in names)
    assert "one dark canvas" not in SKILL_MD.lower() and "six cards" not in SKILL_MD.lower()


def test_every_entry_is_documented():
    """What the generator accepts is what the reference explains."""
    spec = (SKILL / "references" / "spec.md").read_text(encoding="utf-8")
    code = (SKILL / "scripts" / "motiondiagram" / "spec.py").read_text(encoding="utf-8")
    keys = {key for call in re.findall(r"_take\((?:data|entry|given), [^)]*?dict\((.*?)\)\)", code, re.S) for key in re.findall(r"\b(\w+)=", call)}
    assert {"canvas", "ground", "page", "at", "width", "shape", "words", "points", "bend", "smooth", "dashed", "label_at", "badge"} <= keys
    assert [key for key in sorted(keys) if f"`{key}`" not in spec and f"`{key}=" not in spec] == []


def test_named_files_exist():
    for doc in DOCS:
        text = doc.read_text(encoding="utf-8")
        links = [link for link in re.findall(r"\]\(([^)#]+)\)", text) if "://" not in link]
        for link in links:
            assert (doc.parent / link).exists(), f"{doc.name}: {link}"
        for path in re.findall(r"`((?:scripts|examples|references|assets)/[\w./-]+)`", text):
            assert (SKILL / path).exists(), f"{doc.name}: {path}"


def test_documented_commands_exist():
    lines = re.findall(r"^python3 \$T (.+?)(?:\s+#.*)?$", SKILL_MD, re.M)
    assert len(lines) >= 10
    for line in lines:
        tool.parser().parse_args(shlex.split(line))
    commands = next(action for action in tool.parser()._actions if action.dest == "command").choices
    options = re.findall(r"^\| `(--[\w-]+)", SKILL_MD, re.M)
    assert len(options) == 6 and all(option in commands["cards"].format_help() for option in options)


def test_no_brand_look_no_local_path_no_excluded_words():
    banned = [r"\bmaster", r"\bslave", r"whitelist", r"blacklist", r"claude", r"anthropic", r"openai", r"chatgpt", r"\bgpt-", r"#d97757", r"#10a37f",
              r"/Users/", r"/home/\w+/", r"\.corp\.", r"a2z\.com", r"\.aws\.dev"]
    for file in TEXTS:
        text = file.read_text(encoding="utf-8")
        for word in banned:
            found = re.search(word, text, re.I)
            assert not found, f"{file.relative_to(SKILL)}: {found[0]!r}"


def test_nothing_listens_and_nothing_is_fetched():
    for file in SKILL.rglob("*.py"):
        code = file.read_text(encoding="utf-8")
        found = re.search(r"\bsocket\b|http\.server|urllib|import requests|listen\(|0\.0\.0\.0|--host", code)
        assert not found, f"{file.name}: {found[0]!r}"


def test_the_font_is_the_unchanged_one_with_its_licence():
    folder = SKILL / "assets" / "fonts"
    assert (folder / "PretendardVariable.woff2").stat().st_size > 1_500_000
    assert "SIL OPEN FONT LICENSE Version 1.1" in (folder / "Pretendard-OFL.txt").read_text(encoding="utf-8")


def test_force_is_told_where_it_works():
    """The documents name --force only together with the commands that take it."""
    takes = {name for name, one in next(a for a in tool.parser()._actions if a.dest == "command").choices.items() if "--force" in one.format_help()}
    assert takes == {"render", "cards"}
    for doc in [*DOCS, PLUGIN / "README.md"]:
        for sentence in re.findall(r"[^.;|\n]*--force[^.;|\n]*", doc.read_text(encoding="utf-8")):
            assert all(name in sentence for name in takes), f"{doc.name}: {sentence}"
    assert "--force" in SKILL_MD


def test_the_two_svg_files_are_told_apart():
    for doc in (SKILL_MD, (PLUGIN / "README.md").read_text(encoding="utf-8")):
        rows = [line for line in doc.splitlines() if line.startswith("| `") and ".svg`" in line]
        moving, still = [next(r for r in rows if r.split("|")[1].count(end) and "cards/" not in r) for end in ("-moving.svg`", ">.svg`")]
        assert moving != still and re.search("moves|움직", moving) and re.search("does not move|움직이지 않", still)
