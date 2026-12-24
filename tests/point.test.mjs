// look.mjs --point: outline and number the things a comment could mean, so the user can say which.
// Run from the repo root with: node --test
import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, test } from "node:test";
import { decodePng } from "../skills/rda/scripts/lib/browser.mjs";
import { folder, run, serve } from "./helpers.mjs";

const box = (cls, x, y, colour, more = "") => `<div class="${cls}" style="position:absolute;left:${x}px;top:${y}px;width:120px;height:80px;background:${colour};${more}"></div>`;
const html = (...boxes) => `<!doctype html><title>Boxes</title><body style="margin:0;height:4000px;background:#fff">${boxes.join("")}`;
const RED = [200, 0, 0], GREEN = [0, 150, 0], BLUE = [0, 0, 200], MARK = [255, 0, 170];

/** The saved pictures, each with a count of pixels in a colour. */
const pictures = (dir) => readdirSync(dir).filter((f) => f.endsWith(".png")).sort().map((name) => {
  const { width, height, data } = decodePng(readFileSync(join(dir, name)));
  return { name, width, height, count: ([r, g, b]) => { let n = 0; for (let i = 0; i < data.length; i += 4) if (data[i] === r && data[i + 1] === g && data[i + 2] === b) n++; return n; } };
});
const look = (site, out, ...points) => run("look.mjs", `${site}/`, "--widths", "1000", "--wait", "50", ...points.flatMap((p) => ["--point", p]), "--out", out.dir);

describe("--point", { concurrency: 3 }, () => {
  test("shows two candidates in one close-up, outlined, without the rest of the page", async (t) => {
    const site = await serve(t, { "/": html(box("card", 100, 200, "rgb(200,0,0)"), box("strip", 400, 260, "rgb(0,150,0)"), box("other", 100, 3000, "rgb(0,0,200)")) }), out = folder(t);
    const r = await look(site, out, ".card", ".strip");
    assert.equal(r.code, 0, r.stderr);
    const [p, ...rest] = pictures(out.dir);
    assert.deepEqual(rest.map((x) => x.name), []);
    assert.ok(p.count(RED) > 7000 && p.count(GREEN) > 7000, "both are shown, not covered by their marks");
    assert.ok(p.count(MARK) > 1500, "both are outlined");
    assert.equal(p.count(BLUE), 0);
    assert.ok(p.height < 500, `a close-up, not the page (${p.height}px tall)`);
    assert.match(r.stdout, /1 = \.card/);
    assert.match(r.stdout, /2 = \.strip/);
  });

  test("saves one close-up each when the candidates are far apart", async (t) => {
    const site = await serve(t, { "/": html(box("card", 100, 200, "rgb(200,0,0)"), box("strip", 100, 3000, "rgb(0,150,0)")) }), out = folder(t);
    const r = await look(site, out, ".card", ".strip");
    assert.equal(r.code, 0, r.stderr);
    const [a, b, ...rest] = pictures(out.dir);
    assert.equal(rest.length, 0);
    assert.ok(a.count(RED) > 7000 && a.count(GREEN) === 0);
    assert.ok(b.count(GREEN) > 7000 && b.count(RED) === 0);
  });

  test("one candidate can be several things: all of them are outlined", async (t) => {
    const site = await serve(t, { "/": html(box("stripe", 100, 200, "rgb(200,0,0)"), box("stripe", 300, 200, "rgb(200,0,0)")) }), out = folder(t);
    const r = await look(site, out, ".stripe");
    assert.equal(r.code, 0, r.stderr);
    assert.ok(pictures(out.dir)[0].count(RED) > 15000);
    assert.match(r.stdout, /1 = \.stripe \(2 of them\)/);
  });

  test("a candidate that isn't on the page, or can't be seen, is named", async (t) => {
    const site = await serve(t, { "/": html(box("card", 100, 200, "rgb(200,0,0)"), box("ghost", 100, 400, "rgb(0,150,0)", "visibility:hidden")) }), out = folder(t);
    const r = await look(site, out, ".card", ".ghost", ".nowhere");
    assert.equal(r.code, 1);
    assert.match(r.stdout, /not found or not visible[^]*\.ghost[^]*\.nowhere/i);
    assert.equal(pictures(out.dir).length, 1);
  });

  test("a selector the browser can't read is reported as that, not as missing", async (t) => {
    const site = await serve(t, { "/": html(box("card", 100, 200, "rgb(200,0,0)")) }), out = folder(t);
    const r = await look(site, out, ".card[");
    assert.equal(r.code, 2);
    assert.match(r.stderr, /\.card\[.*(not a valid|selector)/i);
  });
});
