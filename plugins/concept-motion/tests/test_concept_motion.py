"""Checks that hold for the whole plugin: manifests, registration, documents, licences, safety. Offline."""

import getpass
import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1]
REPO = PLUGIN.parents[1]
SKILLS = {d.name: d for d in sorted((PLUGIN / "skills").iterdir()) if d.is_dir()}
SIBLINGS = {"scene-film", "sim-film", "explainer-film"}
TEXT = {".md", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".py", ".css", ".json", ".html", ".svg", ".txt", ".sh"}
PRETENDARD = "9599f12fd42fc0bce1cd50b47a0c022e108d7aa64dd0d1bb0ed44f3282d900b4"

each_skill = pytest.mark.parametrize("name", sorted(SIBLINGS))


def text_files(root=PLUGIN):
    skip = {"node_modules", "__pycache__", "tests"}
    return [p for p in root.rglob("*") if p.is_file() and p.suffix in TEXT and not skip & set(p.parts) and p.name != "package-lock.json"]


def frontmatter(name):
    head = (SKILLS[name] / "SKILL.md").read_text(encoding="utf-8").split("---", 2)[1]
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
    for skill in SIBLINGS:
        assert f"plugins/{PLUGIN.name}/skills/{skill}" in readme, skill


# ---------------------------------------------------------------- skills
def test_the_plugin_has_its_three_skills():
    assert set(SKILLS) == SIBLINGS


@each_skill
def test_description_says_when_to_use_it(name):
    meta = frontmatter(name)
    description = meta["description"]
    assert meta["name"] == name
    assert description.startswith("Use when ") and len(description) <= 1024
    assert ": " not in description, "a colon and a space break the YAML line"
    assert "Korean triggers - " in description and "Not for" in description
    for other in SIBLINGS - {name}:
        assert other in description, f"{name} does not send {other} requests to {other}"


@each_skill
def test_skill_folder_works_alone(name):
    root = SKILLS[name]
    for f in ("SKILL.md", "UPSTREAM.md", "LICENSE.upstream", "scripts/new-film.mjs", "assets/fonts/PretendardVariable.woff2", "assets/fonts/Pretendard-OFL.txt"):
        assert (root / f).is_file(), f
    for doc in root.rglob("*.md"):
        if "node_modules" in doc.parts:
            continue
        for target in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", doc.read_text(encoding="utf-8")):
            if not re.match(r"[a-z]+:", target):
                path = (doc.parent / target).resolve()
                assert path.exists() and root.resolve() in [path, *path.parents], f"{doc.name}: {target}"


# ---------------------------------------------------------------- licences
@each_skill
def test_licences_travel_with_the_code(name):
    fonts = SKILLS[name] / "assets/fonts"
    assert hashlib.sha256((fonts / "PretendardVariable.woff2").read_bytes()).hexdigest() == PRETENDARD
    assert "SIL OPEN FONT LICENSE" in (fonts / "Pretendard-OFL.txt").read_text(encoding="utf-8").upper()
    source = re.search(r"https://github\.com/[\w./-]+", (SKILLS[name] / "UPSTREAM.md").read_text(encoding="utf-8")).group(0)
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
    assert found <= {"skills/sim-film/toolkit-remotion/scripts/loopback-only.cjs"}, found


# ---------------------------------------------------------------- the point of these films
@each_skill
def test_every_skill_plans_a_technical_explanation(name):
    text = (SKILLS[name] / "SKILL.md").read_text(encoding="utf-8")
    assert "technical explanation" in text
    for row in ("Takeaway", "Parts", "Steps", "What moves", "Why", "Limit", "Example", "Facts"):
        assert re.search(rf"^\| \**{row}\**", text, re.M), f"{name}: the plan has no row for {row}"


# ---------------------------------------------------------------- the finished film
@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
@pytest.mark.parametrize("script", ["sim-film/toolkit/sims/capture.mjs", "explainer-film/toolkit/core/render/render-video.mjs"])
def test_a_film_keeps_the_colours_of_its_frames(script, tmp_path):
    """The macOS player shows a film without tags, or with the BT.709 curve, lighter than it was drawn."""
    image = pytest.importorskip("PIL.Image")
    source = (PLUGIN / "skills" / script).read_text(encoding="utf-8")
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
