// Shared headless-browser helpers for RDA's scripts (look, specimen, audit).
// Node 22+ only: uses the built-in WebSocket and fetch, no npm packages.
// Talks to Chrome, Chromium or Edge over the DevTools protocol.

import { spawn } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { inflateSync } from "node:zlib";

export const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

export function findChrome() {
  const candidates = [process.env.CHROME_PATH, "chromium", "chromium-browser", "google-chrome",
    "google-chrome-stable", "chrome", "msedge", "microsoft-edge",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
    "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe"].filter(Boolean);
  const dirs = (process.env.PATH || "").split(process.platform === "win32" ? ";" : ":");
  for (const c of candidates) {
    if (c.includes("/") || c.includes("\\")) { if (existsSync(c)) return c; continue; }
    for (const d of dirs) { const p = join(d, c); if (existsSync(p)) return p; }
  }
  return null;
}

// Browsers still running, each with its throwaway profile. Whatever ends the script, they go with it:
// a profile weighs 13 MB or more, and leftovers fill the temporary disk.
const running = new Map();
function dispose(proc) {
  const profile = running.get(proc);
  if (!profile) return;
  running.delete(proc);
  // Stop its helper processes with it: left alone they write one last file into the deleted folder.
  try { process.platform === "win32" ? proc.kill() : process.kill(-proc.pid, "SIGKILL"); } catch {}
  // Synchronous, because the script may be exiting. Look again after a moment, to be sure it stays gone.
  let problem;
  for (let i = 0; i < 40; i++) {
    try { rmSync(profile, { recursive: true, force: true }); problem = null; } catch (e) { problem = e; }
    Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 50);
    if (!existsSync(profile)) return;
  }
  console.error(`Could not delete the temporary browser profile ${profile}${problem ? ": " + problem.message : ""}`);
}
process.on("exit", () => [...running.keys()].forEach(dispose));
for (const [signal, code] of [["SIGINT", 130], ["SIGTERM", 143], ["SIGHUP", 129]]) process.on(signal, () => process.exit(code));

/**
 * Start a headless browser with one tab. WebGL runs on the software renderer
 * (SwiftShader), so 3D scenes render, slowly, on machines without a GPU.
 *
 * A headless browser says it has no mouse, which switches off every hover style, and whether it has one
 * is fixed when it starts. So phone pages get a second browser, started the first time open() needs it.
 * The two share nothing: a page that signs in has to do it in each (storageScript does).
 */
export async function launch() {
  const listeners = new Set(), enabled = new Map(), browsers = {};
  let current;
  const start = (kind) => connect(kind, (msg, from) => { if (from === current) listeners.forEach((l) => l(msg)); });
  const send = (method, params = {}) => { if (method.endsWith(".enable")) enabled.set(method, params); return current.send(method, params); };
  const on = (fn) => { listeners.add(fn); return () => listeners.delete(fn); };
  const waitFor = (method, ms) => new Promise((ok) => {
    const off = on((m) => { if (m.method === method) { clearTimeout(t); off(); ok(true); } });
    const t = setTimeout(() => { off(); ok(false); }, ms);
  });
  /** Switch to the browser with a mouse or the one with a touch screen. */
  const device = async (mobile) => {
    const kind = mobile ? "touch" : "mouse", isNew = !browsers[kind];
    current = browsers[kind] ||= await start(kind);
    if (isNew) for (const [method, params] of enabled) await current.send(method, params);
  };
  const close = () => Object.values(browsers).forEach((x) => x.close());
  await device(false);
  await send("Page.enable");
  await send("Runtime.enable");
  return { send, on, waitFor, device, close };
}

/** Start one browser process and connect to its tab. */
async function connect(kind, onEvent) {
  const bin = findChrome();
  if (!bin) throw new Error("No Chrome, Chromium or Edge found. Set CHROME_PATH to the browser binary.");
  const profile = mkdtempSync(join(tmpdir(), "rda-browser-"));
  const proc = spawn(bin, ["--headless=new", "--remote-debugging-port=0", "--user-data-dir=" + profile,
    "--no-first-run", "--no-default-browser-check", "--disable-gpu", "--enable-unsafe-swiftshader",
    "--hide-scrollbars", "--mute-audio",
    ...(kind === "mouse" ? ["--blink-settings=primaryHoverType=2,availableHoverTypes=2,primaryPointerType=4,availablePointerTypes=4"] : []),
    "about:blank"], { stdio: "ignore", detached: process.platform !== "win32" });
  running.set(proc, profile);
  const portFile = join(profile, "DevToolsActivePort");
  // The first start on a computer, or a start on a busy one, can take well over ten seconds. A browser that quit won't come back.
  let quit = "";
  proc.on("error", (e) => { quit = e.message; });
  proc.on("exit", (code, signal) => { if (code || signal) quit = `it quit with ${signal || "code " + code}`; });
  for (let i = 0; i < 450 && !quit && !existsSync(portFile); i++) await sleep(100);
  if (!existsSync(portFile)) { dispose(proc); throw new Error(`The browser did not start: ${quit || "no answer in 45 seconds"}. (${bin})`); }
  // The port file appears a moment before the browser answers on it, longer on a busy computer.
  let webSocketDebuggerUrl;
  for (let i = 0; !webSocketDebuggerUrl; i++) {
    try {
      const port = readFileSync(portFile, "utf8").split("\n")[0];
      ({ webSocketDebuggerUrl } = await (await fetch(`http://127.0.0.1:${port}/json/new?about:blank`, { method: "PUT" })).json());
    } catch (e) { if (i === 50) { dispose(proc); throw new Error(`The browser started but doesn't answer: ${e.message}`); } await sleep(100); }
  }
  const ws = new WebSocket(webSocketDebuggerUrl);
  await new Promise((ok, fail) => { ws.onopen = ok; ws.onerror = () => fail(new Error("Could not connect to the browser.")); });

  let id = 0;
  const pending = new Map(), self = {};
  ws.onmessage = (e) => {
    const msg = JSON.parse(e.data);
    if (msg.id && pending.has(msg.id)) {
      const { ok, fail } = pending.get(msg.id); pending.delete(msg.id);
      msg.error ? fail(new Error(msg.error.message)) : ok(msg.result);
    } else if (msg.method) onEvent(msg, self);
  };
  const send = (method, params = {}) => new Promise((ok, fail) => {
    pending.set(++id, { ok, fail }); ws.send(JSON.stringify({ id, method, params }));
  });
  const close = () => { try { ws.close(); } catch {} dispose(proc); };
  return Object.assign(self, { send, close });
}

/**
 * Whether storage saved on one origin may be restored on another: the same origin, or both on
 * this machine, so a sign-in saved on localhost:5173 still works when the dev server moves to 5174.
 */
export function sameSite(savedOrigin, origin) {
  if (!savedOrigin || savedOrigin === origin) return true;
  const local = (o) => /^https?:\/\/(localhost|127\.0\.0\.1|\[::1\])(:\d+)?$/i.test(o);
  return local(savedOrigin) && local(origin);
}

/** The origin a storage file was saved on, or "" when it names none. */
export const storageOrigin = (file) => (file && JSON.parse(readFileSync(file, "utf8")).origin) || "";

/**
 * A script that restores saved browser storage before the page runs, so pages behind a
 * sign-in can be captured. The file is JSON: { origin, localStorage: {..}, sessionStorage: {..} }.
 * It only applies on that origin, or on any localhost port if it was saved on localhost. An app that saves its own theme setting can add
 * { themes: { dark: { localStorage: {..} }, light: {..} } }: those values go on top for that theme.
 */
export function storageScript(file, theme = "") {
  if (!file) return "";
  const saved = JSON.parse(readFileSync(file, "utf8")), extra = saved.themes?.[theme] || {};
  const s = { origin: saved.origin, localStorage: { ...saved.localStorage, ...extra.localStorage },
    sessionStorage: { ...saved.sessionStorage, ...extra.sessionStorage } };
  // Captures share one browser, so clear what another theme's capture may have set.
  const stale = (kind) => Object.values(saved.themes || {}).flatMap((t) => Object.keys(t[kind] || {})).filter((k) => !(k in s[kind]));
  const drop = { localStorage: stale("localStorage"), sessionStorage: stale("sessionStorage") };
  return `(() => { const s = ${JSON.stringify(s)}, drop = ${JSON.stringify(drop)};
    if (!(${sameSite.toString()})(s.origin, location.origin)) return;
    drop.localStorage.forEach((k) => localStorage.removeItem(k)); drop.sessionStorage.forEach((k) => sessionStorage.removeItem(k));
    for (const [k, v] of Object.entries(s.localStorage || {})) localStorage.setItem(k, v);
    for (const [k, v] of Object.entries(s.sessionStorage || {})) sessionStorage.setItem(k, v); })();`;
}

/** Run a function inside the page and return its (JSON-able) result. */
export async function evaluate(b, fn, ...args) {
  const res = await b.send("Runtime.evaluate", {
    expression: `(${fn.toString()})(...${JSON.stringify(args)})`, returnByValue: true, awaitPromise: true,
  });
  if (res.exceptionDetails) throw new Error("In-page script failed: " + (res.exceptionDetails.exception?.description || res.exceptionDetails.text));
  return res.result.value;
}

/**
 * Why a page looks like a refusal or a human check rather than the page itself, or "" if it doesn't.
 * Bot checks answer with a near-empty page: usually HTTP 403, 429 or 503, sometimes 200 with a
 * telltale title. On this machine the status alone doesn't count: an app may design its own 403 page.
 */
export function refusal({ status, title, text, local }) {
  if (text.trim().length > 1500) return "";
  const challenge = /^\s*(just a moment|attention required|access denied|checking your browser|security check|robot check|pardon our interruption|are you (a )?(human|robot)|verify(ing)? (that )?you are (a )?human)/i.test(title);
  if (!challenge && (local || ![403, 429, 503].includes(status))) return "";
  return [`HTTP ${status}`, title.trim() && `"${title.trim().slice(0, 60)}"`].filter(Boolean).join(", ");
}

/**
 * Load a page at a viewport size and wait until it has settled: load event,
 * web fonts ready, then `settle` ms for late layout and first frames.
 * Options: theme ("light" or "dark", emulates prefers-color-scheme),
 * reducedMotion (emulate prefers-reduced-motion), noWebGL (getContext
 * returns null for WebGL, as on devices without it), beforeLoad (a script run
 * before any page script), scale (device pixel ratio, default 1). `mobile` also turns touch on,
 * so (pointer: coarse) styles apply. `patience` is how long to wait
 * for the site to answer. Throws with `blocked: true` when the site refuses, and with
 * `giveUp: true` whenever trying again at another size is pointless.
 */
export async function open(b, url, { width = 1440, height = 900, mobile = false, settle = 800, scale = 1,
  theme = "", reducedMotion = false, noWebGL = false, beforeLoad = "", patience = 30000 } = {}) {
  await b.device(mobile);
  await b.send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: scale, mobile });
  await b.send("Emulation.setTouchEmulationEnabled", mobile ? { enabled: true, maxTouchPoints: 5 } : { enabled: false });
  await b.send("Emulation.setEmulatedMedia", {
    features: [{ name: "prefers-reduced-motion", value: reducedMotion ? "reduce" : "no-preference" },
      ...(theme ? [{ name: "prefers-color-scheme", value: theme }] : [])],
  });
  const scripts = [];
  if (noWebGL) scripts.push(`(() => { const g = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function (t, ...a) { return /webgl|webgpu/i.test(t) ? null : g.call(this, t, ...a); };
    try { Object.defineProperty(navigator, "gpu", { get: () => undefined }); } catch {} })();`);
  if (beforeLoad) scripts.push(beforeLoad);
  const added = [];
  for (const source of scripts) added.push((await b.send("Page.addScriptToEvaluateOnNewDocument", { source })).identifier);
  const loaded = b.waitFor("Page.loadEventFired", 30000);
  // Some sites never answer a visit they don't like, and the browser would wait for minutes.
  let timer;
  const nav = await Promise.race([b.send("Page.navigate", { url }), new Promise((ok) => { timer = setTimeout(() => ok(null), patience); })]);
  clearTimeout(timer);
  if (!nav) {
    await b.send("Page.stopLoading");
    throw Object.assign(new Error(`no answer from ${url} in ${patience / 1000}s. Check it opens in a normal browser; it may be down, or ignoring automated visits`), { giveUp: true });
  }
  if (nav.errorText) {
    const local = /^https?:\/\/(localhost|127\.0\.0\.1|\[::1\])(:|\/|$)/i.test(url);
    throw new Error(`could not open ${url} (${nav.errorText})${local ? ". Is the dev server running?" : ""}`);
  }
  await loaded;
  // A page may move on just after loading (a sign-in check, a dev server's reload). That throws
  // away whatever we were waiting for in it, so start again on the page it went to.
  try {
    for (let moves = 0; ; moves++) {
      try { return await settled(b, settle); } catch (e) {
        if (moves === 3 || !/navigated or closed|context was destroyed|Cannot find context|Promise was collected/i.test(e.message)) throw e;
        await sleep(300);
      }
    }
  } finally {
    for (const identifier of added) await b.send("Page.removeScriptToEvaluateOnNewDocument", { identifier });
  }
}

/** Check the page isn't a refusal, then wait for its fonts and for `settle` ms. */
async function settled(b, settle) {
  const answer = await evaluate(b, () => ({ status: performance.getEntriesByType("navigation")[0]?.responseStatus || 0,
    title: document.title, text: document.body?.innerText || "", local: /^(localhost|127\.0\.0\.1|\[::1\]|)$/.test(location.hostname) }));
  const why = refusal(answer);
  if (why) throw Object.assign(new Error(`the site refuses automated visits (${why}). Open it in a browser tool the user can see, or ask the user for a screenshot. Don't try to get around the check.`), { blocked: true, giveUp: true });
  // Wait for web fonts, including faces still downloading on a slow connection (up to 15s).
  await evaluate(b, () => Promise.race([
    document.fonts.ready.then(() => Promise.all([...document.fonts].filter((f) => f.status === "loading").map((f) => f.loaded.catch(() => null)))),
    new Promise((r) => setTimeout(r, 15000))]).then(() => true));
  await sleep(settle);
  await evaluate(b, () => Promise.race([Promise.all([...document.fonts].filter((f) => f.status === "loading").map((f) => f.loaded.catch(() => null))),
    new Promise((r) => setTimeout(r, 8000))]).then(() => true));
}

/** Save a PNG of the page: the viewport, a clip, or the full page (capped in height). */
export async function screenshot(b, { full = false, clip = null, maxHeight = 12000 } = {}) {
  const params = { format: "png" };
  if (clip) { params.clip = { ...clip, scale: 1 }; params.captureBeyondViewport = true; }
  else if (full) {
    const { cssContentSize, cssLayoutViewport } = await b.send("Page.getLayoutMetrics");
    params.captureBeyondViewport = true;
    params.clip = { x: 0, y: 0, width: cssLayoutViewport.clientWidth,
      height: Math.min(Math.ceil(cssContentSize.height), maxHeight), scale: 1 };
  }
  const shot = await b.send("Page.captureScreenshot", params);
  return Buffer.from(shot.data, "base64");
}

/** Decode an 8-bit, non-interlaced PNG (what Chrome produces) into RGBA pixels. */
export function decodePng(buf) {
  let pos = 8, width = 0, height = 0, type = 0;
  const idat = [];
  while (pos < buf.length) {
    const len = buf.readUInt32BE(pos), kind = buf.toString("ascii", pos + 4, pos + 8);
    const data = buf.subarray(pos + 8, pos + 8 + len);
    if (kind === "IHDR") { width = data.readUInt32BE(0); height = data.readUInt32BE(4); type = data[9]; }
    else if (kind === "IDAT") idat.push(data);
    else if (kind === "IEND") break;
    pos += 12 + len;
  }
  const bpp = type === 6 ? 4 : type === 2 ? 3 : 0;
  if (!bpp) throw new Error("Unsupported PNG colour type " + type);
  const raw = inflateSync(Buffer.concat(idat)), stride = width * bpp;
  const out = Buffer.alloc(width * height * 4), prev = Buffer.alloc(stride), cur = Buffer.alloc(stride);
  for (let y = 0; y < height; y++) {
    const f = raw[y * (stride + 1)];
    raw.copy(cur, 0, y * (stride + 1) + 1, (y + 1) * (stride + 1));
    for (let i = 0; i < stride; i++) {
      const a = i >= bpp ? cur[i - bpp] : 0, up = prev[i], c = i >= bpp ? prev[i - bpp] : 0;
      let v = cur[i];
      if (f === 1) v += a; else if (f === 2) v += up; else if (f === 3) v += (a + up) >> 1;
      else if (f === 4) { const p = a + up - c, pa = Math.abs(p - a), pb = Math.abs(p - up), pc = Math.abs(p - c); v += pa <= pb && pa <= pc ? a : pb <= pc ? up : c; }
      cur[i] = v & 255;
    }
    for (let x = 0; x < width; x++) {
      const o = (y * width + x) * 4;
      out[o] = cur[x * bpp]; out[o + 1] = cur[x * bpp + 1]; out[o + 2] = cur[x * bpp + 2]; out[o + 3] = bpp === 4 ? cur[x * bpp + 3] : 255;
    }
    cur.copy(prev);
  }
  return { width, height, data: out };
}

/** How much an image varies: share of pixels that differ clearly from the most common colour. */
export function imageVariety(png) {
  const { data } = decodePng(png), counts = new Map();
  for (let i = 0; i < data.length; i += 16) { const k = (data[i] >> 4) << 8 | (data[i + 1] >> 4) << 4 | data[i + 2] >> 4; counts.set(k, (counts.get(k) || 0) + 1); }
  const top = Math.max(...counts.values()), total = data.length / 16;
  return { distinctColours: counts.size, variedShare: 1 - top / total };
}

/** Share of pixels that differ clearly between two same-sized PNGs. */
export function imageDifference(a, b) {
  const A = decodePng(a).data, B = decodePng(b).data;
  if (A.length !== B.length) return 1;
  let diff = 0;
  for (let i = 0; i < A.length; i += 16) if (Math.abs(A[i] - B[i]) + Math.abs(A[i + 1] - B[i + 1]) + Math.abs(A[i + 2] - B[i + 2]) > 30) diff++;
  return diff / (A.length / 16);
}
