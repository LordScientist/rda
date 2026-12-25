#!/usr/bin/env node
// Render fonts so they can be judged by looking, not by name.
//
//   node specimen.mjs "Fraunces" "Hanken Grotesk" --text "Hand-thrown stoneware" --out .rda/fonts
//
// Verifies each font with check_fonts.py, loads every available weight from
// Google Fonts or Fontshare, and renders one specimen image: each face at
// display size, a weight ladder, a size ladder, its character set and the
// letters people confuse (Il1 O0 rn/m), then, for two or more fonts, the pair
// working together as a headline over body text. It also confirms in the
// browser that every face really loaded, so the image never shows a fallback.
//
// Options:
//   --text "..."       headline to set (use a real one from the brief)
//   --paragraph "..."  body text to set (use real copy where possible)
//   --bg "#hex" --ink "#hex"   colours for the specimen (default warm white, near black)
//   --out DIR          where to save (default .rda/fonts)
//   --name NAME        image file name (default from the font names)
//
// Exit codes: 0 rendered, 1 a font is missing or didn't load, 2 usage or browser error,
// 3 a font service couldn't be reached.

import { execFileSync } from "node:child_process";
import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { evaluate, launch, open, screenshot } from "./lib/browser.mjs";

const args = process.argv.slice(2);
const VALUED = ["--text", "--paragraph", "--bg", "--ink", "--out", "--name"];
const opt = (n, d) => { const i = args.indexOf(n); return i === -1 ? d : args[i + 1]; };
const fonts = args.filter((a, i) => !a.startsWith("--") && !VALUED.includes(args[i - 1]));
if (!fonts.length) {
  console.error('Usage: node specimen.mjs "Font One" ["Font Two" ...] [--text "..."] [--paragraph "..."] [--out DIR]');
  process.exit(2);
}
const headline = opt("--text", "Quiet craft, made to last");
const paragraph = opt("--paragraph", "Good type disappears into reading. This paragraph shows the face at body size: " +
  "watch the rhythm of the lines, the openness of letters like a, e and s, and whether the italics feel like the same voice. " +
  "Numbers matter too: 1,204 orders shipped on 18 March, 7.5% faster than in 2025.");
const bg = opt("--bg", "#F7F5F0"), ink = opt("--ink", "#1B1B1F");
const outDir = opt("--out", ".rda/fonts");
const name = opt("--name", fonts.map((f) => f.toLowerCase().replace(/[^a-z0-9]+/g, "-")).join("+"));

// 1. Verify every font and get its exact name, weights and stylesheet.
const here = dirname(fileURLToPath(import.meta.url));
let info;
for (const py of ["python3", "python"]) {
  try {
    info = JSON.parse(execFileSync(py, [join(here, "check_fonts.py"), "--json", ...fonts], { encoding: "utf8", timeout: 120000 }));
    break;
  } catch (e) {
    if (e.code !== "ENOENT" && e.stdout) { try { info = JSON.parse(e.stdout); break; } catch {} }
  }
}
if (!info) { console.error("Could not run scripts/check_fonts.py (needs Python 3 and internet)."); process.exit(2); }
const missing = info.filter((f) => f.found === false), unknown = info.filter((f) => f.found === null);
if (missing.length) { console.error("Not on Google Fonts or Fontshare: " + missing.map((f) => f.name + (f.close?.length ? ` (did you mean ${f.close.join(" or ")}?)` : "")).join(", ") + ". Check the spelling or pick another font."); process.exit(1); }
if (unknown.length) { console.error("Couldn't check: " + unknown.map((f) => `${f.name} (${f.error})`).join(", ") + ". Try again."); process.exit(3); }

// 2. Build the specimen page.
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const fam = (f) => `'${f.exact_name}', ${/serif/i.test(f.exact_name) && !/sans/i.test(f.exact_name) ? "serif" : "sans-serif"}`;
const LABEL = "font: 500 13px/1.4 ui-monospace, Menlo, Consolas, monospace; letter-spacing: 0.02em; opacity: .6";
const section = (f) => {
  const mid = f.weights.includes(400) ? 400 : f.weights[Math.floor(f.weights.length / 2)];
  const heavy = Math.max(...f.weights);
  return `
  <section>
    <div style="${LABEL}">${esc(f.exact_name)} · ${esc(f.source)} · weights ${f.weights.join(" ")}${f.italic ? " · italic" : ""}</div>
    <div style="font-family:${fam(f)}; font-weight:${heavy >= 700 ? 700 : heavy}; font-size:104px; line-height:1.02; letter-spacing:-0.02em; margin:18px 0 26px">${esc(headline)}</div>
    <div class="grid">
      <div>
        <div style="${LABEL}">weights</div>
        ${f.weights.map((w) => `<div style="font-family:${fam(f)}; font-weight:${w}; font-size:30px; line-height:1.3; white-space:nowrap; overflow:hidden"><span style="${LABEL}; display:inline-block; width:44px">${w}</span>${esc(headline)}</div>`).join("")}
        ${f.italic ? `<div style="font-family:${fam(f)}; font-style:italic; font-weight:${f.source === "Google Fonts" ? 400 : mid}; font-size:30px; line-height:1.3"><span style="${LABEL}; display:inline-block; width:44px">ital</span>${esc(headline)}</div>` : ""}
      </div>
      <div>
        <div style="${LABEL}">sizes, weight ${mid}</div>
        ${[14, 16, 20, 28, 44].map((s) => `<div style="font-family:${fam(f)}; font-weight:${mid}; font-size:${s}px; line-height:1.35; white-space:nowrap; overflow:hidden"><span style="${LABEL}; display:inline-block; width:44px">${s}</span>${esc(headline)}</div>`).join("")}
        <div style="${LABEL}; margin-top:18px">characters</div>
        <div style="font-family:${fam(f)}; font-weight:${mid}; font-size:26px; line-height:1.4">ABCDEFGHIJKLMNOPQRSTUVWXYZ<br>abcdefghijklmnopqrstuvwxyz<br>0123456789 &amp; ? ! ‘ ’ “ ” – — € £ $ % @</div>
        <div style="${LABEL}; margin-top:18px">letters people confuse</div>
        <div style="font-family:${fam(f)}; font-weight:${mid}; font-size:40px; letter-spacing:0.04em">Il1| O0o rn m cl d</div>
      </div>
    </div>
    <div style="${LABEL}; margin-top:22px">body, 17px / 1.6, weight ${mid}</div>
    <p style="font-family:${fam(f)}; font-weight:${mid}; font-size:17px; line-height:1.6; max-width:34em; margin:8px 0 0">${esc(paragraph)}</p>
  </section>`;
};
const pair = info.length >= 2 ? `
  <section>
    <div style="${LABEL}">together: ${esc(info[0].exact_name)} over ${esc(info[1].exact_name)}</div>
    <div style="max-width:1000px; margin-top:20px">
      <div style="font-family:${fam(info[0])}; font-weight:${Math.max(...info[0].weights) >= 700 ? 700 : Math.max(...info[0].weights)}; font-size:72px; line-height:1.04; letter-spacing:-0.02em">${esc(headline)}</div>
      <p style="font-family:${fam(info[1])}; font-size:20px; line-height:1.55; max-width:32em; margin:22px 0 0; opacity:.85">${esc(paragraph.split(". ")[0])}.</p>
      <div style="font-family:${fam(info[0])}; font-weight:600; font-size:30px; margin:40px 0 8px">A smaller heading</div>
      <p style="font-family:${fam(info[1])}; font-size:17px; line-height:1.6; max-width:34em; margin:0">${esc(paragraph)}</p>
    </div>
  </section>` : "";
const html = `<!doctype html><html><head><meta charset="utf-8">
${info.map((f) => `<link rel="stylesheet" href="${esc(f.css_all || f.css)}">`).join("\n")}
<style>body{margin:0;background:${bg};color:${ink};padding:56px 64px} section{padding:36px 0 48px;border-bottom:1px solid color-mix(in srgb, ${ink} 14%, transparent)}
.grid{display:grid;grid-template-columns:1.1fr 1fr;gap:48px}</style></head>
<body>${info.map(section).join("")}${pair}</body></html>`;

mkdirSync(outDir, { recursive: true });
const htmlFile = join(outDir, `${name}.html`), pngFile = join(outDir, `${name}.png`);
writeFileSync(htmlFile, html);

// 3. Render it and confirm every face loaded.
let b;
try {
  b = await launch();
  await open(b, pathToFileURL(htmlFile).href, { width: 1400, height: 1000, settle: 600 });
  // Ask every face to load and give slow connections up to 15 seconds.
  await evaluate(b, () => Promise.race([Promise.all([...document.fonts].map((f) => f.load().catch(() => null))),
    new Promise((r) => setTimeout(r, 15000))]).then(() => true));
  const loaded = await evaluate(b, (names) => names.map((n) => {
    const faces = [...document.fonts].filter((f) => f.family.replace(/["']/g, "") === n);
    return { name: n, loaded: faces.filter((f) => f.status === "loaded").length, faces: faces.length };
  }), info.map((f) => f.exact_name));
  writeFileSync(pngFile, await screenshot(b, { full: true }));
  b.close();
  console.log(`Specimen: ${pngFile}`);
  let bad = 0;
  for (const l of loaded) {
    const ok = l.loaded > 0;
    if (!ok) bad++;
    console.log(`${ok ? "OK  " : "FAIL"}  ${l.name}: ${l.loaded} face(s) loaded${ok ? "" : " - the image shows a fallback font, not this one"}`);
  }
  console.log(`
Now open ${pngFile} and look. Write in .rda/looks.md what you see for each face:
  - its voice at display size (does it say the brief's three feeling words?)
  - the body text: even rhythm, open letters, comfortable at 17px?
  - weak spots: awkward letters, clumsy numerals, poor italics, confusable Il1 / O0
  - the pair: one voice in two registers, or two strangers?`);
  process.exit(bad ? 1 : 0);
} catch (e) {
  if (b) b.close();
  console.error("Specimen failed: " + e.message);
  process.exit(2);
}
