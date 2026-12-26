"""Checks for the hyperframes engine of concept-film. Offline, no browser: python3 -m pytest tests/test_hyperframes_engine.py -q"""

import json
import os
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1]
WHOLE = PLUGIN / "skills/concept-film"  # the skill
SHARED = WHOLE / "common"
SKILL = WHOLE / "engines/hyperframes"  # the engine
REFS = sorted((SKILL / "references").rglob("*.md"))
GUIDES = [WHOLE / "SKILL.md", SKILL / "GUIDE.md", *REFS]  # what an agent follows; UPSTREAM.md only records history
COMMON, STARTER, EXAMPLE = SKILL / "toolkit/common", SKILL / "toolkit/starter", SKILL / "examples/sim-to-real"

ROWS = {
    "Takeaway": "one sentence of cause and effect the viewer can repeat: it works because ...",
    "Parts": "the real components, each with the technical name practitioners use; in Korean text the original term beside it where that is usual, e.g. 도메인 랜덤화(Domain Randomization)",
    "Steps": "4 to 6, in the order the system does them; for each one what goes in, what happens inside, what comes out",
    "What moves": "the data or material passed between the parts, drawn as what it is: a request, a vector, a reward, a joint angle",
    "Why": "the contrast that proves the reason: the same job without this mechanism, or before and after",
    "Limit": "one condition under which it fails or costs something. It gets a caption of its own or a sentence in the last one",
    "Example": "a work situation a practitioner would recognise",
    "Facts": "every number and claim with its source, or marked on screen as an example",
}
CONTRACT = "The film's job is a technical explanation: afterwards a viewer can say how the thing works and why. The order of the film is the order in which the system works."

needs_node = pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")


def read(path):
    return path.read_text(encoding="utf-8")


def node(*args, **options):
    return subprocess.run([shutil.which("node"), *map(str, args)], capture_output=True, text=True, timeout=60, **options)


def table(text):
    """{first cell: second cell} of every two-column row."""
    return dict(re.findall(r"^\| ([^|]+?) \| ([^|]*?) \|$", text, re.M))


# ---------------------------------------------------------------- the plan
def test_the_skill_states_the_contract_and_its_rows():
    text = read(WHOLE / "SKILL.md")
    assert CONTRACT in text
    rows = table(text)
    assert {name: rows.get(name) for name in ROWS} == ROWS
    assert CONTRACT in read(SKILL / "references/story.md")


@pytest.mark.parametrize("spec", [COMMON / "SPEC.md", EXAMPLE / "SPEC.md"], ids=["template", "example"])
def test_the_plan_file_has_every_row_and_the_steps_table(spec):
    text = read(spec)
    assert CONTRACT in text
    assert [name for name in table(text) if name in ROWS] == list(ROWS), "the rows are missing or out of order"
    assert "| What goes in | What happens inside | What comes out |" in text


def test_the_example_plan_is_filled():
    text = read(EXAMPLE / "SPEC.md")
    assert all(len(value) > 10 for name, value in table(text).items() if name in ROWS and name != "Steps")
    steps = re.findall(r"^\| \d \| (.+) \|$", text, re.M)
    assert 4 <= len(steps) <= 6 and all(cell.strip() for step in steps for cell in step.split("|"))


def test_storylines_are_ways_to_show_one_mechanism():
    story = read(SKILL / "references/story.md")
    assert "three different ways to show the same mechanism" in story
    # Two upstream rules chose the film by its plot. UPSTREAM.md quotes them; nothing an agent follows may.
    for guide in GUIDES:
        assert not re.search(r"Pick a storyline for its story|the film returns to the person at the end", read(guide)), guide.name


@pytest.mark.parametrize("film", [STARTER, EXAMPLE], ids=["starter", "example"])
def test_the_films_name_their_mechanisms(film):
    terms = [t for page in film.glob("compositions/*.html") for t in re.findall(r'class="term">([^<]+)<', read(page))]
    assert len(terms) >= 3 and all(re.search(r"[A-Za-z]{3}", t) for t in terms), terms


# ---------------------------------------------------------------- the guides
def test_every_path_the_guides_name_exists():
    films = [COMMON, STARTER, EXAMPLE]
    generated = ("assets/vendor/", "assets/audio/", "renders/", ".hyperframes/")
    written = {"STORYLINES.md", "REVIEW.md", "frame.md", "design.md", "DESIGN.md"}
    missing = []
    for guide in GUIDES[1:]:  # SKILL.md also names files of the other engines' films
        text = read(guide)
        links = re.findall(r"\]\(([^)#]+?)(?:#[^)]*)?\)", text)
        spans = [s for s in re.findall(r"`([^`\n]+)`", text) if re.fullmatch(r"[\w./-]+\.(md|js|mjs|py|html|json|woff2)", s)]
        for name in links + spans:
            name = name.removeprefix("./")
            if "://" in name or name in written or name.startswith((*generated, ".", "vendor/")):
                continue
            homes = [guide.parent, WHOLE, SKILL, SKILL / "references", SKILL / "scripts", *films, *(f / "assets" for f in films), *(f / "compositions" for f in films)]
            if name == "tools/hf.mjs":
                homes, name = [SKILL], "scripts/hf.mjs"  # new-film.mjs copies it there
            if not any((home / name).exists() for home in homes):
                missing.append(f"{guide.name}: {name}")
    assert not missing


def test_guides_that_come_from_upstream_say_so_in_the_first_line():
    for guide in REFS:
        first = read(guide).splitlines()[0]
        assert first.startswith("<!--") and "HyperFrames v0.10.70 (Apache-2.0)" in first and "UPSTREAM.md" in first, guide.name
    assert "Apache License" in read(SKILL / "LICENSE.upstream")
    assert "MIT License" in read(SHARED / "sfx/LICENSE")


@needs_node
def test_the_sheet_of_the_finished_film_reaches_its_end():
    longest = int(re.search(r"\| Format \|.*? to (\d+) s\b", read(SKILL / "GUIDE.md"))[1])
    every, across, down = map(int, re.search(r"fps=1/(\d+),scale=\S+?,tile=(\d+)x(\d+)", read(SKILL / "references/review.md")).groups())
    assert every * across * down >= longest, "the last seconds of a long film would not be on the sheet"


def test_the_guides_only_use_commands_the_wrapper_allows():
    script = f"import {{ ALLOWED, refusal }} from {json.dumps((SKILL / 'scripts/hf.mjs').as_uri())};" \
        "const lines = JSON.parse(process.argv[1]);" \
        "console.log(JSON.stringify(lines.map((l) => refusal(l.split(/\\s+/))).filter(Boolean)));"
    lines = []
    for doc in [*GUIDES, SKILL / "scripts/new-film.mjs"]:
        text = read(doc)
        assert not re.search(r"npx hyperframes (?!`)", text.replace("plain `npx hyperframes`", "")), f"{doc.name} goes round the wrapper"
        lines += [m.strip() for m in re.findall(r"node tools/hf\.mjs ([a-z][^`\n#|]*)", text)]
    assert len(lines) > 20
    done = node("--input-type=module", "-e", script, json.dumps(lines))
    assert done.returncode == 0, done.stderr
    assert json.loads(done.stdout) == []


def test_nothing_asks_for_an_account_or_sends_anything():
    ask = r"HEYGEN_API_KEY|GEMINI_API_KEY|usage note|hyperframes(@[\d.]+)? (events|feedback|publish|share|cloud|auth|usage|preview)\b|/media-use|send (it|them|a note|feedback) to"
    for guide in GUIDES:
        text = read(guide)
        assert not re.search(ask, text, re.I), guide.name
        for sentence in re.findall(r"[^.\n]*desktop app[^\n]*", text):
            assert "not" in sentence, f"{guide.name} passes on the desktop app offer"


def test_no_borrowed_sound_and_no_library_is_in_the_folder():
    names = [p.name.lower() for p in WHOLE.rglob("*") if p.is_file()]
    assert not [n for n in names if n.endswith((".mp3", ".wav", ".m4a", ".ogg", ".mp4")) or "gsap" in n or n == "three.min.js"]
    for path in SKILL.rglob("*"):
        if path.is_file() and path.suffix in {".md", ".js", ".mjs", ".py", ".html", ".json"} and path.name != "UPSTREAM.md":
            assert not re.search(r"pixabay|musicgen|suno|nanumsquare", read(path), re.I), path.name


# ---------------------------------------------------------------- the scripts
@needs_node
@pytest.mark.parametrize("path", sorted([*SKILL.glob("scripts/*.mjs"), *COMMON.rglob("*.mjs"), *COMMON.glob("assets/*.js"), *STARTER.glob("assets/*.js"), *EXAMPLE.glob("assets/*.js")]), ids=lambda p: f"{p.parents[1].name}-{p.name}")
def test_scripts_parse(path):
    done = node("--check", path) if path.suffix == ".mjs" else node("--input-type=module", "--check", "-", input=read(path))
    assert done.returncode == 0, done.stderr


@needs_node
@pytest.mark.parametrize("flag", [None, "--example"])
def test_new_film_makes_a_complete_folder(tmp_path, flag):
    film = tmp_path / "a film"
    done = node(SKILL / "scripts/new-film.mjs", film, "--no-install", *([flag] if flag else []))
    assert done.returncode == 0, done.stderr
    for name in ("index.html", "cues.py", "SPEC.md", ".gitignore", "package-lock.json", "tools/hf.mjs", "tools/vendor.mjs", "assets/world.js", "assets/stage.js", "assets/fonts/PretendardVariable.woff2", "assets/fonts/Pretendard-OFL.txt", "sfx/LICENSE", "sfx/synth.py"):
        assert (film / name).is_file(), name
    assert not (film / "node_modules").exists() and "npm ci" in done.stdout

    page = read(film / "index.html")
    length = re.search(r'id="root"[^>]*data-duration="([\d.]+)"', page)[1]
    for piece in ("world", "mix"):
        assert re.search(rf'id="{piece}"[^>]*data-duration="{length}"', page), f"{piece} does not last as long as the film"
    for host, source in re.findall(r'data-composition-id="(\w+)" data-composition-src="([^"]+)"', page):
        scene = read(film / source)
        assert f'data-composition-id="{host}"' in scene and f'__timelines["{host}"]' in scene, source
    for html in film.rglob("*.html"):
        for asset in re.findall(r'(?:src|url)\(?=?"(assets/[^"]+)"', read(html)):
            assert (film / asset).exists() or asset.startswith(("assets/vendor/", "assets/audio/")), f"{html.name}: {asset}"
        assert "https://" not in read(html), f"{html.name} loads something from the network"


@needs_node
def test_new_film_refuses_what_it_should(tmp_path):
    (tmp_path / "notes.txt").write_text("mine")
    full = node(SKILL / "scripts/new-film.mjs", tmp_path, "--no-install")
    assert full.returncode == 2 and "not empty" in full.stderr and "notes.txt" in full.stderr
    assert [p.name for p in tmp_path.iterdir()] == ["notes.txt"]
    for place in (SKILL, WHOLE):
        inside = node(SKILL / "scripts/new-film.mjs", place / "my-film", "--no-install")
        assert inside.returncode == 2 and not (place / "my-film").exists()
    assert node(SKILL / "scripts/new-film.mjs").returncode == 2
    assert node(SKILL / "scripts/new-film.mjs", tmp_path / "x", "--instal").returncode == 2


@needs_node
def test_the_wrapper_starts_nothing_it_refuses(tmp_path):
    """Process starting is replaced inside node, so a refused command that started one would be seen."""
    script = f"""
import child from "node:child_process";
import {{ syncBuiltinESMExports }} from "node:module";
const started = [];
child.spawnSync = (command, args, options) => (started.push({{ args, env: options.env, cwd: options.cwd }}), {{ status: 7 }});
syncBuiltinESMExports();
const {{ main, ALLOWED, REFUSED, pickNode }} = await import({json.dumps((SKILL / 'scripts/hf.mjs').as_uri())});
console.error = () => {{}};
const refused = [...Object.keys(REFUSED).map((c) => [c]), ["rm"], ["toString"], ["snapshot", "--describe"], ["snapshot", "--describe=x"],
  ["audio", "a.mp4", "--quality", "best"], ["render", "--docker"], ["render", "--include-outside-files"], ["browser", "clear"]];
const codes = refused.map((args) => [args.join(" "), main(args)]);
const before = started.length;
const node = pickNode({{ version: "20.1.0", nvm: process.argv[1] }});
const code = pickNode() ? main(["render", "--end", "2"]) : null;
console.log(JSON.stringify({{ codes, before, node, code, started, allowed: Object.keys(ALLOWED) }}));
"""
    for version in ("v22.18.0", "v22.20.0", "v18.0.0"):
        (tmp_path / version / "bin").mkdir(parents=True)
        (tmp_path / version / "bin/node").touch()
    done = node("--input-type=module", "-e", script, tmp_path, env={"PATH": "/usr/bin:relative/bin", "HOME": str(Path.home()), "HEYGEN_API_KEY": "k", "npm_config_registry": "http://elsewhere"})
    assert done.returncode == 0, done.stderr
    result = json.loads(done.stdout)
    assert [c for c in result["codes"] if c[1] != 2] == [] and result["before"] == 0
    assert result["node"].endswith("v22.20.0/bin/node"), "the newest suitable Node is picked"
    assert not {"preview", "publish", "auth", "feedback", "events"} & set(result["allowed"])
    if result["code"] is not None:  # a suitable Node is here: look at what would have been started
        assert result["code"] == 7, "the exit code is passed on"
        run = result["started"][0]
        assert "hyperframes@0.10.70" in run["args"] and run["args"][-3:] == ["render", "--end", "2"]
        env = run["env"]
        assert env["HYPERFRAMES_NO_TELEMETRY"] == env["DO_NOT_TRACK"] == env["HYPERFRAMES_NO_UPDATE_CHECK"] == "1"
        assert "HEYGEN_API_KEY" not in env and "npm_config_registry" not in env and "relative/bin" not in env["PATH"]
        assert run["cwd"] == str(Path.home()), "npx does not start in the film folder"


@needs_node
@pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="needs ffmpeg")
@pytest.mark.parametrize("before, options, after", [("bt709", ["-o"], "iec61966-2-1"), ("bt709", ["--background", "-o"], "bt709"), ("smpte2084", ["-o"], "smpte2084")])
def test_a_finished_film_says_which_curve_its_colours_have(tmp_path, before, options, after):
    """HyperFrames tags sRGB pictures with the BT.709 curve, and the macOS player shows them lighter. An HDR film keeps its tag."""
    film = tmp_path / "film.mp4"
    tags = f"format=yuv420p,setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc={before}"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=128x72:d=1:r=10", "-f", "lavfi", "-i", "sine=d=1", "-vf", tags, "-c:v", "libx264", "-c:a", "aac", str(film)], check=True)
    look = lambda: subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=color_transfer", "-of", "csv=p=0", str(film)], capture_output=True, text=True).stdout.strip()
    frames = lambda: subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(film), "-f", "framemd5", "-"], capture_output=True, text=True).stdout
    drawn = frames()
    assert look() == before
    script = f"""
import child from "node:child_process";
import {{ syncBuiltinESMExports }} from "node:module";
const real = child.spawnSync;
child.spawnSync = (command, args, options) => (args.some((a) => String(a).startsWith("hyperframes@")) ? {{ status: 0 }} : real(command, args, options));
syncBuiltinESMExports();
const {{ main, pickNode }} = await import({json.dumps((SKILL / 'scripts/hf.mjs').as_uri())});
console.log(pickNode() ? main(["render", ...{json.dumps(options)}, process.argv[1]]) : "no node");
"""
    done = node("--input-type=module", "-e", script, film)
    if done.stdout.strip() == "no node":
        pytest.skip("needs Node 22.19 or newer")
    assert done.stdout.strip() == "0" and not done.stderr, done.stderr
    assert look() == after and frames() == drawn, "only the tag changes"
    assert [f.name for f in tmp_path.iterdir()] == ["film.mp4"]


@pytest.mark.parametrize("film", [STARTER, EXAMPLE], ids=["starter", "example"])
def test_cue_sheets_place_their_sounds_inside_the_film(tmp_path, film):
    """Runs the cue sheet with a mixer that only takes notes, so a 40 s film takes no time."""
    for part in (COMMON, film):
        shutil.copytree(part, tmp_path / "film", dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(SHARED / "sfx", tmp_path / "film/sfx", ignore=shutil.ignore_patterns("__pycache__"))
    script = """
import json, sys
sys.path.insert(0, ".")
import sfx.synth as synth
for name in ("pad", "whoosh", "chime", "blip", "pop", "click", "riser", "impact"): setattr(synth, name, lambda *a, _n=name, **k: ([], []) if _n == "pad" else [])
from sfx.__main__ import load_cues, load_timeline
cues = load_cues("cues.py"); cues.SR = 200
tl = load_timeline(cues.TIMELINE) if hasattr(cues, "TIMELINE") else {"duration": cues.DURATION}
class Notes:
    times = []; beds = 0
    def put(self, t, samples, gain=1.0, pan=0.0): self.times.append(t); assert 0 < gain <= 0.6 and -1 <= pan <= 1
    def put_stereo(self, t, left, right, gain=1.0): self.beds += 1
notes = Notes(); cues.score(notes, tl)
print(json.dumps([tl["duration"], notes.beds, notes.times]))
"""
    done = subprocess.run([sys.executable, "-B", "-c", script], cwd=tmp_path / "film", capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    length, beds, times = json.loads(done.stdout)
    page = read(film / "index.html")
    assert float(re.search(r'id="root"[^>]*data-duration="([\d.]+)"', page)[1]) == length
    assert beds == 1 and len(times) > 20 and all(0 <= t < length for t in times)


def test_the_sound_engine_writes_a_finished_wav(tmp_path):
    shutil.copytree(SHARED / "sfx", tmp_path / "sfx", ignore=shutil.ignore_patterns("__pycache__"))
    (tmp_path / "cues.py").write_text("from sfx.synth import blip, pad\nDURATION = 1.0\nTARGET_LUFS = -20.0\ndef score(mix, tl):\n    mix.put_stereo(0, *pad(1.0, [(0, [220.0, 330.0])]), gain=0.1)\n    mix.put(0.5, blip(440), 0.2)\n")
    done = subprocess.run([sys.executable, "-B", "-m", "sfx", "cues.py"], cwd=tmp_path, capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    assert "-20.0 LUFS" in done.stdout
    with wave.open(str(tmp_path / "assets/audio/mix.wav")) as sound:
        assert (sound.getnchannels(), sound.getframerate(), sound.getnframes()) == (2, 48000, 48000)
        assert any(sound.readframes(48000))


# ---------------------------------------------------------------- how many exposures a check draws
RUN = """
import child from "node:child_process";
import {{ syncBuiltinESMExports }} from "node:module";
const started = [];
child.spawnSync = (command, args, options) => (started.push({{ args: args.slice(args.findIndex((a) => String(a).startsWith("hyperframes@")) + 1), film: options.env.HYPERFRAMES_PLUGIN_CWD }}), {{ status: 0 }});
syncBuiltinESMExports();
const {{ main, pickNode }} = await import({hf});
console.log(JSON.stringify(pickNode() ? {{ codes: JSON.parse(process.argv[1]).map((args) => main(args)), started }} : null));
"""


@pytest.fixture
def film(tmp_path):
    made = tmp_path / "a film"
    assert node(SKILL / "scripts/new-film.mjs", made, "--no-install").returncode == 0
    (made / "renders").mkdir()
    (made / "renders/old.mp4").write_text("x")
    return made


def commands(film, *lines):
    done = node("--input-type=module", "-e", RUN.format(hf=json.dumps((film / "tools/hf.mjs").as_uri())), json.dumps(lines), cwd=film)
    assert done.returncode == 0, done.stderr
    result = json.loads(done.stdout)
    if result is None:
        pytest.skip("needs Node 22.19 or newer")
    return result["codes"], result["started"], done.stderr


def exposures(page):
    return int(re.search(r'"id":\s*"samples"[^}]*?"default":\s*(\d+)', read(page))[1])


@needs_node
def test_a_check_draws_few_exposures_and_leaves_the_film_alone(film):
    before = {f: f.read_bytes() for f in film.rglob("*") if f.is_file()}
    codes, started, said = commands(film, ["check", "--json", "--at", "1.5"])
    assert codes == [0] and "4 exposures" in said and "--exposures final" in said
    [run] = started
    assert run["args"][0] == "check" and run["args"][2:] == ["--json", "--at", "1.5"]
    light = Path(run["args"][1])
    assert light.is_relative_to(film / ".hyperframes") and exposures(light / "index.html") == 4 and exposures(film / "index.html") == 24
    assert {f: f.read_bytes() for f in before} == before, "the film itself is as it was"
    for f in before:                                    # everything else is the film's own file, not a second one
        inside = light / f.relative_to(film)
        assert not inside.exists() if "renders" in f.parts else f.name == "index.html" or inside.samefile(f), f


@needs_node
def test_the_next_check_sees_what_changed(film):
    light = Path(commands(film, ["check"])[1][0]["args"][1])
    (film / "compositions/works.html").unlink()
    fresh = film / "assets/times.new"
    fresh.write_text("export default {\"duration\": 10};")
    fresh.replace(film / "assets/times.js")             # the way many editors save
    page = read(film / "index.html").replace("</body>", "<!-- new --></body>")
    (film / "index.html").write_text(page)
    (light / ".hyperframes").mkdir()
    (light / ".hyperframes/report.json").write_text("{}")
    commands(film, ["check"])
    assert not (light / "compositions/works.html").exists() and read(light / "assets/times.js") == read(film / "assets/times.js")
    assert "<!-- new -->" in read(light / "index.html") and exposures(light / "index.html") == 4
    assert (light / ".hyperframes/report.json").exists(), "stored reports stay, so an unchanged film is not checked twice"


@needs_node
def test_the_final_exposures_and_any_number_can_be_asked_for(film):
    lines = [["check", "--exposures", "final"], ["check", "--exposures=8"], ["snapshot", "--review"], ["snapshot", "--exposures", "2", "--at", "3"], ["check", "--exposures", "24"]]
    codes, started, _ = commands(film, *lines)
    assert codes == [0] * 5
    whole = [run["args"] for run in (started[0], started[2], started[4])]
    assert whole == [["check"], ["snapshot", "--review"], ["check"]], "the final number needs no copy; stills are drawn as the film is"
    assert "--exposures" not in str(started) and started[3]["args"][2:] == ["--at", "3"]
    assert exposures(Path(started[3]["args"][1]) / "index.html") == 2


@needs_node
def test_wrong_exposures_start_nothing(film):
    codes, started, said = commands(film, ["check", "--exposures", "few"], ["check", "--exposures"], ["check", "--exposures", "0"], ["render", "--exposures", "4"])
    assert codes == [2] * 4 and not started and "--variables" in said


@needs_node
def test_a_film_without_exposures_is_checked_as_it_is(film):
    page = film / "index.html"
    page.write_text(re.sub(r"data-composition-variables='[^']*'", "", read(page)))
    codes, started, _ = commands(film, ["check"])
    assert codes == [0] and started[0]["args"] == ["check"]


@needs_node
def test_another_folder_can_be_named(film, tmp_path):
    done = node("--input-type=module", "-e", RUN.format(hf=json.dumps((SKILL / "scripts/hf.mjs").as_uri())), json.dumps([["check", film.name, "--json"]]), cwd=tmp_path)
    result = json.loads(done.stdout)
    if result:
        args = result["started"][0]["args"]
        assert Path(args[1]).is_relative_to(film) and args[2:] == ["--json"]


def test_the_guides_say_how_long_it_takes():
    """Without a GPU a final render of a minute takes the better part of an hour; whoever starts it has to know before."""
    guide = read(SKILL / "GUIDE.md")
    top = guide[:guide.index("## What this engine adds to the plan")]
    for word in ("GPU", "--timeout", "--background", "estimate", "--exposures"):
        assert word in top, word
    skill = read(WHOLE / "SKILL.md")
    assert skill.index("draft") < skill.index("how long the final") < skill.index("## Hand over")
    cli = read(SKILL / "references/cli.md")
    assert "--exposures final" in cli and "can miss" in cli


@needs_node
@pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="needs ffmpeg")
def test_a_film_from_the_background_gets_its_colour_entry(tmp_path):
    """A render with --background ends after the wrapper, so the entry is corrected by a command of its own."""
    film = tmp_path / "film.mp4"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=128x72:d=1:r=10", "-vf",
                    "format=yuv420p,setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=bt709", "-c:v", "libx264", str(film)], check=True)
    for _ in range(2):                                  # a second time does no harm
        done = node(SKILL / "scripts/hf.mjs", "tag", film)
        assert done.returncode == 0, done.stderr
    curve = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=color_transfer", "-of", "csv=p=0", str(film)], capture_output=True, text=True).stdout.strip()
    assert curve == "iec61966-2-1"
    assert node(SKILL / "scripts/hf.mjs", "tag", tmp_path / "none.mp4").returncode == 2 and node(SKILL / "scripts/hf.mjs", "tag").returncode == 2


@needs_node
@pytest.mark.parametrize("where", [".hyperframes", ".hyperframes/light", ".hyperframes/light/assets", ".hyperframes/light/index.html"])
def test_a_link_in_the_place_of_the_copy_is_never_followed(film, tmp_path, where):
    """A film folder may come from somebody else. What a link in it points to is neither emptied nor written to."""
    outside = tmp_path / "outside"
    (outside / "light").mkdir(parents=True)
    for name in ("mine.txt", "light/mine.txt", "index.html"):
        (outside / name).write_text("keep")
    (film / where).parent.mkdir(parents=True, exist_ok=True)
    (film / where).symlink_to(outside / "index.html" if where.endswith(".html") else outside)
    before = {f: f.read_bytes() for f in outside.rglob("*") if f.is_file()}
    codes, started, _ = commands(film, ["check"])
    assert codes == [0] and len(started) == 1
    assert {f: f.read_bytes() for f in outside.rglob("*") if f.is_file()} == before
    if where == ".hyperframes":                         # somebody may keep it on another disk
        assert (film / where).is_symlink() and started[0]["args"] == ["check"]
    else:
        assert Path(started[0]["args"][1]).resolve().is_relative_to(film.resolve())


@needs_node
@pytest.mark.parametrize("kind", ["file", "folder", "loop"])
def test_a_film_with_links_in_it_is_checked_as_it_is(film, tmp_path, kind):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "secret.txt").write_text("secret")
    (film / "assets/linked").symlink_to({"file": outside / "secret.txt", "folder": outside, "loop": film}[kind])
    codes, started, said = commands(film, ["check"], ["check", "--exposures", "2"])
    assert codes == [0, 0] and [run["args"] for run in started] == [["check"], ["check"]] and "link" in said
    assert not [f for f in (film / ".hyperframes").rglob("*") if f.name in ("linked", "secret.txt")]


@needs_node
def test_a_planted_index_does_not_reach_another_file(film, tmp_path):
    other = tmp_path / "other.html"
    other.write_text("keep")
    (film / ".hyperframes/light").mkdir(parents=True)
    os.link(other, film / ".hyperframes/light/index.html")
    commands(film, ["check"])
    assert other.read_text() == "keep"
