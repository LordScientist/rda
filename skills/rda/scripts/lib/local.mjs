// Opens pages from disk through a small server on this machine, alive only during the capture.
// Chrome treats every file:// page as its own site, so CSS masks, modules and fetches fail there
// though the same page works once deployed. It also lets us name the files a page asks for in vain.

import { existsSync, readFileSync, realpathSync, statSync } from "node:fs";
import { createServer } from "node:http";
import { dirname, extname, join, relative, resolve, sep } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const TYPES = { html: "text/html", htm: "text/html", css: "text/css", js: "text/javascript", mjs: "text/javascript", json: "application/json",
  svg: "image/svg+xml", png: "image/png", jpg: "image/jpeg", jpeg: "image/jpeg", webp: "image/webp", avif: "image/avif", gif: "image/gif", ico: "image/x-icon",
  woff2: "font/woff2", woff: "font/woff", ttf: "font/ttf", otf: "font/otf", mp4: "video/mp4", webm: "video/webm", wasm: "application/wasm",
  glb: "model/gltf-binary", gltf: "model/gltf+json", txt: "text/plain", md: "text/plain" };

const inside = (root, file) => { const r = relative(root, file); return r === "" || (r !== ".." && !r.startsWith(".." + sep) && resolve(root, r) === file); };

/** The folder a page may load from: the project it belongs to, or its own folder. */
function rootFor(file, cwd) {
  if (inside(cwd, file)) return cwd;
  const parts = file.split(sep), at = parts.indexOf(".rda");
  return at > 0 ? parts.slice(0, at).join(sep) || sep : dirname(file);
}

/**
 * Serve the page's folder on a free port of this machine only. Returns { url, missing, close };
 * `missing` fills up with the paths the page asked for and didn't get.
 * Hidden files (.env, .git) and anything outside the folder, links included, are refused: a saved
 * page may carry someone else's scripts. Only hidden folders the page itself lives in, like .rda, are open.
 */
export async function localServer(page, cwd = process.cwd()) {
  if (!existsSync(page)) throw new Error("no such file");
  const file = realpathSync(resolve(page)), root = rootFor(file, realpathSync(cwd)), missing = new Set();
  const path = relative(root, file).split(sep), open = new Set(path.slice(0, -1).filter((s) => s.startsWith(".")));
  const find = (pathname) => {
    const parts = pathname.split("/").filter(Boolean);
    if (parts.some((s) => /[\\/\0]/.test(s) || (s.startsWith(".") && !open.has(s)))) return null;
    let f = join(root, ...parts);
    if (existsSync(f) && statSync(f).isDirectory()) f = join(f, "index.html");
    return existsSync(f) && inside(root, realpathSync(f)) ? f : null;
  };
  const server = createServer((req, res) => {
    let name = req.url.split(/[?#]/)[0], f = null;
    try { name = name.split("/").map(decodeURIComponent).join("/"); f = find(name); } catch {}
    if (!f) {
      if (name !== "/favicon.ico") missing.add(name.replace(/^\//, ""));
      res.writeHead(404); return res.end();
    }
    const type = TYPES[extname(f).slice(1).toLowerCase()] || "application/octet-stream";
    let body = readFileSync(f);
    // Full file:// addresses can't load from a served page: point the ones in this folder at the server.
    if (/html|css/.test(type)) body = body.toString("utf8").replaceAll(pathToFileURL(root).href + "/", "/").replaceAll(`file://${root}/`, "/");
    res.writeHead(200, { "content-type": /^text|json|javascript|svg/.test(type) ? type + "; charset=utf-8" : type, "cache-control": "no-store" });
    res.end(body);
  });
  await new Promise((ok, fail) => { server.on("error", fail); server.listen(0, "127.0.0.1", ok); });
  return { url: `http://localhost:${server.address().port}/${path.map(encodeURIComponent).join("/")}`, missing,
    close: () => { server.closeAllConnections(); server.close(); } };
}

/** How to open a target: web addresses as they are, files through localServer. */
export async function openable(target) {
  if (/^file:/i.test(target)) target = fileURLToPath(target);
  if (/^[a-z]+:\/\//i.test(target)) return { url: target, missing: new Set(), close() {} };
  return localServer(target);
}

export const isWeb = (target) => /^(?!file:)[a-z]+:\/\//i.test(target);
