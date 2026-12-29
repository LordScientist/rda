// compare_boards.mjs: options that share one layout are one option. Run with: node --test
import assert from "node:assert/strict";
import { existsSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { describe, test } from "node:test";
import { folder, run } from "./helpers.mjs";

const board = (css, body) => `<!doctype html><title>Board</title><style>body{margin:0;font:18px sans-serif}${css}</style>${body}`;
const PHOTO = `<svg style="position:absolute;right:0;top:0;width:560px;height:900px;background:#333"></svg>`;
const split = (colour, font) => board(`body{background:${colour};font-family:${font}}h1{margin:200px 60px 0;font-size:80px;width:640px}p{margin:30px 60px;width:600px}`,
  `<h1>I build things that keep working</h1><p>Some words about the person and the work they do.</p>${PHOTO}`);
const poster = board("h1{margin:0;font-size:420px;line-height:900px;text-align:center}", "<h1>SEVEN</h1>");
const list = board("li{font-size:20px;line-height:56px;margin-left:900px}", `<ul>${"<li>A project, and its year</li>".repeat(14)}</ul>`);

const compare = async (t, pages, ...more) => {
  const d = folder(t), files = Object.entries(pages).map(([n, h]) => d.write(n, h)), out = join(d.dir, "out");
  return { ...(await run("compare_boards.mjs", ...files, "--out", out, ...more)), out };
};

describe("compare boards", { concurrency: 3 }, () => {
  test("the same layout in other colours and fonts is called alike", async (t) => {
    const r = await compare(t, { "a.html": split("#fff", "serif"), "b.html": split("#fb0", "sans-serif"), "c.html": poster });
    assert.equal(r.code, 1, r.stderr);
    assert.match(r.stdout, /ALIKE\s+a and b/);
    assert.doesNotMatch(r.stdout, /ALIKE\s+\w+ and c/);
  });

  test("really different layouts pass, and there is a picture to look at", async (t) => {
    const r = await compare(t, { "a.html": split("#fff", "serif"), "b.html": poster, "c.html": list });
    assert.equal(r.code, 0, r.stdout + r.stderr);
    assert.match(r.stdout, /OK/);
    assert.ok(readdirSync(r.out).some((f) => /^contact-sheet-1\.png$/.test(f)));
  });

  test("only the marked first screen is compared, not the notes around it", async (t) => {
    const notes = (hero) => board(".n{font-size:44px;height:420px}[data-first-screen]{position:relative;width:1440px;height:480px;overflow:hidden}",
      `<div class="n">${"Notes about type and colour. ".repeat(9)}</div><div data-first-screen>${hero}</div>`);
    const r = await compare(t, { "a.html": notes(`<h1 style="font-size:90px;width:500px">Left words here</h1>`), "b.html": notes(`<svg style="position:absolute;right:0;width:700px;height:480px;background:#111"></svg>`) });
    assert.equal(r.code, 0, r.stdout + r.stderr);
  });

  test("empty boards are an error, not a match", async (t) => {
    const r = await compare(t, { "a.html": board("", ""), "b.html": split("#fff", "serif") });
    assert.equal(r.code, 2);
    assert.match(r.stderr, /a.*nothing/i);
  });

  test("one board, or a missing file, is a usage error", async (t) => {
    assert.equal((await compare(t, { "a.html": poster })).code, 2);
    const r = await run("compare_boards.mjs", "nope.html", "nope2.html");
    assert.equal(r.code, 2);
    assert.ok(!existsSync("nope"));
  });
});
