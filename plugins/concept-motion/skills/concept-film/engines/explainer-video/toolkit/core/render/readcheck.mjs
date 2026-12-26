#!/usr/bin/env node
/**
 * concept-film, explainer-video engine · core/render/readcheck.mjs
 * The layout check. At several moments of the film it looks for text that leaves the frame, text that covers other
 * text, an empty or frozen picture, script and shader errors, missing files, and requests to the internet.
 */

import { execFileSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { isDirectCliRun, pythonWith, readCli } from "../env.mjs";
import { launchHeadlessBrowser, openFilm } from "./browser.mjs";

export const IMAGES_PY = fileURLToPath(new URL("images.py", import.meta.url));

/** Share of the smaller box that the other one covers. */
function overlap(a, b) {
  const w = Math.min(a.x1, b.x1) - Math.max(a.x0, b.x0);
  const h = Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0);
  if (w <= 0 || h <= 0) return 0;
  const area = (r) => Math.max(1, (r.x1 - r.x0) * (r.y1 - r.y0));
  return (w * h) / Math.min(area(a), area(b));
}

export async function checkFilm(film, { samples = 8 } = {}) {
  const python = pythonWith("numpy", "PIL");
  const { duration } = film.meta;
  const issues = new Set();
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "readcheck-"));
  let smallest = null;
  try {
    const shots = [];
    for (let i = 0; i < samples; i++) {
      const t = Number((((i + 0.45) / samples) * duration).toFixed(2));
      const { texts, width, height } = await film.page.evaluate((s) => window.__EXPLAINER_READCHECK__(s), t);
      const edge = 14;
      for (const box of texts) {
        if (box.alpha >= 0.55 && box.size && (!smallest || box.size < smallest.px)) smallest = { px: box.size, text: box.text.slice(0, 32), t };
        if (box.alpha >= 0.45 && (box.x0 < edge || box.x1 > width - edge || box.y0 < edge || box.y1 > height - edge)) {
          issues.add(`t=${t}: "${box.text.slice(0, 32)}" leaves the frame: (${box.x0},${box.y0})-(${box.x1},${box.y1}) in ${width}x${height}`);
        }
      }
      const solid = texts.filter((box) => box.alpha >= 0.55 && box.role !== "stamp");
      solid.forEach((a, n) =>
        solid.slice(n + 1).forEach((b) => {
          const share = overlap(a, b);
          if (share > 0.32) issues.add(`t=${t}: "${a.text.slice(0, 24)}" and "${b.text.slice(0, 24)}" overlap by ${Math.round(share * 100)}%`);
        })
      );
      if (i === 1 || i === Math.floor(samples / 2) || i === samples - 1) {
        shots.push(path.join(dir, `${i}.jpg`));
        await film.page.screenshot({ type: "jpeg", quality: 75, path: shots.at(-1) });
      }
    }
    const { minStd, maxDiff } = JSON.parse(execFileSync(python, [IMAGES_PY, "stats", ...shots], { encoding: "utf-8" }));
    if (minStd < 4.5) issues.add(`A frame is empty or one flat colour (spread ${minStd.toFixed(2)})`);
    if (maxDiff < 1.2) issues.add(`The picture does not move (largest change ${maxDiff.toFixed(2)})`);
    film.problems.forEach((problem) => issues.add(problem));
    return {
      passed: issues.size === 0,
      duration,
      smallestText: smallest,
      minPixelStd: Number(minStd.toFixed(2)),
      maxMotionDiff: Number(maxDiff.toFixed(2)),
      issues: [...issues],
    };
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
}

/** Checks one aspect, or every aspect the film is drawn for. */
export async function runReadcheck({ target, aspect, samples = 8 } = {}) {
  const browser = await launchHeadlessBrowser();
  const report = { target, passed: true, aspects: {} };
  try {
    for (const format of aspect ? [aspect] : ["16:9", "9:16"]) {
      const film = await openFilm(browser, { target, aspect: format, scale: 0.5 }).catch((e) => {
        if (e.otherAspect && !aspect) return null;
        throw e;
      });
      if (!film) continue;
      try {
        report.aspects[format] = await checkFilm(film, { samples });
      } finally {
        await film.close();
      }
      report.passed &&= report.aspects[format].passed;
    }
    return report;
  } finally {
    await browser.close();
  }
}

if (isDirectCliRun(import.meta.url)) {
  const cli = readCli(
    `Usage: node core/render/readcheck.mjs <film> [--aspect 16:9|9:16] [--samples 8]
Checks the layout at several moments, in every aspect the film is drawn for. <film> is a folder, an .html file or a
style name. Exit code 1 means it found a problem.`,
    { aspect: { type: "string" }, samples: { type: "string", default: "8" } }
  );
  runReadcheck({
    target: cli.target,
    aspect: cli.aspect,
    samples: Math.max(2, Number(cli.samples) || 8),
  })
    .then((report) => {
      console.log(JSON.stringify(report, null, 2));
      process.exitCode = report.passed ? 0 : 1;
    })
    .catch((e) => {
      console.error(e.message);
      process.exitCode = 1;
    });
}
