// Pages opened from disk (direction boards, icon sheets) must load everything a real site would,
// and nothing they shouldn't. Run from the repo root with: node --test
import assert from "node:assert/strict";
import { symlinkSync } from "node:fs";
import { join } from "node:path";
import { describe, test } from "node:test";
import { localServer } from "../skills/rda/scripts/lib/local.mjs";
import { folder, page, pixel, run, runIn } from "./helpers.mjs";

const QUICK = ["--widths", "800", "--parts", "0", "--wait", "50"];
const SOLID = '<svg xmlns="http://www.w3.org/2000/svg" width="200" height="200"><rect width="200" height="200" fill="#0a0"/></svg>';
const GREEN = [0, 170, 0];
const corner = (css, inside = "") => page("h1{margin-left:300px}", `<div style="position:absolute;left:0;top:0;width:200px;height:200px;${css}">${inside}</div>`);

describe("local pages", { concurrency: 3 }, () => {
  test("a CSS mask image prints on a board opened from disk", async (t) => {
    const f = folder(t);
    f.write("img/dots.svg", SOLID);
    const board = f.write("board.html", corner("background:#0a0;mask-image:url(img/dots.svg)"));
    const r = await run("look.mjs", board, ...QUICK, "--out", join(f.dir, "out"));
    assert.equal(r.code, 0, r.stderr + r.stdout);
    assert.deepEqual(pixel(join(f.dir, "out", "board-800.png"), 50, 50), GREEN);
  });

  test("a board inside .rda can use images from the rest of the project", async (t) => {
    const f = folder(t);
    f.write("public/photo.svg", SOLID);
    f.write(".rda/directions/a.html", corner("", '<img alt="" src="../../public/photo.svg">'));
    const r = await runIn(f.dir, "look.mjs", ".rda/directions/a.html", ...QUICK, "--out", "out");
    assert.equal(r.code, 0, r.stderr + r.stdout);
    assert.deepEqual(pixel(join(f.dir, "out", "a-800.png"), 50, 50), GREEN);
  });

  test("full file:// addresses inside the project still load", async (t) => {
    const f = folder(t), image = f.write("photo.svg", SOLID);
    const r = await run("look.mjs", f.write("a.html", corner("", `<img alt="" src="file://${image}">`)), ...QUICK, "--out", join(f.dir, "out"));
    assert.equal(r.code, 0, r.stderr + r.stdout);
    assert.deepEqual(pixel(join(f.dir, "out", "a-800.png"), 50, 50), GREEN);
  });

  test("a missing image is named, by look and by the audit", async (t) => {
    const f = folder(t), board = f.write("a.html", corner("", '<img alt="" src="img/gone.png">'));
    const look = await run("look.mjs", board, ...QUICK, "--out", join(f.dir, "out"));
    assert.equal(look.code, 1);
    assert.match(look.stdout, /img\/gone\.png/);
    const audit = await run("audit_page.mjs", board, "--board", "--json", "--out", join(f.dir, "audit"));
    const found = JSON.parse(audit.stdout).findings.find((x) => x.check === "files");
    assert.equal(found?.level, "FAIL");
    assert.match(found.items[0].file, /img\/gone\.png/);
  });

  test("a page that isn't there is reported plainly", async (t) => {
    const r = await run("look.mjs", "./nope.html", ...QUICK, "--out", folder(t).dir);
    assert.equal(r.code, 2);
    assert.match(r.stderr, /nope\.html.*no such file/i);
  });

  test("a local page can't read hidden files or anything outside the project", async (t) => {
    const f = folder(t), outside = folder(t).write("secret.txt", "secret");
    f.write(".env", "KEY=secret"); f.write(".git/config", "secret"); f.write("ok.txt", "fine");
    symlinkSync(outside, join(f.dir, "link.txt"));
    const site = await localServer(f.write(".rda/a.html", page("")), f.dir);
    t.after(() => site.close());
    const { origin } = new URL(site.url), status = async (p) => (await fetch(origin + p)).status;
    assert.equal(await status("/ok.txt"), 200);
    assert.equal(await status("/.rda/a.html"), 200);
    for (const p of ["/.env", "/.git/config", "/link.txt", "/..%2f..%2fetc%2fpasswd", "/%2fetc%2fpasswd"]) assert.equal(await status(p), 404, p);
  });
});
