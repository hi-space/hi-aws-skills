#!/usr/bin/env node
/**
 * concept-film, explainer-video engine · core/render/stills.mjs
 * Single frames at chosen times, and one contact sheet with all of them. This is how to look at a film while making it.
 */

import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { isDirectCliRun, pythonWith, readCli } from "../env.mjs";
import { launchHeadlessBrowser, openFilm } from "./browser.mjs";
import { IMAGES_PY } from "./readcheck.mjs";

export async function takeStills(film, times, dir) {
  fs.mkdirSync(dir, { recursive: true });
  const shots = [];
  for (const t of times) {
    const file = path.join(dir, `t${t.toFixed(2).padStart(6, "0")}.jpg`);
    await film.seek(t);
    await film.page.screenshot({ type: "jpeg", quality: 90, path: file });
    shots.push({ t, file });
  }
  return shots;
}

if (isDirectCliRun(import.meta.url)) {
  const text = { type: "string" };
  const cli = readCli(
    `Usage: node core/render/stills.mjs <film> [--at 1,2.5,4] [--out out/stills] [--sheet out/sheet.jpg]
  --at <sec,sec,...>   moments to draw; without it, eight spread over the film
  --aspect 16:9|9:16   default 16:9
  --scale <n>          default 0.5 (960x540); use 1 to judge small text
  --sheet <file>       also join the stills into one labelled picture
  --cols <n>           columns in the sheet, default 4`,
    { at: text, sheet: text, out: { ...text, default: "out/stills" }, aspect: { ...text, default: "16:9" }, scale: { ...text, default: "0.5" }, cols: { ...text, default: "4" } }
  );
  try {
    const browser = await launchHeadlessBrowser();
    try {
      const film = await openFilm(browser, { target: cli.target, aspect: cli.aspect, scale: Number(cli.scale) });
      const { duration } = film.meta;
      const times = cli.at ? cli.at.split(",").map(Number) : Array.from({ length: 8 }, (_, i) => Number(((duration * (i + 0.5)) / 8).toFixed(2)));
      const wrong = times.find((t) => !(t >= 0 && t <= duration));
      if (wrong !== undefined) throw new Error(`--at takes seconds from 0 to ${duration}, separated by commas.`);
      const shots = await takeStills(film, times, cli.out);
      const problems = [...film.problems];
      await film.close();
      if (cli.sheet) {
        fs.mkdirSync(path.dirname(path.resolve(cli.sheet)), { recursive: true });
        const cell = cli.aspect === "9:16" ? "270" : "480";
        execFileSync(pythonWith("numpy", "PIL"), [IMAGES_PY, "sheet", cli.sheet, cli.cols, cell, ...shots.flatMap(({ t, file }) => [`${t} s`, file])]);
      }
      console.log(JSON.stringify({ duration, stills: shots.map((s) => s.file), sheet: cli.sheet, problems }, null, 2));
      process.exitCode = problems.length ? 1 : 0;
    } finally {
      await browser.close();
    }
  } catch (e) {
    console.error(e.message);
    process.exitCode = 1;
  }
}
