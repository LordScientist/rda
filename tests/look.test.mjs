// Run from the repo root with: node --test      (Node 22+ and Chrome, Chromium or Edge)
import assert from "node:assert/strict";
import { readdirSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { folder, page, pixel, run, serve } from "./helpers.mjs";

const QUICK = ["--widths", "800", "--parts", "0", "--wait", "50"];
const images = (dir) => readdirSync(dir).filter((f) => f.endsWith(".png")).sort();

const FOLLOWS_SYSTEM = page("body{background:#fff;color:#000}@media(prefers-color-scheme:dark){body{background:#102030;color:#fff}}");
// Like many apps: a saved choice wins over the system setting.
const SAVES_THEME = page("body{background:#fff;color:#000}[data-theme=dark] body{background:#102030;color:#fff}",
  "<script>document.documentElement.dataset.theme = localStorage.getItem('theme') || 'light'</script>");

test("--theme light,dark captures the page once in each colour scheme", async (t) => {
  const site = await serve(t, { "/home": FOLLOWS_SYSTEM }), out = folder(t);
  const r = await run("look.mjs", `${site}/home`, "--theme", "light,dark", ...QUICK, "--out", out.dir);
  assert.equal(r.code, 0, r.stderr);
  const [dark, light] = images(out.dir);
  assert.match(dark, /home-800-dark\.png$/);
  assert.match(light, /home-800-light\.png$/);
  assert.deepEqual(pixel(join(out.dir, dark), 5, 5), [16, 32, 48]);
  assert.deepEqual(pixel(join(out.dir, light), 5, 5), [255, 255, 255]);
});

test("an app that saves its theme is switched by the storage file's themes section", async (t) => {
  const site = await serve(t, { "/home": SAVES_THEME }), out = folder(t);
  const state = out.write("state.json", JSON.stringify({ origin: site, localStorage: { theme: "light" },
    themes: { dark: { localStorage: { theme: "dark" } } } }));
  const r = await run("look.mjs", `${site}/home`, "--storage", state, "--theme", "light,dark", ...QUICK, "--out", out.dir);
  assert.equal(r.code, 0, r.stderr);
  const [dark, light] = images(out.dir);
  assert.deepEqual(pixel(join(out.dir, dark), 5, 5), [16, 32, 48]);
  assert.deepEqual(pixel(join(out.dir, light), 5, 5), [255, 255, 255]);
});

test("a theme that changes nothing is reported, not passed off as a dark capture", async (t) => {
  const site = await serve(t, { "/home": SAVES_THEME }), out = folder(t);
  const r = await run("look.mjs", `${site}/home`, "--theme", "light,dark", ...QUICK, "--out", out.dir);
  assert.equal(r.code, 1);
  assert.match(r.stdout, /home.*800px.*light and dark look the same/i);
});

test("an unknown theme name is refused", async (t) => {
  const site = await serve(t, { "/home": FOLLOWS_SYSTEM }), out = folder(t);
  const r = await run("look.mjs", `${site}/home`, "--theme", "drak", ...QUICK, "--out", out.dir);
  assert.equal(r.code, 2);
  assert.match(r.stderr, /drak/);
  assert.deepEqual(images(out.dir), []);
});

test("one theme's saved setting doesn't leak into the next capture", async (t) => {
  const site = await serve(t, { "/home": SAVES_THEME }), out = folder(t);
  const state = out.write("state.json", JSON.stringify({ origin: site, themes: { dark: { localStorage: { theme: "dark" } } } }));
  const r = await run("look.mjs", `${site}/home`, "--storage", state, "--theme", "dark,light", ...QUICK, "--out", out.dir);
  assert.equal(r.code, 0, r.stdout);
  assert.deepEqual(pixel(join(out.dir, images(out.dir)[1]), 5, 5), [255, 255, 255]);
});

const NEEDS_SIGN_IN = page("body{background:#c00}[data-in=yes] body{background:#0a0}",
  "<script>document.documentElement.dataset.in = localStorage.getItem('session') || 'no'</script>");
const RED = [204, 0, 0], GREEN = [0, 170, 0];

test("a sign-in saved on one localhost port works on another", async (t) => {
  const site = await serve(t, { "/home": NEEDS_SIGN_IN }), out = folder(t);
  const state = out.write("state.json", JSON.stringify({ origin: "http://localhost:1", localStorage: { session: "yes" } }));
  const r = await run("look.mjs", `${site}/home`, "--storage", state, ...QUICK, "--out", out.dir);
  assert.equal(r.code, 0, r.stderr);
  assert.deepEqual(pixel(join(out.dir, images(out.dir)[0]), 5, 5), GREEN);
});

test("a sign-in saved for another site is not given to this one, and that is reported", async (t) => {
  const site = await serve(t, { "/home": NEEDS_SIGN_IN }), out = folder(t);
  const state = out.write("state.json", JSON.stringify({ origin: "https://app.example.com", localStorage: { session: "yes" } }));
  const r = await run("look.mjs", `${site}/home`, "--storage", state, ...QUICK, "--out", out.dir);
  assert.deepEqual(pixel(join(out.dir, images(out.dir)[0]), 5, 5), RED);
  assert.match(r.stdout, /not restored.*app\.example\.com/is);
  assert.equal(r.code, 1);
});
