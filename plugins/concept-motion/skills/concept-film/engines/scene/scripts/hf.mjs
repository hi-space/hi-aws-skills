#!/usr/bin/env node
// Runs one pinned HyperFrames release through npx, in the film folder:
//
//   node tools/hf.mjs <command> [arguments]
//
// `check` draws 4 exposures per frame instead of the film's own number, which is many times faster without a GPU and
// measures the same words. `--exposures final` checks the film as it is; `check` and `snapshot` take any number.
//
// Usage data, update checks and skill checks are switched off, and only the commands below run.
// Anything that uploads, signs in, sends feedback, talks to an outside service or starts a preview
// server is refused here, before npx is started. Node standard library only.
import { spawnSync } from "node:child_process";
import { copyFileSync, existsSync, linkSync, lstatSync, mkdirSync, readFileSync, readdirSync, realpathSync, renameSync, rmSync, utimesSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { delimiter, dirname, isAbsolute, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

export const CLI = "hyperframes@0.10.70";
export const MIN_NODE = [22, 19, 0];

export const ALLOWED = {
  check: "lint, layout, motion, contrast and audio checks in one browser pass",
  lint: "static checks only, no browser",
  snapshot: "still pictures at chosen times",
  render: "write the video file",
  audio: "measure the sound of a file or of the film",
  keyframes: "list keyframes, or draw one element's motion path",
  timeline: "what plays when",
  compositions: "list the scene files",
  info: "project summary",
  doctor: "check Node, FFmpeg, Chrome and memory",
  browser: "'ensure' downloads the pinned Chrome, 'path' prints where it is",
  tag: "correct the colour entry of an mp4 that a render with --background has written",
};

const SENDS = "it sends the film or data about it to an outside service";
const SERVER = "it starts a server or opens another app; look at stills and the rendered file instead";
const FETCHES = "it downloads content this skill does not use";
const HOME = "it changes the HyperFrames installation, not the film";
export const REFUSED = {
  publish: SENDS, share: SENDS, cloud: SENDS, lambda: SENDS, cloudrun: SENDS, auth: SENDS, billing: SENDS,
  feedback: SENDS, events: SENDS, telemetry: SENDS, usage: SENDS, tts: SENDS, transcribe: SENDS, models: SENDS,
  preview: SERVER, play: SERVER, present: SERVER, open: SERVER, "catch-up": SERVER,
  add: FETCHES, catalog: FETCHES, capture: FETCHES, figma: FETCHES, "media-use": FETCHES, templates: FETCHES,
  "remove-background": FETCHES, init: "use scripts/new-film.mjs to start a film",
  skills: HOME, upgrade: HOME, update: HOME,
};

// Flags of an allowed command that would leave this computer or reach outside the film folder.
export const REFUSED_FLAGS = {
  snapshot: { describe: "it uploads the frames to an AI service" },
  audio: { quality: "'best' uploads the sound", read: "it uploads the sound", provider: "it can pick an outside service" },
  render: { docker: "it builds and downloads a container", includeoutsidefiles: "it runs scripts from outside the film folder" },
  browser: { force: "it deletes the Chrome other films use" },
};

const SETTINGS = {
  HYPERFRAMES_NO_TELEMETRY: "1",
  DO_NOT_TRACK: "1",
  HYPERFRAMES_NO_UPDATE_CHECK: "1",
  HYPERFRAMES_NO_AUTO_INSTALL: "1",
  HYPERFRAMES_SKIP_SKILLS: "1",
  // No process stays behind after a command, and none looks for a running preview.
  HYPERFRAMES_NO_WARM_CHECK: "1",
  HYPERFRAMES_NO_PREVIEW_DISCOVERY: "1",
  npm_config_audit: "false",
  npm_config_fund: "false",
  npm_config_update_notifier: "false",
};
// The CLI reads these to reach paid services. It never needs them here.
const KEYS = /^(HEYGEN|HYPERFRAMES|ELEVENLABS|OPENROUTER|GEMINI|GOOGLE)_API_KEY$|^FIGMA_TOKEN$/;

const parts = (version) => version.replace(/^v/, "").split(".").map(Number);
const compare = (a, b) => a[0] - b[0] || a[1] - b[1] || a[2] - b[2];
const newEnough = (version) => /^v?\d+\.\d+\.\d+$/.test(version) && compare(parts(version), MIN_NODE) >= 0;

/** The current Node when it is new enough, else the newest suitable one nvm has, else null. */
export function pickNode({
  version = process.versions.node,
  node = process.execPath,
  nvm = join(process.env.NVM_DIR || join(homedir(), ".nvm"), "versions", "node"),
} = {}) {
  if (newEnough(version)) return node;
  let installed = [];
  try {
    installed = readdirSync(nvm);
  } catch {
    // nvm is not installed here
  }
  return (
    installed
      .filter(newEnough)
      .sort((a, b) => compare(parts(b), parts(a)))
      .map((name) => join(nvm, name, "bin", "node"))
      .find(existsSync) ?? null
  );
}

/** Why this command line is not run, or null when it is fine. */
export function refusal(args) {
  const [command, ...rest] = args;
  const list = `Allowed: ${Object.keys(ALLOWED).join(", ")}.`;
  if (Object.hasOwn(REFUSED, command)) return `'${command}' is switched off: ${REFUSED[command]}. ${list}`;
  if (!Object.hasOwn(ALLOWED, command)) return `'${command}' is not a command of this skill. ${list}`;
  const blocked = REFUSED_FLAGS[command] ?? {};
  for (const arg of rest) {
    if (!arg.startsWith("--")) continue;
    const flag = arg.slice(2).split("=")[0].replaceAll("-", "").toLowerCase();
    if (Object.hasOwn(blocked, flag)) return `'${command} ${arg.split("=")[0]}' is switched off: ${blocked[flag]}.`;
  }
  const action = rest.find((arg) => !arg.startsWith("-"));
  if (command === "browser" && action !== undefined && action !== "ensure" && action !== "path")
    return `'browser ${action}' is switched off: only 'browser ensure' and 'browser path' are used here.`;
  return null;
}

const CHECK_EXPOSURES = 4;
// The declaration of the variable in index.html, up to the number; its quotes may be written as &quot;.
const SAMPLES = /((?:"|&quot;)id(?:"|&quot;)\s*:\s*(?:"|&quot;)samples(?:"|&quot;)[^{}]*?(?:"|&quot;)default(?:"|&quot;)\s*:\s*)(\d+)/;
const OUTPUT = /^(\.hyperframes|node_modules|renders|__pycache__|\.git)$/;

const look = (path) => lstatSync(path, { throwIfNoEntry: false });

/** Is there a link among the files a copy would hold? It could lead out of the film, or in a circle. */
function hasLink(folder) {
  return readdirSync(folder, { withFileTypes: true }).some(
    (entry) => !OUTPUT.test(entry.name) && (entry.isSymbolicLink() || (entry.isDirectory() && hasLink(join(folder, entry.name)))),
  );
}

/** Makes a real folder of `path`. A link or a file in its place is removed; what a link points to is not touched. */
function realFolder(path) {
  if (look(path) && !look(path).isDirectory()) rmSync(path);
  mkdirSync(path, { recursive: true });
}

/** Makes `to` hold what `from` holds. Files are hard links, so this costs no space; what is already the same is left alone. */
function mirror(from, to, keep = []) {
  realFolder(to);
  const names = readdirSync(from).filter((name) => !OUTPUT.test(name) && !keep.includes(name));
  for (const old of readdirSync(to)) if (old !== ".hyperframes" && !keep.includes(old) && !names.includes(old)) rmSync(join(to, old), { recursive: true });
  for (const name of names) {
    const [source, target] = [join(from, name), join(to, name)];
    const now = lstatSync(source);
    const there = look(target);
    if (now.isDirectory()) {
      mirror(source, target);
      continue;
    }
    if (there?.isFile() && (there.ino === now.ino && there.dev === now.dev || there.size === now.size && Math.abs(there.mtimeMs - now.mtimeMs) < 2)) continue;
    rmSync(target, { recursive: true, force: true });
    try {
      linkSync(source, target);
    } catch {
      copyFileSync(source, target); // a disk without hard links
      utimesSync(target, now.atime, now.mtime);
    }
  }
}

/**
 * Takes `--exposures` out of a command line. `check` and `snapshot` of the CLI always use the number in index.html, so
 * for another one they get a copy of the film in .hyperframes/light that differs in this number alone.
 */
export function withExposures(args, cwd = process.cwd()) {
  const at = args.findIndex((arg) => /^--exposures(=|$)/.test(arg));
  const asked = at < 0 ? null : args[at].includes("=") ? args[at].slice(args[at].indexOf("=") + 1) : (args[at + 1] ?? "");
  const rest = at < 0 ? args : args.toSpliced(at, args[at].includes("=") ? 1 : 2);
  const [command, ...options] = rest;
  if (asked !== null && command !== "check" && command !== "snapshot")
    return { error: `'${command}' has no --exposures. For a render write --variables '{"samples":4}'.` };
  if (asked !== null && asked !== "final" && !(/^\d+$/.test(asked) && Number(asked) >= 1 && Number(asked) <= 128))
    return { error: "--exposures takes a number from 1 to 128, or final for the number the film is rendered with." };
  if (asked === "final" || (asked === null && command !== "check") || options.includes("--help")) return { args: rest };

  const named = options.findIndex((arg) => !arg.startsWith("-") && existsSync(join(resolve(cwd, arg), "index.html")));
  const film = named < 0 ? cwd : resolve(cwd, options[named]);
  const page = existsSync(join(film, "index.html")) ? readFileSync(join(film, "index.html"), "utf8") : "";
  const own = Number(page.match(SAMPLES)?.[2]);
  const wanted = asked === null ? CHECK_EXPOSURES : Number(asked);
  if (!own || own === wanted || (asked === null && own < wanted)) return { args: rest }; // no such variable, or nothing to gain
  if (hasLink(film) || look(join(film, ".hyperframes"))?.isSymbolicLink()) return { args: rest, note: `the film folder has links in it, so it is checked as it is, with ${own} exposures per frame.` };
  const light = join(film, ".hyperframes", "light");
  realFolder(join(film, ".hyperframes"));
  mirror(film, light, ["index.html"]);
  const changed = page.replace(SAMPLES, `$1${wanted}`);
  const target = join(light, "index.html");
  if (!look(target)?.isFile() || readFileSync(target, "utf8") !== changed) {
    rmSync(target, { recursive: true, force: true });
    writeFileSync(target, changed, { flag: "wx" });
  }
  if (named >= 0) options.splice(named, 1);
  return {
    args: [command, light, ...options],
    note: `${command} with ${wanted} exposures per frame, the film has ${own}. Same words, places and times, rougher shadows and edges. ` +
      `As the film is rendered: --exposures final`,
  };
}

/** The process to start. npx runs in the home folder, so no file of the film can choose the CLI. */
export function invocation(args, { node, cwd = process.cwd(), env = process.env, home = homedir() }) {
  const bin = dirname(node);
  const kept = Object.entries(env).filter(([name]) => !/^npm_config_/i.test(name) && !KEYS.test(name));
  const path = (env.PATH ?? env.Path ?? "").split(delimiter).filter((folder) => isAbsolute(folder));
  const npx = [
    join(bin, "..", "lib", "node_modules", "npm", "bin", "npx-cli.js"),
    join(bin, "node_modules", "npm", "bin", "npx-cli.js"),
  ].find(existsSync);
  const cli = ["--yes", "--prefer-offline", CLI, ...args];
  return {
    command: npx ? node : "npx",
    args: npx ? [npx, ...cli] : cli,
    cwd: home,
    env: { ...Object.fromEntries(kept), ...SETTINGS, PATH: [bin, ...path].join(delimiter), HYPERFRAMES_PLUGIN_CWD: cwd },
  };
}

/** The mp4 a finished `render` has written, or null: another format, no -o, or a render that goes on in the background. */
function filmOf(args) {
  if (args[0] !== "render" || args.includes("--background")) return null;
  const at = args.findIndex((arg) => /^(-o|--output)(=|$)/.test(arg));
  const file = at < 0 ? null : args[at].includes("=") ? args[at].slice(args[at].indexOf("=") + 1) : args[at + 1];
  return file && /\.mp4$/i.test(file) && existsSync(file) ? file : null;
}

/**
 * HyperFrames keeps the sRGB curve of the pictures but writes "BT.709 curve" into the file, and the macOS player then
 * shows the film lighter than it was drawn. This corrects the entry. Picture and sound are copied, not encoded again.
 */
function tagCurve(file) {
  const about = ["-v", "error", "-select_streams", "v:0", "-show_entries", "stream=codec_name,color_transfer", "-of", "csv=p=0"];
  if (spawnSync("ffprobe", [...about, file], { encoding: "utf8" }).stdout?.trim() !== "h264,bt709") return true; // HDR, or right already
  const part = `${file}.part.mp4`;
  const tag = ["-bsf:v", "h264_metadata=transfer_characteristics=13", "-color_trc", "iec61966-2-1"];
  const done = spawnSync("ffmpeg", ["-nostdin", "-v", "error", "-y", "-i", file, "-map", "0", "-c", "copy", ...tag, "-movflags", "+faststart", part], { encoding: "utf8" });
  if (done.status === 0) {
    renameSync(part, file);
    return true;
  }
  rmSync(part, { force: true });
  console.error(`hf: the film is complete, but its colour tag could not be corrected: ${done.stderr || done.error?.message}`);
  return false;
}

function usage() {
  const rows = Object.entries(ALLOWED).map(([name, what]) => `  ${name.padEnd(13)} ${what}`);
  return [`Usage: node tools/hf.mjs <command> [arguments]   (${CLI})`, "", ...rows, "", "Add --help to a command for its flags. `check` and `snapshot` also take --exposures <number|final>."].join("\n");
}

export function main(args = process.argv.slice(2)) {
  if (args.length === 0 || args[0] === "--help" || args[0] === "-h") {
    console.log(usage());
    return args.length === 0 ? 2 : 0;
  }
  const reason = refusal(args);
  if (reason) {
    console.error(`hf: ${reason}`);
    return 2;
  }
  if (args[0] === "tag") { // done here, the CLI has no such command
    if (args.length !== 2 || !existsSync(args[1])) {
      console.error("hf: tag needs one mp4 that exists");
      return 2;
    }
    return tagCurve(args[1]) ? 0 : 1;
  }
  const node = pickNode();
  if (!node) {
    console.error(
      `hf: HyperFrames needs Node ${MIN_NODE.join(".")} or newer; this is ${process.versions.node}, and nvm has no newer one.\n` +
        "    Install one, for example: nvm install 22",
    );
    return 1;
  }
  const light = withExposures(args);
  if (light.error) {
    console.error(`hf: ${light.error}`);
    return 2;
  }
  if (light.note) console.error(`hf: ${light.note}`);
  const run = invocation(light.args, { node });
  const result = spawnSync(run.command, run.args, { cwd: run.cwd, env: run.env, stdio: "inherit", windowsHide: true });
  if (result.error) {
    console.error(`hf: could not start npx: ${result.error.message}`);
    return 1;
  }
  const film = result.status === 0 ? filmOf(args) : null;
  if (film) tagCurve(film);
  return result.status ?? 1;
}

const isMain = () => {
  try {
    return realpathSync(process.argv[1]) === realpathSync(fileURLToPath(import.meta.url));
  } catch {
    return false;
  }
};
if (isMain()) process.exitCode = main();
