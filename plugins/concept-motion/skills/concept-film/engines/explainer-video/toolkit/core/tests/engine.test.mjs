/**
 * concept-film, explainer-video engine · core/tests/engine.test.mjs
 * Checks the parts of the engine that work without a browser. Run: npm test
 * Offline: where a test needs a voice, a stand-in for `say` or for edge-tts plays it.
 */

import assert from "node:assert/strict";
import { execFileSync, spawnSync } from "node:child_process";
import fs from "node:fs";
import * as module from "node:module";
import os from "node:os";
import path from "node:path";
import test, { after } from "node:test";
import { fileURLToPath, pathToFileURL } from "node:url";
import { planVoice, speak } from "../audio/voice.mjs";
import { needFfmpeg, pythonWith, ROOT } from "../env.mjs";
import { clamp, createRng, Easing, lerp, noise2D, spring } from "../runtime/motion.js";

const audio = (name) => fileURLToPath(new URL(`../audio/${name}`, import.meta.url));
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "engine-test-"));
after(() => fs.rmSync(tmp, { recursive: true, force: true }));
process.env.PYTHONDONTWRITEBYTECODE = "1";

let python = null;
try {
  needFfmpeg();
  python = pythonWith("numpy", "scipy");
} catch {
  // the tests below say what they need
}
const withSound = { skip: !python && "needs ffmpeg and Python with numpy and scipy" };
const run = (bin, args, env = {}) => spawnSync(bin, args, { encoding: "utf-8", env: { ...process.env, ...env } });

// ---------- movement ----------

test("movement depends on nothing but its input", () => {
  assert.deepEqual([clamp(1.5), clamp(-1), lerp(10, 20, 0.5)], [1, 0, 15]);
  assert.equal(spring(0), 0);
  assert.ok(Math.abs(spring(4) - 1) < 0.002, "a spring settles at 1");
  for (const [name, ease] of Object.entries(Easing)) {
    assert.ok(Math.abs(ease(0)) < 1e-3 && Math.abs(ease(1) - 1) < 1e-9, `${name} runs from 0 to 1`);
  }
  const [a, b] = [createRng("seed"), createRng("seed")];
  for (let i = 0; i < 20; i++) assert.equal(a(), b());
  assert.equal(noise2D(1.23, 4.56, 99), noise2D(1.23, 4.56, 99));
});

test("no film, style or runtime module reads a clock or draws random numbers", () => {
  const files = ["film", "styles", "core/runtime"].flatMap((dir) =>
    fs.readdirSync(path.join(ROOT, dir), { recursive: true }).filter((f) => /\.(js|mjs|html)$/.test(f)).map((f) => path.join(ROOT, dir, f))
  );
  assert.ok(files.length > 15);
  for (const file of files) {
    const found = fs.readFileSync(file, "utf-8").match(/\b(Math\.random|Date\.now|performance\.now|new Date)\s*\(/);
    assert.equal(found, null, `${path.relative(ROOT, file)} uses ${found?.[1]}`);
  }
});

// ---------- parts ----------

const three = path.join(ROOT, "node_modules/three/build/three.module.js");
const withThree = { skip: !(fs.existsSync(three) && module.registerHooks) && "runs in a film folder, where three.js is installed, with Node 22.15 or later" };

/** kit.js with three.js from the film folder, and what the tests measure on its parts. */
async function modelling() {
  const address = (name) => (name === "three" ? pathToFileURL(three).href : name.startsWith("/node_modules/") ? pathToFileURL(path.join(ROOT, name)).href : name);
  modelling.hooks ||= module.registerHooks({ resolve: (name, context, next) => next(address(name), context) });
  const kit = await import("../runtime/kit.js"), { V } = kit;
  const list = (g, name) => Array.from({ length: g.attributes[name].count }, (_, i) => V().fromBufferAttribute(g.attributes[name], i));
  const corners = (g) => list(g, "position");
  // Right only when the surface has no hole and all its triangles face outwards.
  const volume = (...parts) => parts.flatMap(corners).reduce((sum, a, i, all) => (i % 3 ? sum : sum + a.dot(all[i + 1].clone().cross(all[i + 2])) / 6), 0);
  return { ...kit, list, corners, volume };
}
const SIDES = ["x", "-x", "y", "-y", "z", "-z"];
const near = (a, b, within, what) => assert.ok(Math.abs(a - b) < within, `${what}: ${a} instead of ${b}`);

test("a turned part is solid, and so is what stays when a wedge is sawn out of it", withThree, async () => {
  const { Kit, V, corners, volume } = await modelling();
  const ring = [[0.5, -1], [1, -1], [1, 2], [0.5, 2]], whole = Math.PI * 0.75 * 3, close = 0.004 * whole;

  for (const section of [ring, [...ring].reverse(), [...ring, ring[0]]]) near(volume(new Kit().turned("body", section).bake().body), whole, close, "whole");
  for (const axis of ["x", "y", "z"])
    for (const open of SIDES.filter((side) => !side.endsWith(axis)))
      for (const by of [90, 180]) {
        const way = V(...["x", "y", "z"].map((k) => (open === k ? 1 : open === `-${k}` ? -1 : 0)));
        const angle = (p) => { const q = p.clone(); q[axis] = 0; return (q.angleTo(way) * 180) / Math.PI; };
        const [body, lid] = [false, true].map((lid) => new Kit().turned("body", ring, { axis, open, by, lid }).bake());
        near(volume(body.body, body.bodyCut), whole * (1 - by / 360), close, `body, axis ${axis}, open ${open}, ${by}`);
        near(volume(lid.body, lid.bodyCut), (whole * by) / 360, close, `lid, axis ${axis}, open ${open}, ${by}`);
        assert.ok(corners(body.body).every((p) => angle(p) > by / 2 - 0.1) && corners(lid.body).every((p) => angle(p) < by / 2 + 0.1), `${axis} ${open} ${by}`);
      }
  assert.throws(() => new Kit().turned("body", ring, { axis: "z", open: "-z" }), /Choose one of/);
});

test("a part with one outline is solid, with its holes, and so are its halves", withThree, async () => {
  const { Kit, arc, corners, volume } = await modelling();
  const outline = [[-2, -1], [2, -1], [2, 1], [0, 1.5], [-2, 1]], holes = [[[-1.5, -0.5], [-0.5, -0.5], [-0.5, 0.5], [-1.5, 0.5]], arc(0.6, 0.1, 0.4, 0, 360, 64)];
  const area = 8 + 1 - 1 - Math.PI * 0.16, close = 0.01;
  for (const axis of ["x", "y", "z"]) {
    const make = (options) => new Kit().prism("body", outline, { holes, axis, from: -1, to: 2, ...options }).bake();
    for (const turned of [holes, holes.map((h) => [...h].reverse())]) near(volume(make({ holes: turned }).body), area * 3, close, `whole, axis ${axis}`);
    for (const open of SIDES.filter((side) => !side.endsWith(axis))) {
      const [rest, lid] = [false, true].map((lid) => make({ open, lid })), key = open.at(-1), way = open.length > 1 ? -1 : 1;
      near(volume(rest.body, rest.bodyCut) + volume(lid.body, lid.bodyCut), area * 3, close, `both halves, axis ${axis}, open ${open}`);
      assert.ok(corners(rest.body).every((p) => way * p[key] < 1e-6) && corners(lid.body).every((p) => way * p[key] > -1e-6), `${axis} ${open}`);
      assert.ok(corners(rest.bodyCut).every((p) => Math.abs(p[key]) < 1e-6), "the sawn faces lie in the plane of the saw");
    }
    const end = make({ open: axis });
    near(volume(end.body, end.bodyCut), area * 3, close, "open towards an end, nothing is taken away");
    assert.ok(corners(end.bodyCut).every((p) => Math.abs(p[axis] - 2) < 1e-6), "and that end is the sawn face");
  }
  assert.throws(() => new Kit().prism("body", outline, { open: "front" }), /Choose one of/);
});

test("the hatching runs on from part to part, whatever axis they have", withThree, async () => {
  const { Kit, V, list, corners } = await modelling();
  const wall = [[0.5, -2], [1, -2], [1, 2], [0.5, 2]];
  for (const [open, right, up] of [["z", V(1), V(0, 1)], ["-z", V(-1), V(0, 1)], ["x", V(0, 0, -1), V(0, 1)], ["y", V(1), V(0, 0, -1)]]) {
    const kits = ["x", "y", "z"].filter((axis) => axis !== open.at(-1)).map((axis) => new Kit().turned("body", wall, { axis, open, x: 0.3, y: 0.2 }));
    kits.push(new Kit().prism("body", [[-1, -2], [1, -2], [1, 2], [-1, 2]], { axis: open.at(-1) === "x" ? "y" : "x", open }));
    for (const { bodyCut } of kits.map((kit) => kit.bake())) {
      const uv = bodyCut.attributes.uv;
      corners(bodyCut).forEach((p, i) => {
        near(uv.getX(i), p.dot(right), 1e-4, `${open}, to the right`);
        near(uv.getY(i), p.dot(up), 1e-4, `${open}, up`);
      });
      assert.ok(list(bodyCut, "normal").every((n) => Math.abs(n.dot(right)) < 1e-6 && Math.abs(n.dot(up)) < 1e-6));
    }
  }
});

test("a curve in a section is smooth and a corner stays sharp", withThree, async () => {
  const { Kit, V, arc, list, corners } = await modelling();
  const ball = new Kit().turned("ball", arc(0, 0, 2, -90, 90, 12)).bake().ball, normals = list(ball, "normal");
  corners(ball).forEach((p, i) => { if (Math.hypot(p.x, p.z) > 0.6) assert.ok(normals[i].angleTo(p) < 0.03, `the normal at ${p.toArray().map((v) => v.toFixed(2))} leaves the ball straight`); });
  const drum = new Kit().turned("drum", [[0, -1], [1, -1], [1, 1], [0, 1]]).bake().drum;
  assert.ok(list(drum, "normal").every((n) => Math.abs(n.y) < 1e-6 || Math.abs(n.y) > 1 - 1e-6), "the rim of a drum is a corner");
  const pill = new Kit().prism("pill", arc(0, 0, 1, 0, 360, 48)).bake().pill, side = list(pill, "normal").map((n, i) => [n, corners(pill)[i]]).filter(([n]) => Math.abs(n.z) < 0.5);
  assert.ok(side.length && side.every(([n, p]) => n.angleTo(V(p.x, p.y)) < 0.01));
});

test("any three.js geometry can join a kit", withThree, async () => {
  const { Kit, THREE } = await modelling();
  const bare = new THREE.BufferGeometry().setAttribute("position", new THREE.Float32BufferAttribute([0, 0, 0, 1, 0, 0, 0, 1, 0], 3));
  const shape = new THREE.Shape([[0, 0], [1, 0], [1, 1]].map((p) => new THREE.Vector2(...p)));
  const kit = new Kit().cyl("body", 0, 0, 0, 1, 1).add("body", new THREE.TorusGeometry(1, 0.3), 0, 2, 0).add("body", new THREE.ExtrudeGeometry(shape, {})).add("cut", new THREE.CircleGeometry(1)).add("cut", bare).bake();
  assert.deepEqual(Object.keys(kit), ["body", "cut", "_edges"]);
  kit.body.computeBoundingBox();
  near(kit.body.boundingBox.max.y, 3.3, 0.02, "the torus was put at y = 2");
  for (const part of [kit.body, kit.cut]) assert.deepEqual(Object.keys(part.attributes).sort(), ["normal", "position", "uv"]);
});

test("bolts and hoses keep their shape at any size", withThree, async () => {
  const { Kit, corners } = await modelling();
  const box = (kit) => { const g = kit.bake().a; g.computeBoundingBox(); return g.boundingBox; };
  for (const [axis, r] of [["x", "y"], ["y", "x"], ["z", "x"]]) {
    const { min, max } = box(new Kit().bolts("a", 0, 0, 0, 2, 8, axis, 0.2));
    near(max[axis] - min[axis], 0.2, 0.05, `height of a bolt head along ${axis}`);
    near(max[r], 2.2, 0.03, `bolts on a circle round ${axis}`);
  }
  const small = box(new Kit().bolts("a", 0, 0, 0, 0.4, 8));
  near(small.max.y - small.min.y, 0.03, 1e-6, "a small head is as it was");
  const round = (r) => { // how far the hose dents inwards between its sides
    const cut = corners(new Kit().tube("a", [[0, 0, 0], [0, 0, 1], [0, 0, 2]], r).bake().a).filter((p) => Math.abs(p.z) < 1e-6);
    return Math.max(...cut.map((p, i) => r - p.clone().add(cut[(i + 1) % cut.length]).multiplyScalar(0.5).length()).filter((d) => d < r / 2));
  };
  assert.ok(round(0.8) < 0.012, `a thick pipe is round: ${round(0.8)}`);
});

// ---------- sound ----------

test("every sound and every music bed can be made", withSound, () => {
  const script = `import sys; sys.path.insert(0, sys.argv[1])
import numpy as np
from synth_audio import SFX, CHORD_PROGRESSIONS, synth_sfx, synth_bgm
for name, clip in [(n, synth_sfx(n)) for n in SFX] + [(n, synth_bgm(n, 2.0)) for n in CHORD_PROGRESSIONS]:
    assert clip.ndim == 2 and clip.shape[1] == 2 and np.isfinite(clip).all() and np.abs(clip).max() > 0.02, name
print(len(SFX), len(CHORD_PROGRESSIONS))`;
  assert.equal(execFileSync(python, ["-c", script, path.dirname(audio("mix.py"))], { encoding: "utf-8" }).trim(), "20 6");
});

/** The samples of a sound file, -32768 to 32767. */
const pcm = (file, channels, rate) => {
  const raw = execFileSync("ffmpeg", ["-v", "error", "-i", file, "-ac", String(channels), "-ar", String(rate), "-f", "s16le", "-"]);
  return new Int16Array(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.length));
};
/** When a sound file first gets loud, in ms. */
const firstSound = (file) => pcm(file, 1, 1000).findIndex((v) => Math.abs(v) > 200);

test("the mix is as long as the film and plays at -14 LUFS", withSound, () => {
  const events = JSON.stringify([{ t: 0.3, sfx: "whoosh" }, { t: 2, sfx: "pop", pan: -0.5 }, { t: 3.6, sfx: "chime" }]);
  const out = path.join(tmp, "film.wav");
  const { status, stderr } = run(python, [audio("mix.py"), "--duration", "4", "--bgm", "bento_warm", "--events-json", events, "--out", out]);
  assert.equal(status, 0, stderr);
  assert.equal(pcm(out, 2, 48000).length, 4 * 48000 * 2);
  const log = run("ffmpeg", ["-hide_banner", "-nostats", "-i", out, "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr;
  const value = (label) => Number(log.match(new RegExp(`${label}:\\s+(-?[\\d.]+) (LUFS|dBFS)(?![^]*${label}:)`))[1]);
  assert.ok(Math.abs(value("I") + 14) < 1, `loudness ${value("I")} LUFS`);
  assert.ok(value("Peak") < -1, `peak ${value("Peak")} dBTP`);
});

/** Calls mix_film once for each set of arguments, in one Python. What stopped it, or null. */
function mixes(calls) {
  const script = `import json, sys; sys.path.insert(0, sys.argv[1])
from mix import mix_film
results = []
for call in json.loads(sys.argv[2]):
    try: mix_film(**call); results.append(None)
    except SystemExit as stop: results.append(str(stop))
print(json.dumps(results))`;
  return JSON.parse(execFileSync(python, ["-c", script, path.dirname(audio("mix.py")), JSON.stringify(calls)], { encoding: "utf-8" }));
}

test("a sound that cannot be played stops the mix", withSound, () => {
  const film = { duration: 2, out_wav: path.join(tmp, "bad.wav"), bgm_style: "none" };
  const [misspelt, unnamed, late, bed] = mixes([
    { ...film, events: [{ t: 0.5, sfx: "wosh" }] },
    { ...film, events: [{ t: 0.5 }] },
    { ...film, events: [{ t: 2.5, sfx: "pop" }] },
    { ...film, bgm_style: "jazz" },
  ]);
  assert.match(misspelt, /^There is no sound effect called "wosh"\. Choose from: whoosh, pop, /);
  assert.match(unnamed, /^The event at 0\.5 s has no "sfx"/);
  assert.match(late, /^The "pop" event at 2\.5 s is outside the film/);
  assert.match(bed, /^There is no music bed called "jazz"/);
});

test("a voice starts at its offset and must end inside the film", withSound, () => {
  const voice = path.join(tmp, "sine.wav");
  execFileSync("ffmpeg", ["-v", "error", "-y", "-f", "lavfi", "-i", "sine=d=1:r=48000", voice]);
  const film = { out_wav: path.join(tmp, "late.wav"), bgm_style: "none", voice_path: voice, voice_offset: 1 };
  assert.deepEqual(mixes([{ ...film, duration: 3 }, { ...film, duration: 1.5 }]), [
    null,
    "The voice ends at 2.0 s, but the film ends at 1.5 s. Shorten the text, start the voice earlier or make the film longer.",
  ]);
  const at = firstSound(film.out_wav);
  assert.ok(at > 950 && at < 1100, `first sound at ${at} ms`);
});

test("a quiet recording is as clear as a loud one", withSound, () => {
  const film = { duration: 3, bgm_style: "minimal_pad", voice_offset: 1 };
  const [loud, quiet, silent] = ["-3", "-36", "-200"].map((db) => {
    const voice_path = path.join(tmp, `voice${db}.wav`);
    execFileSync("ffmpeg", ["-v", "error", "-y", "-f", "lavfi", "-i", "sine=d=1:r=48000", "-af", `volume=${db}dB`, voice_path]);
    return { ...film, voice_path, out_wav: path.join(tmp, `film${db}.wav`) };
  });
  assert.deepEqual(mixes([loud, quiet, silent]), [null, null, "The voice file is silent."]);
  const level = ({ out_wav }, from, to) => {
    const part = pcm(out_wav, 1, 8000).subarray(from * 8000, to * 8000);
    return 10 * Math.log10(part.reduce((sum, v) => sum + v * v, 0) / part.length);
  };
  const above = (mix) => level(mix, 1.2, 1.8) - level(mix, 0.2, 0.8); // voice over music
  assert.ok(Math.abs(above(loud) - above(quiet)) < 1, `${above(loud).toFixed(1)} dB and ${above(quiet).toFixed(1)} dB over the music`);
});

// ---------- voice ----------

test("a film has no voice until an option asks for one", () => {
  const lines = [{ at: 0, text: "One." }];
  assert.equal(planVoice(lines), null);
  assert.equal(planVoice("Read this.", {}), null);
  assert.equal(planVoice(lines, { local: true }).engine, "macos-say");
  assert.equal(planVoice(lines, { online: true }).engine, "edge-tts");
  assert.equal(planVoice(undefined, { file: audio("mix.py") }).engine, "recording");
  for (const [narration, options, message] of [
    [lines, { local: true, online: true }, /Choose one voice/],
    [lines, { file: audio("mix.py"), local: true }, /Choose one voice/],
    [lines, { name: "Yuna" }, /need --voice-file, --local-voice or --online-voice/],
    [undefined, { local: true }, /has none/],
    [lines, { file: path.join(tmp, "none.wav") }, /There is no recording/],
    [lines, { local: true, offset: 1 }, /their own times/],
  ]) {
    assert.throws(() => planVoice(narration, options), message);
  }
});

/** Stand-ins: `say` knows two voices, edge_tts notes each time it is used. Both speak 0.9 s. */
function standIns() {
  const dir = fs.mkdtempSync(path.join(tmp, "voices-"));
  execFileSync("ffmpeg", ["-v", "error", "-y", "-f", "lavfi", "-i", "sine=d=0.9", path.join(dir, "speech.mp3")]);
  fs.writeFileSync(
    path.join(dir, "say"),
    `#!/bin/sh
if [ "$2" = "?" ]; then
  echo "Samantha            en_US    # Hello."
  echo "Yuna                ko_KR    # 안녕하세요."
else ffmpeg -v error -y -i "${dir}/speech.mp3" "$4"; fi
`,
    { mode: 0o755 }
  );
  fs.writeFileSync(path.join(dir, "fails"), "0");
  fs.writeFileSync(
    path.join(dir, "edge_tts.py"),
    `import pathlib, time
time.sleep = lambda seconds: None  # the pause before the second try
here = pathlib.Path(__file__).parent
(here / "imported").touch()
class Communicate:
    def __init__(self, text, **kwargs): self.text = text
    async def stream(self):
        with open(here / "sent", "a", encoding="utf-8") as f: f.write(self.text + "\\n")
        fails = int((here / "fails").read_text())
        if fails:
            (here / "fails").write_text(str(fails - 1))
            raise ConnectionError("connection dropped")
        yield {"type": "audio", "data": (here / "speech.mp3").read_bytes()}
        yield {"type": "WordBoundary", "offset": 1000000, "duration": 7000000, "text": self.text.strip(".")}
`
  );
  return dir;
}

/** `speak` with the stand-ins first in line. */
function speakWith(dir, narration, options, meta = { lang: "en", duration: 4 }) {
  const before = { PATH: process.env.PATH, PYTHONPATH: process.env.PYTHONPATH };
  Object.assign(process.env, { PATH: `${dir}${path.delimiter}${before.PATH}`, PYTHONPATH: dir });
  try {
    return speak(planVoice(narration, options), meta, fs.mkdtempSync(path.join(dir, "out-")));
  } finally {
    process.env.PATH = before.PATH;
    if (before.PYTHONPATH === undefined) delete process.env.PYTHONPATH;
    else process.env.PYTHONPATH = before.PYTHONPATH;
  }
}

const withVoice = { skip: withSound.skip || (process.platform === "win32" && "the stand-in for `say` is a shell script") };

test("the local voice says which voice it was and never touches the online one", withVoice, () => {
  const dir = standIns();
  const voice = speakWith(dir, "안녕하세요. 반갑습니다.", { local: true }, { lang: "ko", duration: 4 });
  assert.deepEqual([voice.engine, voice.voice], ["macos-say", "Yuna"]);
  assert.equal(fs.existsSync(path.join(dir, "imported")), false);
  const srt = fs.readFileSync(voice.srt, "utf-8");
  assert.match(srt, /^1\n00:00:00,330 --> [\d:,]+\n안녕하세요\.\n\n2\n[^\n]+\n반갑습니다\.\n/, "captions include the 0.25 s before the voice");
  assert.throws(() => speakWith(dir, "Bonjour.", { local: true }, { lang: "fr", duration: 4 }), /No local voice for "fr"\. Installed for this language: none/);
  assert.throws(() => speakWith(dir, "Hello.", { local: true, name: "Alex" }), /No local voice called "Alex" for "en"\. Installed for this language: Samantha/);
});

test("each narration line is heard at its own time", withVoice, () => {
  const dir = standIns();
  const voice = speakWith(dir, [{ at: 2.5, text: "Second." }, { at: 0.5, text: "First." }], { online: true });
  assert.equal(voice.engine, "edge-tts");
  assert.equal(fs.readFileSync(path.join(dir, "sent"), "utf-8"), "First.\nSecond.\n");
  assert.match(fs.readFileSync(voice.srt, "utf-8"), /00:00:00,600 --> 00:00:01,300\nFirst\.\n\n2\n00:00:02,600 --> 00:00:03,300\nSecond\.\n/);
  const at = firstSound(voice.wav);
  assert.ok(at > 480 && at < 620, `first sound at ${at} ms`);
});

test("an online voice that fails is tried once more and never replaced", withVoice, () => {
  const dir = standIns();
  fs.writeFileSync(path.join(dir, "fails"), "1");
  assert.equal(speakWith(dir, "Hello.", { online: true }).engine, "edge-tts");
  fs.writeFileSync(path.join(dir, "fails"), "9");
  assert.throws(() => speakWith(dir, "Hello.", { online: true }), /The online voice failed twice\. ConnectionError: connection dropped/);
});

test("narration that does not fit stops the build", withVoice, () => {
  const dir = standIns();
  for (const [lines, message] of [
    [[{ at: 0.5, text: "First." }, { at: 1, text: "Second." }], /the line at 0\.5 s \("First\."\) is 0\.30 s too long, the next line starts at 1 s/],
    [[{ at: 3.5, text: "Third." }], /the line at 3\.5 s \("Third\."\) is 0\.30 s too long, the film ends at 4 s/],
    [[{ at: 9, text: "Late." }], /starts after the film ends at 4 s/],
    [[{ at: 1, text: "One." }, { at: 1, text: "Two." }], /Two narration lines start at 1 s/],
    [[{ text: "No start time." }], /Narration line 1 needs "at"/],
  ]) {
    assert.throws(() => speakWith(dir, lines, { online: true }), message);
  }
});
