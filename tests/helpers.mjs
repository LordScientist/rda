// Runs the real scripts in a real headless browser against small pages served locally.
import { execFile } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { decodePng } from "../skills/rda/scripts/lib/browser.mjs";

const SCRIPTS = fileURLToPath(new URL("../skills/rda/scripts/", import.meta.url));

/** Serve { "/path": "<html>" } on a free port; returns the origin. Closed when the test ends.
 *  A page can also be a function (res) => {} that writes its own answer. */
export async function serve(t, pages) {
  const server = createServer((req, res) => {
    const html = pages[new URL(req.url, "http://x").pathname];
    if (typeof html === "function") return html(res);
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
  return { dir, write: (name, text) => { const f = join(dir, name); mkdirSync(dirname(f), { recursive: true }); writeFileSync(f, text); return f; } };
}

export const run = (script, ...args) => runIn(process.cwd(), script, ...args);

/** Run a script from another working folder. */
export function runIn(cwd, script, ...args) {
  return new Promise((ok) => execFile(process.execPath, [join(SCRIPTS, script), ...args], { cwd },
    (err, stdout, stderr) => ok({ code: err ? err.code : 0, stdout, stderr })));
}

/** Run a script with extra environment variables, from this folder or another. */
export const runWith = (env, script, ...args) => runInWith(process.cwd(), env, script, ...args);
export function runInWith(cwd, env, script, ...args) {
  return new Promise((ok) => execFile(process.execPath, [join(SCRIPTS, script), ...args], { cwd, env: { ...process.env, ...env } },
    (err, stdout, stderr) => ok({ code: err ? err.code : 0, stdout, stderr })));
}

/** The colour of one pixel in a saved PNG, as [r, g, b]. */
export function pixel(file, x, y) {
  const { width, data } = decodePng(readFileSync(file)), o = (y * width + x) * 4;
  return [data[o], data[o + 1], data[o + 2]];
}

export const page = (css, body = "") => `<!doctype html><title>Test page</title>
<style>body{margin:0;min-height:100vh;font:20px sans-serif}h1{margin:120px 40px;font-size:90px}${css}</style><h1>Hello there</h1>${body}`;

/** A tiny font drawn for these tests: every character is a box. */
export const BOX_FONT = Buffer.from("AAEAAAAKAIAAAwAgT1MvMkEYQbYAAAEoAAAAYGNtYXAAXwG8AAABkAAAAPBnbHlmG9gb1gAAAogAAAA0aGVhZC+s8wQAAACsAAAANmhoZWEFFgFgAAAA5AAAACRobXR4AiYAMgAAAYgAAAAGbG9jYQAaAA0AAAKAAAAABm1heHAABAAGAAABCAAAACBuYW1l9DT84AAAArwAAABpcG9zdAADAAAAAAMoAAAAIAABAAAAAQAAlHv3Ml8PPPUAAwPoAAAAAOdRV7QAAAAA51FXtAAyAAABwgK8AAAAAwACAAAAAAAAAAEAAAMg/zgAAAH0ADIAMgHCAAEAAAAAAAAAAAAAAAAAAAABAAEAAAACAAQAAQAAAAAAAgAAAAAAAAAAAAAAAAAAAAAAAwH0AZAABQAEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAABAAAAAAAAAAAAAAAAPz8/PwAAACEAfgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAgAAAB9AAyADIAAAAAAAIAAAADAAAAFAADAAEAAAAUAAQA3AAAAAQABAABAAAAfv//AAAAIf//AAAAAQAEAAAAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQABAAEAAQAAAA0AGgAAAAEAMgAAAcICvAADAAAzESERMgGQArz9RAAAAQAyAAABwgK8AAMAADMRIREyAZACvP1EAAAAAAQANgABAAAAAAABAAoAAAABAAAAAAACAAcACgADAAEECQABABQAEQADAAEECQACAA4AJVRlc3QgQm94ZXNSZWd1bGFyAFQAZQBzAHQAIABCAG8AeABlAHMAUgBlAGcAdQBsAGEAcgAAAAADAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA", "base64");
