#!/usr/bin/env node
// Are these options really different, or one layout in different clothes?
//
//   node compare_boards.mjs .rda/directions/a.html .rda/directions/b.html .rda/directions/c.html --out .rda/directions/compare
//
// Reads the first screen of each page and maps where the large words, the small
// words and the pictures sit, ignoring colour, font and wording. Two maps that
// mostly match are one layout. Also saves a contact sheet of the first screens.
//
// If a board has notes around its mock-up, mark the mock-up with data-first-screen
// so that only it is compared.
//
// Options:
//   --out DIR      where to save the pictures (default .rda/directions/compare)
//   --limit N      how alike is too alike, 0 to 1 (default 0.4)
//
// The limit comes from 25 pairs of real boards in four projects. Twenty scored 0.03 to
// 0.36. Three pairs from a set the user turned down for having no spark scored 0.43 to
// 0.52, and one pair in each of two other projects scored 0.52 and 0.68. That is a small
// sample and a rough map, so look at the sheet before you change anything.
//
// Exit codes: 0 all different, 1 at least two are alike, 2 usage or browser error.

import { existsSync, mkdirSync, writeFileSync } from "node:fs";
import { basename, join } from "node:path";
import { evaluate, launch, open, screenshot } from "./lib/browser.mjs";
import { openable } from "./lib/local.mjs";
import { contactSheets } from "./lib/sheet.mjs";

const args = process.argv.slice(2), VALUED = ["--out", "--limit"];
const opt = (n, d) => { const i = args.indexOf(n); return i === -1 ? d : args[i + 1]; };
const files = args.filter((a, i) => !a.startsWith("--") && !VALUED.includes(args[i - 1]));
const outDir = opt("--out", ".rda/directions/compare"), limit = Number(opt("--limit", 0.4));
const missing = files.filter((f) => !/^[a-z]+:\/\//i.test(f) && !existsSync(f));
if (files.length < 2 || missing.length || !(limit > 0 && limit <= 1)) {
  console.error(missing.length ? `No such file: ${missing.join(", ")}` : "Usage: node compare_boards.mjs <a.html> <b.html> [more] [--out DIR] [--limit 0.4]");
  process.exit(2);
}
const WIDTH = 1440, HEIGHT = 900, COLS = 12, ROWS = 8;

/** Runs in the page: a grid of what each part of the first screen holds. T large words, t small words, P picture. */
function layoutMap(cols, rows) {
  const marked = document.querySelector("[data-first-screen]");
  marked?.scrollIntoView({ block: "start", behavior: "instant" });
  const at = marked?.getBoundingClientRect();
  const area = at ? { x: at.left, y: at.top, w: at.width, h: Math.min(at.height, innerHeight) } : { x: 0, y: 0, w: innerWidth, h: innerHeight };
  const grid = Array.from({ length: rows }, () => Array(cols).fill(".")), rank = { ".": 0, t: 1, T: 2, P: 3 };
  const put = (r, kind) => {
    for (let y = 0; y < rows; y++) for (let x = 0; x < cols; x++) {
      const cx = area.x + ((x + 0.5) * area.w) / cols, cy = area.y + ((y + 0.5) * area.h) / rows;
      if (cx >= r.left && cx <= r.right && cy >= r.top && cy <= r.bottom && rank[kind] > rank[grid[y][x]]) grid[y][x] = kind;
    }
  };
  const root = marked || document.body;
  const seen = (e) => e.checkVisibility?.({ checkOpacity: true, checkVisibilityCSS: true }) !== false;
  const words = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  while (words.nextNode()) {
    const n = words.currentNode;
    if (!n.data.trim() || !seen(n.parentElement)) continue;
    const range = document.createRange(), large = parseFloat(getComputedStyle(n.parentElement).fontSize) >= area.w / 36;
    range.selectNodeContents(n);
    for (const r of range.getClientRects()) if (r.width > 2) put(r, large ? "T" : "t");
  }
  const whole = area.w * area.h;
  for (const e of root.querySelectorAll("*")) {
    const drawn = e.matches("img, video, canvas, svg"), r = e.getBoundingClientRect(), size = r.width * r.height;
    if (size < whole * 0.02 || !seen(e)) continue;
    // A picture behind everything is a ground, not a place in the layout.
    if (drawn || (getComputedStyle(e).backgroundImage.includes("url(") && size < whole * 0.9)) put(r, "P");
  }
  return { rows: grid.map((r) => r.join("")), area };
}

/** 0 to 1: how much of what is filled in either map is filled the same way in both. */
function alike(a, b) {
  let match = 0, filled = 0;
  for (let y = 0; y < a.length; y++) for (let x = 0; x < a[y].length; x++) {
    const p = a[y][x], q = b[y][x];
    if (p === "." && q === ".") continue;
    filled++;
    match += p === q ? 1 : p.toLowerCase() === q.toLowerCase() ? 0.5 : 0;
  }
  return match / filled;
}

let b;
try {
  b = await launch();
  mkdirSync(outDir, { recursive: true });
  const boards = [];
  for (const f of files) {
    const page = await openable(f), name = basename(f).replace(/\.html?$/i, "") || f;
    try {
      await open(b, page.url, { width: WIDTH, height: HEIGHT, settle: 1200 });
      const map = await evaluate(b, layoutMap, COLS, ROWS), file = join(outDir, `${name}.png`);
      if (map.rows.every((r) => /^\.+$/.test(r))) throw new Error(`${name} shows nothing on its first screen: no words and no pictures. Fix it, then compare.`);
      writeFileSync(file, await screenshot(b));
      boards.push({ name, map: map.rows, file });
    } finally { page.close?.(); }
  }
  const sheets = await contactSheets(b, boards.map((x) => ({ file: x.file, group: x.name, label: "", width: WIDTH, height: HEIGHT / 1.5 })), outDir);
  await b.close();

  console.log("Where things sit on each first screen (T large words, t small words, P picture):\n");
  console.log("  " + boards.map((x) => x.name.slice(0, COLS).padEnd(COLS + 3)).join(""));
  for (let y = 0; y < ROWS; y++) console.log("  " + boards.map((x) => x.map[y].padEnd(COLS + 3)).join(""));
  console.log("");
  let same = 0;
  for (let i = 0; i < boards.length; i++) for (let j = i + 1; j < boards.length; j++) {
    const score = alike(boards[i].map, boards[j].map), too = score >= limit;
    same += too;
    console.log(`${too ? "ALIKE" : "OK   "}  ${boards[i].name} and ${boards[j].name}  ${score.toFixed(2)}`);
  }
  console.log(`\nLook at ${sheets.join(", ")} and squint: forget the colours and fonts.`);
  console.log(same
    ? "Boards marked ALIKE are one layout in different clothes. Give one of them a different first screen, or drop it."
    : "The layouts differ. That says nothing about whether any of them is exciting: see references/spark.md.");
  process.exit(same ? 1 : 0);
} catch (e) {
  await b?.close();
  console.error("Compare failed: " + e.message);
  process.exit(2);
}
