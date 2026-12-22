#!/usr/bin/env node
// Measure a built page against its design, without needing to look at it.
//
// Usage:
//   node audit_page.mjs http://localhost:3000
//   node audit_page.mjs http://localhost:3000 --design DESIGN.md --out .rda/audit
//   node audit_page.mjs ./index.html --json
//
// Loads the page in headless Chrome/Chromium at desktop (1440x900) and mobile
// (390x844) sizes, saves full-page screenshots, and checks:
//   fonts      the expected fonts really loaded (no silent fallback)
//   contrast   every visible text element against its background (WCAG AA)
//   overflow   nothing wider than the screen (sideways scrolling on mobile)
//   measure    body text line length, in characters per line
//   scale      how many font sizes are used, and that headings shrink by level
//   headings   one h1, no skipped levels
//   palette    text and background colours that aren't in DESIGN.md
//   targets    links and buttons too small to tap on mobile
//   images     missing alt text or missing width/height
//   small text text under 12px
//
// Each check reports PASS, WARN or FAIL with the offending elements, so a model
// can fix problems it cannot see. Exit code: 0 no FAIL, 1 some FAIL, 2 usage or
// browser error.
//
// Needs Node 22+ (built-in WebSocket) and Chrome, Chromium or Edge. Set
// CHROME_PATH if the browser isn't found. No npm packages.

import { spawn } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const VIEWPORTS = { desktop: [1440, 900, false], mobile: [390, 844, true] };

// ------------------------------------------------------------------ arguments

const args = process.argv.slice(2);
const opt = (name) => { const i = args.indexOf(name); return i === -1 ? null : args[i + 1]; };
const target = args.find((a, i) => !a.startsWith("--") && !["--design", "--out", "--fonts"].includes(args[i - 1]));
if (!target) {
  console.error("Usage: node audit_page.mjs <url-or-file> [--design DESIGN.md] [--fonts \"A,B\"] [--out DIR] [--json]");
  process.exit(2);
}
if (typeof WebSocket === "undefined") {
  console.error("This script needs Node 22 or newer (for the built-in WebSocket). Found " + process.version + ".");
  process.exit(2);
}
const url = /^[a-z]+:\/\//i.test(target) ? target : pathToFileURL(resolve(target)).href;
const outDir = opt("--out") || ".rda/audit";
const asJson = args.includes("--json");

// Palette and fonts from DESIGN.md (YAML front matter), if given.
let palette = [], expectedFonts = [];
if (opt("--design")) {
  const text = readFileSync(opt("--design"), "utf8");
  const front = (text.match(/^---\n([\s\S]*?)\n---/) || [, text])[1];
  palette = [...front.matchAll(/#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b/g)].map((m) => m[0]);
  expectedFonts = [...new Set([...front.matchAll(/fontFamily:\s*["']?([^"'\n]+)/g)].map((m) => m[1].trim()))];
}
if (opt("--fonts")) expectedFonts = opt("--fonts").split(",").map((s) => s.trim()).filter(Boolean);

// ------------------------------------------------------------------ browser

function findChrome() {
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

async function launch() {
  const bin = findChrome();
  if (!bin) throw new Error("No Chrome, Chromium or Edge found. Set CHROME_PATH to the browser binary.");
  const profile = mkdtempSync(join(tmpdir(), "rda-audit-"));
  const proc = spawn(bin, ["--headless=new", "--remote-debugging-port=0", "--user-data-dir=" + profile,
    "--no-first-run", "--no-default-browser-check", "--disable-gpu", "--hide-scrollbars", "about:blank"],
    { stdio: "ignore" });
  const portFile = join(profile, "DevToolsActivePort");
  for (let i = 0; i < 100 && !existsSync(portFile); i++) await sleep(100);
  if (!existsSync(portFile)) { proc.kill(); throw new Error("The browser did not start."); }
  const port = readFileSync(portFile, "utf8").split("\n")[0];
  const res = await fetch(`http://127.0.0.1:${port}/json/new?about:blank`, { method: "PUT" });
  const { webSocketDebuggerUrl } = await res.json();
  const ws = new WebSocket(webSocketDebuggerUrl);
  await new Promise((ok, fail) => { ws.onopen = ok; ws.onerror = () => fail(new Error("Could not connect to the browser.")); });
  let id = 0;
  const pending = new Map(), listeners = [];
  ws.onmessage = (e) => {
    const msg = JSON.parse(e.data);
    if (msg.id && pending.has(msg.id)) {
      const { ok, fail } = pending.get(msg.id); pending.delete(msg.id);
      msg.error ? fail(new Error(msg.error.message)) : ok(msg.result);
    } else if (msg.method) listeners.forEach((l) => l(msg));
  };
  const send = (method, params = {}) => new Promise((ok, fail) => {
    pending.set(++id, { ok, fail }); ws.send(JSON.stringify({ id, method, params }));
  });
  const waitFor = (method, ms) => new Promise((ok) => {
    const t = setTimeout(ok, ms);
    listeners.push((m) => { if (m.method === method) { clearTimeout(t); ok(); } });
  });
  const close = () => { try { ws.close(); } catch {} proc.kill(); setTimeout(() => rmSync(profile, { recursive: true, force: true }), 500); };
  return { send, waitFor, close };
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// ------------------------------------------------------------------ in-page checks
// This function runs inside the page; it must not use anything from outside it.

function pageChecks(isMobile) {
  const parse = (c) => {
    const m = c.match(/rgba?\(([^)]+)\)/);
    if (!m) return null;
    const p = m[1].split(/[ ,/]+/).filter(Boolean).map(Number);
    return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 };
  };
  const lum = ({ r, g, b }) => {
    const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
  };
  const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  const hex = ({ r, g, b }) => "#" + [r, g, b].map((v) => Math.round(v).toString(16).padStart(2, "0")).join("");
  const blend = (top, under) => ({
    r: top.r * top.a + under.r * (1 - top.a), g: top.g * top.a + under.g * (1 - top.a),
    b: top.b * top.a + under.b * (1 - top.a), a: 1,
  });
  const where = (el) => {
    const parts = [];
    for (let e = el; e && e !== document.body && parts.length < 4; e = e.parentElement) {
      let s = e.tagName.toLowerCase();
      if (e.id) { s += "#" + e.id; parts.unshift(s); break; }
      if (e.classList.length) s += "." + [...e.classList].slice(0, 2).join(".");
      parts.unshift(s);
    }
    return parts.join(" > ");
  };
  const snippet = (el) => (el.innerText || el.textContent || "").trim().replace(/\s+/g, " ").slice(0, 50);
  const visible = (el) => {
    const r = el.getBoundingClientRect(), s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== "hidden" && s.display !== "none" && +s.opacity > 0.05;
  };
  // Background behind an element: blend backgrounds up the tree; an image makes it unknown.
  const background = (el) => {
    const layers = [];
    for (let e = el; e; e = e.parentElement) {
      const s = getComputedStyle(e);
      if (s.backgroundImage && s.backgroundImage !== "none") return null;
      const c = parse(s.backgroundColor);
      if (c && c.a > 0) { layers.push(c); if (c.a >= 1) break; }
    }
    let base = { r: 255, g: 255, b: 255, a: 1 };
    for (const c of layers.reverse()) base = blend(c, base);
    return base;
  };

  // Text elements: elements with their own direct text.
  const textEls = [...document.body.querySelectorAll("*")].filter((el) =>
    !["SCRIPT", "STYLE", "NOSCRIPT", "SVG", "PATH"].includes(el.tagName) &&
    [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim().length > 1) && visible(el));

  // Fonts
  const loaded = [...document.fonts].filter((f) => f.status === "loaded").map((f) => f.family.replace(/["']/g, ""));
  const used = {};
  for (const el of textEls) {
    const fam = getComputedStyle(el).fontFamily.split(",")[0].replace(/["']/g, "").trim();
    const r = el.getBoundingClientRect();
    used[fam] = (used[fam] || 0) + r.width * r.height;
  }

  // Contrast and small text
  const contrast = [], small = [], textColors = {}, bgColors = {};
  for (const el of textEls) {
    const s = getComputedStyle(el);
    const fg = parse(s.color), size = parseFloat(s.fontSize), weight = parseInt(s.fontWeight) || 400;
    const bg = background(el);
    if (fg) textColors[hex(fg)] = (textColors[hex(fg)] || 0) + 1;
    if (bg) bgColors[hex(bg)] = (bgColors[hex(bg)] || 0) + 1;
    if (size < 12) small.push({ where: where(el), text: snippet(el), size });
    if (!fg || !bg) continue;
    const large = size >= 24 || (size >= 18.66 && weight >= 700);
    const need = large ? 3 : 4.5, got = ratio(blend(fg, bg), bg);
    if (got < need) contrast.push({ where: where(el), text: snippet(el), ratio: +got.toFixed(2), need, fg: hex(fg), bg: hex(bg) });
  }
  const unknownBg = textEls.filter((el) => background(el) === null).length;

  // Overflow
  const vw = document.documentElement.clientWidth;
  const overflow = [...document.body.querySelectorAll("*")].filter((el) => {
    const r = el.getBoundingClientRect();
    return visible(el) && r.right > vw + 1 && getComputedStyle(el).position !== "fixed";
  }).slice(0, 10).map((el) => ({ where: where(el), right: Math.round(el.getBoundingClientRect().right), viewport: vw }));
  const pageWider = document.documentElement.scrollWidth > vw + 1;

  // Line length (characters per line) for paragraphs
  const ctx = document.createElement("canvas").getContext("2d");
  const measure = [];
  for (const el of document.querySelectorAll("p, li, blockquote, dd")) {
    const text = (el.innerText || "").trim();
    if (text.length < 120 || !visible(el)) continue;
    const s = getComputedStyle(el);
    ctx.font = `${s.fontStyle} ${s.fontWeight} ${s.fontSize} ${s.fontFamily}`;
    const avg = ctx.measureText(text.slice(0, 400)).width / Math.min(400, text.length);
    const width = el.getBoundingClientRect().width - parseFloat(s.paddingLeft) - parseFloat(s.paddingRight);
    measure.push({ where: where(el), cpl: Math.round(width / avg), text: snippet(el) });
  }

  // Type scale and headings
  const sizes = {};
  for (const el of textEls) { const z = Math.round(parseFloat(getComputedStyle(el).fontSize)); sizes[z] = (sizes[z] || 0) + 1; }
  const headings = [...document.querySelectorAll("h1,h2,h3,h4,h5,h6")].filter(visible).map((h) => ({
    level: +h.tagName[1], size: parseFloat(getComputedStyle(h).fontSize), text: snippet(h), where: where(h),
  }));

  // Tap targets (mobile only)
  const targets = [];
  if (isMobile) {
    for (const el of document.querySelectorAll("a[href], button, input, select, textarea, [role=button]")) {
      if (!visible(el)) continue;
      const r = el.getBoundingClientRect();
      const inline = getComputedStyle(el).display === "inline" && el.closest("p, li");
      if (inline) continue; // links inside a sentence are exempt
      if (r.width < 44 || r.height < 44) targets.push({ where: where(el), text: snippet(el) || el.getAttribute("aria-label") || "", w: Math.round(r.width), h: Math.round(r.height) });
    }
  }

  // Images
  const images = [...document.images].filter(visible).map((img) => ({
    where: where(img), src: (img.currentSrc || img.src).split("/").pop().slice(0, 40),
    alt: img.hasAttribute("alt"), sized: img.hasAttribute("width") && img.hasAttribute("height"),
  })).filter((i) => !i.alt || !i.sized);

  return { loaded: [...new Set(loaded)], used, contrast, unknownBg, small, overflow, pageWider, measure,
    sizes, headings, targets, images, textColors, bgColors, textCount: textEls.length };
}

// ------------------------------------------------------------------ judging

function near(a, b) {
  const p = (h) => [1, 3, 5].map((i) => parseInt(h.length === 4 ? h[Math.ceil(i / 2)].repeat(2) : h.slice(i, i + 2), 16));
  const [x, y] = [p(a.toLowerCase()), p(b.toLowerCase())];
  return Math.hypot(x[0] - y[0], x[1] - y[1], x[2] - y[2]) < 18;
}

function judge(name, r, isMobile) {
  const out = [];
  const add = (check, level, summary, items = []) => out.push({ viewport: name, check, level, summary, items: items.slice(0, 8) });

  // fonts
  const usedFams = Object.entries(r.used).sort((a, b) => b[1] - a[1]).map(([f]) => f);
  const notLoaded = usedFams.filter((f) => !r.loaded.includes(f) && !/^(-apple-system|system-ui|ui-|serif|sans-serif|monospace|cursive|fantasy|emoji|math)$/i.test(f));
  const missingExpected = expectedFonts.filter((f) => !r.loaded.some((l) => l.toLowerCase() === f.toLowerCase()));
  if (missingExpected.length) add("fonts", "FAIL", `expected fonts not loaded: ${missingExpected.join(", ")} (loaded: ${r.loaded.join(", ") || "none"})`);
  else if (notLoaded.length) add("fonts", "WARN", `text set in fonts that were not loaded as web fonts (may fall back): ${notLoaded.join(", ")}`);
  else add("fonts", "PASS", `loaded: ${r.loaded.join(", ") || "none"}; most text in ${usedFams.slice(0, 2).join(", ")}`);

  // contrast
  if (r.contrast.length) add("contrast", "FAIL", `${r.contrast.length} text element(s) below WCAG AA`, r.contrast);
  else add("contrast", "PASS", `all ${r.textCount} text elements meet WCAG AA`);
  if (r.unknownBg) add("contrast", "WARN", `${r.unknownBg} text element(s) sit on images or gradients; check them in the screenshot`);

  // overflow
  if (r.pageWider || r.overflow.length) add("overflow", "FAIL", `content wider than the ${name} screen`, r.overflow);
  else add("overflow", "PASS", "nothing wider than the screen");

  // measure
  const long = r.measure.filter((m) => m.cpl > 85), short = r.measure.filter((m) => m.cpl < 35);
  if (long.length) add("measure", "WARN", `${long.length} paragraph(s) over 85 characters per line (aim for 45-75)`, long);
  if (short.length && !isMobile) add("measure", "WARN", `${short.length} paragraph(s) under 35 characters per line`, short);
  if (!long.length && !(short.length && !isMobile)) add("measure", "PASS", r.measure.length ? `paragraphs at ${r.measure.map((m) => m.cpl).join(", ")} characters per line` : "no long paragraphs to measure");

  // scale
  const sizeList = Object.keys(r.sizes).map(Number).sort((a, b) => a - b);
  if (sizeList.length > 9) add("scale", "WARN", `${sizeList.length} different font sizes (${sizeList.join(", ")}px); a tight scale uses 5-7`);
  else add("scale", "PASS", `${sizeList.length} font sizes: ${sizeList.join(", ")}px`);
  const inverted = [];
  for (const a of r.headings) for (const b of r.headings) if (a.level < b.level && a.size < b.size - 0.5) inverted.push({ where: `${a.where} (h${a.level}, ${a.size}px) smaller than ${b.where} (h${b.level}, ${b.size}px)` });
  if (inverted.length) add("scale", "WARN", "some headings are smaller than lower-level headings", inverted);

  // headings
  const levels = r.headings.map((h) => h.level), h1s = levels.filter((l) => l === 1).length;
  const skips = levels.filter((l, i) => i > 0 && l > levels[i - 1] + 1);
  if (h1s !== 1) add("headings", "WARN", `${h1s} h1 element(s); a page should have exactly one`);
  if (skips.length) add("headings", "WARN", `heading levels skip (e.g. h2 to h4): ${levels.join(" ")}`);
  if (h1s === 1 && !skips.length) add("headings", "PASS", `order: ${levels.join(" ") || "none"}`);

  // palette
  if (palette.length) {
    // Pure white and black are allowed even when DESIGN.md doesn't list them (e.g. text on the accent).
    const allowed = [...palette, "#ffffff", "#000000"];
    const off = (colors) => Object.entries(colors).filter(([c]) => !allowed.some((p) => near(c, p))).map(([c, n]) => ({ color: c, uses: n }));
    const offText = off(r.textColors), offBg = off(r.bgColors);
    if (offText.length || offBg.length) add("palette", "WARN", `colours not in DESIGN.md: text ${offText.map((o) => o.color).join(", ") || "none"}; backgrounds ${offBg.map((o) => o.color).join(", ") || "none"}`, [...offText, ...offBg]);
    else add("palette", "PASS", "all text and background colours come from DESIGN.md");
  }

  // targets
  if (isMobile) {
    const tiny = r.targets.filter((t) => t.w < 24 || t.h < 24);
    if (tiny.length) add("targets", "FAIL", `${tiny.length} tap target(s) under 24px (WCAG 2.2 minimum)`, tiny);
    else if (r.targets.length) add("targets", "WARN", `${r.targets.length} tap target(s) under the recommended 44px`, r.targets);
    else add("targets", "PASS", "all tap targets at least 44px");
  }

  // images and small text
  if (r.images.length) add("images", "WARN", `${r.images.length} image(s) missing alt text or width/height`, r.images);
  if (r.small.length) add("small text", "WARN", `${r.small.length} text element(s) under 12px`, r.small);
  return out;
}

// ------------------------------------------------------------------ run

const browser = await launch().catch((e) => { console.error(e.message); process.exit(2); });
const findings = [], shots = [];
try {
  mkdirSync(outDir, { recursive: true });
  await browser.send("Page.enable");
  for (const [name, [w, h, mobile]] of Object.entries(VIEWPORTS)) {
    await browser.send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile });
    const loaded = browser.waitFor("Page.loadEventFired", 20000);
    const nav = await browser.send("Page.navigate", { url });
    if (nav.errorText) throw new Error(`could not open ${url} (${nav.errorText}). Is the dev server running?`);
    await loaded;
    await browser.send("Runtime.evaluate", { expression: "document.fonts.ready.then(() => true)", awaitPromise: true });
    await sleep(800); // let late layout and transitions settle
    const res = await browser.send("Runtime.evaluate", {
      expression: `(${pageChecks.toString()})(${mobile})`, returnByValue: true,
    });
    if (res.exceptionDetails) throw new Error("Page check failed: " + res.exceptionDetails.text);
    findings.push(...judge(name, res.result.value, mobile));
    const { cssContentSize } = await browser.send("Page.getLayoutMetrics");
    const shot = await browser.send("Page.captureScreenshot", {
      format: "png", captureBeyondViewport: true,
      clip: { x: 0, y: 0, width: w, height: Math.min(Math.ceil(cssContentSize.height), 12000), scale: 1 },
    });
    const file = join(outDir, `${name}.png`);
    writeFileSync(file, Buffer.from(shot.data, "base64"));
    shots.push(file);
  }
} catch (e) {
  console.error("Audit failed: " + e.message);
  browser.close();
  process.exit(2);
}
browser.close();

const fails = findings.filter((f) => f.level === "FAIL").length;
const warns = findings.filter((f) => f.level === "WARN").length;
if (asJson) {
  console.log(JSON.stringify({ url, screenshots: shots, fails, warns, findings }, null, 2));
} else {
  console.log(`Audit of ${url}`);
  console.log(`Screenshots: ${shots.join(", ")}\n`);
  for (const f of findings) {
    console.log(`${f.level.padEnd(4)}  ${f.viewport.padEnd(7)}  ${f.check.padEnd(10)}  ${f.summary}`);
    for (const i of f.items) console.log("                               - " + Object.entries(i).map(([k, v]) => `${k}: ${v}`).join("; "));
  }
  console.log(`\n${fails} FAIL, ${warns} WARN. Fix every FAIL; fix or justify every WARN.`);
}
process.exit(fails ? 1 : 0);
