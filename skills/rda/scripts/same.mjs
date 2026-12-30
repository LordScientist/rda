#!/usr/bin/env node
// Is the new page a blend, or one of its sources again?
//
//   node same.mjs http://localhost:3000 --with https://their-current-site.com --with https://the-target.com
//
// Give it what the user already has first, then the references you leaned on most. It measures eight things a
// visitor would recognise: background, accent colour, heading and text typefaces, small code-style labels,
// pictures, whole phrases, and the arrangement of the first screen. One or two in common is a family
// resemblance. Four or more with the SAME source means people will say "I've seen this one".
//
// It can't see an idea. Open both and ask: what is the one thing people remember about theirs, and what about ours?
//
// Options:
//   --with URL   a source to compare with; repeat it for several
//   --out FILE   default .rda/same.json, which gate.py finish reads
//   --wait MS    extra time after loading (default 2500)
//
// Exit codes: 0 a blend, 1 too close to a source, 2 usage, or a page that couldn't be read.

import { mkdirSync, writeFileSync } from "node:fs";
import { dirname } from "node:path";
import { evaluate, launch, open } from "./lib/browser.mjs";
import { openable } from "./lib/local.mjs";

const args = process.argv.slice(2), VALUED = ["--with", "--out", "--wait"], LIMIT = 4;
const opt = (n, d) => { const i = args.indexOf(n); return i === -1 ? d : args[i + 1]; };
const [mine] = args.filter((a, i) => !a.startsWith("--") && !VALUED.includes(args[i - 1]));
const sources = args.filter((a, i) => args[i - 1] === "--with"), out = opt("--out", ".rda/same.json"), wait = Number(opt("--wait", 2500));
if (!mine || !sources.length) { console.error("Usage: node same.mjs <new page> --with <their current site> [--with <a reference>] [--out FILE]"); process.exit(2); }

/** In the page: what a visitor would recognise again. */
async function look() {
  const pause = (ms) => new Promise((r) => setTimeout(r, ms));
  for (let y = 0; y < Math.min(document.documentElement.scrollHeight, 16000); y += innerHeight * 0.8) { scrollTo(0, y); await pause(60); } // wake lazy pictures
  scrollTo(0, 0); await pause(300);
  const seen = (e) => e.checkVisibility?.({ checkVisibilityCSS: true }) !== false;
  const rgb = (c) => { const m = c.match(/[\d.]+/g)?.map(Number); return !m || m[3] === 0 ? null : m.slice(0, 3).map(Math.round); };
  const vivid = ([r, g, b]) => { const hi = Math.max(r, g, b), lo = Math.min(r, g, b); return hi > 60 && (hi - lo) / hi > 0.45; };
  const family = (s) => s.fontFamily.split(",")[0].replace(/["']/g, "").trim().toLowerCase();
  const add = (map, k, n) => map.set(k, (map.get(k) || 0) + n), most = (map) => [...map].sort((a, b) => b[1] - a[1])[0]?.[0] ?? null;
  const ground = new Map(), accent = new Map(), fonts = new Map(); let labels = 0;
  for (const e of [document.documentElement, ...document.querySelectorAll("body, body *")].slice(0, 6000)) {
    const r = e.getBoundingClientRect(), c = rgb(getComputedStyle(e).backgroundColor), area = r.width * r.height;
    if (!c || !area || !seen(e)) continue;
    if (area > 60000) add(ground, c.join(), area); else if (area > 300 && vivid(c)) add(accent, c.join(), area);
  }
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walk.nextNode()) {
    const e = walk.currentNode.parentElement, text = walk.currentNode.data.trim();
    if (!text || /^(SCRIPT|STYLE|NOSCRIPT|TEMPLATE)$/.test(e.tagName) || !seen(e)) continue;
    const s = getComputedStyle(e), c = rgb(s.color);
    add(fonts, family(s), text.length); if (c && vivid(c)) add(accent, c.join(), text.length * 60);
    if (parseFloat(s.fontSize) <= 14 && text.length <= 48 && /mono|courier|consol/i.test(s.fontFamily.split(",")[0])) labels++;
  }
  const pictures = [];
  for (const i of [...document.images].filter((i) => i.naturalWidth >= 120 && i.getBoundingClientRect().width * i.getBoundingClientRect().height > 15000).slice(0, 40)) {
    try {
      const c = document.createElement("canvas"); c.width = 9; c.height = 8; const x = c.getContext("2d"); x.drawImage(i, 0, 0, 9, 8);
      const d = x.getImageData(0, 0, 9, 8).data, grey = (px, py) => { const o = (py * 9 + px) * 4; return d[o] * 0.3 + d[o + 1] * 0.59 + d[o + 2] * 0.11; };
      let bits = ""; for (let py = 0; py < 8; py++) for (let px = 0; px < 8; px++) bits += grey(px, py) > grey(px + 1, py) ? 1 : 0;
      if (/01/.test(bits)) pictures.push(bits);
    } catch { /* a picture from another site can't be read */ }
  }
  const third = (r) => ["left", "middle", "right"][Math.min(2, Math.max(0, Math.floor(((r.left + r.width / 2) / innerWidth) * 3)))];
  const top = (sel) => [...document.querySelectorAll(sel)].filter((e) => { const r = e.getBoundingClientRect(); return seen(e) && r.width > 40 && r.height > 15 && r.top < innerHeight * 0.9 && r.bottom > 0; });
  const size = (e) => { const r = e.getBoundingClientRect(); return r.width * r.height; };
  const h = top("h1, h2")[0], big = top("img, video, canvas, [role=img]").filter((e) => size(e) > 40000 && size(e) < innerWidth * innerHeight * 0.8).sort((a, b) => size(b) - size(a))[0];
  const heading = document.querySelector("h1, h2");
  return { status: performance.getEntriesByType("navigation")[0]?.responseStatus || 0, ground: most(ground)?.split(",").map(Number) ?? [255, 255, 255], accent: most(accent)?.split(",").map(Number) ?? null, heading: heading && family(getComputedStyle(heading)), text: most(fonts), labels, pictures,
    screen: h && big ? `headline ${third(h.getBoundingClientRect())}, picture ${third(big.getBoundingClientRect())}` : null, words: document.body.innerText.slice(0, 60000) };
}

const hue = ([r, g, b]) => { const hi = Math.max(r, g, b), d = hi - Math.min(r, g, b) || 1; const h = hi === r ? ((g - b) / d) % 6 : hi === g ? (b - r) / d + 2 : (r - g) / d + 4; return (h * 60 + 360) % 360; };
const hex = (c) => "#" + c.map((v) => v.toString(16).padStart(2, "0")).join("");
const list = (text) => text.toLowerCase().replace(/[’']/g, "").match(/[\p{L}\p{N}]+/gu) || [];

/** Phrases of five words or more that stand in both texts, longest first. */
function phrases(a, b) {
  const A = list(a), at = new Map(), B = list(b), found = new Set(); B.forEach((_, i) => { const k = B.slice(i, i + 5).join(" "); if (i + 5 <= B.length && !at.has(k)) at.set(k, i); });
  for (let i = 0; i + 5 <= A.length; i++) {
    let j = at.get(A.slice(i, i + 5).join(" ")), n = 5; if (j === undefined) continue;
    while (A[i + n] && A[i + n] === B[j + n]) n++;
    found.add(A.slice(i, i + n).join(" ")); i += n - 1;
  }
  return [...found].sort((x, y) => y.length - x.length);
}

function compare(a, b) {
  const same = [], far = Math.hypot(...a.ground.map((v, i) => v - b.ground[i]));
  if (far <= 14) same.push(`background: ${hex(a.ground)}, theirs ${hex(b.ground)}`);
  if (a.accent && b.accent) { const d = Math.abs(hue(a.accent) - hue(b.accent)); if (Math.min(d, 360 - d) <= 14) same.push(`accent colour: ${hex(a.accent)}, theirs ${hex(b.accent)}`); }
  if (a.heading && a.heading === b.heading) same.push(`heading typeface: ${a.heading}`);
  if (a.text && a.text === b.text) same.push(`text typeface: ${a.text}`);
  if (a.labels >= 3 && b.labels >= 3) same.push(`small code-style labels: ${a.labels}, theirs ${b.labels}`);
  const shared = a.pictures.filter((p) => b.pictures.some((q) => [...p].filter((v, i) => v !== q[i]).length <= 8)).length;
  if (shared) same.push(`picture: ${shared} of the same`);
  const said = phrases(a.words, b.words);
  if (said.length >= 2 || said[0]?.split(" ").length >= 8) same.push(`words: ${said.slice(0, 3).map((s) => `"${s}"`).join(", ")}`);
  if (a.screen && a.screen === b.screen) same.push(`first screen: ${a.screen}`);
  return same;
}

let b;
const visit = async (url) => { const page = await openable(url); try { await open(b, page.url, { width: 1440, height: 900, settle: wait }); const seen = await evaluate(b, look); if (seen.status >= 400 || (seen.words.trim().length < 20 && !seen.pictures.length)) throw new Error(`${url} shows almost nothing (${seen.status || "no answer"}). Check the address.`); return seen; } finally { page.close?.(); } };
try {
  b = await launch();
  const ours = await visit(mine), results = [];
  for (const url of sources) {
    const same = compare(ours, await visit(url)), close = same.length >= LIMIT; results.push({ url, same, close });
    console.log(`${close ? "TOO CLOSE" : "OK"} to ${url}: ${same.length} of 8 in common${same.length ? "\n  - " + same.join("\n  - ") : ""}`.replace(/^OK to/, "Beside"));
  }
  await b.close();
  mkdirSync(dirname(out), { recursive: true }); writeFileSync(out, JSON.stringify({ page: mine, sources: results }, null, 2) + "\n");
  if (results.some((r) => r.close)) { console.log("\nThis is one source in new clothes. Keep what the user asked to keep, take the rest from the other references, and find the one thing only this page has."); process.exit(1); }
  console.log("\nBLEND: no single source shows through. A script can't see an idea, so open them side by side and check that too.");
} catch (e) { await b?.close(); console.error((e.blocked ? "BLOCKED  " : "Can't compare: ") + e.message); process.exit(2); }
