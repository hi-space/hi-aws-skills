/**
 * concept-film, explainer-video engine · core/render/browser.mjs
 * Starts a headless Chrome-family browser and opens film pages in it.
 */

import fs from "node:fs";
import path from "node:path";
import { chromium } from "playwright-core";
import { findChromeExecutable, ROOT } from "../env.mjs";
import { inside, startStaticServer } from "./server.mjs";

export async function launchHeadlessBrowser() {
  const executablePath = findChromeExecutable();
  const args = [
    "--disable-dev-shm-usage",
    "--enable-webgl",
    "--ignore-gpu-blocklist",
    "--use-gl=angle",
    "--font-render-hinting=none",
    "--hide-scrollbars",
    "--mute-audio",
  ];
  // Chrome refuses to start as root on Linux (a container, usually) with its sandbox on.
  if (process.platform === "linux" && process.getuid() === 0) args.push("--no-sandbox");
  try {
    return await chromium.launch({ headless: true, args, ...(executablePath && { executablePath }) });
  } catch (e) {
    if (executablePath) throw e;
    throw new Error(
      "No browser was found. Install Chrome, Chromium, Brave or Edge, or set CHROME_PATH to one. " +
        'To use a separate copy instead, run "npx playwright-core install chromium" in the film folder.'
    );
  }
}

/** Where a film page is: a style name such as "machine-cutaway", a folder, or an .html file. "?query" is passed on. */
export function resolveTarget(input, root = ROOT) {
  const [target, extraQuery = ""] = input.split(/\?(.*)/s);
  const style = path.join(root, "styles", target, "index.html");
  let file = /^[a-z0-9-]+$/.test(target) && fs.existsSync(style) ? style : path.resolve(target);
  if (fs.existsSync(file) && fs.statSync(file).isDirectory()) file = path.join(file, "index.html");
  if (!fs.existsSync(file)) throw new Error(`There is no film page at ${file}, and no style called "${target}".`);

  file = fs.realpathSync(file);
  const base = fs.realpathSync(root);
  const encode = (rel) => rel.split(path.sep).map(encodeURIComponent).join("/");
  if (inside(base, file)) return { urlPath: `/${encode(path.relative(base, file))}`, file, extraMount: null, extraQuery };
  return { urlPath: `/external/${encode(path.basename(file))}`, file, extraMount: path.dirname(file), extraQuery };
}

/**
 * Opens a film page and waits for its first frame. When that fails, the error says what the page complained about:
 * a script error, a missing file, or a request to the internet, which is always blocked.
 */
export async function openFilm(browser, { target, aspect = "16:9", scale = 1, timeout = 45000 }) {
  if (!["16:9", "9:16"].includes(aspect)) throw new Error(`The aspect must be 16:9 or 9:16, not "${aspect}".`);
  const [width, height] = aspect === "9:16" ? [1080, 1920] : [1920, 1080];
  const { urlPath, extraMount, extraQuery } = resolveTarget(target);
  const context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: scale });
  const server = await startStaticServer({ extraMount });
  context.once("close", server.close); // closing the browser closes it too: no server outlives its film
  const close = () => context.close();

  const problems = new Set();
  let giveUp;
  const broken = new Promise((_, reject) => (giveUp = reject));
  broken.catch(() => {});

  try {
    await context.route(
      (url) => !["data:", "blob:"].includes(url.protocol) && url.origin !== server.baseUrl,
      (route) => {
        problems.add(`The page asked for ${route.request().url()}. A film uses only files from its own folder.`);
        return route.abort();
      }
    );
    const page = await context.newPage();
    page.on("pageerror", (e) => {
      problems.add(`Script error: ${e.message}`);
      giveUp(e);
    });
    page.on("response", (r) => {
      if (r.status() >= 400) problems.add(`${r.status()} for ${decodeURIComponent(new URL(r.url()).pathname)}`);
    });
    page.on("console", (m) => {
      if (m.type() === "error" && !m.text().startsWith("Failed to load resource")) problems.add(`Console error: ${m.text().slice(0, 400)}`);
    });

    const ready = (async () => {
      const query = `aspect=${encodeURIComponent(aspect)}&capture=1${extraQuery && `&${extraQuery}`}`;
      await page.goto(`${server.baseUrl}${urlPath}?${query}`, { waitUntil: "networkidle", timeout });
      await page.waitForFunction(() => window.READY === true && typeof window.seekTo === "function", null, { timeout });
    })();
    await Promise.race([ready, broken]);

    const meta = await page.evaluate(() => ({ ...window.EXPLAINER_META, duration: window.DUR, events: window.EV || [] }));
    if (!(meta.duration > 0)) throw new Error("The film has no duration.");
    if (meta.aspects && !meta.aspects.includes(aspect)) throw Object.assign(new Error(`This film is drawn for ${meta.aspects.join(" and ")} only.`), { otherAspect: true });
    return { page, meta, aspect, width, height, problems, close, seek: (t) => page.evaluate((s) => window.seekTo(s), t) };
  } catch (e) {
    await close();
    if (e.otherAspect) throw e;
    const why = problems.size ? [...problems].join("\n  ") : e.message;
    throw new Error(`The film did not start:\n  ${why}\nA film page builds an ExplainerStage and calls stage.start(draw).`);
  }
}
