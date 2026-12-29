#!/usr/bin/env node
// Take a great site apart by measuring it, so that it can be matched and not only admired.
//
//   node dissect.mjs https://an-award-site.com --out .rda/match
//   node dissect.mjs https://an-award-site.com --beside http://localhost:3000 --out .rda/match
//
// Scrolls through the page like a person and writes build-sheet.md: the tools it is made with, its
// type scale, colours by area, how long each part lasts, what stays put, what moves at another speed
// (and which), and its timing curves. It saves a frame at each stop and one sheet with all of them.
// With --beside it films your page at the same moments and puts the two next to each other.
//
// It measures how the thing is built. It never saves the site's words, pictures or code: those stay
// theirs, and yours have to be your own.
//
// Options:
//   --out DIR      default .rda/match
//   --beside URL   your page, to compare at the same moments
//   --steps N      stops down the page (default 12)
//   --wait MS      extra time after loading, for intros (default 3500)
//   --patience MS  how long to wait for a loading screen to finish (default 60000)
//   --enter TEXT   press the site's entrance first ("Enter"), never a consent button
//
// Exit codes: 0 done, 1 it never got past a loading screen, so the film and movement are missing, 2 usage, browser error, or the site refused.

import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { evaluate, imageVariety, launch, open, screenshot, sleep } from "./lib/browser.mjs";
import { openable } from "./lib/local.mjs";
import { contactSheets } from "./lib/sheet.mjs";

const args = process.argv.slice(2), VALUED = ["--out", "--beside", "--steps", "--wait", "--enter", "--patience"];
const opt = (n, d) => { const i = args.indexOf(n); return i === -1 ? d : args[i + 1]; };
const [target] = args.filter((a, i) => !a.startsWith("--") && !VALUED.includes(args[i - 1]));
const outDir = opt("--out", ".rda/match"), beside = opt("--beside", ""), steps = Math.max(3, Number(opt("--steps", 12))), wait = Number(opt("--wait", 3500)), enter = opt("--enter", ""), patience = Number(opt("--patience", 60000));
if (!target) { console.error("Usage: node dissect.mjs <url> [--beside <your url>] [--out DIR] [--steps 12] [--enter TEXT]"); process.exit(2); }
if (/\b(accept|agree|allow|consent|cookies?|buy|pay|order|delete)\b/i.test(enter)) { console.error("--enter only opens a site's entrance."); process.exit(2); }
const W = 1440, H = 900;
let stuck = false;

/** Great sites often open on a counter or a dot. An almost empty first screen means it's still loading. */
async function pastLoading(b) {
  for (const until = Date.now() + patience; ; await sleep(1200)) {
    if (imageVariety(await screenshot(b)).variedShare > 0.012) { await sleep(Math.min(wait, 2500)); return true; }
    if (Date.now() > until) return false;
  }
}

const TOOLS = [["GSAP", /ScrollTrigger|\bgsap\b/], ["Lenis smooth scroll", /\blenis\b/i], ["Locomotive Scroll", /locomotive-?scroll/i], ["Three.js", /WebGLRenderer|three\.module|THREE\.REVISION/], ["OGL", /\bogl\b/],
  ["PixiJS", /pixi\.js|PIXI\./], ["Motion (Framer Motion)", /framer-motion|motion\/react|useMotionValue/], ["Barba page transitions", /barba/i], ["Swiper", /\bswiper\b/i], ["Lottie", /lottie/i], ["Rive", /rive-app|\.riv\b/], ["Theatre.js", /theatre\/core/]];

/** In the page: everything that can be measured standing still. */
function still() {
  const seen = (e) => e.checkVisibility?.({ checkOpacity: true, checkVisibilityCSS: true }) !== false;
  const hex = (c) => { const m = c.match(/[\d.]+/g)?.map(Number); return !m || m[3] === 0 ? "" : "#" + m.slice(0, 3).map((v) => Math.round(v).toString(16).padStart(2, "0")).join(""); };
  const add = (map, k, n) => map.set(k, (map.get(k) || 0) + n), top = (map, n) => [...map].sort((a, b) => b[1] - a[1]).slice(0, n);
  const type = new Map(), ink = new Map(), ground = new Map(), timing = new Map();
  const words = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (words.nextNode()) {
    const n = words.currentNode, e = n.parentElement, len = n.data.trim().length;
    if (!len || !seen(e) || /^(SCRIPT|STYLE|NOSCRIPT)$/.test(e.tagName)) continue;
    const s = getComputedStyle(e), size = parseFloat(s.fontSize), lh = s.lineHeight === "normal" ? "normal" : +(parseFloat(s.lineHeight) / size).toFixed(2), ls = s.letterSpacing === "normal" ? 0 : +(parseFloat(s.letterSpacing) / size).toFixed(3);
    add(type, JSON.stringify([size, s.fontFamily.split(",")[0].replace(/["']/g, ""), s.fontWeight, lh, ls, s.textTransform === "none" ? "" : s.textTransform]), len); add(ink, hex(s.color), len);
  }
  const all = [...document.querySelectorAll("body, body *")].slice(0, 6000);
  for (const e of all) {
    const s = getComputedStyle(e), r = e.getBoundingClientRect(), bg = hex(s.backgroundColor);
    if (bg && r.width * r.height > 20000) add(ground, bg, Math.round(r.width * r.height));
    const d = s.transitionDuration.split(", ")[0]; if (parseFloat(d) > 0.05) add(timing, `${d} ${s.transitionTimingFunction.match(/^(cubic-bezier\([^)]*\)|steps\([^)]*\)|[\w-]+)/)?.[0]}`, 1);
  }
  const canvases = [...document.querySelectorAll("canvas")].map((c) => { const r = c.getBoundingClientRect(); return `${Math.round(r.width)}x${Math.round(r.height)}`; });
  return { screens: +(document.documentElement.scrollHeight / innerHeight).toFixed(1), type: top(type, 14).map(([k, n]) => [...JSON.parse(k), n]).sort((a, b) => b[0] - a[0]), ink: top(ink, 5), ground: top(ground, 7), timing: top(timing, 6),
    canvases, videos: document.querySelectorAll("video").length, images: [...document.images].filter((i) => i.getBoundingClientRect().width > 200).length,
    scripts: performance.getEntriesByType("resource").filter((r) => r.initiatorType === "script" || /\.m?js(\?|$)/.test(r.name)).map((r) => r.name), generator: document.querySelector("meta[name=generator]")?.content || "", next: !!document.querySelector("#__next, script[src*='/_next/']") };
}

/** In the page: where each sizeable thing is now, so that movement shows up between stops. */
function places() {
  window.__rda ??= [...document.querySelectorAll("body *")].filter((e) => { const r = e.getBoundingClientRect(); return r.width * r.height > innerWidth * innerHeight * 0.02 && !/^(SCRIPT|STYLE|BR|PATH|G)$/i.test(e.tagName); }).slice(0, 500);
  return { y: scrollY, at: window.__rda.map((e) => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return [Math.round(r.top + scrollY), Math.round(r.left), Math.round(r.width), Math.round(r.height), +s.opacity, s.position]; }) };
}
const names = () => window.__rda.map((e) => (e.tagName.toLowerCase() + (e.id ? "#" + e.id : "") + (typeof e.className === "string" && e.className.trim() ? "." + e.className.trim().split(/\s+/)[0] : "")).slice(0, 48));

async function visit(b, url, tag) {
  const page = await openable(url);
  try {
    await open(b, page.url, { width: W, height: H, settle: wait });
    if (enter) { await evaluate(b, (t) => { [...document.querySelectorAll("button, a, [role=button]")].find((e) => e.textContent.toLowerCase().includes(t.toLowerCase()))?.click(); }, enter); await sleep(wait); }
    if (!(await pastLoading(b))) { stuck = true; console.error(`${url} still showed an almost empty loading screen after ${patience / 1000} seconds. The film and the movement below are not of the real page: try --enter, a longer --patience, or a browser tool the user can see.`); }
    const facts = await evaluate(b, still), stops = [], shots = [];
    for (let i = 0; i < steps; i++) {
      await evaluate(b, async (f) => {
        const from = scrollY, to = (document.documentElement.scrollHeight - innerHeight) * f;
        for (let s = 1; s <= 14; s++) { scrollTo(0, from + ((to - from) * s) / 14); await new Promise((r) => requestAnimationFrame(() => r())); }
        await new Promise((r) => setTimeout(r, 450));
      }, i / (steps - 1));
      stops.push(await evaluate(b, places));
      const file = join(outDir, `${tag}-${String(i + 1).padStart(2, "0")}.png`); writeFileSync(file, await screenshot(b));
      shots.push({ file, group: tag === "frame" ? "theirs" : "mine", label: `${Math.round((i / (steps - 1)) * 100)}%`, width: W, height: H / 1.5 });
    }
    return { facts, stops, shots, names: await evaluate(b, names) };
  } finally { page.close?.(); }
}

/** What moves differently from the page: pinned blocks, slower or faster layers, growth and fading. */
function movement({ stops, names }) {
  const pinned = new Map(), layers = [], grows = [], fades = [];
  names.forEach((name, i) => {
    const near = stops.filter((s) => { const [top, , , h] = s.at[i]; return top + h > s.y - H && top < s.y + 2 * H; });
    if (near.length < 2) return;
    let rate = 0, n = 0;
    for (let k = 1; k < near.length; k++) { const dy = near[k].y - near[k - 1].y; if (dy > 40) { rate += (near[k].at[i][0] - near[k - 1].at[i][0]) / dy; n++; } }
    rate = n ? rate / n : 0;
    const w = near.map((s) => s.at[i][2]), o = near.map((s) => s.at[i][4]), px = near[0].at[i], size = `${px[2]}x${px[3]}`;
    if (px[5] === "fixed" || (px[5] === "sticky" && Math.abs(rate) > 0.2) || rate > 0.92) { const span = near.filter((s, k) => k && s.at[i][0] !== near[k - 1].at[i][0]).length; if (span) pinned.set(`${name} (${size})`, Math.max(pinned.get(`${name} (${size})`) || 0, +((near.at(-1).y - near[0].y) / H).toFixed(1))); }
    else if (Math.abs(rate) > 0.04) layers.push([name, size, +rate.toFixed(2)]);
    if (Math.max(...w) > Math.min(...w) * 1.08 && Math.min(...w) > 0) grows.push([name, `${Math.min(...w)}px to ${Math.max(...w)}px wide`]);
    if (Math.max(...o) - Math.min(...o) > 0.5) fades.push(name);
  });
  return { pinned: [...pinned].slice(0, 8), layers: layers.sort((a, b) => Math.abs(b[2]) - Math.abs(a[2])).slice(0, 12), grows: grows.slice(0, 8), fades: [...new Set(fades)].slice(0, 8) };
}

async function toolsIn(urls) {
  const found = new Set();
  await Promise.all(urls.slice(0, 30).map(async (u) => {
    try { const text = u + (await (await fetch(u, { signal: AbortSignal.timeout(9000) })).text()).slice(0, 3e6); for (const [name, re] of TOOLS) if (re.test(text)) found.add(name); } catch {}
  }));
  return [...found].sort();
}

let b;
try {
  mkdirSync(outDir, { recursive: true });
  b = await launch();
  const theirs = await visit(b, target, "frame"), f = theirs.facts, m = movement(theirs), tools = await toolsIn(f.scripts);
  const total = (rows) => rows.reduce((s, r) => s + r[1], 0) || 1, share = (rows) => rows.map(([k, n]) => `${k || "clear"} ${Math.round((n / total(rows)) * 100)}%`).join(", ");
  const list = (rows, none) => (rows.length ? rows.map((r) => "- " + r).join("\n") : "- " + none);
  writeFileSync(join(outDir, "build-sheet.md"), `# Build sheet: ${new URL(target, "file://").host || target}
Measured at ${W} x ${H}. How it's built, not what it says: words, pictures, logo and code are theirs.

## Made with
${list([...tools, ...(f.next ? ["Next.js"] : []), ...(f.generator ? [f.generator] : [])], "nothing recognised: look at the frames for how it moves")}
- ${f.canvases.length} canvas (${f.canvases.join(", ") || "none"}), ${f.videos} videos, ${f.images} large pictures

## Length
${f.screens} screens of scrolling.

## Type (size, family, weight, line height, letter spacing in em, share of characters)
${list(f.type.map(([s, fam, w, lh, ls, tt, n]) => `${s}px ${fam} ${w}, line ${lh}, spacing ${ls}${tt ? ", " + tt : ""} (${n} characters)`), "none")}

## Colour
- Grounds by area: ${share(f.ground)}
- Text by amount: ${share(f.ink)}

## Movement while scrolling
Stays put:
${list(m.pinned.map(([n, s]) => `${n} stays put for about ${s} screens`), "nothing pinned")}
Moves at its own speed (0 is with the page, 1 is standing still, below 0 is faster):
${list(m.layers.map(([n, s, r]) => `${n} (${s}) ${r}`), "no separate layers measured")}
Grows or shrinks:
${list(m.grows.map(([n, s]) => `${n}: ${s}`), "nothing")}
Fades: ${m.fades.join(", ") || "nothing"}

## Timing (how often each is used)
${list(f.timing.map(([k, n]) => `${k} (${n})`), "no CSS transitions: the timing is in scripts, read it from the frames")}

## What a script can't see
Open contact-sheet-1.png and write here: what happens at each stop, what the pictures are of, where the light comes from, and the one second you'd show a friend.
`);
  let mine = null;
  if (beside) mine = await visit(b, beside, "mine");
  const sheets = await contactSheets(b, theirs.shots, outDir), pairs = [];
  if (mine) {
    const { copyFileSync, mkdtempSync, rmSync } = await import("node:fs"), { tmpdir } = await import("node:os"), dir = mkdtempSync(join(tmpdir(), "rda-beside-"));
    const both = await contactSheets(b, theirs.shots.flatMap((s, i) => [{ ...s, group: `at ${s.label}`, label: "theirs" }, { ...mine.shots[i], group: `at ${s.label}`, label: "mine" }]), dir);
    both.forEach((p, i) => { const to = join(outDir, `beside-${i + 1}.png`); copyFileSync(p, to); pairs.push(to); }); rmSync(dir, { recursive: true, force: true });
  }
  await b.close();
  console.log(`Measured. Read ${join(outDir, "build-sheet.md")}, then open:\n  ${[...sheets, ...pairs].join("\n  ")}`);
  if (pairs.length) console.log("Theirs and mine, moment by moment. Where mine is emptier, slower, flatter or smaller, that's the work left.");
  process.exit(stuck ? 1 : 0);
} catch (e) {
  await b?.close();
  console.error((e.blocked ? "BLOCKED  " : "Dissect failed: ") + e.message);
  process.exit(2);
}
