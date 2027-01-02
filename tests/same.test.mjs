// same.mjs: is the new page a blend, or one of its sources again? Run with: node --test
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, test } from "node:test";
import { folder, run, serve } from "./helpers.mjs";

// A picture with a real pattern, drawn in the page so that nothing is fetched.
const picture = (seed) => `<canvas id="c" width="320" height="400" hidden></canvas><img id="p" style="position:absolute;right:80px;top:120px;width:400px;height:500px"><script>
const x=c.getContext("2d");for(let i=0;i<8;i++)for(let j=0;j<10;j++){const v=((i*${seed}+j*j*7+i*j*${seed})%11)*23;x.fillStyle="rgb("+v+","+v+","+v+")";x.fillRect(i*40,j*40,40,40)}p.src=c.toDataURL()</script>`;
const site = ({ bg, ink, accent, head, body, labels, h1, words, seed, left = "80px" }) => `<!doctype html><title>x</title><style>body{margin:0;background:${bg};color:${ink};font-family:${body}}
h1{font:700 80px ${head};margin:160px 0 0 ${left};width:560px}p{margin:24px 0 0 ${left};width:520px;font-size:18px}a{display:inline-block;margin:24px 0 0 ${left};padding:14px 24px;background:${accent};color:#fff}small{display:block;font:12px ${labels};margin:12px 0 0 ${left}}</style>
<h1>${h1}</h1><p>${words}</p><a href="#">Go</a><small>FIG 01</small><small>SYS 02</small><small>DATA 03</small>${picture(seed)}<div style="height:1200px"></div>`;
const old = { bg: "#0b0a09", ink: "#fff", accent: "#d97706", head: "Georgia", body: "Verdana", labels: "monospace", h1: "Resilient software", words: "I am open to software engineering internships and frontend roles. Reach out directly by email or connect online.", seed: 3 };
const again = { ...old, bg: "#0c0b0a", accent: "#d99b4e", head: "Arial", h1: "Ada Lovelace", words: "Open to software engineering internships and frontend roles in Accra. Reach out directly by email or by phone." };
const fresh = { bg: "#e4eee6", ink: "#123", accent: "#1746c2", head: "Courier New", body: "Arial", labels: "Arial", h1: "Built in the rain", words: "Three tools that keep working when the power goes out, and the story of each one.", seed: 5, left: "700px" };
const plain = { bg: "#ffffff", ink: "#111", accent: "#2563eb", head: "Inter", body: "Inter", labels: "Arial" };
const story = "We bake sourdough every morning from flour milled nearby. Come early, because the rye is gone by nine. On Fridays there are buns with cardamom, and on Sundays we close to sleep.";
const pages = { "/old": site(old), "/again": site(again), "/fresh": site(fresh), "/plain": "<!doctype html><title>x</title><p>Hello</p>" };

describe("same", { concurrency: 2 }, () => {
  test("their old site in new clothes is caught, and it says what carried over", async (t) => {
    const at = await serve(t, pages), out = join(folder(t).dir, "same.json"), r = await run("same.mjs", at + "/again", "--with", at + "/old", "--out", out);
    assert.equal(r.code, 1, r.stdout + r.stderr);
    assert.match(r.stdout, /TOO CLOSE/);
    for (const part of [/background/i, /accent/i, /labels/i, /picture/i, /software engineering internships and frontend roles/i]) assert.match(r.stdout, part);
    const saved = JSON.parse(readFileSync(out, "utf8"));
    assert.equal(saved.sources[0].close, true);
    assert.equal(saved.sources[0].url, at + "/old");
  });

  test("a new page is a blend, even beside several sources", async (t) => {
    const at = await serve(t, pages), out = join(folder(t).dir, "same.json"), r = await run("same.mjs", at + "/fresh", "--with", at + "/old", "--with", at + "/again", "--out", out);
    assert.equal(r.code, 0, r.stdout + r.stderr);
    assert.match(r.stdout, /BLEND/);
    assert.equal(JSON.parse(readFileSync(out, "utf8")).sources.length, 2);
  });

  test("common choices alone are not a copy, and a retyped page is", async (t) => {
    const at = await serve(t, { "/bakery": site({ ...plain, h1: "Bread at dawn", words: story, seed: 3 }), "/tax": site({ ...plain, h1: "File your return", words: "Send us your receipts and we do the sums, then you sign and it is over for another year.", seed: 5 }),
      "/retyped": site({ ...fresh, h1: "Bread at dawn", words: story }) }), out = join(folder(t).dir, "same.json");
    const calm = await run("same.mjs", at + "/tax", "--with", at + "/bakery", "--out", out);
    assert.equal(calm.code, 0, calm.stdout);
    const copy = await run("same.mjs", at + "/retyped", "--with", at + "/bakery", "--out", out);
    assert.equal(copy.code, 1, copy.stdout);
    assert.match(copy.stdout, /text/i);
  });

  test("a redesign may keep the user's own words, but not the old look, and nobody else's words", async (t) => {
    const at = await serve(t, { "/mine": site({ ...plain, h1: "Bread at dawn", words: story, seed: 3 }), "/retyped": site({ ...fresh, h1: "Bread at dawn", words: story }), "/old": site(old), "/again": site({ ...again, words: old.words }) }), out = join(folder(t).dir, "same.json");
    const kept = await run("same.mjs", at + "/retyped", "--own", at + "/mine", "--out", out);
    assert.equal(kept.code, 0, kept.stdout + kept.stderr);
    assert.match(kept.stdout, /kept from their own site/);
    assert.equal(JSON.parse(readFileSync(out, "utf8")).sources[0].own, true);
    const look = await run("same.mjs", at + "/again", "--own", at + "/old", "--out", out);
    assert.equal(look.code, 1, "the old look still counts: " + look.stdout);
    const both = await run("same.mjs", at + "/retyped", "--own", at + "/old", "--with", at + "/mine", "--out", out);
    assert.equal(both.code, 1, "a reference's words are still a copy: " + both.stdout);
  });

  test("a picture kept on another server is still recognised", async (t) => {
    const png = readFileSync(new URL("../.claude-plugin/icon.png", import.meta.url));
    const cdn = await serve(t, { "/a.png": (res) => { res.writeHead(200, { "content-type": "image/png" }); res.end(png); }, "/b.png": (res) => { res.writeHead(200, { "content-type": "image/png" }); res.end(png); } });
    const page = (src, bg) => `<!doctype html><body style="background:${bg}"><h1>${bg}</h1><p>Some words that differ ${src}</p><img src="${src}" style="width:500px;height:500px">`;
    const at = await serve(t, { "/one": page(cdn + "/a.png", "#aaddcc"), "/two": page(cdn + "/b.png", "#552211") });
    assert.match((await run("same.mjs", at + "/one", "--with", at + "/two", "--out", join(folder(t).dir, "s.json"))).stdout, /same picture/i);
  });

  test("a source that is all canvas is left to the eye, and the others still count", async (t) => {
    const at = await serve(t, { ...pages, "/world": "<!doctype html><title>x</title><canvas width=1400 height=800></canvas>" }), out = join(folder(t).dir, "same.json");
    const r = await run("same.mjs", at + "/fresh", "--with", at + "/world", "--with", at + "/old", "--out", out);
    assert.equal(r.code, 0, r.stdout + r.stderr);
    assert.match(r.stdout, /by eye/i);
    assert.deepEqual(JSON.parse(readFileSync(out, "utf8")).sources.map((s) => !!s.eye), [true, false]);
  });

  test("a source it can't read is never called different", async (t) => {
    const at = await serve(t, pages), out = join(folder(t).dir, "same.json");
    assert.equal((await run("same.mjs", at + "/fresh", "--with", at + "/none", "--out", out)).code, 2);
    assert.equal((await run("same.mjs", at + "/fresh")).code, 2, "nothing to compare with");
    const bare = await run("same.mjs", at + "/fresh", "--with", at.replace("http://", "") + "/old", "--out", out);
    assert.equal(bare.code, 0, "an address without http is still an address: " + bare.stderr);
  });
});
