#!/usr/bin/env node
// Put many icon families side by side, on the icons this project needs, so one is chosen by looking.
//
//   node icons.mjs home,house search calendar "settings,gear" bell --text "Start studying" --out .rda/icons
//
// Reads 16 families at a time from Iconify's open icon packages (npm, through the jsDelivr CDN): only
// interface families whose licence allows use and changes in any project, in an order that depends on the
// icons asked for, so different projects start from different families. Then draws the ones that differ
// most, taking turns between line, solid, light and two-tone. It compares the drawings themselves, so
// near-copies of one look don't fill the sheet. --page 2 looks at the next 16 families, and so on.
//
// A first run fetches several MB and keeps them in <out>/cache for 30 days, so later runs are quick.
//
// Then look closer at one family, in every style it comes in, and save the style you chose:
//
//   node icons.mjs home,house search calendar --family solar
//   node icons.mjs home,house search calendar --family solar --style linear --save src/icons
//
// Give each icon its common names separated by commas, the first being the name to save it under.
//
// Options:
//   --show N           how many to draw (default 14)
//   --page N           which 16 families to look at (default 1)
//   --family ID        only this family, in every style
//   --style NAME       only this style, as printed ("base" for the one without a name)
//   --save DIR         write the icons as SVG files, with SOURCE.md naming their origin and licence
//                      (needs --family and --style; never overwrites a file)
//   --text "..."       a real label to set beside the icons
//   --font "Name"      the project's body font, from Google Fonts (default: a system font)
//   --bg "#hex" --ink "#hex"   colours for the sheet
//   --out DIR          where to save the sheet (default .rda/icons)
//
// Nothing about the project is sent anywhere. Exit codes: 0 done, 1 nothing found, 2 usage or browser
// error, 3 the icon packages couldn't be reached.

import { existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import { evaluate, launch, open, screenshot } from "./lib/browser.mjs";

const BASE = process.env.RDA_ICON_BASE || "https://cdn.jsdelivr.net/npm";
const args = process.argv.slice(2);
const VALUED = ["--show", "--page", "--family", "--style", "--save", "--text", "--font", "--bg", "--ink", "--out"];
const opt = (n, d) => { const i = args.indexOf(n); return i === -1 ? d : args[i + 1]; };
const wanted = args.filter((a, i) => !a.startsWith("--") && !VALUED.includes(args[i - 1]))
  .map((a) => a.split(",").map((w) => w.trim().toLowerCase().replace(/[\s_]+/g, "-")).filter(Boolean)).filter((w) => w.length);
const family = opt("--family", ""), style = opt("--style", ""), save = opt("--save", "");
if (!wanted.length || (save && !(family && style))) {
  console.error(save ? "--save needs --family and --style: choose from the sheet first." : 'Usage: node icons.mjs home,house search calendar [...] [--text "Label"] [--family ID [--style NAME --save DIR]] [--out DIR]');
  process.exit(2);
}
const show = Number(opt("--show", 14)), pageNo = Math.max(1, Number(opt("--page", 1)) || 1), outDir = opt("--out", ".rda/icons");
const bg = opt("--bg", "#ffffff"), ink = opt("--ink", "#1b1b1f"), label = opt("--text", "Start here"), font = opt("--font", "");

// Licences that let anyone use and change the icons in any project. CC BY also asks for a credit.
const OPEN = /^(MIT|ISC|Apache-2\.0|CC0-1\.0|BSD-\d-Clause|Unlicense|OFL-1\.1|CC-BY-[34]\.0)$/;
// Words in an icon's name that say how it is drawn, not what it shows.
const STYLE = new Set("outline outlined line linear light thin regular medium semibold bold black heavy fill filled solid duotone twotone duo bulk broken sharp round rounded baseline curved square-corners pixel 12 16 20 24 28 32 48".split(" "));
const NEUTRAL = new Set("blank simple alt default base plain icon 1 2 3 4 5 6 01 02 03 04 05".split(" "));
// Taboo: the sets that arrive by default in component kits and generated pages.
const taboo = (p) => /^(lucide|heroicons|feather|material-symbols|ic|mdi|bi|fa|fa\d?-(solid|regular|brands))(-light|-lab|-extended)?$/.test(p);

/** Read a JSON file from the packages, or from the copy kept by an earlier run. */
async function get(path) {
  const kept = join(outDir, "cache", path.replace(/[^a-z0-9]+/gi, "-").replace(/^-|-json$/g, "") + ".json");
  try { if (Date.now() - statSync(kept).mtimeMs < 30 * 864e5) return JSON.parse(readFileSync(kept, "utf8")); } catch {}
  let last;
  for (let i = 0; i < 2; i++) {
    try {
      const r = await fetch(BASE + path, { signal: AbortSignal.timeout(45000) });
      if (r.ok) {
        const text = await r.text(), data = JSON.parse(text);
        mkdirSync(join(outDir, "cache"), { recursive: true });
        writeFileSync(kept, text);
        return data;
      }
      last = `HTTP ${r.status}`;
      if (r.status === 429) break; // asked to slow down: don't try again
    } catch (e) { last = e.message; }
  }
  throw Object.assign(new Error(`the icon packages couldn't be reached (${last}). Try again later.`), { offline: true });
}

/** Every line an icon is drawn with, spaces aside. Very short ones (a tick, a dot) are the same everywhere. */
const lines = (body) => [...body.matchAll(/\sd="([^"]{16,})"/g)].map((m) => m[1].replace(/\s+/g, ""));

/**
 * Whether a family is another one under a new name: it has the same list of icons, redrawn, or a tenth
 * or more of the original's icons are drawn with its exact lines, perhaps at another thickness.
 */
function copied(icons, original) {
  const own = Object.keys(icons), theirs = Object.keys(original);
  if (own.length < 5) return false;
  if (own.filter((n) => original[n]).length >= 0.9 * own.length) return true;
  const known = new Set(theirs.flatMap((n) => lines(original[n].body)));
  return own.filter((n) => lines(icons[n].body).some((d) => known.has(d))).length >= 0.1 * Math.min(own.length, theirs.length);
}

/** The same shuffle for the same icons, so pages don't overlap but projects start from different families. */
function shuffled(items, seed) {
  let h = 2166136261;
  const next = (s) => { for (const c of s) h = Math.imul(h ^ c.charCodeAt(0), 16777619) >>> 0; h ^= h >>> 15; return h >>> 0; };
  return items.map((x) => { h = 2166136261; return [next(`${seed}/${x}`), x]; }).sort((a, b) => a[0] - b[0]).map((p) => p[1]);
}

/** Run `work` on every item, a few at a time. */
async function each(items, work) {
  const queue = [...items];
  await Promise.all(Array.from({ length: 4 }, async () => { while (queue.length) await work(queue.shift()); }));
}

/** How an icon called `name` is drawn if it shows `word`, or null if it shows something else. */
function styleOf(name, word) {
  const t = name.split("-"), w = word.split("-");
  for (let i = 0; i + w.length <= t.length; i++) {
    if (!w.every((x, k) => t[i + k] === x)) continue;
    const rest = [...t.slice(0, i), ...t.slice(i + w.length)];
    if (rest.every((x) => STYLE.has(x) || NEUTRAL.has(x))) return { style: rest.filter((x) => STYLE.has(x)).join(" ") || "base", extra: rest.filter((x) => NEUTRAL.has(x)).reduce((n, x) => n + (Number(x) || 1), 0) };
  }
  return null;
}

const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const svg = (i, size) => `<svg xmlns="http://www.w3.org/2000/svg"${size ? ` width="${size}" height="${size}"` : ""} viewBox="${i.box}" fill="none">${i.body}</svg>`;

let b;
try {
  // 1. Every family and style that has the icons.
  const info = await get("/@iconify/collections@latest/collections.json");
  const forScreens = (p) => /^(UI|Material)/.test(info[p].category || "") && !/Multicolor/.test(info[p].category) && !info[p].palette && info[p].total >= 400 && info[p].total <= 11000; // small ones lack icons later; huge ones are slow to fetch
  if (family && !info[family]) { console.error(`No family called ${family}. Use the name printed after --family on the first sheet.`); process.exit(1); }
  const families = family ? [family] : shuffled(Object.keys(info).filter((p) => forScreens(p) && !taboo(p)), wanted.map((w) => w[0]).join());
  const closed = families.filter((p) => !OPEN.test(info[p].license?.spdx || ""));
  if (family && closed.length) { console.error(`${info[family].name} is under ${info[family].license?.title}, which could bind the user's own work. Choose another family.`); process.exit(1); }
  const usable = families.filter((p) => !closed.includes(p)), looked = family ? usable : usable.slice((pageNo - 1) * 16, pageNo * 16);
  if (!looked.length) { console.error(`There are only ${Math.ceil(usable.length / 16)} pages of families.`); process.exit(1); }
  const sets = new Map(), data = {}, failed = [], originals = {}, copies = new Map();
  await each(["lucide", "heroicons"].filter((p) => info[p] && p !== family), async (p) => { try { originals[p] = (await get(`/@iconify-json/${p}@latest/icons.json`)).icons; } catch {} });
  await each(looked, async (prefix) => {
    let d;
    try { d = data[prefix] = await get(`/@iconify-json/${prefix}@latest/icons.json`); } catch (e) { failed.push(prefix); if (failed.length === looked.length) throw e; return; }
    const original = Object.keys(originals).find((p) => copied(d.icons, originals[p]));
    if (original) { copies.set(prefix, original); if (!family) return; }
    const names = [...Object.keys(d.icons).filter((n) => !d.icons[n].hidden), ...Object.keys(d.aliases || {})];
    for (const name of names) wanted.forEach((words, n) => words.forEach((word, rank) => {
      const m = name.includes(word) && styleOf(name, word);
      if (!m || (style && m.style !== style)) return;
      const key = `${prefix} ${m.style}`, set = sets.get(key) || { prefix, style: m.style, names: [], score: [] };
      const score = rank * 100 + m.extra;
      if (set.names[n] === undefined || score < set.score[n]) { set.names[n] = name; set.score[n] = score; }
      sets.set(key, set);
    }));
  });
  let pool = [...sets.values()].map((s) => ({ ...s, info: info[s.prefix], count: s.names.filter(Boolean).length }))
    .sort((x, y) => y.count - x.count || y.info.total - x.info.total);
  // A family that lacks several of the icons would leave holes to fill by hand.
  if (!family && pool.length) pool = pool.filter((s) => s.count >= pool[0].count - Math.floor(wanted.length / 6)).slice(0, 200);
  if (!pool.length) {
    console.error(`No family with an open licence has: ${wanted.map((w) => w.join(" or ")).join("; ")}. Try other common names for them, separated by commas.`);
    process.exit(1);
  }

  // 2. The drawings.
  for (const s of pool) {
    const d = data[s.prefix];
    s.icons = wanted.map((_, n) => {
      let name = s.names[n];
      for (let k = 0; k < 5 && d.aliases?.[name]; k++) { if (d.aliases[name].rotate || d.aliases[name].hFlip || d.aliases[name].vFlip) return null; name = d.aliases[name].parent; }
      const i = d.icons[name];
      if (!i || /<script|<animate|<set|<foreignObject|\son\w+=|href="(?!#)/i.test(i.body)) return null;
      return { body: i.body, box: `${i.left ?? d.left ?? 0} ${i.top ?? d.top ?? 0} ${i.width ?? d.width ?? 16} ${i.height ?? d.height ?? 16}` };
    });
    s.count = s.icons.filter(Boolean).length;
  }
  pool = pool.filter((s) => s.count);

  // 3. Compare the drawings themselves and put the most different first.
  b = await launch();
  await open(b, "about:blank", { settle: 0 });
  const looks = await evaluate(b, async (all) => {
    const c = document.createElement("canvas"); c.width = c.height = 16;
    const x = c.getContext("2d", { willReadFrequently: true });
    const draw = async (src) => {
      if (!src) return new Array(256).fill(0);
      const i = new Image(); i.src = `data:image/svg+xml,${encodeURIComponent(src)}`;
      try { await i.decode(); } catch { return new Array(256).fill(0); }
      x.clearRect(0, 0, 16, 16); x.drawImage(i, 0, 0, 16, 16);
      return [...x.getImageData(0, 0, 16, 16).data].filter((_, k) => k % 4 === 3);
    };
    const out = [];
    for (const icons of all) { const v = []; for (const i of icons) v.push(...await draw(i)); out.push(v); }
    return out;
  }, pool.map((s) => s.icons.map((i) => i && svg(i, 16))));
  pool.forEach((s, i) => {
    s.look = looks[i];
    // How much of its square an icon fills separates light, line and solid drawings.
    const ink = s.look.reduce((sum, v) => sum + v, 0) / 255 / 256 / s.count;
    const twoTone = s.icons.filter((x) => x && /opacity=/.test(x.body)).length >= s.count / 2;
    s.kind = twoTone ? "two-tone" : ink >= 0.31 ? "solid" : ink < 0.19 ? "light line" : "line";
  });
  const apart = (s, t) => Math.sqrt(s.look.reduce((sum, v, i) => sum + (v - t.look[i]) ** 2, 0) / s.look.length);
  let chosen = pool;
  if (!family) {
    chosen = [];
    const left = new Set(pool), turns = ["line", "solid", "light line", "line", "two-tone"];
    for (let turn = 0, idle = 0; chosen.length < show && left.size && idle < turns.length; turn++) {
      const kind = [...left].filter((s) => s.kind === turns[turn % turns.length]);
      const fresh = kind.filter((s) => !chosen.some((c) => c.prefix === s.prefix));
      const next = (fresh.length ? fresh : kind).map((s) => ({ s, d: chosen.length ? Math.min(...chosen.map((c) => apart(s, c))) : 1e9 })).sort((p, q) => q.d - p.d)[0];
      if (!next || next.d < 4) { idle++; continue; } // what's left of this kind is drawn like something already shown
      idle = 0; chosen.push(next.s); left.delete(next.s);
    }
  }
  chosen = chosen.slice(0, family ? 30 : show);

  // 4. The sheet: small, at reading size beside a real label, and large.
  const name = [family, style.replace(/ /g, "-")].filter(Boolean).join("-") || (pageNo > 1 ? `icons-${pageNo}` : "icons");
  const row = (s, n) => `<tr><th>${n + 1}</th><td class="who"><b>${esc(s.info.name)}</b><br>${esc(s.style)}</td>${s.icons.map((i) => `<td>${i ? svg(i, 24) : '<i class="none">none</i>'}</td>`).join("")}
    <td class="label">${s.icons.find(Boolean) ? svg(s.icons.find(Boolean), 20) : ""}<span>${esc(label)}</span></td>${s.icons.slice(0, 3).map((i) => `<td>${i ? svg(i, 48) : ""}</td>`).join("")}</tr>`;
  const html = `<!doctype html><meta charset="utf-8"><title>Icons</title>${font ? `<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=${encodeURIComponent(font)}&display=block">` : ""}
<style>body{margin:0;padding:32px 40px;background:${esc(bg)};color:${esc(ink)};font:16px/1.4 ${font ? `'${esc(font)}', ` : ""}system-ui,sans-serif}table{border-collapse:collapse;width:max-content}td,th{padding:14px 13px;text-align:center;vertical-align:middle;border-bottom:1px solid color-mix(in srgb, ${esc(ink)} 14%, transparent)}
th{font-weight:600}thead td{font-size:13px;opacity:.7}.who{text-align:left;min-width:150px;font-size:14px}.label{white-space:nowrap;padding:0 28px}.label svg{vertical-align:-4px;margin-right:8px}.none{font-size:12px;opacity:.5}svg{display:inline-block}</style>
<table><thead><tr><th></th><td></td>${wanted.map((w) => `<td>${esc(w[0])}</td>`).join("")}<td>beside text</td><td colspan="3">large</td></tr></thead><tbody>${chosen.map(row).join("")}</tbody></table>`;
  mkdirSync(outDir, { recursive: true });
  const page = join(outDir, `${name}.html`), png = join(outDir, `${name}.png`);
  writeFileSync(page, html);
  await open(b, pathToFileURL(page).href, { width: 1000, height: 900, settle: 300 });
  const width = await evaluate(b, () => Math.ceil(document.querySelector("table").getBoundingClientRect().right) + 40);
  if (width > 1000) await open(b, pathToFileURL(page).href, { width, height: 900, settle: 300 });
  writeFileSync(png, await screenshot(b, { full: true }));
  b.close();

  console.log(`Sheet: ${png}\n`);
  chosen.forEach((s, i) => {
    const missing = wanted.filter((_, n) => !s.icons[n]).map((w) => w[0]), spdx = s.info.license.spdx;
    console.log(`${i + 1} = ${s.info.name}, ${s.style}  (--family ${s.prefix}): ${s.kind}, ${s.count} of ${wanted.length} icons, ${spdx}${/^CC-BY/.test(spdx) ? " (asks for a credit)" : ""}, ${s.info.total} in the family${missing.length ? `; missing: ${missing.join(", ")}` : ""}${copies.has(s.prefix) ? `; a near-copy of ${info[copies.get(s.prefix)].name}, which is taboo: only if the user asks for it` : ""}${taboo(s.prefix) ? "; taboo, because every generated page uses it: only if the user asks for it" : ""}`);
  });
  if (!family) console.log(`\nCompared ${pool.length} styles from ${looked.length - failed.length} families: page ${pageNo} of ${Math.ceil(usable.length / 16)} (--page ${pageNo % Math.ceil(usable.length / 16) + 1} for others). ${closed.length} left out for their licence.`);
  if (!family && copies.size) console.log(`Left out as near-copies of a taboo set: ${[...copies].map(([p, o]) => `${info[p].name} (${info[o].name})`).join(", ")}.`);
  if (!Object.keys(originals).length && !taboo(family)) console.log("Not checked for copies of the taboo sets: Lucide and Heroicons couldn't be fetched. Compare by eye.");
  if (failed.length) console.log(`Couldn't fetch: ${failed.join(", ")}. The sheet doesn't cover them.`);

  if (save) {
    const s = chosen[0], kept = [], written = [];
    mkdirSync(save, { recursive: true });
    const put = (file, text) => { const f = join(save, file); if (existsSync(f)) kept.push(file); else { writeFileSync(f, text); written.push(file); } };
    wanted.forEach((w, n) => { if (s.icons[n]) put(`${w[0]}.svg`, svg(s.icons[n], 0).replace("<svg", '<svg width="24" height="24"') + "\n"); });
    put("SOURCE.md", `# Icons from ${s.info.name}\n\n- Style: ${s.style}\n- Made by: ${s.info.author?.name || s.info.name}, ${s.info.author?.url || ""}\n- Licence: ${s.info.license.title} (${s.info.license.spdx}) ${s.info.license.url || ""}\n- Files changed from the original: none yet. List any you adapt or draw to match.\n`);
    console.log(`\nWritten to ${save}: ${written.join(", ") || "nothing"}`);
    if (kept.length) console.log(`Kept what was already there: ${kept.join(", ")}`);
  }
  console.log(`
Now open ${png} and look. Which line feels like the text's line? Note in .rda/looks.md what you see in each
candidate, then show the user two or three that differ clearly. Don't stop at the first row that works.`);
} catch (e) {
  if (b) b.close();
  console.error("Icons failed: " + e.message);
  process.exit(e.offline ? 3 : 2);
}
