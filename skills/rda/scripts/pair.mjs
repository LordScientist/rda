#!/usr/bin/env node
// Put a picture that inspired a part next to the part itself, so the two are compared and not remembered.
//
//   node pair.mjs .rda/refs/behance-2.png http://localhost:3000 --out .rda/pairs/open-1.png
//   node pair.mjs .rda/refs/film-3.png .rda/look/shot-3.png --out .rda/pairs/shot3-1.png
//
// The second can be a picture, or a page: --at 40 films it 40% of the way down, --select ".hero" only that part.
// Look at it, name the biggest gap, fix that, and make the next one (open-2.png).
// Exit codes: 0 done, 2 usage or browser error.

import { copyFileSync, existsSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { evaluate, launch, open, screenshot, sleep } from "./lib/browser.mjs";
import { openable } from "./lib/local.mjs";

const args = process.argv.slice(2), VALUED = ["--out", "--at", "--select", "--wait"];
const opt = (n, d) => { const i = args.indexOf(n); return i === -1 ? d : args[i + 1]; };
const [ref, mine] = args.filter((a, i) => !a.startsWith("--") && !VALUED.includes(args[i - 1])), out = opt("--out", ".rda/pairs/pair-1.png");
if (!ref || !mine || !existsSync(ref)) { console.error(ref && !existsSync(ref) ? `No picture at ${ref}` : "Usage: node pair.mjs <picture> <picture or page> [--at 0-100] [--select CSS] [--out FILE]"); process.exit(2); }
if (!/^[a-z]+:\/\//i.test(mine) && !existsSync(mine)) { console.error(`Nothing at ${mine}`); process.exit(2); }
let b;
const tmp = mkdtempSync(join(tmpdir(), "rda-pair-"));
try {
  b = await launch();
  let ours = resolve(mine);
  if (!/\.(png|jpe?g|webp)$/i.test(mine)) {
    const page = await openable(mine);
    await open(b, page.url, { width: 1440, height: 900, settle: Number(opt("--wait", 1500)) });
    await evaluate(b, (f, css) => { css ? document.querySelector(css)?.scrollIntoView({ block: "center" }) : scrollTo(0, (document.documentElement.scrollHeight - innerHeight) * f); }, Number(opt("--at", 0)) / 100, opt("--select", ""));
    await sleep(900);
    const r = opt("--select", "") && (await evaluate(b, (css) => { const e = document.querySelector(css)?.getBoundingClientRect(); return e && { x: e.x + scrollX, y: e.y + scrollY, width: e.width, height: e.height }; }, opt("--select", "")));
    if (opt("--select", "") && !r) throw new Error(`nothing on the page matches ${opt("--select", "")}`);
    ours = join(tmp, "ours.png"); writeFileSync(ours, await screenshot(b, r ? { clip: r } : {})); page.close();
  }
  copyFileSync(ref, join(tmp, "ref.png"));
  const html = join(tmp, "pair.html"), side = (t, f) => `<figure><figcaption>${t}</figcaption><img src="${pathToFileURL(f).href}" alt=""></figure>`;
  writeFileSync(html, `<!doctype html><meta charset="utf-8"><style>body{margin:0;padding:16px;background:#8a8d91;display:flex;gap:16px;align-items:flex-start;font:600 18px system-ui}figure{margin:0;flex:1;min-width:0}figcaption{height:32px}img{width:100%;max-height:1100px;object-fit:contain;object-position:top;display:block}</style>${side("What inspired it", join(tmp, "ref.png"))}${side("Ours", ours)}`);
  await open(b, pathToFileURL(html).href, { width: 1700, height: 500, settle: 200 });
  mkdirSync(dirname(resolve(out)), { recursive: true }); writeFileSync(out, await screenshot(b, { full: true }));
  await b.close(); rmSync(tmp, { recursive: true, force: true });
  console.log(`${out}\nLook at both. Name the one biggest gap, fix it, and compare again.`);
  process.exit(0);
} catch (e) { await b?.close(); rmSync(tmp, { recursive: true, force: true }); console.error("Pair failed: " + e.message); process.exit(2); }
