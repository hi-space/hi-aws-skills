"""Tests for the explainer-film skill. Offline, no browser, nothing installed: node, python, ffmpeg and loopback HTTP."""

import ast
import http.client
import json
import os
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1]
SKILL = PLUGIN / "skills" / "explainer-film"
TOOLKIT = SKILL / "toolkit"
CORE = TOOLKIT / "core"
GENERATED = {"node_modules", "__pycache__", "out"}
FILES = [p for p in sorted(SKILL.rglob("*")) if p.is_file() and not GENERATED & set(p.parts)]
TEXTS = {p: p.read_text(encoding="utf-8") for p in FILES if p.suffix in {".md", ".html", ".js", ".mjs", ".py", ".json", ".txt"}}
DOCS = [SKILL / "SKILL.md", *sorted((SKILL / "references").glob("*.md"))]
SCRIPTS = [p for p in FILES if p.suffix in {".js", ".mjs"}]
PAGES = [p for p in FILES if p.suffix == ".html"]


def node(script, *args, **options):
    """Runs an ES module given as text. The first argument in the script is process.argv[1]."""
    return subprocess.run(
        ["node", "--input-type=module", "-e", script, *map(str, args)], capture_output=True, text=True, timeout=30, **options
    )


# ---------- the file server: every case is a real request over loopback ----------

SERVE = """
import { startStaticServer } from %s;
const [rootDir, extraMount] = process.argv.slice(1);
const server = await startStaticServer({ rootDir, extraMount });
console.log(JSON.stringify({ port: server.port, address: server.server.address().address }));
process.stdin.on("end", () => server.close()).resume();
""" % json.dumps((CORE / "render" / "server.mjs").as_uri())

SECRET = "not for the film"


@pytest.fixture(scope="module")
def served(tmp_path_factory):
    base = tmp_path_factory.mktemp("films")
    film, mount = base / "film", base / "mount"
    for folder in (film / "sub", film / "empty", mount, base / "film-old", base / "mount-old"):
        folder.mkdir(parents=True)
    (film / "index.html").write_text("<p>film</p>")
    (film / "sub" / "index.html").write_text("<p>sub</p>")
    (film / "한글 이름.txt").write_text("이름")
    (film / ".env").write_text(SECRET)
    (mount / "page.html").write_text("<p>mount</p>")
    for outside in (base / "secret.txt", base / "film-old" / "secret.txt", base / "mount-old" / "secret.txt"):
        outside.write_text(SECRET)
    (film / "link-file.txt").symlink_to(base / "secret.txt")
    (film / "link-folder").symlink_to(base / "film-old")
    (film / "link-inside.html").symlink_to(film / "sub" / "index.html")
    (mount / "link-file.txt").symlink_to(base / "secret.txt")

    process = subprocess.Popen(
        ["node", "--input-type=module", "-e", SERVE, str(film), str(mount)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True
    )
    started = json.loads(process.stdout.readline())
    yield {**started, "base": base}
    process.stdin.close()
    assert process.wait(timeout=10) == 0


def ask(served, path, method="GET", host=None):
    """A request exactly as written: http.client does not tidy up `..`."""
    connection = http.client.HTTPConnection("127.0.0.1", served["port"], timeout=5)
    try:
        connection.putrequest(method, path, skip_host=True)
        connection.putheader("Host", host or f"127.0.0.1:{served['port']}")
        connection.endheaders()
        response = connection.getresponse()
        return response.status, response.read().decode(), dict(response.getheaders())
    finally:
        connection.close()


@pytest.mark.parametrize(
    "path, body",
    [
        ("/", "<p>film</p>"),
        ("/index.html?aspect=9:16&capture=1", "<p>film</p>"),
        ("/sub", "<p>sub</p>"),
        ("/link-inside.html", "<p>sub</p>"),
        ("/%ED%95%9C%EA%B8%80%20%EC%9D%B4%EB%A6%84.txt", "이름"),
        ("/external/page.html", "<p>mount</p>"),
    ],
)
def test_server_gives_files_of_the_film(served, path, body):
    status, text, headers = ask(served, path)
    assert (status, text) == (200, body)
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert not [name for name in headers if name.lower().startswith("access-control-")]


@pytest.mark.parametrize(
    "path, status",
    [
        ("/../secret.txt", 403),
        ("/sub/../../secret.txt", 403),
        ("/%2e%2e/secret.txt", 403),
        ("/..%2fsecret.txt", 403),
        ("/%2e%2e%2fsecret.txt", 403),
        ("/..%5csecret.txt", 403),
        ("/%252e%252e/secret.txt", 404),  # encoded twice: a folder that is really called "%2e%2e"
        ("/../film-old/secret.txt", 403),  # sibling folder with the same first letters
        ("/link-file.txt", 403),
        ("/link-folder/secret.txt", 403),
        ("/link-folder", 403),
        ("/.env", 403),
        ("/external/../secret.txt", 403),
        ("/external/%2e%2e/mount-old/secret.txt", 403),
        ("/external/link-file.txt", 403),
        ("/externalpage.html", 404),
        ("/empty", 404),
        ("/no-such-file", 404),
        ("/index.html%00.txt", 400),
        ("/%zz", 400),
        ("http://127.0.0.1/index.html", 400),
    ],
)
def test_server_refuses_everything_else(served, path, status):
    got, text, headers = ask(served, path)
    assert got == status
    assert text == f"{status} {http.client.responses[status]}", "the answer is only the status, no path and no error text"
    assert str(served["base"]) not in str(headers)


@pytest.mark.parametrize("host", ["films.example", "localhost", "127.0.0.1", "0.0.0.0", "127.0.0.1.films.example"])
def test_server_refuses_other_host_names(served, host):
    assert ask(served, "/", host=f"{host}:1" if host == "127.0.0.1" else host)[:2] == (403, "403 Forbidden")


def test_server_only_reads(served):
    for method in ("POST", "PUT", "DELETE", "OPTIONS"):
        assert ask(served, "/", method=method)[0] == 405
    status, text, headers = ask(served, "/", method="HEAD")
    assert (status, text, headers["Content-Length"]) == (200, "", "11")


def test_server_listens_on_loopback_only(served, tmp_path):
    assert served["address"] == "127.0.0.1"
    script = """
import { startStaticServer } from %s;
const refused = [];
for (const host of ["0.0.0.0", "::", "", "localhost", "192.168.0.10", null, "127.0.0.1 ", "constructor"]) {
  try { (await startStaticServer({ rootDir: process.argv[1], host })).close(); }
  catch (e) { refused.push(e.message); }
}
console.log(JSON.stringify(refused));
""" % json.dumps((CORE / "render" / "server.mjs").as_uri())
    refused = json.loads(node(script, tmp_path).stdout)
    assert refused == ["The film server listens only on 127.0.0.1 or ::1."] * 8


# ---------- the documents ----------

def test_frontmatter():
    _, head, body = TEXTS[SKILL / "SKILL.md"].split("---", 2)
    meta = dict(line.split(": ", 1) for line in head.strip().splitlines())
    assert set(meta) == {"name", "description"} and meta["name"] == SKILL.name
    description = meta["description"]
    assert description.startswith("Use when ") and len(description) <= 1024 and ": " not in description
    assert "Not for" in description and "scene-film" in description and "sim-film" in description
    assert re.search(r"Korean triggers - .*단면으로 보여줘.*세로 영상.*\.$", description)
    assert len(body.split()) < 1600, "long explanations belong in references/"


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
CONTRACT = (
    "The film's job is a technical explanation: afterwards a viewer can say how the thing works and why. "
    "The order of the film is the order in which the system works."
)


def test_the_plan_is_a_technical_explanation():
    for file in (SKILL / "SKILL.md", TOOLKIT / "film" / "plan.md"):
        assert CONTRACT in TEXTS[file]
        for row, what in ROWS.items():
            assert f"| {row} | {what} |" in TEXTS[file], f"{file.name}: {row}"


def test_the_examples_have_a_filled_plan():
    for plan in sorted((SKILL / "examples").glob("*/plan.md")):
        for row in ROWS:
            filled = re.search(rf"^\| {row} \| (.+) \|$", TEXTS[plan], re.M)
            assert filled and len(filled[1]) > 40, f"{plan.parent.name}: {row}"


def code_in(document):
    """What stands in backticks and in code blocks."""
    text = TEXTS[document]
    return re.findall(r"```\w*\n(.*?)```", text, re.S) + re.findall(r"(?<!`)`([^`\n]+)`(?!`)", text)


def test_files_named_in_the_documents_exist():
    named, missing = 0, []
    for doc in [*DOCS, *(f for f in FILES if f.name in {"STYLE.md", "plan.md"})]:
        for target in re.findall(r"\]\(([^)#\s]+)", TEXTS[doc]):
            if not target.startswith("https://"):
                named += 1
                missing += [] if (doc.parent / target).exists() else [(doc.name, target)]
        for code in code_in(doc):
            for path in re.findall(r"(?<![\w/.])(?:\$S)?/?((?:core|styles|film|examples|references|scripts|toolkit|assets)/[\w./-]*[\w-])", code):
                named += 1
                missing += [] if any((root / path).exists() for root in (SKILL, TOOLKIT)) else [(doc.name, path)]
    assert named > 25 and not missing, missing


def test_names_in_the_documents_exist():
    """Every function, option and world the documents name is in the code."""
    code = "\n".join(TEXTS[p] for p in [*SCRIPTS, *PAGES, *FILES] if p.suffix in {".js", ".mjs", ".html", ".py"})
    words = set(re.findall(r"[\w-]+", code))
    platform = {"updateMatrixWorld", "localToWorld", "environmentIntensity", "drawImage", "updateScreen"}
    unknown = []
    for doc in DOCS:
        for span in re.sub(r"(?m)^ff(?:probe|mpeg) .*$", "", "\n".join(code_in(doc))).split("\n"):
            names = re.findall(r"\b[a-z]+[A-Z]\w*|\b[a-z]\w*(?=\()|\b[a-z]+(?:-[a-z]+)+\b(?!\.)|\b[a-z]+_[a-z_]+\b", span)
            unknown += [(doc.name, name) for name in names if name not in words | platform and not (TOOLKIT / "styles" / name).exists()]
    assert not unknown, unknown


def test_options_in_the_documents_exist():
    seen, unknown = 0, []
    scripts = {p.name: p for p in FILES if p.suffix in {".mjs", ".py"}}
    for doc in [*DOCS, *(f for f in FILES if f.name == "STYLE.md")]:
        for script, line in re.findall(r"([\w-]+\.(?:mjs|py))((?: [^\n`|]*)?)", "\n".join(code_in(doc))):
            for option in re.findall(r"--([a-z][a-z-]*)", line.split("#")[0]):
                seen += 1
                if not re.search(rf"""["']?(?:--)?{option}["']?:|"--{option}\"|\b{option}: """, TEXTS[scripts[script]]):
                    unknown.append((doc.name, script, option))
    for option in re.findall(r"`(--[a-z-]+)", TEXTS[SKILL / "references" / "sound-and-voice.md"]):
        assert f'"{option[2:]}"' in TEXTS[CORE / "build-film.mjs"] or option in TEXTS[CORE / "build-film.mjs"], option
    assert seen > 15 and not unknown, unknown


# ---------- what must not travel with the skill ----------

def hits(pattern, files=None):
    return [(str(p.relative_to(SKILL)), m[0]) for p in files or TEXTS for m in re.finditer(pattern, TEXTS[p], re.I) if p.name != "package-lock.json"]


def test_no_paid_services_channels_or_referral_links():
    services = r"open ?speaker|renoise|eleven ?labs|mini ?max|fish ?audio|\bvbee\b"
    channels = (
        r"\bvox\b|kurzgesagt|\bfern\b|3 ?blue ?1 ?brown|3b1b|johnny ?harris|lemmino|branch ?education|oversimplified|\bted-?ed\b|\bhoog\b"
        r"|meta ?ball ?studios|jared ?owen|khutoryansky|gal ?lahat|dan ?koe|bloomberg"
    )
    assert not hits(rf"{services}|{channels}")
    assert not hits(r"[?&](?:r|ref|aff|via|utm_\w+)=|affiliate link|sign up|coupon|free credits")


def test_pages_load_nothing_from_the_internet():
    assert not hits(r"""(?:src|href|from|import|url|fetch)\s*[=(]?\s*["'(]\s*(?:https?:)?//""", [*PAGES, *SCRIPTS])


def test_one_server_and_one_way_to_the_online_voice():
    code = [p for p in FILES if p.suffix in {".js", ".mjs", ".py", ".html"}]
    assert [f for f, _ in hits(r"\.listen\(|createServer\(", code)] == ["toolkit/core/render/server.mjs"] * 2
    engine = [p for p in code if p.parent.name != "tests"]
    assert {f for f, _ in hits(r"edge_tts\.|import edge_tts", engine)} == {"toolkit/core/audio/tts_align.py"}
    assert not hits(r"requests\.(?:get|post)|urllib\.request|https?\.request\(|XMLHttpRequest|sendBeacon|WebSocket", code)


def test_packages_are_pinned():
    package, lock = (json.loads(TEXTS[TOOLKIT / name]) for name in ("package.json", "package-lock.json"))
    assert set(package["dependencies"]) == {"three", "playwright-core"} and "devDependencies" not in package
    assert all(re.fullmatch(r"\d+\.\d+\.\d+", version) for version in package["dependencies"].values())
    assert lock["packages"][""]["dependencies"] == package["dependencies"]
    assert not {"preinstall", "install", "postinstall", "prepare"} & set(package.get("scripts", {}))
    for name, entry in lock["packages"].items():
        assert not name or (entry["resolved"].startswith("https://registry.npmjs.org/") and entry["integrity"]), name


# ---------- the code ----------

def test_scripts_have_no_syntax_errors(tmp_path):
    files = list(SCRIPTS)
    for n, page in enumerate(PAGES):
        for m, (attributes, code) in enumerate(re.findall(r"<script([^>]*)>(.*?)</script>", TEXTS[page], re.S)):
            if "importmap" in attributes:
                assert json.loads(code)["imports"]["three"].startswith("/node_modules/three/")
            elif code.strip():
                files.append(tmp_path / f"{n}-{m}-{page.parent.name}.mjs")
                files[-1].write_text(code, encoding="utf-8")
    assert len(files) > len(SCRIPTS) + 8
    for p in FILES:
        if p.suffix == ".py":
            ast.parse(TEXTS[p], p.name)
    with ThreadPoolExecutor(8) as pool:
        runs = pool.map(lambda p: subprocess.run(["node", "--check", str(p)], capture_output=True, text=True), files)
    assert not [run.stderr for run in runs if run.returncode]


def new_film(*args):
    return subprocess.run(["node", str(SKILL / "scripts" / "new-film.mjs"), *map(str, args)], capture_output=True, text=True, timeout=60)


@pytest.mark.parametrize("start", ["starter", *sorted(p.name for p in (SKILL / "examples").iterdir() if p.is_dir())])
def test_new_film_makes_a_complete_folder(tmp_path, start):
    before = {p: p.stat().st_mtime_ns for p in SKILL.rglob("*")}
    film = tmp_path / "새 영상"
    run = new_film(film, "--no-install", *([] if start == "starter" else ["--from", start]))
    assert run.returncode == 0, run.stderr
    assert "npm ci" in run.stdout and "core/build-film.mjs film" in run.stdout
    source = TOOLKIT / "film" if start == "starter" else SKILL / "examples" / start
    made = {p.relative_to(film).as_posix(): p for p in film.rglob("*") if p.is_file()}
    wanted = {
        **{p.relative_to(TOOLKIT).as_posix(): p for p in FILES if TOOLKIT in p.parents and TOOLKIT / "film" not in p.parents},
        **{"film/" + p.relative_to(source).as_posix(): p for p in FILES if source in p.parents},
        **{"assets/fonts/" + p.name: p for p in (SKILL / "assets" / "fonts").iterdir()},
    }
    assert set(made) == set(wanted)
    assert all(made[name].read_bytes() == wanted[name].read_bytes() for name in made)
    assert {p: p.stat().st_mtime_ns for p in SKILL.rglob("*")} == before, "the skill folder was written to"


def test_new_film_refuses_bad_calls(tmp_path):
    full = tmp_path / "full"
    full.mkdir()
    (full / "mine.txt").write_text("keep")
    run = new_film(full, "--no-install")
    assert run.returncode == 2 and "is not an empty folder" in run.stderr
    assert [p.name for p in full.iterdir()] == ["mine.txt"] and (full / "mine.txt").read_text() == "keep"
    assert new_film(full / "mine.txt", "--no-install").returncode == 2
    for args in ([], [tmp_path / "a", tmp_path / "b"], [tmp_path / "a", "--from", "../../film"], [tmp_path / "a", "--serve"]):
        run = new_film(*args)
        assert run.returncode == 2 and "at " not in run.stderr.split("Usage")[0][:3], run.stderr
    assert not (tmp_path / "a").exists()


VOICE = "import { planVoice } from %s;\n" % json.dumps((CORE / "audio" / "voice.mjs").as_uri())


def test_no_voice_unless_asked_and_online_only_by_its_own_option(tmp_path):
    talk = tmp_path / "talk.wav"
    talk.write_bytes(b"x")
    script = VOICE + """
const plan = (options) => { try { return planVoice("가상에서 먼저 연습합니다.", options)?.engine ?? null; } catch (e) { return e.message; } };
const file = process.argv[1];
console.log(JSON.stringify([
  plan(undefined), plan({}), plan({ local: true }), plan({ file }), plan({ online: true }),
  plan({ local: true, online: true }), plan({ name: "Yuna" }), plan({ file: file + ".no" }),
]));"""
    none, empty, local, recording, online, both, name, missing = json.loads(node(script, talk).stdout)
    assert (none, empty) == (None, None), "a film with narration still has no voice"
    assert (local, recording, online) == ("macos-say", "recording", "edge-tts")
    assert "Choose one voice" in both and "need --voice-file" in name and "There is no recording" in missing


FAKE_BROWSER = """
import { EventEmitter } from "node:events";
import fs from "node:fs";
const film = JSON.parse(fs.readFileSync(process.env.FAKE_FILM, "utf-8")), picture = fs.readFileSync(process.env.FAKE_PICTURE);
class Page extends EventEmitter {
  async goto(url) { if (!(await fetch(url)).ok) throw new Error("no page"); }
  async waitForFunction() {}
  async evaluate() { return film; }
  async screenshot() { return picture; }
}
class Context extends EventEmitter {
  async route() {}
  async newPage() { return new Page(); }
  async close() { this.emit("close"); }
}
class Browser {
  async newContext() { return (this.context = new Context()); }
  async close() { this.context?.emit("close"); }
}
export const chromium = { launch: async () => new Browser() };
"""
FAKE_EDGE_TTS = """
import pathlib
here = pathlib.Path(__file__).parent
(here / "used").touch()
class Communicate:
    def __init__(self, text, **options): self.text = text
    async def stream(self):
        yield {"type": "audio", "data": (here / "speech.mp3").read_bytes()}
        yield {"type": "WordBoundary", "text": self.text, "offset": 0, "duration": 5_000_000}
"""


@pytest.fixture(scope="module")
def build(tmp_path_factory):
    """Runs the real build-film.mjs of a new film folder. The browser and the online voice are stand-ins."""
    if not shutil.which("ffmpeg"):
        pytest.skip("needs ffmpeg")
    pytest.importorskip("scipy")
    base = tmp_path_factory.mktemp("build")
    film, voice = base / "film", base / "voice"
    assert new_film(film, "--no-install").returncode == 0
    browser = film / "node_modules" / "playwright-core"
    browser.mkdir(parents=True)
    (browser / "package.json").write_text('{"name": "playwright-core", "type": "module", "exports": "./index.js"}')
    (browser / "index.js").write_text(FAKE_BROWSER)
    voice.mkdir()
    (voice / "edge_tts.py").write_text(FAKE_EDGE_TTS)
    lavfi = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i"]
    subprocess.run([*lavfi, "sine=d=0.6", str(voice / "speech.mp3")], check=True)
    subprocess.run([*lavfi, "color=c=blue:s=64x36", "-frames:v", "1", str(base / "picture.jpg")], check=True)

    def run(meta, *options):
        (base / "film.json").write_text(json.dumps({"id": "test", "duration": 1, "fps": 5, "bgm": "none", "events": [{"t": 0.2, "sfx": "pop"}], **meta}))
        (voice / "used").unlink(missing_ok=True)
        out = base / "out.mp4"
        out.unlink(missing_ok=True)
        fakes = {"FAKE_FILM": base / "film.json", "FAKE_PICTURE": base / "picture.jpg", "PYTHONPATH": voice, "PYTHONDONTWRITEBYTECODE": "1"}
        done = subprocess.run(
            ["node", "core/build-film.mjs", "film", "--skip-qa", "--out", str(out), *options],
            cwd=film, capture_output=True, text=True, timeout=90, env={**os.environ, **{k: str(v) for k, v in fakes.items()}},
        )
        return done, out.exists(), (voice / "used").exists()

    return run


def test_build_reaches_the_online_voice_only_with_its_option(build):
    talk = {"narration": "One.", "lang": "en"}
    done, made, asked_microsoft = build(talk)
    assert done.returncode == 0 and made, done.stderr
    assert json.loads(done.stdout)["voice"] is None and not asked_microsoft
    done, made, asked_microsoft = build(talk, "--online-voice")
    assert json.loads(done.stdout)["voice"] == {"engine": "edge-tts", "name": "en-US-ChristopherNeural"} and asked_microsoft


def test_the_music_bed_is_as_loud_as_the_page_or_the_option_says(build):
    for page, options, level in (({}, [], 0.28), ({"bgmGain": 0.12}, [], 0.12), ({"bgmGain": 0.12}, ["--bgm-gain", "0.4"], 0.4)):
        done, made, _ = build({"bgm": "minimal_pad", **page}, *options)
        assert made and json.loads(done.stdout)["bgmGain"] == level, done.stderr


def test_a_build_that_fails_ends_and_leaves_no_film(build):
    done, made, _ = build({"events": [{"t": 0.2, "sfx": "wosh"}]})  # a server left open would keep it running
    assert done.returncode == 1 and 'no sound effect called "wosh"' in done.stderr and not made


@pytest.mark.parametrize("script, option", [("build-film.mjs", "--online-voice"), ("audio/tts_align.py", "--online")])
def test_help_says_where_the_text_goes(script, option):
    text = TEXTS[CORE / script]
    assert option in text or f'"{option[2:]}"' in text
    assert "to Microsoft" in text and re.search(r"only after\s+the user has\s+agreed", text)
    for doc in (SKILL / "SKILL.md", SKILL / "references" / "sound-and-voice.md"):
        assert "Microsoft's speech service" in TEXTS[doc] and "only after they" in TEXTS[doc]


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
def test_engine():
    """The toolkit's own tests: movement, sounds, loudness, voice. They run in every film folder as `npm test`."""
    pytest.importorskip("scipy")
    run = subprocess.run(["node", "--test", str(CORE / "tests" / "engine.test.mjs")], capture_output=True, text=True, timeout=600)
    assert run.returncode == 0, run.stdout[-3000:]
