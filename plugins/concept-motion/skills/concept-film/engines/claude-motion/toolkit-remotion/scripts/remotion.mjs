#!/usr/bin/env node
// Runs the Remotion CLI with its local servers kept on this computer
// (loopback-only.cjs) and with a Chromium that is already installed.
//
//   node scripts/remotion.mjs still EffortVideo out/still.png --frame=222
//   node scripts/remotion.mjs render <Id> out/<name>-silent.mp4 --scale=0.5
import {spawnSync} from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {chromium} from 'playwright';
import {chromiumPath} from '../sims/browser.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const cli = path.join(ROOT, 'node_modules/@remotion/cli/remotion-cli.js');
if (!fs.existsSync(cli)) {
  console.error('Remotion is not installed in this folder. Run "npm ci" first.');
  process.exit(1);
}
const guard = path.join(ROOT, 'scripts/loopback-only.cjs');
const env = {...process.env, NODE_OPTIONS: `${process.env.NODE_OPTIONS ?? ''} --require "${guard}"`.trim()};
env.REMOTION_BROWSER ??= chromiumPath() ?? chromium.executablePath();
const run = spawnSync(process.execPath, [cli, ...process.argv.slice(2)], {cwd: ROOT, env, stdio: 'inherit'});
process.exit(run.status ?? 1);
