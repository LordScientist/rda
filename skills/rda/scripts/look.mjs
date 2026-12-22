#!/usr/bin/env node
// Take pictures of pages so they can be judged by looking, not from memory or code.
//
//   node look.mjs https://example.com ./index.html --out .rda/refs
//   node look.mjs http://localhost:3000 --frames 6 --out .rda/look
//
// For each target and width it saves a full-page image. With --frames N it
// also scrolls down the page and saves N screen-sized frames, which is the only
// honest way to see scroll-driven work (3D scenes, pinned sections, reveals):
// a full-page capture shows such pages in their first state only.
//
// Options:
//   --out DIR          where to save (default .rda/look)
//   --widths 1440,390  viewport widths (default desktop and mobile)
//   --frames N         also save N frames down the page at each width
//   --wait MS          extra time after load, for intros and 3D scenes (default 1200)
//
// Exit codes: 0 done, 1 a page looked blank, 2 usage or browser error.

import { mkdirSync, writeFileSync } from "node:fs";
import { basename, join } from "node:path";
import { evaluate, imageVariety, launch, open, screenshot, sleep, toUrl } from "./lib/browser.mjs";

const args = process.argv.slice(2);
const VALUED = ["--out", "--widths", "--frames", "--wait"];
const opt = (n, d) => { const i = args.indexOf(n); return i === -1 ? d : args[i + 1]; };
const targets = args.filter((a, i) => !a.startsWith("--") && !VALUED.includes(args[i - 1]));
if (!targets.length) {
  console.error("Usage: node look.mjs <url-or-file> [more ...] [--out DIR] [--widths 1440,390] [--frames N] [--wait MS]");
  process.exit(2);
}
const outDir = opt("--out", ".rda/look");
const widths = opt("--widths", "1440,390").split(",").map(Number).filter(Boolean);
const frames = Number(opt("--frames", 0));
const wait = Number(opt("--wait", 1200));

// Short, readable names: the file name for local files, host and path for web pages.
const slug = (u) => {
  const s = /^[a-z]+:\/\//i.test(u) ? u.replace(/^[a-z]+:\/\/(www\.)?/i, "").replace(/[?#].*$/, "").replace(/\/index\.html?$/, "")
    : basename(u).replace(/\.[a-z0-9]+$/i, "");
  return s.replace(/[^a-z0-9]+/gi, "-").toLowerCase().slice(0, 60).replace(/^-+|-+$/g, "") || "page";
};

mkdirSync(outDir, { recursive: true });
let b, blank = 0;
const saved = [];
try {
  b = await launch();
  for (const target of targets) {
    const url = toUrl(target), base = slug(target);
    for (const w of widths) {
      const h = w < 768 ? 844 : 900;
      try {
        await open(b, url, { width: w, height: h, mobile: w < 768, settle: wait });
      } catch (e) { console.error(`SKIP  ${target} at ${w}px: ${e.message}`); continue; }
      const file = join(outDir, `${base}-${w}.png`);
      const png = await screenshot(b, { full: true });
      writeFileSync(file, png);
      const v = imageVariety(png);
      const isBlank = v.variedShare < 0.004;
      if (isBlank) blank++;
      saved.push(file + (isBlank ? "   <- looks blank: check the page loaded and isn't waiting on a script" : ""));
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
          const f = join(outDir, `${base}-${w}-frame${i + 1}.png`);
          writeFileSync(f, await screenshot(b));
          saved.push(f);
        }
      }
    }
  }
  b.close();
} catch (e) {
  if (b) b.close();
  console.error("Look failed: " + e.message);
  process.exit(2);
}
console.log("Saved:\n  " + saved.join("\n  "));
console.log(`
Open every image above and look before you judge or describe the page.
Note in .rda/looks.md, one line each: the file, what you actually see, and what it means for the design.`);
process.exit(blank ? 1 : 0);
