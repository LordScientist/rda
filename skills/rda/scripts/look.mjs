#!/usr/bin/env node
// Take pictures of pages so they can be judged by looking, not from memory or code.
//
//   node look.mjs https://example.com ./index.html --out .rda/refs
//   node look.mjs http://localhost:3000 --frames 6 --out .rda/look
//
//   node look.mjs --screens .rda/screens.md --base http://localhost:3000 --theme light,dark --sheet --parts 0
//
// For each target and width it saves a full-page image, plus the page cut into
// screen-sized parts: a tall full-page image shrinks to illegibility when viewed,
// so judge details from the parts and use the full page for overall rhythm. With --frames N it
// also scrolls down the page and saves N screen-sized frames, which is the only
// honest way to see scroll-driven work (3D scenes, pinned sections, reveals):
// a full-page capture shows such pages in their first state only.
//
// It also prints the fonts each page really uses (headings and text), read from
// computed styles, so references can be described from fact, not from memory.
//
// Local files are opened through a small server on this machine, so CSS masks and modules work
// as they would online, and files a page asks for that don't exist are named.
//
// Options:
//   --out DIR          where to save (default .rda/look)
//   --widths 1440,390  viewport widths (default desktop and mobile)
//   --parts N          save up to N screen-sized parts of each page (default 8; 0 for none)
//   --frames N         also save N frames down the page at each width
//   --theme light,dark capture in each colour scheme (emulates the system setting). For an app that
//                      saves its own theme, put that setting in the --storage file:
//                      { ..., themes: { dark: { localStorage: {...} }, light: { localStorage: {...} } } }
//   --screens FILE     capture every screen listed in FILE, one per line starting with its route
//                      (- [ ] /courses Course list); lines without a route are listed as not captured
//   --base URL         the site those routes belong to
//   --sheet            also save contact-sheet-N.png: every capture side by side, one row per screen,
//                      showing the first screen and a half of each page
//   --point "CSS"      instead of the whole page, save a close-up with everything matching CSS outlined
//                      and numbered; repeat it for each thing a comment could mean, then ask the user which
//   --storage FILE     restore saved localStorage/sessionStorage first, to see screens behind a sign-in
//                      (JSON: { origin, localStorage: {...}, sessionStorage: {...} }; saved on one
//                      localhost port, it works on every other)
//   --enter "TEXT"     press the button or link with this text first, for sites that wait behind an entrance
//                      ("Enter", "View site"). Never for cookie or consent buttons: those are the user's to press
//   --enter-wait MS    how long to wait for that entrance to be ready (default 20000)
//   --wait MS          extra time after load, for intros and 3D scenes (default 1200)
//
// Exit codes: 0 done, 1 a page looked blank, some captures failed, a page's files were missing, a theme
// or sign-in wasn't applied, or a --point or --enter matched nothing, 2 usage or browser error, or nothing captured.

import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { basename, join } from "node:path";
import { evaluate, imageDifference, imageVariety, launch, open, sameSite, screenshot, sleep, storageOrigin, storageScript } from "./lib/browser.mjs";
import { isWeb, openable } from "./lib/local.mjs";
import { pointAt } from "./lib/point.mjs";
import { readScreens } from "./lib/screens.mjs";
import { contactSheets } from "./lib/sheet.mjs";

const args = process.argv.slice(2);
const VALUED = ["--out", "--widths", "--frames", "--wait", "--parts", "--storage", "--theme", "--screens", "--base", "--point", "--enter", "--enter-wait"];
const opt = (n, d) => { const i = args.indexOf(n); return i === -1 ? d : args[i + 1]; };
const points = args.flatMap((a, i) => (args[i - 1] === "--point" ? [a] : []));
// A list of URLs that arrived as one argument (zsh doesn't split "$URLS"; quoted lists don't either)
// is split here. A local path with spaces stays whole, because its pieces aren't all URLs.
const splitList = (a) => { const p = a.trim().split(/\s+/); return p.length > 1 && p.every((x) => /^[a-z]+:\/\//i.test(x)) ? p : [a]; };
const targets = args.filter((a, i) => !a.startsWith("--") && !VALUED.includes(args[i - 1])).flatMap(splitList);
let manual = [];
if (opt("--screens", "")) {
  const list = readScreens(readFileSync(opt("--screens"), "utf8")), base = opt("--base", "").replace(/\/$/, "");
  const fail = (why) => { console.error(`${opt("--screens")}: ${why}`); process.exit(2); };
  if (!list.routes.length) fail("no routes found. Start each screen's line with its route, like: - [ ] /courses Course list");
  if (!base && list.routes.some((r) => r.startsWith("/"))) fail("its routes need a site: add --base http://localhost:3000");
  targets.push(...list.routes.map((r) => (r.startsWith("/") ? base + r : r)));
  manual = list.manual;
}
if (!targets.length) {
  console.error("Usage: node look.mjs <url-or-file> [more ...] [--screens FILE --base URL] [--out DIR] [--widths 1440,390] [--theme light,dark] [--sheet] [--frames N] [--point CSS ...] [--wait MS]");
  process.exit(2);
}
const outDir = opt("--out", ".rda/look");
const widths = opt("--widths", "1440,390").split(",").map(Number).filter(Boolean);
const frames = Number(opt("--frames", 0));
const wait = Number(opt("--wait", 1200));
const parts = Number(opt("--parts", 8));
const enter = opt("--enter", ""), enterWait = Number(opt("--enter-wait", 20000));
if (/\b(accept|agree|allow|consent|cookies?|buy|pay|order|delete)\b/i.test(enter)) {
  console.error("--enter only opens a site's entrance. Consent, payment and deletion buttons are for the user to press.");
  process.exit(2);
}
const storage = opt("--storage", ""), savedOn = storageOrigin(storage);
// [""] means one capture, in whatever scheme the browser defaults to.
const themes = opt("--theme", "").split(",").map((s) => s.trim());
const unknown = themes.filter((s) => s && s !== "light" && s !== "dark");
if (unknown.length) { console.error(`Unknown --theme ${unknown.join(", ")}: use light, dark or light,dark.`); process.exit(2); }

// Short, readable names: the file name for local files, host and path for web pages.
const slug = (u) => {
  const s = /^[a-z]+:\/\//i.test(u) ? u.replace(/^[a-z]+:\/\/(www\.)?/i, "").replace(/[?#].*$/, "").replace(/\/index\.html?$/, "")
    : basename(u).replace(/\.[a-z0-9]+$/i, "");
  return s.replace(/[^a-z0-9]+/gi, "-").toLowerCase().slice(0, 60).replace(/^-+|-+$/g, "") || "page";
};

// Two targets can share a name (/goals?tab=open and ?tab=done): number the later ones, never overwrite.
const taken = new Set();
const uniqueSlug = (u) => { const s = slug(u); let name = s; for (let i = 2; taken.has(name); i++) name = `${s}-${i}`; taken.add(name); return name; };

// How a target is named on the contact sheet: just the path for a local app.
const shown = (u) => u.replace(/^https?:\/\/(localhost|127\.0\.0\.1|\[::1\])(:\d+)?(?=\/)/i, "").replace(/^https?:\/\/(www\.)?/i, "");

mkdirSync(outDir, { recursive: true });
// Named as they are saved, so a run that is stopped halfway still says what it has.
const keep = (line) => { if (!saved.length) console.log("Saved:"); saved.push(line); console.log("  " + line); };
let b, blank = 0, skipped = 0;
const saved = [], shots = [], fontNotes = [], sameThemes = [], absent = [], pointed = [], notFound = [], notEntered = [];
let sheets = [];
try {
  b = await launch();
  for (const target of targets) {
    let left = widths.length * themes.length, site;
    try { site = await openable(target); } catch (e) { skipped += left; console.error(`SKIP  ${target}: ${e.message}`); continue; }
    const { url } = site, base = uniqueSlug(target);
    visits: for (const w of widths) {
      const h = w < 768 ? 844 : 900, byTheme = {};
      for (const theme of themes) {
        const name = `${base}-${w}${theme && "-" + theme}`;
        try {
          await open(b, url, { width: w, height: h, mobile: w < 768, settle: wait, theme, beforeLoad: storageScript(storage, theme) });
        } catch (e) {
          // A site that refuses or ignores one visit will do the same at every size: say so and leave it alone.
          if (e.giveUp) { skipped += left; console.error(`${e.blocked ? "BLOCKED" : "SKIP"}  ${target}: ${e.message}`); break visits; }
          skipped++; left--; console.error(`SKIP  ${target} at ${w}px${theme && ` in ${theme}`}: ${e.message}`); continue;
        }
        left--;
        if (enter) {
          const inside = await evaluate(b, async (text, ms) => {
            const named = (e) => `${e.textContent} ${e.getAttribute("aria-label") || ""}`.replace(/\s+/g, " ").toLowerCase().includes(text.toLowerCase());
            for (const until = Date.now() + ms; Date.now() < until; await new Promise((r) => setTimeout(r, 150))) {
              const e = [...document.querySelectorAll("button, a, [role=button]")].find((e) => named(e) && !e.disabled && e.checkVisibility?.() !== false);
              if (e) { e.click(); return true; }
            }
            return false;
          }, enter, enterWait);
          if (inside) await sleep(Math.max(wait, 600)); else notEntered.push(name);
        }
        if (w === widths[0] && theme === themes[0]) {
          const f = await evaluate(b, () => {
            const face = (sel) => { const e = document.querySelector(sel); if (!e) return null; const s = getComputedStyle(e); return `${s.fontFamily.split(",")[0].replace(/["']/g, "")} ${s.fontWeight}`; };
            return { headings: face("h1") || face("h2"), text: face("main p") || face("p") };
          });
          fontNotes.push(`${base}: headings ${f.headings || "none found"}; text ${f.text || "none found"}`);
        }
        if (points.length) {
          const p = await pointAt(b, points, h);
          if (p.invalid.length) throw new Error(`${p.invalid.join(", ")}: not a valid CSS selector.`);
          for (const s of p.shots) {
            const f = join(outDir, `${name}-point${p.shots.length > 1 ? s.numbers.join("") : ""}.png`);
            writeFileSync(f, s.png);
            keep(f);
          }
          if (p.notes.length) pointed.push(`${name}: ${p.notes.join(", ")}`);
          for (const s of p.missing) notFound.push(`${name}: ${s}`);
          continue;
        }
        const file = join(outDir, `${name}.png`);
        const png = await screenshot(b, { full: true });
        writeFileSync(file, png);
        if (theme) byTheme[theme] = png;
        shots.push({ file, group: shown(target), label: `${w}px ${theme}`, width: w, height: h });
        const v = imageVariety(png);
        const isBlank = v.variedShare < 0.004;
        if (isBlank) blank++;
        keep(file + (isBlank ? "   <- looks blank: check the page loaded and isn't waiting on a script" : ""));
        if (parts > 0 && !isBlank) {
          // Parts a little taller than the screen, so sections are seen whole more often.
          const pageH = Math.min(12000, await evaluate(b, () => Math.max(document.documentElement.scrollHeight, document.body?.scrollHeight || 0)));
          const partH = Math.round(h * 1.5), n = Math.min(parts, Math.ceil(pageH / partH));
          if (n > 1) {
            for (let i = 0; i < n; i++) {
              const y = i * partH, f = join(outDir, `${name}-part${i + 1}.png`);
              writeFileSync(f, await screenshot(b, { clip: { x: 0, y, width: w, height: Math.min(partH, pageH - y) } }));
              keep(f);
            }
            if (pageH > n * partH) keep(`(parts cover the top ${n * partH}px of ${pageH}px; raise --parts to see the rest)`);
          }
        }
        if (frames > 0) {
          const total = await evaluate(b, () => Math.max(document.documentElement.scrollHeight, document.body?.scrollHeight || 0) - innerHeight);
          for (let i = 0; i < frames; i++) {
            const y = frames === 1 ? 0 : Math.round((total * i) / (frames - 1));
            // Scroll in steps so scroll-driven animation sees continuous movement.
            await evaluate(b, async (to) => {
              const from = scrollY, steps = 12;
              for (let s = 1; s <= steps; s++) { scrollTo(0, from + ((to - from) * s) / steps); await new Promise((r) => requestAnimationFrame(() => r())); }
            }, y);
            await sleep(700);
            const f = join(outDir, `${name}-frame${i + 1}.png`);
            writeFileSync(f, await screenshot(b));
            keep(f);
          }
        }
      }
      if (byTheme.light && byTheme.dark && imageDifference(byTheme.light, byTheme.dark) < 0.01) sameThemes.push(`${base} at ${w}px`);
    }
    for (const f of site.missing) absent.push(`${f}  (asked for by ${target})`);
    site.close();
  }
  if (args.includes("--sheet") && shots.length) sheets = await contactSheets(b, shots, outDir);
  b.close();
} catch (e) {
  if (b) b.close();
  console.error("Look failed: " + e.message);
  process.exit(2);
}
const wanted = targets.length * widths.length * themes.length;
const lost = notFound.length ? `Not found or not visible:\n  ${notFound.join("\n  ")}` : "";
if (!saved.length && lost) { console.error(`Nothing was captured. ${lost}`); process.exit(2); }
if (!saved.length) {
  console.error(`Nothing was captured: all ${wanted} capture(s) failed (see the SKIP and BLOCKED lines above). Check each URL or path is right and the server is running.`);
  process.exit(2);
}
if (pointed.length) console.log("\nNumbered on the picture:\n  " + pointed.join("\n  "));
if (lost) console.log("\n" + lost);
if (notEntered.length) console.log(`\nNo entrance called "${enter}" was ready on:\n  ${notEntered.join("\n  ")}\nThese pictures show the page as it stood outside.`);
if (sheets.length) console.log("\nContact sheets (start here, then open the full images for detail):\n  " + sheets.join("\n  "));
if (skipped) console.log(`\n${skipped} of ${wanted} capture(s) failed (see the SKIP and BLOCKED lines above); the list is incomplete.`);
if (manual.length) console.log(`\nNot captured, because a URL alone doesn't reach them. Open each one and capture it yourself:\n  ${manual.join("\n  ")}`);
const notRestored = targets.filter((x) => isWeb(x) && !sameSite(savedOn, new URL(x).origin));
if (notRestored.length) console.log(`\nStorage not restored: ${storage} was saved on ${savedOn}, not on:\n  ${notRestored.join("\n  ")}
These pages were captured signed out.`);
if (absent.length) console.log(`\nMissing files, so the captures show gaps where these belong:\n  ${absent.join("\n  ")}`);
if (sameThemes.length) console.log(`\nTheme not applied:\n  ${sameThemes.map((s) => s + ": light and dark look the same").join("\n  ")}
The page has one theme, or it saves its own setting: add that setting under "themes" in the --storage file.`);
if (fontNotes.length) console.log("\nFonts in use (computed styles):\n  " + fontNotes.join("\n  "));
console.log(`
Open every image above and look before you judge or describe the page.
Note in .rda/looks.md, one line each: the file, what you actually see, and what it means for the design.`);
process.exit(blank || skipped || sameThemes.length || notRestored.length || absent.length || notFound.length || notEntered.length ? 1 : 0);
