// Capturing every screen listed in .rda/screens.md. Run from the repo root with: node --test
import assert from "node:assert/strict";
import { readdirSync } from "node:fs";
import { test } from "node:test";
import { folder, page, run, serve } from "./helpers.mjs";

const QUICK = ["--widths", "800", "--parts", "0", "--wait", "50"];
const images = (dir) => readdirSync(dir).filter((f) => f.endsWith(".png")).map((f) => f.replace(/^localhost-\d+-?/, "")).sort();
const LIST = `# Screens

Every route in src/router.tsx, checked against /nav too.

- [ ] /courses Course list
- [x] \`/grades\` Grades
* /goals?tab=done Finished goals
1. /goals?tab=open Open goals
- [ ] /courses the same page again
- [ ] /courses/:id One course
- [ ] Add course dialog, opened from /courses
`;
const PAGES = Object.fromEntries(["/courses", "/grades", "/goals", "/nav"].map((p) => [p, page("")]));

test("--screens captures each listed route once, and nothing mentioned in passing", async (t) => {
  const site = await serve(t, PAGES), out = folder(t);
  const list = out.write("screens.md", LIST);
  const r = await run("look.mjs", "--screens", list, "--base", site, ...QUICK, "--out", out.dir);
  assert.equal(r.code, 0, r.stderr);
  assert.deepEqual(images(out.dir), ["courses-800.png", "goals-2-800.png", "goals-800.png", "grades-800.png"]);
});

test("lines it can't capture are listed, so the gap is visible", async (t) => {
  const site = await serve(t, PAGES), out = folder(t);
  const r = await run("look.mjs", "--screens", out.write("screens.md", LIST), "--base", site, ...QUICK, "--out", out.dir);
  const gap = r.stdout.split(/not captured/i)[1] || "";
  assert.match(gap, /\/courses\/:id/);
  assert.match(gap, /Add course dialog/);
  assert.doesNotMatch(gap, /Grades/);
});

test("a screens list with routes but no --base is refused with the reason", async (t) => {
  const out = folder(t);
  const r = await run("look.mjs", "--screens", out.write("screens.md", LIST), ...QUICK, "--out", out.dir);
  assert.equal(r.code, 2);
  assert.match(r.stderr, /--base/);
});

test("a screens list with no routes is refused rather than reported as done", async (t) => {
  const out = folder(t);
  const r = await run("look.mjs", "--screens", out.write("screens.md", "- [ ] Logo\n"), "--base", "http://localhost:1", ...QUICK, "--out", out.dir);
  assert.equal(r.code, 2);
  assert.match(r.stderr, /no routes/i);
});
