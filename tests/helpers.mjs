// Runs the real scripts in a real headless browser against small pages served locally.
import { execFile } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { decodePng } from "../skills/rda/scripts/lib/browser.mjs";

const SCRIPTS = fileURLToPath(new URL("../skills/rda/scripts/", import.meta.url));

/** Serve { "/path": "<html>" } on a free port; returns the origin. Closed when the test ends. */
export async function serve(t, pages) {
  const server = createServer((req, res) => {
    const html = pages[new URL(req.url, "http://x").pathname];
    res.writeHead(html ? 200 : 404, { "content-type": "text/html" });
    res.end(html || "not found");
  });
  await new Promise((ok) => server.listen(0, "127.0.0.1", ok));
  t.after(() => { server.closeAllConnections(); server.close(); });
  return `http://localhost:${server.address().port}`;
}

/** A temporary folder, removed when the test ends. `write` saves a file in it and returns the path. */
export function folder(t) {
  const dir = mkdtempSync(join(tmpdir(), "rda-test-"));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  return { dir, write: (name, text) => { const f = join(dir, name); writeFileSync(f, text); return f; } };
}

export function run(script, ...args) {
  return new Promise((ok) => execFile(process.execPath, [join(SCRIPTS, script), ...args],
    (err, stdout, stderr) => ok({ code: err ? err.code : 0, stdout, stderr })));
}

/** The colour of one pixel in a saved PNG, as [r, g, b]. */
export function pixel(file, x, y) {
  const { width, data } = decodePng(readFileSync(file)), o = (y * width + x) * 4;
  return [data[o], data[o + 1], data[o + 2]];
}

export const page = (css, body = "") => `<!doctype html><title>Test page</title>
<style>body{margin:0;min-height:100vh;font:20px sans-serif}h1{margin:120px 40px;font-size:90px}${css}</style><h1>Hello there</h1>${body}`;
