#!/usr/bin/env node
/**
 * Creates a film folder with everything a film needs: the engine, the style demos, the Korean font, a first film and
 * the pinned packages. The skill folder itself is never written to.
 *
 *   node <skill>/engines/explainer-video/scripts/new-film.mjs <dir> [--from starter|<example>] [--no-install]
 */

import { spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";
import { findChromeExecutable, needFfmpeg, pythonWith } from "../toolkit/core/env.mjs";

const ENGINE = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const COMMON = path.resolve(ENGINE, "../../common"); // what the engines of concept-film share
const EXAMPLES = fs.readdirSync(path.join(ENGINE, "examples")).filter((d) => fs.existsSync(path.join(ENGINE, "examples", d, "index.html")));
const USAGE = `Usage: node new-film.mjs <dir> [--from ${["starter", ...EXAMPLES].join("|")}] [--no-install]
<dir> is a new or empty folder. --from chooses the film to start from. --no-install leaves out the packages.`;

function fail(message) {
  console.error(message);
  process.exit(2);
}

let args;
try {
  args = parseArgs({
    options: { from: { type: "string", default: "starter" }, "no-install": { type: "boolean", default: false }, help: { type: "boolean", short: "h" } },
    allowPositionals: true,
  });
} catch (e) {
  fail(`${e.message}\n\n${USAGE}`);
}
const { from, help, "no-install": noInstall } = args.values;
if (help) {
  console.log(USAGE);
  process.exit(0);
}
if (args.positionals.length !== 1) fail(USAGE);
if (from !== "starter" && !EXAMPLES.includes(from)) fail(`There is no example "${from}". Choose from: starter, ${EXAMPLES.join(", ")}`);

const dir = path.resolve(args.positionals[0]);
if (fs.existsSync(dir) && (!fs.statSync(dir).isDirectory() || fs.readdirSync(dir).length)) {
  fail(`${dir} already exists and is not an empty folder. Give a new or empty folder.`);
}

// Leftovers from running the toolkit in place never travel into a film.
const GENERATED = new Set(["node_modules", "out", "__pycache__", ".DS_Store"]);
const copy = (src, dest) =>
  fs.cpSync(path.join(ENGINE, src), path.join(dir, dest), { recursive: true, filter: (file) => !GENERATED.has(path.basename(file)) });
copy("toolkit", ".");
copy(path.relative(ENGINE, path.join(COMMON, "fonts")), "assets/fonts");
if (from !== "starter") {
  fs.rmSync(path.join(dir, "film"), { recursive: true });
  copy(path.join("examples", from), "film");
}
console.log(`${dir}
  film/     the film to change into yours (a copy of ${from === "starter" ? "the starter" : `the example "${from}"`})
  styles/   demos of single techniques; read them and borrow from them
  core/     the engine`);

if (!noInstall) {
  const npm = spawnSync("npm", ["ci", "--no-audit", "--no-fund"], { cwd: dir, stdio: "inherit", shell: process.platform === "win32" });
  if (npm.status !== 0) {
    console.error('\n"npm ci" failed. The folder is ready; run "npm ci" in it once the cause is fixed.');
    process.exit(1);
  }
}

console.log(`
Next, inside that folder:${noInstall ? "\n  npm ci" : ""}
  node core/render/stills.mjs film --sheet out/sheet.jpg    look at eight moments
  node core/render/readcheck.mjs film                       check the text in every format
  node core/build-film.mjs film --out out/film.mp4          make the film with sound`);

const missing = [];
for (const check of [() => needFfmpeg(), () => pythonWith("numpy", "scipy", "PIL")]) {
  try {
    check();
  } catch (e) {
    missing.push(e.message);
  }
}
if (!findChromeExecutable()) {
  missing.push('No Chrome, Chromium, Brave or Edge was found. Install one, set CHROME_PATH, or run "npx playwright-core install chromium" in the film folder.');
}
if (missing.length) console.log(`\nStill missing on this computer:\n  ${missing.join("\n  ")}`);
