#!/usr/bin/env node
/**
 * concept-film, explainer-video engine · core/build-film.mjs
 * Makes the finished film: checks the layout, mixes the sound, adds a voice when one is asked for, draws every frame
 * and writes the .mp4. The film page supplies the length, the sound events, the music bed and the narration.
 */

import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { planVoice, runPython, speak } from "./audio/voice.mjs";
import { isDirectCliRun, needFfmpeg, readCli } from "./env.mjs";
import { launchHeadlessBrowser, openFilm } from "./render/browser.mjs";
import { checkFilm } from "./render/readcheck.mjs";
import { renderFilm } from "./render/render-video.mjs";

export async function buildFilm({ target, out, aspect = "16:9", fps, scale = 1, bgm, bgmGain, voice: voiceOptions = {}, webp, poster, posterTime, skipQa = false }) {
  if (!/\.mp4$/i.test(out || "")) throw new Error("Give the film to write: --out film.mp4");
  needFfmpeg();
  const browser = await launchHeadlessBrowser();
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "build-film-"));
  try {
    const film = await openFilm(browser, { target, aspect, scale });
    const { meta } = film;
    const plan = planVoice(meta.narration, voiceOptions);

    if (!skipQa) {
      const { issues } = await checkFilm(film, { samples: 6 });
      if (issues.length) throw new Error(`The layout check found problems in ${aspect}:\n  ${issues.join("\n  ")}`);
    }

    const voice = plan && speak(plan, meta, dir);
    const [mix, events] = [path.join(dir, "mix.wav"), path.join(dir, "events.json")];
    fs.writeFileSync(events, JSON.stringify(meta.events));
    const level = bgmGain ?? meta.bgmGain;
    const sound = runPython(["numpy", "scipy"], "mix.py", [
      ...["--duration", String(meta.duration), "--bgm", bgm || meta.bgm || "editorial_pulse", "--events-json", events, "--out", mix],
      ...(level === undefined || level === null ? [] : ["--bgm-gain", String(level)]),
      ...(voice ? ["--voice", voice.wav, "--voice-offset", String(plan.offset)] : []),
    ]);

    await renderFilm(film, { out, fps, audio: mix, webp, poster, posterTime });
    await film.close();

    const captions = voice?.srt ? out.replace(/\.mp4$/i, ".srt") : null;
    if (captions) fs.copyFileSync(voice.srt, captions);
    return {
      ok: true,
      id: meta.id,
      duration: meta.duration,
      aspect,
      bgm: sound.bgm,
      bgmGain: sound.bgmGain,
      sounds: sound.sfxCount,
      voice: voice && { engine: voice.engine, name: voice.voice },
      out,
      captions,
      webp,
      poster,
    };
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
    await browser.close();
  }
}

if (isDirectCliRun(import.meta.url)) {
  const text = { type: "string" };
  const flag = { type: "boolean", default: false };
  const cli = readCli(
    `Usage: node core/build-film.mjs <film> --out film.mp4 [options]
<film> is a folder with an index.html, an .html file, or the name of a folder in styles/.

  --aspect 16:9|9:16      default 16:9
  --fps <n>               default: the film's own, or 30
  --scale <n>             0.5 draws 960x540, for a quick look
  --bgm <name|none>       music bed: editorial_pulse, minimal_pad, cyber_grid, docu_drone, bento_warm, finance_drive
  --bgm-gain <n>          how loud it is under the effects, 0.28 when neither this nor the page says it
  --poster <file>         also write one frame (.webp, .jpg or .png); --poster-time <sec> chooses it
  --webp <file>           also write a short looping preview
  --skip-qa               do not check the layout first

Voice. A film has none unless you choose one of these:
  --voice-file <audio>    a recording
  --local-voice           the macOS voice reads the page's narration; nothing leaves the computer
  --online-voice          a neural voice reads it. This sends the narration text to Microsoft's speech service, so
                          use it only after the user has agreed to that. Needs: python3 -m pip install edge-tts
  --voice-name <name>     which voice, for --local-voice and --online-voice
  --voice-offset <sec>    when the voice starts: 0 for a recording, 0.25 for one narration text`,
    {
      ...{ out: text, fps: text, bgm: text, "bgm-gain": text, webp: text, poster: text, "poster-time": text, "skip-qa": flag },
      ...{ aspect: { ...text, default: "16:9" }, scale: { ...text, default: "1" } },
      ...{ "voice-file": text, "local-voice": flag, "online-voice": flag, "voice-name": text, "voice-offset": text },
    }
  );
  const number = (v) => (v === undefined ? undefined : Number(v));
  buildFilm({
    ...{ target: cli.target, out: cli.out, aspect: cli.aspect, fps: number(cli.fps), scale: number(cli.scale), bgm: cli.bgm, bgmGain: number(cli["bgm-gain"]) },
    ...{ webp: cli.webp, poster: cli.poster, posterTime: number(cli["poster-time"]), skipQa: cli["skip-qa"] },
    voice: { file: cli["voice-file"], local: cli["local-voice"], online: cli["online-voice"], name: cli["voice-name"], offset: number(cli["voice-offset"]) },
  })
    .then((result) => console.log(JSON.stringify(result, null, 2)))
    .catch((e) => {
      console.error(`The film was not made. ${e.message}`);
      process.exitCode = 1;
    });
}
