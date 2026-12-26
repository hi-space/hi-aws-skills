#!/usr/bin/env node
// Contact sheets for the visual review loop.
//
//   node scripts/sheet.mjs                     every beat in timeline.json, settled (+0.3s)
//   node scripts/sheet.mjs 2.3 4.5 6.9         exact timestamps
//   node scripts/sheet.mjs --every 1           one frame per second
//   node scripts/sheet.mjs --from 3 --to 5 --every 0.2   scrub a transition
//
// Options: --video out/film.mp4 (default: the newest mp4 in out/ or out/sims/)
//          --timeline timeline.json  --offset 0.3  --cols 4  --rows 2  --size 540  --name beats
import {execFileSync} from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const argv = process.argv.slice(2);
const opt = (name, fallback) => {
  const i = argv.indexOf(`--${name}`);
  if (i === -1) return fallback;
  const v = argv[i + 1];
  argv.splice(i, 2);
  return v;
};

const newest = ['out', 'out/sims']
  .map((d) => path.join(ROOT, d))
  .filter((d) => fs.existsSync(d))
  .flatMap((d) => fs.readdirSync(d).filter((f) => f.endsWith('.mp4')).map((f) => path.join(d, f)))
  .sort((a, b) => fs.statSync(b).mtimeMs - fs.statSync(a).mtimeMs)[0];
const picked = opt('video', newest);
const video = picked && path.resolve(picked);
const timelinePath = path.resolve(opt('timeline', path.join(ROOT, 'timeline.json')));
const offset = Number(opt('offset', '0.3'));
const every = opt('every', null);
const from = Number(opt('from', '0'));
const to = opt('to', null);
const cols = Number(opt('cols', '4'));
const rows = Number(opt('rows', '2'));
const size = Number(opt('size', '540'));
let name = opt('name', null);

if (!video || !fs.existsSync(video)) {
  console.error('No video found. Capture one first or pass --video <file>.');
  process.exit(1);
}

const probe = (args) =>
  execFileSync('ffprobe', ['-v', 'error', ...args, '-of', 'csv=p=0', video]).toString().trim();
const duration = Number(probe(['-show_entries', 'format=duration']));

const beats = () => {
  if (!fs.existsSync(timelinePath)) {
    console.error(`No timeline at ${timelinePath}. Pass --timeline sims/<film>/timeline.json, --every <seconds>, or timestamps.`);
    process.exit(1);
  }
  const tl = JSON.parse(fs.readFileSync(timelinePath, 'utf8'));
  const out = [];
  const walk = (v, key) => {
    if (/^fps$|dur(s|ation)?$/i.test(key ?? '') || /Rate$/.test(key ?? '')) return; // lengths and factors, not moments
    if (typeof v === 'number') out.push(v);
    else if (Array.isArray(v)) v.forEach((x) => walk(x));
    else if (v && typeof v === 'object') Object.entries(v).forEach(([k, x]) => walk(x, k));
  };
  walk(tl);
  return out.map((t) => t + offset);
};

let times;
if (argv.length) {
  times = argv.map(Number);
  name ??= 'picked';
} else if (every) {
  const end = to === null ? duration : Number(to);
  times = [];
  for (let t = from; t <= end + 1e-6; t += Number(every)) times.push(Number(t.toFixed(3)));
  name ??= `every${every}`;
} else {
  times = beats();
  name ??= 'beats';
}

const eps = 1 / 120;
times = [...new Set(times.map((t) => Math.min(Math.max(t, 0), duration - eps).toFixed(2)))]
  .map(Number)
  .sort((a, b) => a - b);

const dir = path.join(ROOT, 'out', 'sheets', name);
fs.rmSync(dir, {recursive: true, force: true});
fs.mkdirSync(dir, {recursive: true});

const ffmpeg = (args) => execFileSync('ffmpeg', ['-nostdin', '-loglevel', 'error', '-y', ...args], {stdio: 'pipe'});

let labels = true;
times.forEach((t, i) => {
  const file = path.join(dir, `${String(i).padStart(3, '0')}.png`);
  const scale = `scale=${size}:-2`;
  const label = `drawtext=font=monospace:text='t=${t.toFixed(2)}':x=10:y=10:fontsize=${Math.round(
    size / 24,
  )}:fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=6`;
  const grab = (vf) => ffmpeg(['-ss', String(t), '-i', video, '-frames:v', '1', '-vf', vf, file]);
  if (labels) {
    try {
      grab(`${scale},${label}`);
      return;
    } catch {
      labels = false;
      console.warn('drawtext unavailable in this ffmpeg build; sheets will have no timestamps.');
    }
  }
  grab(scale);
});

const perSheet = cols * rows;
const sheets = [];
for (let s = 0; s * perSheet < times.length; s++) {
  const out = path.join(ROOT, 'out', 'sheets', `${name}-${s + 1}.png`);
  ffmpeg([
    '-framerate', '1',
    '-start_number', String(s * perSheet),
    '-i', path.join(dir, '%03d.png'),
    '-vf', `tile=${cols}x${rows}:padding=6:color=0x333333`,
    '-frames:v', '1',
    out,
  ]);
  sheets.push(`${path.relative(ROOT, out)}  ${times.slice(s * perSheet, (s + 1) * perSheet).map((t) => t.toFixed(2)).join('  ')}`);
}

console.log(`${times.length} frames from ${path.relative(ROOT, video)} → ${sheets.length} sheet(s), with the second each tile shows:`);
sheets.forEach((s) => console.log(`  ${s}`));
