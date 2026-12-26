"""Offline checks for the claude-motion engine of concept-film: no browser, no network, no install."""

import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

WHOLE = Path(__file__).resolve().parents[1] / "skills" / "concept-film"  # the skill
SHARED = WHOLE / "common"
SKILL = WHOLE / "engines" / "claude-motion"  # the engine
TOOLKIT = SKILL / "toolkit"
EXAMPLE = SKILL / "examples" / "sim-to-real"
STARTER = SKILL / "starter"
DOCS = [SKILL / "GUIDE.md", *sorted((SKILL / "references").glob("*.md"))]
CODE = [p for p in [*SKILL.rglob("*"), *SHARED.rglob("*")] if p.is_file() and p.suffix in {".js", ".mjs", ".cjs", ".ts", ".tsx", ".py", ".css", ".json"} and "__pycache__" not in p.parts]

node = pytest.mark.skipif(not shutil.which("node"), reason="needs node")
ffmpeg = pytest.mark.skipif(not (shutil.which("node") and shutil.which("ffmpeg")), reason="needs node and ffmpeg")


def new_film(*args):
    return subprocess.run(["node", str(SKILL / "scripts/new-film.mjs"), *map(str, args)], capture_output=True, text=True)


# ---------------------------------------------------------------- documents
def test_links_in_the_documents_exist():
    for doc in DOCS:
        for target in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", doc.read_text(encoding="utf-8")):
            if not target.startswith("http"):
                assert (doc.parent / target).exists(), f"{doc.name}: {target}"


def test_files_named_in_the_documents_exist():
    """Every script, kit file and example the documents name is really there."""
    roots = [SKILL, SHARED, TOOLKIT, TOOLKIT / "sims", SKILL / "examples", SKILL / "toolkit-remotion", SKILL / "references"]
    pattern = re.compile(r"`(?:\$S/)?((?:[\w-]+/)+[\w.-]+\.(?:mjs|cjs|js|py|md|tsx?|json))`")
    named = {(d.name, m) for d in DOCS for m in pattern.findall(d.read_text(encoding="utf-8"))}
    assert named
    made_by_the_user = re.compile(r"^(sims/film/|sims/dist/|out/|sims/<film>/)")
    missing = [(d, m) for d, m in named if not made_by_the_user.match(m) and not any((r / m).exists() for r in roots)]
    assert not missing


def test_flags_in_the_documents_exist():
    text = "\n".join(d.read_text(encoding="utf-8") for d in DOCS)
    sources = {
        "capture.mjs": (TOOLKIT / "sims/capture.mjs").read_text(encoding="utf-8"),
        "sheet.mjs": (TOOLKIT / "scripts/sheet.mjs").read_text(encoding="utf-8"),
        "wave.mjs": (TOOLKIT / "scripts/wave.mjs").read_text(encoding="utf-8"),
        "new-film.mjs": (SKILL / "scripts/new-film.mjs").read_text(encoding="utf-8"),
    }
    seen = 0
    for script, source in sources.items():
        for line in re.findall(rf"{re.escape(script)}[^\n`|&]*", text):
            for flag in re.findall(r"--([a-z-]+)", line):
                seen += 1
                assert f"'{flag}'" in source or f"--{flag}" in source, f"{script} has no --{flag}"
    assert seen > 15


# ---------------------------------------------------------------- new-film.mjs
@node
def test_new_film_refuses_bad_calls(tmp_path):
    assert new_film().returncode == 2
    assert new_film(tmp_path / "x", "--from", "nothing", "--no-install").returncode == 2
    assert new_film(tmp_path / "x", "--name", "../out", "--no-install").returncode == 2
    assert not (tmp_path / "x").exists()
    (tmp_path / "full").mkdir()
    (tmp_path / "full" / "mine.txt").write_text("keep")
    run = new_film(tmp_path / "full", "--no-install")
    assert run.returncode == 2 and "already has files" in run.stderr
    assert [p.name for p in (tmp_path / "full").iterdir()] == ["mine.txt"]


@node
@pytest.mark.parametrize("start", ["starter", "sim-to-real", "engine", "crawlers", "dossier"])
def test_new_film_makes_a_complete_folder(tmp_path, start):
    film = tmp_path / "film"
    run = new_film(film, "--from", start, "--name", "demo", "--no-install")
    assert run.returncode == 0, run.stderr
    for f in ("package.json", "package-lock.json", "sims/capture.mjs", "sims/kit/runtime.js", "sims/kit/fonts/PretendardVariable.woff2", "sfx/synth.py", "scripts/sheet.mjs", "sims/demo/main.js"):
        assert (film / f).is_file(), f
    assert not list(film.rglob("__pycache__")) and not (film / "node_modules").exists()
    assert not (film / "src").exists(), "Remotion is only added on request"


@node
def test_a_film_starts_from_the_empty_stage(tmp_path):
    """Without --from nothing of an example may arrive in the new film."""
    film = tmp_path / "film"
    assert new_film(film, "--no-install").returncode == 0
    made = {p.name: p.read_bytes() for p in (film / "sims/film").iterdir()}
    assert made == {p.name: p.read_bytes() for p in STARTER.iterdir() if p.is_file()}
    assert {"main.js", "plan.md", "timeline.json", "cues.py", "style.css"} <= set(made)


def test_the_plan_is_empty_and_names_no_example():
    skill = (SKILL / "GUIDE.md").read_text(encoding="utf-8")
    plan = skill[skill.index("## What this engine adds to the plan"):skill.index("## Build it")]
    assert not re.search(r"sim-to-real|main\.js|441", plan)
    rows = [r for r in (STARTER / "plan.md").read_text(encoding="utf-8").splitlines() if r.startswith("|") and "---" not in r and "This film" not in r]
    assert len(rows) >= 14 and all(r.endswith("| |") for r in rows)


@node
def test_camera_path_passes_its_keys_without_stopping(tmp_path):
    (tmp_path / "util.mjs").write_text((TOOLKIT / "sims/kit/util.js").read_text(encoding="utf-8"))
    (tmp_path / "t.mjs").write_text("""
      import {through} from './util.mjs';
      const f = through([[0, [0, 5]], [1, [2, 5]], [3, [3, 5]], [4, [9, 0]]]);
      const xs = Array.from({length: 401}, (_, i) => f(i / 100)[0]);
      console.log(JSON.stringify({keys: [0, 1, 3, 4, 9].map(f), speed: (f(1.001)[0] - f(0.999)[0]) / 0.002, rising: xs.every((x, i) => !i || x >= xs[i - 1])}));
    """)
    out = json.loads(subprocess.run(["node", str(tmp_path / "t.mjs")], capture_output=True, text=True, check=True).stdout)
    assert out["keys"] == [[0, 5], [2, 5], [3, 5], [9, 0], [9, 0]]
    assert out["speed"] > 0.3 and out["rising"]


@node
def test_new_film_adds_remotion_only_on_request(tmp_path):
    film = tmp_path / "film"
    assert new_film(film, "--remotion", "--no-install").returncode == 0
    scripts = json.loads((film / "package.json").read_text())["scripts"]
    assert (film / "src/Root.tsx").is_file() and (film / "sfx/cues/effort.py").is_file()
    for name, command in scripts.items():
        assert not re.search(r"(?<![\w/-])(npx )?remotion (studio|still|render)", command), f"{name} starts Remotion without the loopback guard"


# ---------------------------------------------------------------- the example film
def moments(value, key=""):
    if re.search(r"^fps$|dur(s|ation)?$", key, re.I):
        return []
    if isinstance(value, dict):
        return [m for k, v in value.items() for m in moments(v, k)]
    if isinstance(value, list):
        return [m for v in value for m in moments(v)]
    return [value]


def test_example_timeline_fits_the_film():
    tl = json.loads((EXAMPLE / "timeline.json").read_text())
    assert all(-1.0 <= m <= tl["duration"] for m in moments(tl))


def test_example_sounds_fall_inside_the_film():
    sys.path.insert(0, str(SHARED))
    try:
        spec = importlib.util.spec_from_file_location("sim_to_real_cues", EXAMPLE / "cues.py")
        cues = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cues)
    finally:
        sys.path.remove(str(SHARED))
    for name in ("blip", "chime", "click", "impact", "pop", "riser", "whoosh"):
        setattr(cues, name, lambda *a, **k: [0.0])
    cues.pad = lambda *a, **k: ([0.0], [0.0])
    tl = json.loads((EXAMPLE / "timeline.json").read_text())
    hits = []

    class Stub:
        def put(self, t, samples, gain=1.0, pan=0.0):
            hits.append((t, gain, pan))

        def put_stereo(self, t, left, right, gain=1.0):
            hits.append((t, gain, 0.0))

    cues.score(Stub(), tl)
    assert len(hits) == 175
    assert all(-1.0 <= t < tl["duration"] for t, _, _ in hits)
    assert all(-1.0 <= pan <= 1.0 and 0 < gain <= 0.4 for _, gain, pan in hits)


# ---------------------------------------------------------------- sound engine and review tools
def test_sound_engine_reaches_its_target(tmp_path):
    (tmp_path / "timeline.json").write_text(json.dumps({"duration": 2.0, "hit": 1.0}))
    (tmp_path / "cues.py").write_text(
        "from pathlib import Path\nfrom sfx.synth import pad, pop\nHERE = Path(__file__).parent\n"
        "TIMELINE = str(HERE / 'timeline.json')\nOUT = str(HERE / 'film.wav')\nTARGET_LUFS = -16.0\n"
        "def score(mix, tl):\n    mix.put_stereo(0, *pad(2.0, [(0, [220.0, 330.0])]), gain=0.1)\n    mix.put(tl['hit'], pop(300, 120), 0.2)\n"
    )
    run = subprocess.run([sys.executable, "-m", "sfx", str(tmp_path / "cues.py")], cwd=SHARED, capture_output=True, text=True, env={"PYTHONDONTWRITEBYTECODE": "1", "PATH": "/usr/bin:/bin"})
    assert run.returncode == 0, run.stderr
    lufs = float(re.search(r"(-?[\d.]+) LUFS", run.stdout).group(1))
    assert abs(lufs + 16) <= 0.6 and (tmp_path / "film.wav").stat().st_size > 300_000


@ffmpeg
def test_review_tools_read_moments_and_skip_lengths(tmp_path):
    film = tmp_path / "film"
    assert new_film(film, "--no-install").returncode == 0
    (film / "out").mkdir()
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=320x180:d=3:r=10", "-f", "lavfi", "-i", "sine=f=440:d=3", "-pix_fmt", "yuv420p", str(film / "out/film.mp4")], check=True)
    timeline = film / "sims/film/timeline.json"
    timeline.write_text(json.dumps({"fps": 10, "duration": 3, "a": {"in": 0.5, "pick": 1.0, "pickDur": 1.7, "durs": [0.2], "slowRate": 0.25, "rate": 2.0}}))
    sheet = subprocess.run(["node", "scripts/sheet.mjs", "--timeline", str(timeline)], cwd=film, capture_output=True, text=True)
    assert sheet.returncode == 0, sheet.stderr
    assert "3 frames" in sheet.stdout and "0.80  1.30  2.30" in sheet.stdout
    wave = subprocess.run(["node", "scripts/wave.mjs", "out/film.mp4", "--timeline", str(timeline), "--lufs", "-20"], cwd=film, capture_output=True, text=True)
    assert wave.returncode == 0 and "3 beats" in wave.stdout and "target -20" in wave.stdout


@node
def test_the_documented_check_recounts_a_film(tmp_path):
    """The two files shown in the reference run in Node as they are, and the check notices a claim that stopped being true."""
    blocks = re.findall(r"```js\n(.*?)```", (SKILL / "references/simulations.md").read_text(encoding="utf-8"), re.S)
    files = {name: code for code in blocks for name in re.findall(r"^// sims/film/([\w.]+):", code)}
    assert set(files) == {"sim.js", "check.mjs"}
    film = tmp_path / "film"
    assert new_film(film, "--no-install").returncode == 0
    for name, code in files.items():
        (film / "sims/film" / name).write_text(code, encoding="utf-8")
    timeline = film / "sims/film/timeline.json"
    beats = {"fps": 60, "duration": 20, "queue": {"flood": 2, "cap": 4, "exit": 16}}
    timeline.write_text(json.dumps(beats))
    good = subprocess.run(["node", "sims/film/check.mjs"], cwd=film, capture_output=True, text=True)
    assert good.returncode == 0 and good.stdout.count("ok ") == 2 and not good.stderr, good.stdout + good.stderr
    beats["queue"]["exit"] = 5
    timeline.write_text(json.dumps(beats))
    bad = subprocess.run(["node", "sims/film/check.mjs"], cwd=film, capture_output=True, text=True)
    assert bad.returncode == 1 and "WRONG" in bad.stdout


def test_the_example_keeps_the_rules_it_shows():
    main = (EXAMPLE / "main.js").read_text(encoding="utf-8")
    assert not re.findall(r"#[0-9a-fA-F]{6}\b", main), "colours belong in P, worlds.js"
    typed = [k for k in re.findall(r"\[(\d+(?:\.\d+)?), ", re.search(r"const skill = .*", main).group(0)) if float(k) > 1]
    assert not typed, "moments belong in timeline.json"


@node
def test_scripts_parse():
    for f in CODE:
        if f.suffix in {".mjs", ".cjs"}:
            run = subprocess.run(["node", "--check", str(f)], capture_output=True, text=True)
            assert run.returncode == 0, f"{f.name}: {run.stderr[:300]}"


# ---------------------------------------------------------------- what the port promises
@node
def test_remotion_servers_stay_on_this_computer():
    guard = SKILL / "toolkit-remotion/scripts/loopback-only.cjs"
    script = """
      const http = require('node:http');
      const calls = [(s, d) => s.listen(0, d), (s, d) => s.listen(0, '0.0.0.0', d), (s, d) => s.listen({port: 0}, d),
                     (s, d) => s.listen({port: 0, host: '::'}, d), (s, d) => s.listen(d)];
      let left = calls.length;
      calls.forEach((call) => { const s = http.createServer(); call(s, () => { console.log(s.address().address); s.close(); if (!--left) process.exit(); }); });
    """
    run = subprocess.run(["node", "--require", str(guard), "-e", script], capture_output=True, text=True, timeout=20)
    assert run.stdout.split() == ["127.0.0.1"] * 5, run.stdout + run.stderr


def test_the_remotion_part_says_how_its_colours_are_read():
    assert "Config.setColorSpace('bt709')" in (SKILL / "toolkit-remotion/remotion.config.ts").read_text(encoding="utf-8")
    assert "transfer_characteristics=13" in json.loads((SKILL / "toolkit-remotion/package.json").read_text(encoding="utf-8"))["scripts"]["mux"]


def test_no_claude_icon_or_its_colours_are_left():
    look = re.compile(r"\bSpark\b|sparkDock|d97757|cc785c|c96442|e08a6d|f0eee6|217, ?119, ?87|\bcoral\b|\bcream\b", re.I)
    hits = [(str(f.relative_to(WHOLE)), m.group(0)) for f in [*CODE, *DOCS] if f.name != "package-lock.json" for m in look.finditer(f.read_text(encoding="utf-8"))]
    assert not hits


def test_nothing_listens_uploads_or_sells():
    banned = re.compile(r"\.listen\((?!\.apply)|createServer|elevenlabs|openspeaker|posthog|@whaleyxbt|x\.com/", re.I)
    hits = [(str(f.relative_to(WHOLE)), m.group(0)) for f in [*CODE, *DOCS] if f.name != "package-lock.json" for m in banned.finditer(f.read_text(encoding="utf-8"))]
    assert not hits
