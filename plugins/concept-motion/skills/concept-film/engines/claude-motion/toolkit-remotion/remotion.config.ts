import fs from 'node:fs';
import {Config} from '@remotion/cli/config';

Config.setVideoImageFormat('jpeg');
Config.setJpegQuality(95);
Config.setOverwriteOutput(true);
Config.setCodec('h264');
Config.setCrf(16);
Config.setPixelFormat('yuv420p');
Config.setColorSpace('bt709'); // limited range and tagged; without it players show other colours

// scripts/remotion.mjs sets REMOTION_BROWSER to a Chromium it found. Without one
// Remotion downloads its own headless Chrome on the first render.
const browser = process.env.REMOTION_BROWSER ?? '/usr/bin/chromium';
if (fs.existsSync(browser)) {
  Config.setBrowserExecutable(browser);
  Config.setChromeMode(/headless[-_]shell/.test(browser) ? 'headless-shell' : 'chrome-for-testing');
}
