#!/usr/bin/env node
/**
 * concept-film, explainer-video engine · core/render/render-video.mjs
 * Draws a film frame by frame in the headless browser and encodes it as H.264, with an optional poster frame and
 * looping preview. Every frame is seeked to by its own time, so a slow computer gives the same film.
 */

import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { once } from "node:events";
import { execFileSync, spawn } from "node:child_process";
import { isDirectCliRun, needFfmpeg, pythonWith, readCli } from "../env.mjs";
import { launchHeadlessBrowser, openFilm } from "./browser.mjs";
import { IMAGES_PY } from "./readcheck.mjs";

// Screenshots are JPEG: full range, BT.601 matrix, sRGB curve. Players expect limited range and the BT.709 matrix, so
// convert, and say so in the file. The curve stays sRGB: the macOS player shows a film tagged with the BT.709 curve
// lighter than it was drawn.
const TO_VIDEO =
  "scale=trunc(iw/2)*2:trunc(ih/2)*2:in_range=full:in_color_matrix=bt601:out_range=tv:out_color_matrix=bt709:flags=bicubic+accurate_rnd+full_chroma_int,format=yuv420p," +
  "setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=iec61966-2-1";

async function encode(film, { out, fps, start, frames, audio }) {
  needFfmpeg();
  fs.mkdirSync(path.dirname(out), { recursive: true });
  const part = `${out}.part.mp4`; // renamed when it is complete, so a stopped render leaves no broken film
  const ffmpeg = spawn(
    "ffmpeg",
    [
      ...["-y", "-v", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", String(fps), "-i", "-"],
      ...(audio ? ["-i", audio, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k"] : []),
      ...["-vf", TO_VIDEO, "-c:v", "libx264", "-preset", "fast", "-crf", "18"],
      ...["-t", String(frames / fps), "-movflags", "+faststart", part],
    ],
    { stdio: ["pipe", "ignore", "pipe"] }
  );
  let log = "";
  ffmpeg.stderr.on("data", (chunk) => (log += chunk));
  ffmpeg.stdin.on("error", () => {}); // `done` reports why ffmpeg stopped reading
  const done = new Promise((resolve, reject) => {
    ffmpeg.on("error", reject);
    ffmpeg.on("close", (code) => (code === 0 ? resolve() : reject(new Error(`ffmpeg stopped with code ${code}: ${log.slice(-600)}`))));
  });
  done.catch(() => {});
  try {
    const began = Date.now();
    for (let f = 0; f < frames; f++) {
      await film.seek(start + f / fps);
      const shot = await film.page.screenshot({ type: "jpeg", quality: 92 });
      if (!ffmpeg.stdin.write(shot)) await Promise.race([once(ffmpeg.stdin, "drain"), done]);
      if (f && f % Math.ceil(frames / 10) === 0) {
        const each = (Date.now() - began) / (f + 1);
        console.error(`frame ${f} of ${frames}, ${Math.round(each)} ms each, about ${Math.round(((frames - f) * each) / 1000)} s left`);
      }
    }
    ffmpeg.stdin.end();
    await done;
    fs.renameSync(part, out);
  } finally {
    ffmpeg.kill();
    fs.rmSync(part, { force: true });
  }
}

export async function renderFilm(film, { out, fps, start = 0, duration, audio, poster, posterTime, posterWidth = 960, webp, webpWidth = 640, webpDuration = 5 } = {}) {
  const rate = Number(fps ?? film.meta.fps ?? 30);
  const length = Number(duration ?? film.meta.duration - start);
  if (!(rate > 0) || !(start >= 0) || !(length > 0)) throw new Error("--fps and --duration must be above 0, and --start inside the film.");
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "film-"));
  try {
    if (poster) {
      const png = path.join(dir, "poster.png");
      await film.seek(posterTime ?? film.meta.duration * 0.4);
      await film.page.screenshot({ type: "png", path: png });
      fs.mkdirSync(path.dirname(path.resolve(poster)), { recursive: true });
      execFileSync(pythonWith("numpy", "PIL"), [IMAGES_PY, "poster", png, poster, String(posterWidth)]);
    }
    if (webp) {
      const shots = [];
      for (let i = 0; i < Math.max(2, Math.round(Math.min(webpDuration, length) * 15)); i++) {
        shots.push(path.join(dir, `${String(i).padStart(4, "0")}.jpg`));
        await film.seek(start + i / 15);
        await film.page.screenshot({ type: "jpeg", quality: 88, path: shots.at(-1) });
      }
      fs.mkdirSync(path.dirname(path.resolve(webp)), { recursive: true });
      execFileSync(pythonWith("numpy", "PIL"), [IMAGES_PY, "loop", webp, "15", String(webpWidth), ...shots]);
    }
    if (out) await encode(film, { out: path.resolve(out), fps: rate, start, frames: Math.max(1, Math.round(length * rate)), audio: audio && path.resolve(audio) });
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
}

if (isDirectCliRun(import.meta.url)) {
  const text = { type: "string" };
  const cli = readCli(
    `Usage: node core/render/render-video.mjs <film> [--out film.mp4] [--poster poster.webp] [--webp loop.webp] [options]
Pictures only. For the finished film with sound use core/build-film.mjs.
  --aspect 16:9|9:16                 default 16:9
  --fps <n>                          default: the film's own, or 30
  --scale <n>                        0.5 draws 960x540
  --start <sec> --duration <sec>     only a part of the film
  --audio <file>                     sound to put under the picture
  --poster-time <sec>                which frame becomes the poster (.webp, .jpg or .png)
  --webp-width <px> --webp-dur <sec> size and length of the looping preview, default 640 and 5`,
    {
      ...{ out: text, poster: text, webp: text, audio: text, fps: text, start: text, duration: text },
      ...{ aspect: { ...text, default: "16:9" }, scale: { ...text, default: "1" } },
      ...{ "poster-time": text, "webp-width": text, "webp-dur": text },
    }
  );
  const number = (v) => (v === undefined ? undefined : Number(v));
  try {
    if (!cli.out && !cli.poster && !cli.webp) throw new Error("Nothing to write: give --out, --poster or --webp.");
    const browser = await launchHeadlessBrowser();
    try {
      const film = await openFilm(browser, { target: cli.target, aspect: cli.aspect, scale: Number(cli.scale) });
      await renderFilm(film, {
        ...{ out: cli.out, poster: cli.poster, webp: cli.webp, audio: cli.audio, fps: number(cli.fps) },
        ...{ start: number(cli.start), duration: number(cli.duration), posterTime: number(cli["poster-time"]) },
        ...{ webpWidth: number(cli["webp-width"]), webpDuration: number(cli["webp-dur"]) },
      });
      await film.close();
      console.log(JSON.stringify({ ok: true, id: film.meta.id, aspect: cli.aspect, out: cli.out, poster: cli.poster, webp: cli.webp }));
    } finally {
      await browser.close();
    }
  } catch (e) {
    console.error(e.message);
    process.exitCode = 1;
  }
}
