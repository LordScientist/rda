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
const pages = { "/old": site(old), "/again": site(again), "/fresh": site(fresh), "/plain": "<!doctype html><title>x</title><p>Hello</p>" };

describe("same", { concurrency: 2 }, () => {
  test("their old site in new clothes is caught, and it says what carried over", async (t) => {
    const at = await serve(t, pages), out = join(folder(t).dir, "same.json"), r = await run("same.mjs", at + "/again", "--with", at + "/old", "--out", out);
    assert.equal(r.code, 1, r.stdout + r.stderr);
    assert.match(r.stdout, /TOO CLOSE/);
    for (const part of [/background/i, /accent/i, /labels/i, /picture/i, /reach out directly by email/i]) assert.match(r.stdout, part);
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

  test("a source it can't read is never called different", async (t) => {
    const at = await serve(t, pages), out = join(folder(t).dir, "same.json");
    assert.equal((await run("same.mjs", at + "/fresh", "--with", at + "/none", "--out", out)).code, 2);
    assert.equal((await run("same.mjs", at + "/fresh")).code, 2, "nothing to compare with");
  });
});
