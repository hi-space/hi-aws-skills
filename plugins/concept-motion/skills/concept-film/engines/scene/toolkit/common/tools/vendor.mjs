#!/usr/bin/env node
// Copies the libraries the page loads out of node_modules into assets/vendor, so a film renders from
// its own files:
//
//   npm ci --ignore-scripts --no-audit --no-fund && node tools/vendor.mjs
//
// Film code then imports one module: import * as T from "./vendor/three.min.js". The .min.js name
// tells the HyperFrames linter that this is a library, so it reads only the film's own code.
// Another three.js addon: add a line to ADDONS and run both commands again.
import { cpSync, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join, posix, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";

// path under three/examples/jsm -> the names to export
const ADDONS = {
  "geometries/RoundedBoxGeometry.js": ["RoundedBoxGeometry"],
  "utils/BufferGeometryUtils.js": ["mergeGeometries", "mergeVertices"],
  "environments/RoomEnvironment.js": ["RoomEnvironment"],
  "postprocessing/Pass.js": ["FullScreenQuad"],
};

const film = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const three = join(film, "node_modules", "three");
const gsap = join(film, "node_modules", "gsap");
const out = join(film, "assets", "vendor");

for (const folder of [three, gsap]) {
  if (existsSync(folder)) continue;
  console.error(`vendor: ${relative(film, folder)} is missing. Run this first: npm ci --ignore-scripts --no-audit --no-fund`);
  process.exit(1);
}
const version = (folder) => JSON.parse(readFileSync(join(folder, "package.json"), "utf8")).version;

mkdirSync(join(out, "three", "addons"), { recursive: true });
for (const file of ["three.module.js", "three.core.js"]) cpSync(join(three, "build", file), join(out, "three", file));

// Addons import "three" by name, which a browser cannot resolve; point them at the copied build.
const copied = new Set();
function copyAddon(path) {
  if (copied.has(path)) return;
  copied.add(path);
  const source = readFileSync(join(three, "examples", "jsm", path), "utf8");
  if (/^(?!\s*\*).*from\s*['"]three\/(webgpu|tsl)['"]/m.test(source)) {
    console.error(`vendor: ${path} needs the WebGPU build of three, which this film does not load. Pick another addon.`);
    process.exit(1);
  }
  const up = "../".repeat(path.split("/").length);
  const code = source.replace(/(\bfrom\s*|\bimport\s*)(['"])([^'"]+)\2/g, (all, keyword, quote, target) => {
    if (target === "three") return `${keyword}${quote}${up}three.module.js${quote}`;
    if (target.startsWith(".")) copyAddon(posix.normalize(posix.join(posix.dirname(path), target)));
    return all;
  });
  const file = join(out, "three", "addons", path);
  mkdirSync(dirname(file), { recursive: true });
  writeFileSync(file, code);
}
for (const path of Object.keys(ADDONS)) copyAddon(path);

writeFileSync(
  join(out, "three.min.js"),
  [
    `// Written by tools/vendor.mjs from three ${version(three)} (MIT, see three/LICENSE).`,
    'export * from "./three/three.module.js";',
    ...Object.entries(ADDONS).map(([path, names]) => `export { ${names.join(", ")} } from "./three/addons/${path}";`),
    "",
  ].join("\n"),
);
cpSync(join(three, "LICENSE"), join(out, "three", "LICENSE"));
cpSync(join(gsap, "dist", "gsap.min.js"), join(out, "gsap.min.js"));
console.log(`vendor: three ${version(three)} (${copied.size} addons) and gsap ${version(gsap)} are in assets/vendor`);
