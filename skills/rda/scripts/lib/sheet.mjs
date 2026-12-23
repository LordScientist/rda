// Contact sheets: many captures on a few labelled images, to compare screens side by side.

import { mkdtempSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { open, screenshot } from "./browser.mjs";

// Image viewers shrink anything much larger than this, so a sheet stays within 1600 x 1600.
const WIDTH = 1600, GAP = 20, THUMB_H = 440, ROWS = 3;
const esc = (s) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

/**
 * Pack captures into rows, keeping one screen's captures (same `group`) on one row when they fit.
 * Each capture is { file, group, label, width, height }: height is the viewport's, not the page's.
 */
function rowsOf(shots) {
  const rows = [], room = WIDTH - GAP;
  let row = [], used = 0;
  const flush = () => { if (row.length) rows.push(row); row = []; used = 0; };
  for (let i = 0; i < shots.length;) {
    let j = i;
    while (j < shots.length && shots[j].group === shots[i].group) j++;
    // Thumbnails show the first screen and a half of each page.
    const group = shots.slice(i, j).map((s) => ({ ...s, thumbW: Math.round((s.width * THUMB_H) / (s.height * 1.5)) }));
    if (used + group.reduce((sum, s) => sum + s.thumbW + GAP, 0) > room) flush();
    for (const s of group) {
      if (used + s.thumbW + GAP > room) flush();
      row.push(s); used += s.thumbW + GAP;
    }
    i = j;
  }
  flush();
  return rows;
}

/** Save contact-sheet-1.png, -2.png ... in outDir, replacing any from an earlier run. Returns the paths. */
export async function contactSheets(b, shots, outDir) {
  for (const f of readdirSync(outDir)) if (/^contact-sheet-\d+\.png$/.test(f)) rmSync(join(outDir, f));
  const rows = rowsOf(shots), files = [], tmp = mkdtempSync(join(tmpdir(), "rda-sheet-"));
  try {
    for (let i = 0; i < rows.length; i += ROWS) {
      const cell = (s) => `<figure style="width:${s.thumbW}px"><figcaption><b>${esc(s.group)}</b> ${esc(s.label)}</figcaption>
        <div><img src="${pathToFileURL(resolve(s.file)).href}" alt=""></div></figure>`;
      const html = join(tmp, "sheet.html");
      writeFileSync(html, `<!doctype html><meta charset="utf-8"><style>
        body{margin:0;padding:${GAP}px 0 0 ${GAP}px;background:#8a8d91;font:13px/1.3 system-ui,sans-serif;color:#000}
        section{display:flex;gap:${GAP}px;margin-bottom:${GAP}px} figure{margin:0;flex:none}
        figcaption{height:36px;overflow:hidden;overflow-wrap:anywhere} div{height:${THUMB_H}px;overflow:hidden} img{display:block;width:100%}
        </style>${rows.slice(i, i + ROWS).map((r) => `<section>${r.map(cell).join("")}</section>`).join("")}`);
      await open(b, pathToFileURL(html).href, { width: WIDTH, height: 400, settle: 100 });
      const file = join(outDir, `contact-sheet-${files.length + 1}.png`);
      writeFileSync(file, await screenshot(b, { full: true }));
      files.push(file);
    }
  } finally { rmSync(tmp, { recursive: true, force: true }); }
  return files;
}
