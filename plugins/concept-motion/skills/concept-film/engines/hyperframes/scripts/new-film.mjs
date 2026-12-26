#!/usr/bin/env node
// Starts a film folder: the starter film (or the example film), the 3D stage, the sound engine, the
// font and the pinned libraries. Everything is written into the new folder, nothing into this skill.
//
//   node engines/hyperframes/scripts/new-film.mjs <dir> [--example] [--no-install]
//
// Exit codes: 0 done, 1 a step failed, 2 wrong arguments or a folder that already has files.
// Node standard library only. The one network step is `npm ci` for gsap and three.
import { spawnSync } from "node:child_process";
import { copyFileSync, cpSync, existsSync, mkdirSync, readdirSync, realpathSync, renameSync, rmSync, statSync } from "node:fs";
import { basename, dirname, join, relative, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";
import { pickNode } from "./hf.mjs";

const engine = realpathSync(join(dirname(fileURLToPath(import.meta.url)), ".."));
const skill = join(engine, "..", ".."); // concept-film: common/ holds what the engines share
const USAGE = `Usage: node scripts/new-film.mjs <dir> [--example] [--no-install]
  --example      start from examples/sim-to-real (40 s) instead of the short starter film
  --no-install   write the files but skip the network step`;
const INSTALL = ["ci", "--ignore-scripts", "--no-audit", "--no-fund"];

function stop(message, code = 2) {
  console.error(`new-film: ${message}`);
  process.exit(code);
}

const args = process.argv.slice(2);
if (args.includes("--help") || args.includes("-h")) {
  console.log(USAGE);
  process.exit(0);
}
const flags = args.filter((arg) => arg.startsWith("-"));
const unknown = flags.find((flag) => flag !== "--no-install" && flag !== "--example");
const folders = args.filter((arg) => !arg.startsWith("-"));
if (unknown) stop(`unknown option ${unknown}\n${USAGE}`);
if (folders.length !== 1) stop(`name one folder for the film\n${USAGE}`);

const film = resolve(folders[0]);
if (existsSync(film)) {
  if (!statSync(film).isDirectory()) stop(`${film} is a file. Name a new or empty folder.`);
  const found = readdirSync(film).filter((name) => name !== ".DS_Store");
  if (found.length > 0)
    stop(`${film} is not empty (${found.slice(0, 3).join(", ")}${found.length > 3 ? ", …" : ""}). Nothing was changed. Name a new or empty folder.`);
}
// The real location of the nearest folder that exists, so a link cannot lead back into this skill.
let nearest = film;
while (!existsSync(nearest)) nearest = dirname(nearest);
const real = join(realpathSync(nearest), relative(nearest, film));
if (real === skill || real.startsWith(skill + sep)) stop("the film folder cannot be inside this skill's folder.");

mkdirSync(film, { recursive: true });
const skip = (source) => !/(^|[\\/])(__pycache__|\.DS_Store|node_modules)$/.test(source);
for (const part of [join("toolkit", "common"), flags.includes("--example") ? join("examples", "sim-to-real") : join("toolkit", "starter")])
  cpSync(join(engine, part), film, { recursive: true, filter: skip });
renameSync(join(film, "gitignore"), join(film, ".gitignore"));
cpSync(join(skill, "common", "fonts"), join(film, "assets", "fonts"), { recursive: true, filter: skip });
cpSync(join(skill, "common", "sfx"), join(film, "sfx"), { recursive: true, filter: skip });
copyFileSync(join(engine, "scripts", "hf.mjs"), join(film, "tools", "hf.mjs"));
console.log(`Film folder: ${film}`);

const libraries = `npm ${INSTALL.join(" ")} && node tools/vendor.mjs`;
if (flags.includes("--no-install")) {
  console.log(`Skipped the libraries. Before the first check, run in the film folder:\n  ${libraries}`);
} else {
  const node = pickNode() ?? process.execPath;
  const bin = dirname(node);
  const npm = [join(bin, "..", "lib", "node_modules", "npm", "bin", "npm-cli.js"), join(bin, "node_modules", "npm", "bin", "npm-cli.js")].find(existsSync);
  const run = (command, list) => spawnSync(command, list, { cwd: film, stdio: "inherit", windowsHide: true });
  const installed = npm ? run(node, [npm, ...INSTALL]) : run("npm", INSTALL);
  if (installed.status !== 0) stop(`npm could not download gsap and three. The files are in place; run this in the film folder:\n  ${libraries}`, 1);
  if (run(node, [join("tools", "vendor.mjs")]).status !== 0) stop("copying the libraries failed; see the line above.", 1);
  // What the page loads is in assets/vendor now. Left in place, this folder also switches off the CLI's check cache.
  rmSync(join(film, "node_modules"), { recursive: true, force: true });
}

const plan = flags.includes("--example") ? "" : "\nSPEC.md holds the plan of the film: fill its rows before you change any code.";
const near = relative(process.cwd(), film) || ".";
const here = near.startsWith("..") ? film : near;
console.log(`${plan}
Next, in the film folder:
  cd ${/^[\w./-]+$/.test(here) ? here : JSON.stringify(here)}
  python3 -m sfx cues.py                      # write the sound to assets/audio/mix.wav
  node tools/hf.mjs check                     # must pass before a render
  node tools/hf.mjs snapshot --at ${flags.includes("--example") ? "9,18,28,38" : "1.2,5.3,9.4"}   # look at the stills it names
  node tools/hf.mjs render --quality draft --variables '{"samples":4}' -o renders/draft.mp4
  node tools/hf.mjs render --quality delivery -o renders/${basename(film).replace(/[^\w.-]+/g, "-") || "film"}.mp4`);
