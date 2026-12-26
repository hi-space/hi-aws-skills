"""Checks that hold for the whole plugin: manifests, registration, documents, licences, safety. Offline."""

import getpass
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1]
REPO = PLUGIN.parents[1]
SKILL = PLUGIN / "skills/concept-film"
ENGINES = {"hyperframes": "tools/hf.mjs", "claude-motion": "sims/capture.mjs", "explainer-video": "core/build-film.mjs"}  # and the file that tells its films apart
OLD_SKILLS = ("scene-film", "sim-film", "explainer-film")  # 1.0.0
TEXT = {".md", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".py", ".css", ".json", ".html", ".svg", ".txt", ".sh"}
PRETENDARD = "9599f12fd42fc0bce1cd50b47a0c022e108d7aa64dd0d1bb0ed44f3282d900b4"

each_engine = pytest.mark.parametrize("name", sorted(ENGINES))


def text_files(root=PLUGIN):
    skip = {"node_modules", "__pycache__", "tests"}
    return [p for p in root.rglob("*") if p.is_file() and p.suffix in TEXT and not skip & set(p.parts) and p.name != "package-lock.json"]


def frontmatter():
    head = (SKILL / "SKILL.md").read_text(encoding="utf-8").split("---", 2)[1]
    return dict(re.findall(r"^(\w[\w-]*): (.*)$", head, re.M))


# ---------------------------------------------------------------- registration
def test_the_two_manifests_agree():
    root = json.loads((PLUGIN / "plugin.json").read_text(encoding="utf-8"))
    claude = json.loads((PLUGIN / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    assert root.pop("$schema").startswith("https://")
    assert root == claude and root["name"] == PLUGIN.name and "Korean triggers: " in root["description"]


def test_the_marketplace_and_readme_know_the_plugin():
    market = json.loads((REPO / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
    entry = [p for p in market["plugins"] if p["name"] == PLUGIN.name]
    assert len(entry) == 1 and entry[0]["source"] == f"./plugins/{PLUGIN.name}"
    assert PLUGIN.name in market["metadata"]["description"]
    readme = (REPO / "README.md").read_text(encoding="utf-8")
    assert f"/plugin install {PLUGIN.name}@hi-aws-skills" in readme
    assert f"plugins/{PLUGIN.name}/skills/concept-film" in readme
    for old in OLD_SKILLS:
        assert f"skills/{old}" not in readme, old


# ---------------------------------------------------------------- skills
def test_one_skill_is_offered():
    """A second entry, also one that only calls an engine, would compete with it for the same requests."""
    assert [f.relative_to(PLUGIN).as_posix() for f in PLUGIN.rglob("SKILL.md")] == ["skills/concept-film/SKILL.md"]
    assert not (PLUGIN / "commands").exists()
    assert {d.name for d in (SKILL / "engines").iterdir() if d.is_dir()} == set(ENGINES)


def test_description_says_when_to_use_it():
    meta = frontmatter()
    description = meta["description"]
    assert set(meta) == {"name", "description"} and meta["name"] == SKILL.name
    assert description.startswith("Use when ") and len(description) <= 1024
    assert ": " not in description, "a colon and a space break the YAML line"
    assert "Not for" in description and re.search(r"Korean triggers - .*시뮬레이션으로 보여줘.*단면으로 보여줘.*세로 영상\.$", description)
    for other in ("motion-diagram", "recording-demo-videos", "svg-figure"):
        assert other in description


def test_the_skill_leads_to_every_engine_and_to_old_films():
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    assert len(text.split()) < 1600, "what belongs to one style goes into its guide"
    for name, mark in ENGINES.items():
        assert f"](engines/{name}/GUIDE.md)" in text and f"`{mark}`" in text, name
        assert "](../../SKILL.md)" in (SKILL / "engines" / name / "GUIDE.md").read_text(encoding="utf-8")
    for old in OLD_SKILLS:
        assert f"`{old}`" in text, f"a film made with {old} is not mentioned"


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
@each_engine
def test_a_film_folder_can_be_told_by_its_files(name, tmp_path):
    done = subprocess.run(["node", str(SKILL / "engines" / name / "scripts/new-film.mjs"), str(tmp_path / "film"), "--no-install"], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert [engine for engine, mark in ENGINES.items() if (tmp_path / "film" / mark).is_file()] == [name]


def test_skill_folder_works_alone():
    for f in ("SKILL.md", "common/fonts/PretendardVariable.woff2", "common/fonts/Pretendard-OFL.txt", "common/sfx/LICENSE",
              *(f"engines/{e}/{f}" for e in ENGINES for f in ("GUIDE.md", "UPSTREAM.md", "LICENSE.upstream", "scripts/new-film.mjs"))):
        assert (SKILL / f).is_file(), f
    for doc in SKILL.rglob("*.md"):
        if "node_modules" in doc.parts:
            continue
        for target in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", doc.read_text(encoding="utf-8")):
            if not re.match(r"[a-z]+:", target):
                path = (doc.parent / target).resolve()
                assert path.exists() and SKILL.resolve() in [path, *path.parents], f"{doc.name}: {target}"


def test_shared_files_are_there_once():
    for f in ("PretendardVariable.woff2", "loudness.py"):
        assert [p.relative_to(SKILL).parts[0] for p in SKILL.rglob(f)] == ["common"], f


@pytest.mark.parametrize("sheet, more, wav", [
    ("DURATION = 0.4", {}, "assets/audio/mix.wav"),
    ("TIMELINE = 'assets/times.js'", {"assets/times.js": "// moments\nexport default {\"duration\": 0.4};\n"}, "assets/audio/mix.wav"),
    ("TIMELINE = 'beats.json'", {"beats.json": "{\"duration\": 0.4}"}, "public/sfx.wav"),
    ("", {"timeline.json": "{\"duration\": 0.4}"}, "public/sfx.wav"),
    ("DURATION = 0.4\nOUT = 'mine/a.wav'", {}, "mine/a.wav"),
])
def test_the_sound_engine_reads_the_cue_sheets_of_both_engines(tmp_path, sheet, more, wav):
    shutil.copytree(SKILL / "common/sfx", tmp_path / "sfx", ignore=shutil.ignore_patterns("__pycache__"))
    for name, text in {**more, "cues.py": f"from sfx.synth import blip\n{sheet}\ndef score(mix, tl):\n    mix.put(0.1, blip(440), 0.2)\n"}.items():
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).write_text(text)
    done = subprocess.run([sys.executable, "-B", "-m", "sfx", "cues.py"], cwd=tmp_path, capture_output=True, text=True)
    assert done.returncode == 0 and [p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*.wav")] == [wav], done.stderr


def test_a_cue_sheet_without_a_length_is_told_so(tmp_path):
    shutil.copytree(SKILL / "common/sfx", tmp_path / "sfx", ignore=shutil.ignore_patterns("__pycache__"))
    (tmp_path / "cues.py").write_text("def score(mix, tl): pass\n")
    done = subprocess.run([sys.executable, "-B", "-m", "sfx", "cues.py"], cwd=tmp_path, capture_output=True, text=True)
    assert done.returncode and "needs DURATION, or a TIMELINE file" in done.stderr and "Traceback" not in done.stderr


# ---------------------------------------------------------------- licences
def test_the_font_is_unchanged():
    fonts = SKILL / "common/fonts"
    assert hashlib.sha256((fonts / "PretendardVariable.woff2").read_bytes()).hexdigest() == PRETENDARD
    assert "SIL OPEN FONT LICENSE" in (fonts / "Pretendard-OFL.txt").read_text(encoding="utf-8").upper()


@each_engine
def test_licences_travel_with_the_code(name):
    source = re.search(r"https://github\.com/[\w./-]+", (SKILL / "engines" / name / "UPSTREAM.md").read_text(encoding="utf-8")).group(0)
    for f in ("THIRD_PARTY_LICENSES.md", "UPSTREAM.md", "README.md"):
        assert source in (PLUGIN / f).read_text(encoding="utf-8"), f"{f} does not name {source}"


# ---------------------------------------------------------------- what must not be in a public plugin
def hits(pattern, files=None):
    rx = re.compile(pattern, re.I)
    return [(str(f.relative_to(PLUGIN)), m.group(0)) for f in files or text_files() for m in rx.finditer(f.read_text(encoding="utf-8", errors="ignore"))]


def test_no_paths_or_names_from_the_authors_computer():
    # The login name is read here and not written down, or this file would publish it.
    login = getpass.getuser()
    name = [] if os.environ.get("CI") or login in ("root", "ubuntu") else [rf"\b{re.escape(login)}\b"]
    assert not hits("|".join([r"/Users/", r"/home/\w", r"@amazon\.", r"\.corp\.", r"a2z\.com", r"amazon\.dev", *name]))


def test_inclusive_words():
    assert not hits(r"\bwhite-?list|\bblack-?list|\bmaster\b(?! ?(clock|volume|gain|bus|fader))|\bslaves?\b")


def test_no_claude_icon_colours():
    assert not hits(r"#?(?<![0-9a-f])(d97757|cc785c|c96442|da7756)(?![0-9a-f])|217, ?119, ?87")


def test_no_media_that_bloats_the_plugin():
    heavy = [p for p in PLUGIN.rglob("*") if p.is_file() and "node_modules" not in p.parts and p.suffix in {".mp4", ".mov", ".wav", ".mp3", ".gif", ".zip"}]
    assert not heavy
    size = sum(p.stat().st_size for p in PLUGIN.rglob("*") if p.is_file() and "node_modules" not in p.parts)
    assert size < 15_000_000, f"{size / 1e6:.1f} MB"


def test_nothing_is_open_to_the_network():
    """The only places that may name an open address are the guard that closes it and the documents about it."""
    found = {f for f, _ in hits(r"0\.0\.0\.0|--host\b|\[::\]")}
    assert found <= {"skills/concept-film/engines/claude-motion/toolkit-remotion/scripts/loopback-only.cjs"}, found


# ---------------------------------------------------------------- the point of these films
def test_the_skill_plans_a_technical_explanation():
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    assert "technical explanation" in text
    for row in ("Takeaway", "Parts", "Steps", "What moves", "Why", "Limit", "Example", "Facts"):
        assert re.search(rf"^\| \**{row}\**", text, re.M), f"the plan has no row for {row}"


# ---------------------------------------------------------------- the finished film
@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
@pytest.mark.parametrize("script", ["claude-motion/toolkit/sims/capture.mjs", "explainer-video/toolkit/core/render/render-video.mjs"])
def test_a_film_keeps_the_colours_of_its_frames(script, tmp_path):
    """The macOS player shows a film without tags, or with the BT.709 curve, lighter than it was drawn."""
    image = pytest.importorskip("PIL.Image")
    source = (SKILL / "engines" / script).read_text(encoding="utf-8")
    assert re.search(r"""['"]-vf['"], TO_VIDEO\b""", source)
    to_video = "".join(re.findall(r"""['"]([^'"]*)['"]""", re.search(r"const TO_VIDEO =([^;]+);", source).group(1)))
    drawn = [(31, 95, 214), (226, 115, 26), (128, 128, 128), (247, 243, 234)]
    frame = image.new("RGB", (256, 64))
    for i, colour in enumerate(drawn):
        frame.paste(colour, (i * 64, 0, i * 64 + 64, 64))
    frame.save(tmp_path / "frame.jpg", quality=95)  # what the browser hands over
    film = str(tmp_path / "film.mp4")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(tmp_path / "frame.jpg"), "-vf", to_video, "-c:v", "libx264", film], check=True)
    seen = subprocess.run(["ffmpeg", "-nostdin", "-i", film, "-frames:v", "1", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], capture_output=True)
    assert "yuv420p(tv, bt709/bt709/iec61966-2-1" in seen.stderr.decode(errors="replace")
    back = image.frombytes("RGB", frame.size, seen.stdout)
    for i, colour in enumerate(drawn):
        assert max(abs(a - b) for a, b in zip(back.getpixel((i * 64 + 32, 32)), colour)) <= 3
