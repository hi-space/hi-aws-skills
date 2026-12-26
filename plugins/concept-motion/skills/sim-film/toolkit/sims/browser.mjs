// Finds a Chromium to drive. Order: $CHROMIUM, the build this Playwright version
// installed, another Playwright build already on the computer, a system browser.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {chromium} from 'playwright';

const NAMES = ['chrome-headless-shell', 'headless_shell', 'Google Chrome for Testing', 'Chromium', 'chrome', 'chrome-headless-shell.exe', 'chrome.exe'];
const SYSTEM = ['/usr/bin/chromium', '/usr/bin/chromium-browser', '/usr/bin/google-chrome', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'];

const cacheDir = () => {
  if (process.env.PLAYWRIGHT_BROWSERS_PATH) return process.env.PLAYWRIGHT_BROWSERS_PATH;
  if (process.platform === 'darwin') return path.join(os.homedir(), 'Library/Caches/ms-playwright');
  if (process.platform === 'win32') return path.join(process.env.LOCALAPPDATA ?? os.homedir(), 'ms-playwright');
  return path.join(os.homedir(), '.cache/ms-playwright');
};

const find = (dir, depth = 5) => {
  const entries = fs.readdirSync(dir, {withFileTypes: true});
  const hit = NAMES.find((n) => entries.some((e) => e.isFile() && e.name === n));
  if (hit) return path.join(dir, hit);
  if (!depth) return null;
  for (const e of entries) {
    const deeper = e.isDirectory() && find(path.join(dir, e.name), depth - 1);
    if (deeper) return deeper;
  }
  return null;
};

/** Path for Playwright's `executablePath`; undefined lets Playwright use its own build or explain how to install it. */
export const chromiumPath = () => {
  if (process.env.CHROMIUM) return process.env.CHROMIUM;
  if (fs.existsSync(chromium.executablePath())) return undefined;
  const cache = cacheDir();
  const builds = fs.existsSync(cache) ? fs.readdirSync(cache).filter((d) => /^chromium(_headless_shell)?-\d+$/.test(d)) : [];
  const rank = (d) => Number(d.split('-').at(-1)) * 2 + (d.includes('headless') ? 1 : 0);
  for (const d of builds.sort((a, b) => rank(b) - rank(a))) {
    const exe = find(path.join(cache, d));
    if (exe) return exe;
  }
  return SYSTEM.find((p) => fs.existsSync(p));
};
