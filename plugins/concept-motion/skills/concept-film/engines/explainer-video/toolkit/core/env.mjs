/**
 * concept-film, explainer-video engine · core/env.mjs
 * Where the film folder is, which local programs are there, and how the command line is read.
 */

import fs from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";

/** The film folder: the one that holds core/, film/, assets/ and node_modules/. */
export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

export function isDirectCliRun(importMetaUrl) {
  if (!process.argv[1]) return false;
  try {
    return fs.realpathSync(fileURLToPath(importMetaUrl)) === fs.realpathSync(process.argv[1]);
  } catch {
    return false;
  }
}

/** Reads the command line. An option that does not exist stops the run instead of being ignored. */
export function readCli(usage, options) {
  let read;
  try {
    read = parseArgs({ options: { help: { type: "boolean", short: "h" }, ...options }, allowPositionals: true });
  } catch (e) {
    console.error(`${e.message}\n\n${usage}`);
    process.exit(2);
  }
  if (read.values.help) {
    console.log(usage);
    process.exit(0);
  }
  if (read.positionals.length !== 1) {
    console.error(usage);
    process.exit(2);
  }
  return { target: read.positionals[0], ...read.values };
}

const PACKAGES = { numpy: "numpy", scipy: "scipy", PIL: "pillow" };
const pythons = new Map();

/** A Python 3 that can import these modules. EXPLAINER_PYTHON names one that is not first on the PATH. */
export function pythonWith(...modules) {
  const key = modules.join(", ");
  if (!pythons.has(key)) {
    const named = process.env.EXPLAINER_PYTHON;
    const candidates = named ? [named] : process.platform === "win32" ? ["python", "python3", "py"] : ["python3", "python"];
    const probe = `import ${["sys", ...modules].join(", ")}; assert sys.version_info >= (3, 9)`;
    pythons.set(key, candidates.find((bin) => spawnSync(bin, ["-c", probe], { stdio: "ignore", windowsHide: true }).status === 0));
  }
  const bin = pythons.get(key);
  if (!bin) {
    const wanted = modules.map((m) => PACKAGES[m] || m);
    throw new Error(
      `This step needs Python 3.9 or later${wanted.length ? ` with ${wanted.join(", ")}` : ""}. ` +
        `Install: python3 -m pip install ${Object.values(PACKAGES).join(" ")}. If another Python has them, set EXPLAINER_PYTHON to it.`
    );
  }
  return bin;
}

/** Stops with a plain message when ffmpeg is missing. */
export function needFfmpeg() {
  if (spawnSync("ffmpeg", ["-version"], { stdio: "ignore" }).status !== 0) {
    throw new Error("ffmpeg was not found. Install it (macOS: brew install ffmpeg, Debian and Ubuntu: apt install ffmpeg).");
  }
}

/** An installed Chrome, Chromium, Brave or Edge, or null. CHROME_PATH names one kept somewhere else. */
export function findChromeExecutable() {
  const { CHROME_PATH, PROGRAMFILES = "C:\\Program Files", "PROGRAMFILES(X86)": x86 = "C:\\Program Files (x86)", LOCALAPPDATA = "" } = process.env;
  if (CHROME_PATH) {
    if (!fs.existsSync(CHROME_PATH)) throw new Error("CHROME_PATH is set, but there is no file at that path.");
    return CHROME_PATH;
  }
  const candidates = {
    darwin: [
      "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
      "/Applications/Chromium.app/Contents/MacOS/Chromium",
      "/Applications/Google Chrome Canary.app/Contents/MacOS/Google Chrome Canary",
      "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
      "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    ],
    linux: ["/usr/bin/google-chrome", "/usr/bin/google-chrome-stable", "/usr/bin/chromium", "/usr/bin/chromium-browser", "/snap/bin/chromium"],
    win32: [
      path.join(PROGRAMFILES, "Google\\Chrome\\Application\\chrome.exe"),
      path.join(x86, "Google\\Chrome\\Application\\chrome.exe"),
      path.join(LOCALAPPDATA, "Google\\Chrome\\Application\\chrome.exe"),
      path.join(PROGRAMFILES, "Microsoft\\Edge\\Application\\msedge.exe"),
    ],
  };
  return (candidates[process.platform] || []).find((c) => fs.existsSync(c)) || null;
}
