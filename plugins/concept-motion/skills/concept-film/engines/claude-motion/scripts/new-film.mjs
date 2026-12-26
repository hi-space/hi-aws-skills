#!/usr/bin/env node
// Creates a film folder with everything a film needs: the capture toolkit, the
// Korean font, an empty stage (or an example, on request) and pinned packages.
// The skill folder itself is never written to.
//
//   node <skill>/engines/claude-motion/scripts/new-film.mjs <dir> [--from starter|<example>] [--name film]
//        [--remotion] [--no-install]
import {spawnSync} from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const ENGINE = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const COMMON = path.resolve(ENGINE, '../../common'); // what the engines of concept-film share
const EXAMPLES = fs.readdirSync(path.join(ENGINE, 'examples')).filter((d) => fs.existsSync(path.join(ENGINE, 'examples', d, 'main.js')));
const argv = process.argv.slice(2);
const flag = (k) => {
  const i = argv.indexOf(`--${k}`);
  if (i === -1) return false;
  argv.splice(i, 1);
  return true;
};
const opt = (k, d) => {
  const i = argv.indexOf(`--${k}`);
  return i === -1 ? d : argv.splice(i, 2)[1];
};
const fail = (message) => {
  console.error(message);
  process.exit(2);
};

const from = opt('from', 'starter');
const STARTS = ['starter', ...EXAMPLES];
const name = opt('name', 'film');
const remotion = flag('remotion');
const install = !flag('no-install');
const usage = `usage: new-film.mjs <dir> [--from ${STARTS.join('|')}] [--name film] [--remotion] [--no-install]`;
if (argv.length !== 1 || argv[0].startsWith('-')) fail(usage);
if (!STARTS.includes(from)) fail(`Nothing to start from called "${from}". Choose one of: ${STARTS.join(', ')}`);
if (!/^[a-z0-9][a-z0-9-]*$/.test(name) || name === 'kit' || name === 'dist') fail('--name takes lowercase letters, digits and hyphens, and not "kit" or "dist".');

const dir = path.resolve(argv[0]);
if (fs.existsSync(dir) && fs.readdirSync(dir).length) fail(`${dir} already has files in it. Give an empty or new folder.`);

// Leftovers from running the toolkit in place never travel into a film.
const GENERATED = new Set(['node_modules', '__pycache__', 'out', 'dist', '.remotion', '.DS_Store']);
const copy = (src, dest) => fs.cpSync(src, dest, {recursive: true, filter: (f) => !GENERATED.has(path.basename(f))});
fs.mkdirSync(dir, {recursive: true});
copy(path.join(ENGINE, 'toolkit'), dir);
copy(path.join(COMMON, 'sfx'), path.join(dir, 'sfx'));
if (remotion) copy(path.join(ENGINE, 'toolkit-remotion'), dir);
copy(path.join(COMMON, 'fonts'), path.join(dir, 'sims/kit/fonts'));
copy(from === 'starter' ? path.join(ENGINE, 'starter') : path.join(ENGINE, 'examples', from), path.join(dir, 'sims', name));
console.log(`${dir}\n  sims/${name}/  ${from === 'starter' ? 'an empty stage and a plan to fill in: write plan.md first' : `a copy of the "${from}" example, for studying or changing that film`}`);

if (install) {
  const npm = spawnSync('npm', ['ci', '--no-audit', '--no-fund'], {cwd: dir, stdio: 'inherit', shell: process.platform === 'win32'});
  if (npm.status !== 0) fail('npm ci failed. The folder is ready; run "npm ci" in it once the cause is fixed.');
}
const cues = ['cues.py', 'sound.py'].find((f) => fs.existsSync(path.join(dir, 'sims', name, f)));
console.log(`
Next, inside ${dir}:
  ${install ? '' : 'npm ci\n  '}node sims/build.mjs ${name}
  node sims/capture.mjs ${name} --stills 0,3,6,9 --cols 2 --out out/sims/${name}-review.png
${cues === 'cues.py' ? `  python3 -m sfx sims/${name}/cues.py\n` : cues ? `  python3 sims/${name}/${cues}\n` : ''}\
Capture needs a Chromium: run "npx playwright install chromium" once, or set CHROMIUM to one you have.`);
