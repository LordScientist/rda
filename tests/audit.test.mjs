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

  // Gradients and stripes on cards. `slop` lists the tells found, and whether one alone fails the page.
  const slop = async (t, css, body, ...args) => { const r = await audit(t, page(css, body), ...args); return { ids: r.find("page", "slop", "WARN").map((f) => f.summary.split(":")[0]), fails: JSON.stringify(r.find("page", "slop", "FAIL")) }; };
  const CARD = "width:300px;height:160px;margin:20px;padding:20px;border:1px solid #ccc;position:relative;";
  const cards = (style, inside = "") => `<div style="${CARD}${style}">One${inside}</div><div style="${CARD}${style}">Two${inside}</div>`;

  for (const [what, css, body] of [
    ["a gold card", "", cards("background:linear-gradient(135deg,#fff3c4,#e0a526)")],
    ["a grey-to-white button", "", `<button style="width:140px;height:44px;border:0;background:linear-gradient(#fff,#ccc)">Save</button>`],
    ["a sheen drawn with ::after", ".c::after{content:'';position:absolute;inset:0;background:linear-gradient(120deg,transparent,rgba(255,200,80,.5),transparent)}", `<div class="c" style="${CARD}">One</div>`],
    ["a thin gradient line on a card", "", cards("", `<i style="position:absolute;left:0;top:0;width:100%;height:4px;background:linear-gradient(90deg,#0a7,#fc0)"></i>`)],
  ]) test(`one gradient is enough to fail: ${what}`, async (t) => {
    const r = await slop(t, css, body);
    assert.ok(r.ids.includes("card-gradient"), JSON.stringify(r));
    assert.match(r.fails, /card-gradient/);
  });

  for (const [what, css, body] of [
    ["two flat colours meeting at a hard edge", "", cards("background:linear-gradient(100deg,#fff 60%,#d22 60%)")],
    ["a difference nobody can see", "", cards("background:linear-gradient(#fff,#fbfbfb)")],
    ["a dark fade that keeps text readable over a photo", "", `<div style="${CARD}">${PHOTO.replace('width="1600" height="400"', 'width="300" height="160" style="position:absolute;inset:0"')}<div style="position:absolute;inset:0;background:linear-gradient(transparent,rgba(0,0,0,.7))"></div></div>`],
    ["navy and black shading over a photo", "", `<div style="${CARD}">${PHOTO.replace('width="1600" height="400"', 'width="300" height="160" style="position:absolute;inset:0"')}<div style="position:absolute;inset:0;background:radial-gradient(rgba(20,40,90,.6),transparent),linear-gradient(transparent,rgba(4,6,12,.8))"></div></div>`],
    ["a loading shimmer", "@keyframes m{to{background-position:200px 0}}.s{animation:m 1s infinite linear}", `<div class="s" style="${CARD}background:linear-gradient(90deg,#eee,#ccc,#eee)"></div>`],
  ]) test(`not a gradient on a card: ${what}`, async (t) => {
    assert.ok(!(await slop(t, css, body)).ids.includes("card-gradient"));
  });

  test("a gradient the user chose to keep doesn't fail", async (t) => {
    const design = folder(t).write("DESIGN.md", "# Design\n<!-- rda-allow: card-gradient -->\n");
    const r = await slop(t, "", cards("background:linear-gradient(135deg,#fff3c4,#e0a526)"), "--design", design);
    assert.ok(!r.ids.includes("card-gradient") && !/card-gradient/.test(r.fails), JSON.stringify(r));
  });

  test("coloured stripes along the edge of cards are named", async (t) => {
    for (const body of [cards("border-left:4px solid #d22"), cards("", `<i style="position:absolute;left:0;top:0;width:100%;height:6px;background:#c39"></i>`)])
      assert.ok((await slop(t, "", body)).ids.includes("accent-stripe"));
  });

  test("a plain border, a progress bar and the current tab's underline are not stripes", async (t) => {
    const tab = `<a href="#" role="tab" style="display:inline-block;width:160px;height:64px;border:1px solid #ccc;border-top:4px solid #22d">Tab</a>`;
    const r = await slop(t, "", cards("border:4px solid #d22") + cards("", `<b role="progressbar" style="position:absolute;left:0;top:0;width:100%;height:6px;background:#22d"></b>`) + tab + tab);
    assert.ok(!r.ids.includes("accent-stripe"), JSON.stringify(r));
  });

  // Taboos: any one of them fails the page by itself.
  const svg = (cls) => `<svg class="${cls}" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#111" stroke-width="2"><path d="M4 4h16v16H4z"/></svg>`;
  for (const [id, what, body] of [
    ["em-dash", "an em dash in the copy", "<p>Study smarter&mdash;not longer.</p>"],
    ["em-dash", "a spaced short dash used the same way", "<p>One plan &ndash; every course.</p>"],
    ["em-dash", "two hyphens standing in for one", "<p>One plan -- every course.</p>"],
    ["em-dash", "one hidden in a field's hint", '<input placeholder="Search&mdash;or browse" style="width:300px;height:44px">'],
    ["generic-icons", "the icon set every generated page uses", `<p>${svg("lucide lucide-home")} Home</p>`],
    ["generic-icons", "emoji standing in for icons", "<button>&#x1F680; Launch</button><button>&#x1F4DA; Learn</button>"],
    ["accent-stripe", "coloured stripes on cards", cards("border-left:4px solid #d22")],
  ]) test(`taboo: ${what}`, async (t) => {
    const r = await slop(t, "", body);
    assert.ok(r.ids.includes(id), JSON.stringify(r));
    assert.match(r.fails, new RegExp(id));
  });

  test("not taboo: ranges, hyphenated words, code, and an icon family chosen with care", async (t) => {
    const r = await slop(t, "", `<p>5&ndash;15 min, 07:00 &ndash; 09:00, well-made, pages 3-4.</p><pre>git log -- file</pre><p>${svg("ph ph-house")} Home</p>`);
    assert.equal(r.fails, "[]");
  });

  test("a short dash between names in the page title is a separator; an em dash there is still taboo", async (t) => {
    const titled = (title) => page("", "").replace("<title>Test page</title>", `<title>${title}</title>`);
    const fails = async (title) => JSON.stringify((await audit(t, titled(title))).find("page", "slop", "FAIL"));
    assert.equal(await fails("Today &ndash; Bloom"), "[]");
    assert.match(await fails("Today &mdash; Bloom"), /em-dash/);
  });

  test("a taboo the user asked for themselves can be recorded", async (t) => {
    const design = folder(t).write("DESIGN.md", "# Design\n<!-- rda-allow: em-dash, generic-icons -->\n");
    const r = await slop(t, "", `<p>Old&mdash;and proud.</p><p>${svg("lucide")} Home</p>`, "--design", design);
    assert.equal(r.fails, "[]", JSON.stringify(r));
  });
});

test("a coloured full stop after the headline is a tell", async (t) => {
  const tells = async (body) => (await audit(t, page("h1{color:#111}", body))).find("page", "slop", "WARN").map((f) => f.summary.split(":")[0]);
  assert.ok((await tells(`<h1>Ada Lovelace<span style="color:#d33">.</span></h1><p>Engineer.</p>`)).includes("dot-accent"));
  assert.ok(!(await tells(`<h1>Ada Lovelace<span>.</span></h1><p>Engineer.</p>`)).includes("dot-accent"), "same colour is only punctuation");
});
