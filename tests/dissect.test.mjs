// dissect.mjs: a great site measured, so it can be matched instead of described. Run with: node --test
import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, test } from "node:test";
import { folder, pixel, run, serve } from "./helpers.mjs";

const SITE = `<!doctype html><title>Ref</title><script src="/app.js"></script><style>
body{margin:0;background:#101418;color:#f4efe6;font-family:Georgia,serif}h1{font-size:120px;line-height:.9;letter-spacing:-4px;font-weight:700;margin:0;padding:200px 40px}
p{font-size:18px;line-height:27px;max-width:500px;margin:40px}.pin{height:2700px}.pin>div{position:sticky;top:0;height:900px;background:#d94f30}
#slow{position:absolute;top:900px;left:700px;width:500px;height:500px;background:#2255cc}a{transition:transform .6s cubic-bezier(.2,.8,.2,1)}</style>
<h1>Secret headline words</h1><p>${"Body words here. ".repeat(20)}</p><a href="#">Go</a><div id="slow"></div><section class="pin"><div></div></section><p>${"More words. ".repeat(30)}</p>
<script>addEventListener("scroll",()=>{document.getElementById("slow").style.transform="translateY("+scrollY*.5+"px)"})</script>`;
const pages = { "/": SITE, "/app.js": (res) => { res.writeHead(200, { "content-type": "text/javascript" }); res.end("/* gsap ScrollTrigger */ var a = 1;"); } };
const QUICK = ["--steps", "6", "--wait", "100"];

describe("dissect", { concurrency: 2 }, () => {
  test("measures type, colour, pinning, movement, timing and tools", async (t) => {
    const site = await serve(t, pages), out = folder(t), r = await run("dissect.mjs", site + "/", ...QUICK, "--out", out.dir);
    assert.equal(r.code, 0, r.stderr);
    const sheet = readFileSync(join(out.dir, "build-sheet.md"), "utf8");
    assert.match(sheet, /120px.*700.*0\.9/, "the headline's size, weight and line height");
    assert.match(sheet, /#101418/);
    assert.match(sheet, /GSAP/);
    assert.match(sheet, /0\.6s.*cubic-bezier\(0\.2, 0\.8, 0\.2, 1\)/);
    assert.match(sheet, /div[^\n]*stays put/i, "the pinned block");
    assert.match(sheet, /slow[^\n]*0\.5/, "the layer that moves at half speed");
    assert.ok(readdirSync(out.dir).filter((f) => /^frame-\d+\.png$/.test(f)).length >= 5);
    assert.ok(readdirSync(out.dir).includes("contact-sheet-1.png"));
  });

  test("never copies the site's words", async (t) => {
    const site = await serve(t, pages), out = folder(t), r = await run("dissect.mjs", site + "/", ...QUICK, "--out", out.dir);
    assert.doesNotMatch(readFileSync(join(out.dir, "build-sheet.md"), "utf8") + r.stdout, /Secret headline|Body words/);
  });

  test("--beside puts mine next to theirs, moment by moment", async (t) => {
    const site = await serve(t, { ...pages, "/mine": SITE.replace("#101418", "#ffffff") }), out = folder(t);
    const r = await run("dissect.mjs", site + "/", "--beside", site + "/mine", ...QUICK, "--out", out.dir);
    assert.equal(r.code, 0, r.stderr);
    assert.ok(readdirSync(out.dir).some((f) => /^beside-1\.png$/.test(f)));
    assert.match(r.stdout, /beside-1\.png/);
  });

  const LOADER = (ms) => SITE.replace("<h1>", `<div id="load" style="position:fixed;inset:0;background:#fff;z-index:9"><i style="position:absolute;left:50%;top:50%;width:14px;height:14px;background:#000"></i></div><script>setTimeout(()=>document.getElementById("load").remove(),${ms})</script><h1>`);
  test("waits until the loading screen is gone before it films", async (t) => {
    const site = await serve(t, { ...pages, "/": LOADER(4000) }), out = folder(t), r = await run("dissect.mjs", site + "/", ...QUICK, "--out", out.dir);
    assert.equal(r.code, 0, r.stderr);
    assert.deepEqual(pixel(join(out.dir, "frame-01.png"), 5, 5), [16, 20, 24]);
  });

  test("says so when it never got past the loading screen", async (t) => {
    const site = await serve(t, { ...pages, "/": LOADER(60000) }), r = await run("dissect.mjs", site + "/", ...QUICK, "--patience", "2500", "--out", folder(t).dir);
    assert.equal(r.code, 1);
    assert.match(r.stdout + r.stderr, /loading screen/i);
  });

  test("a site that refuses is reported, not worked around", async (t) => {
    const site = await serve(t, { "/": (res) => { res.writeHead(403, { "content-type": "text/html" }); res.end("<title>Just a moment...</title>Checking your browser"); } }), r = await run("dissect.mjs", site + "/", ...QUICK, "--out", folder(t).dir);
    assert.equal(r.code, 2);
  });
});
