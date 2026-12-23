// The audit must not give wrong answers in either direction. Run from the repo root with: node --test
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { BOX_FONT, folder, page, run, serve } from "./helpers.mjs";

/** Audit one page and return its findings, plus a lookup by viewport and check. */
async function audit(t, pages, ...args) {
  const site = await serve(t, typeof pages === "string" ? { "/": pages } : pages), out = folder(t);
  const r = await run("audit_page.mjs", `${site}/`, "--json", ...args, "--out", out.dir);
  assert.ok(r.stdout.startsWith("{"), r.stderr);
  const { findings } = JSON.parse(r.stdout);
  return { ...r, find: (viewport, check, level) => findings.filter((f) => f.viewport === viewport && f.check === check && (!level || f.level === level)) };
}
const names = (findings) => findings.flatMap((f) => f.items).map((i) => i.text);
const band = (css, inside = "") => `<div style="position:absolute;z-index:-1;left:0;top:0;width:100%;height:400px;overflow:hidden;${css}">${inside}</div>`;
// Large light and dark patches, like a photo.
const PHOTO = `<img alt="" width="1600" height="400" src="data:image/svg+xml,${encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="400">${
  Array.from({ length: 80 }, (_, i) => `<rect x="${i * 20}" width="20" height="400" fill="${["#111", "#777", "#ddd", "#444"][i % 4]}"/>`).join("")}</svg>`)}">`;

describe("audit", { concurrency: 3 }, () => {
  test("a button that grows for touch is measured at its touch size", async (t) => {
    const r = await audit(t, page("button{height:30px;width:120px;border:0}@media(pointer:coarse){button{height:48px}}", "<button>Save</button>"));
    assert.deepEqual(r.find("mobile", "targets").map((f) => f.level), ["PASS"]);
  });

  test("light text on a dark band placed behind it is not failed against the page colour", async (t) => {
    const r = await audit(t, page("body{background:#fff}h1{color:#fff}", band("background:#102030")));
    assert.deepEqual(names(r.find("desktop", "contrast", "FAIL")), []);
    assert.equal(r.find("desktop", "contrast", "PASS").length, 1);
  });

  test("light text on a light band is failed even though the page colour behind the band is dark", async (t) => {
    const r = await audit(t, page("html{background:#111}body{background:#111;position:relative;z-index:0}h1{color:#fff}", band("background:#eee")));
    assert.deepEqual(names(r.find("desktop", "contrast", "FAIL")), ["Hello there"]);
  });

  test("text over a photo is named for checking by eye, neither passed nor failed", async (t) => {
    const r = await audit(t, page("body{background:#fff}h1{color:#fff}", band("", PHOTO)));
    assert.deepEqual(r.find("desktop", "contrast", "FAIL"), []);
    assert.deepEqual(names(r.find("desktop", "contrast", "WARN")), ["Hello there"]);
  });

  test("a strike-through line isn't mistaken for a varied background", async (t) => {
    const r = await audit(t, page("body{background:#fff;color:#000}h1{font-size:18px;text-decoration:line-through 3px rgba(200,0,0,.5)}"));
    assert.deepEqual(r.find("desktop", "contrast").map((f) => f.level), ["PASS"]);
  });

  test("text under a fixed bar is judged by its own background, not the bar's", async (t) => {
    const r = await audit(t, page("body{background:#fff;color:#000}nav{position:fixed;left:0;right:0;bottom:0;height:90px;background:#111}p{margin:0 40px;line-height:40px}",
      "<p>Line of text</p>".repeat(40) + "<nav></nav>"));
    assert.deepEqual(r.find("mobile", "contrast").map((f) => f.level), ["PASS"]);
  });

  test("colours written as oklch() are checked, not skipped", async (t) => {
    const r = await audit(t, page("body{background:#fff}h1{color:oklch(0.95 0.01 250)}"));
    assert.deepEqual(names(r.find("desktop", "contrast", "FAIL")), ["Hello there"]);
  });

  const withFont = (answer) => ({ "/": page("@font-face{font-family:Boxes;src:url(/f.ttf)}body{font-family:Boxes}"), "/f.ttf": answer });
  const sendFont = (res) => { res.writeHead(200, { "content-type": "font/ttf" }); res.end(BOX_FONT); };
  const drop = (res) => { res.writeHead(503); res.end(); };

  test("a font that fails once and then loads is not a FAIL", async (t) => {
    let asked = 0;
    const r = await audit(t, withFont((res) => (++asked === 1 ? drop(res) : sendFont(res))), "--fonts", "Boxes");
    assert.deepEqual(r.find("desktop", "fonts").map((f) => f.level), ["PASS"]);
  });

  test("a font that never loads is still a FAIL", async (t) => {
    const r = await audit(t, withFont(drop), "--fonts", "Boxes");
    assert.deepEqual(r.find("desktop", "fonts").map((f) => f.level), ["FAIL"]);
  });

  test("a page that shows no text fails instead of passing every check", async (t) => {
    const r = await audit(t, "<!doctype html><title>App</title><div id=root></div>");
    assert.equal(r.code, 1);
    assert.match(r.find("desktop", "content", "FAIL")[0]?.summary || "", /no text/i);
  });
});
