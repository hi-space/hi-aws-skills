/**
 * concept-film, explainer-video engine · core/render/server.mjs
 * The small file server the headless browser loads a film from. It runs for one job, answers only on a loopback
 * address, and serves only the film folder, plus one more folder when the film page is kept somewhere else.
 */

import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { ROOT } from "../env.mjs";

const LOOPBACK = { "127.0.0.1": "127.0.0.1", "::1": "[::1]" };

const MIME_TYPES = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".mjs": "text/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".webp": "image/webp",
  ".avif": "image/avif",
  ".gif": "image/gif",
  ".mp4": "video/mp4",
  ".wav": "audio/wav",
  ".mp3": "audio/mpeg",
  ".woff2": "font/woff2",
  ".woff": "font/woff",
  ".ttf": "font/ttf",
  ".glb": "model/gltf-binary",
  ".gltf": "model/gltf+json",
  ".wasm": "application/wasm",
};

/** True when `target` is `base` or lies under it. `/films/one-old` is not under `/films/one`. */
export function inside(base, target) {
  return target === base || target.startsWith(base.endsWith(path.sep) ? base : base + path.sep);
}

/** The real file behind a request path, or the HTTP status to refuse it with. */
function locate(base, rel) {
  if (rel.includes("\0")) return 400;
  // ".." in any spelling the browser or a script may send, and hidden files such as .env
  if (rel.split(/[\\/]/).some((part) => part.startsWith("."))) return 403;
  try {
    let file = fs.realpathSync(path.join(base, rel)); // follows symlinks, so the check below sees where they lead
    if (inside(base, file) && fs.statSync(file).isDirectory()) file = fs.realpathSync(path.join(file, "index.html"));
    if (!inside(base, file)) return 403;
    const { size } = fs.statSync(file);
    return fs.statSync(file).isFile() ? { file, size } : 404;
  } catch {
    return 404;
  }
}

export async function startStaticServer({ rootDir = ROOT, extraMount = null, host = "127.0.0.1" } = {}) {
  if (!Object.hasOwn(LOOPBACK, host)) {
    throw new Error("The film server listens only on 127.0.0.1 or ::1.");
  }
  const root = fs.realpathSync(rootDir);
  const extra = extraMount && fs.realpathSync(extraMount);
  let authority;

  const server = http.createServer((req, res) => {
    const refuse = (status) => {
      res.writeHead(status, { "Content-Type": "text/plain; charset=utf-8", "X-Content-Type-Options": "nosniff" });
      res.end(`${status} ${http.STATUS_CODES[status]}`);
    };
    // A page on another site can point its own name at 127.0.0.1. Its requests carry that name, not ours.
    if (req.headers.host !== authority) return refuse(403);
    if (req.method !== "GET" && req.method !== "HEAD") return refuse(405);

    let pathname;
    try {
      pathname = decodeURIComponent(req.url.split(/[?#]/, 1)[0]);
    } catch {
      return refuse(400);
    }
    if (!pathname.startsWith("/")) return refuse(400);
    if (pathname === "/favicon.ico") return res.writeHead(204).end();

    const found = extra && pathname.startsWith("/external/") ? locate(extra, pathname.slice("/external/".length)) : locate(root, pathname);
    if (typeof found === "number") return refuse(found);

    res.writeHead(200, {
      "Content-Type": MIME_TYPES[path.extname(found.file).toLowerCase()] || "application/octet-stream",
      "Content-Length": found.size,
      "Cache-Control": "no-store",
      "Cross-Origin-Resource-Policy": "same-origin",
      "X-Content-Type-Options": "nosniff",
    });
    if (req.method === "HEAD") return res.end();
    fs.createReadStream(found.file)
      .on("error", () => res.destroy())
      .pipe(res);
  });

  await new Promise((resolve, reject) => {
    server.once("error", reject);
    server.listen(0, host, resolve); // port 0: any free port, for this job only
  });
  const { port } = server.address();
  authority = `${LOOPBACK[host]}:${port}`;
  return {
    server,
    port,
    baseUrl: `http://${authority}`,
    close: () =>
      new Promise((resolve) => {
        server.close(() => resolve());
        server.closeAllConnections();
      }),
  };
}
