#!/usr/bin/env node
// Is the new page a blend, or one of its sources again?
//
//   node same.mjs http://localhost:3000 --own https://their-current-site.com --with https://the-target.com
//
// Give it what the user already has first, with --own, then the references you leaned on most. It scores what a visitor
// would recognise: the same picture (2), background, accent colour, typeface, small code-style labels, whole
// phrases, and the arrangement of the first screen (1 each). White or black pages and everybody's fonts don't
// count. At 4 points with the SAME source people will say "I've seen this one". Half of the text word for word
// is a copy, whatever the score. Only the user's own site is different: their facts and sentences are theirs to
// keep, so with --own shared words are named and not counted. The old look still counts.
//
// It can't see an idea. Open both and ask: what is the one thing people remember about theirs, and what about ours?
//
// Options:
//   --with URL   a source to compare with; repeat it for several
//   --own URL    the site this user already has. Never use it for somebody else's
//   --out FILE   default .rda/same.json, which gate.py finish reads
//   --wait MS    extra time after loading (default 2500)
//
// Exit codes: 0 a blend, 1 too close to a source, 2 usage, or a page that couldn't be read.

import { existsSync, mkdirSync, writeFileSync } from "node:fs";
import { dirname } from "node:path";
import { evaluate, launch, open, sleep } from "./lib/browser.mjs";
import { openable } from "./lib/local.mjs";

const args = process.argv.slice(2), VALUED = ["--with", "--own", "--out", "--wait"], LIMIT = 4;
const opt = (n, d) => { const i = args.indexOf(n); return i === -1 ? d : args[i + 1]; };
const [mine] = args.filter((a, i) => !a.startsWith("--") && !VALUED.includes(args[i - 1]));
const web = (u) => (/^[a-z]+:\/\//i.test(u) || existsSync(u) ? u : /^(localhost|127\.0\.0\.1)(:|\/|$)/i.test(u) ? "http://" + u : /^([\w-]+\.)+[a-z]{2,}(:\d+)?(\/|$)/i.test(u) && !/\.html?$/i.test(u) ? "https://" + u : u);
const named = (n) => args.filter((a, i) => args[i - 1] === n).map(web), own = named("--own"), sources = [...new Set([...own, ...named("--with")])], out = opt("--out", ".rda/same.json"), wait = Number(opt("--wait", 2500));
if (!mine || !sources.length) { console.error("Usage: node same.mjs <new page> [--own <their current site>] [--with <a reference>] [--out FILE]"); process.exit(2); }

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
  const pictures = [], elsewhere = [];
  for (const i of [...document.images].filter((i) => i.naturalWidth >= 120 && i.getBoundingClientRect().width * i.getBoundingClientRect().height > 15000).slice(0, 40)) {
    try {
      const c = document.createElement("canvas"); c.width = 9; c.height = 8; const x = c.getContext("2d"); x.drawImage(i, 0, 0, 9, 8);
      const d = x.getImageData(0, 0, 9, 8).data, grey = (px, py) => { const o = (py * 9 + px) * 4; return d[o] * 0.3 + d[o + 1] * 0.59 + d[o + 2] * 0.11; };
      let bits = ""; for (let py = 0; py < 8; py++) for (let px = 0; px < 8; px++) bits += grey(px, py) > grey(px + 1, py) ? 1 : 0;
      if (/01/.test(bits)) pictures.push(bits);
    } catch { if (/^https?:/.test(i.currentSrc)) elsewhere.push(i.currentSrc); }
  }
  const third = (r) => ["left", "middle", "right"][Math.min(2, Math.max(0, Math.floor(((r.left + r.width / 2) / innerWidth) * 3)))];
  const top = (sel) => [...document.querySelectorAll(sel)].filter((e) => { const r = e.getBoundingClientRect(); return seen(e) && r.width > 40 && r.height > 15 && r.top < innerHeight * 0.9 && r.bottom > 0; });
  const size = (e) => { const r = e.getBoundingClientRect(); return r.width * r.height; };
  const h = top("h1, h2")[0], big = top("img, video, canvas, [role=img]").filter((e) => size(e) > 40000 && size(e) < innerWidth * innerHeight * 0.8).sort((a, b) => size(b) - size(a))[0];
  const heading = document.querySelector("h1, h2");
  return { status: performance.getEntriesByType("navigation")[0]?.responseStatus || 0, ground: most(ground)?.split(",").map(Number) ?? [255, 255, 255], accent: most(accent)?.split(",").map(Number) ?? null, heading: heading && family(getComputedStyle(heading)), text: most(fonts), labels, pictures, elsewhere: elsewhere.slice(0, 12), canvas: top("canvas").some((e) => size(e) > innerWidth * innerHeight * 0.3),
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

const COMMON = /^(inter|inter variable|roboto|arial|helvetica|helvetica neue|system-ui|-apple-system|segoe ui|sans-serif|serif|times|times new roman|open sans|poppins|geist|ui-sans-serif)$/;
const plain = ([r, g, b]) => (Math.min(r, g, b) >= 244 || Math.max(r, g, b) <= 18) && Math.max(r, g, b) - Math.min(r, g, b) <= 1;

function compare(a, b, theirOwn) {
  const same = [], add = (points, text) => same.push({ points, text });
  const far = Math.hypot(...a.ground.map((v, i) => v - b.ground[i]));
  if (far <= 14 && !plain(a.ground) && !plain(b.ground)) add(1, `background: ${hex(a.ground)}, theirs ${hex(b.ground)}`);
  if (a.accent && b.accent) { const d = Math.abs(hue(a.accent) - hue(b.accent)); if (Math.min(d, 360 - d) <= 14) add(1, `accent colour: ${hex(a.accent)}, theirs ${hex(b.accent)}`); }
  const faces = [...new Set([a.heading === b.heading && a.heading, a.text === b.text && a.text])].filter((f) => f && !COMMON.test(f));
  if (faces.length) add(1, `typeface: ${faces.join(", ")}`);
  if (a.labels >= 3 && b.labels >= 3) add(1, `small code-style labels: ${a.labels}, theirs ${b.labels}`);
  const shared = a.pictures.filter((p) => b.pictures.some((q) => [...p].filter((v, i) => v !== q[i]).length <= 8)).length;
  if (shared) add(2, `same picture: ${shared}`);
  const said = phrases(a.words, b.words), total = list(a.words).length, share = total >= 20 ? said.reduce((n, s) => n + s.split(" ").length, 0) / total : 0;
  if (theirOwn) { if (share >= 0.1) add(0, `words: ${Math.round(share * 100)}% are kept from their own site, which is theirs to decide, so it isn't counted`); }
  else if (share >= 0.5) add(LIMIT, `text: ${Math.round(share * 100)}% of it is theirs, word for word, such as "${said[0]}"`);
  else if (said.length >= 2 || said[0]?.split(" ").length >= 8) add(1, `words: ${said.slice(0, 3).map((s) => `"${s}"`).join(", ")}`);
  if (a.screen && a.screen === b.screen) add(1, `first screen: ${a.screen}`);
  return same;
}

let b;
const visit = async (url) => {
  const page = await openable(url);
  try {
    await open(b, page.url, { width: 1440, height: 900, settle: wait });
    const seen = await evaluate(b, look), empty = seen.words.trim().length < 20 && !seen.pictures.length && !seen.elsewhere.length;
    if (seen.status >= 400 || (empty && !seen.canvas)) throw new Error(`${url} shows almost nothing${seen.status ? ` (${seen.status})` : ""}. Check the address.`);
    return { ...seen, eye: empty, unread: 0 };
  } finally { page.close?.(); }
};

/** Pictures kept on another server can't be read inside the page, so fetch them again and read them on an empty one. */
async function readElsewhere(pages) {
  if (!pages.some((p) => p.elsewhere.length)) return;
  await b.send("Page.navigate", { url: "about:blank" }); await sleep(200);
  for (const p of pages) {
    const files = await Promise.all(p.elsewhere.map(async (u) => {
      try { const r = await fetch(u, { signal: AbortSignal.timeout(8000) }), type = r.headers.get("content-type") || "", data = Buffer.from(await r.arrayBuffer()); return r.ok && /^image\//.test(type) && data.length < 6e6 ? `data:${type.split(";")[0]};base64,${data.toString("base64")}` : null; } catch { return null; }
    }));
    for (const f of files) {
      const bits = f && await evaluate(b, async (src) => {
        const i = new Image(); i.src = src; try { await i.decode(); } catch { return null; }
        const c = document.createElement("canvas"); c.width = 9; c.height = 8; const x = c.getContext("2d"); x.drawImage(i, 0, 0, 9, 8);
        const d = x.getImageData(0, 0, 9, 8).data, grey = (px, py) => { const o = (py * 9 + px) * 4; return d[o] * 0.3 + d[o + 1] * 0.59 + d[o + 2] * 0.11; };
        let out = ""; for (let py = 0; py < 8; py++) for (let px = 0; px < 8; px++) out += grey(px, py) > grey(px + 1, py) ? 1 : 0; return out;
      }, f);
      if (!bits) p.unread++; else if (/01/.test(bits)) p.pictures.push(bits);
    }
  }
}

try {
  b = await launch();
  const ours = await visit(web(mine)), theirs = [], results = [], failed = [];
  for (const url of sources) { try { theirs.push({ url, page: await visit(url) }); } catch (e) { failed.push(e.message); } }
  await readElsewhere([ours, ...theirs.map((t) => t.page)]);
  await b.close();
  for (const { url, page } of theirs) {
    if (page.eye || ours.eye) { results.push({ url, own: own.includes(url), same: [], points: 0, close: false, eye: true }); console.log(`BY EYE: ${url} or your page is drawn on a canvas, so there is nothing to measure. Put pictures of both side by side (pair.mjs).`); continue; }
    const same = compare(ours, page, own.includes(url)), points = same.reduce((n, s) => n + s.points, 0), close = points >= LIMIT;
    results.push({ url, own: own.includes(url), same: same.map((s) => s.text), points, close });
    console.log(`${close ? "TOO CLOSE to" : "Beside"} ${url}: ${points} points in common${close ? "" : `, ${LIMIT} is too many`}${same.map((s) => `\n  - ${s.text}`).join("")}`);
    if (ours.unread + page.unread) console.log(`  (${ours.unread + page.unread} pictures couldn't be read: compare those by eye)`);
  }
  mkdirSync(dirname(out), { recursive: true }); writeFileSync(out, JSON.stringify({ page: mine, sources: results }, null, 2) + "\n");
  if (results.some((r) => r.close)) { console.log("\nThis is one source in new clothes. Keep what the user asked to keep, take the rest from the other references, and find the one thing only this page has."); process.exit(1); }
  if (failed.length) { console.error("Not compared: " + failed.join(" ")); process.exit(2); }
  console.log("\nBLEND: no single source shows through. A script can't see an idea, so open them side by side and check that too.");
} catch (e) { await b?.close(); console.error((e.blocked ? "BLOCKED  " : "Can't compare: ") + e.message); process.exit(2); }
