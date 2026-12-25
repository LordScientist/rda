// Run from the repo root with: node --test      (Node 22+ and Chrome, Chromium or Edge)
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { folder, page, pixel, run, serve } from "./helpers.mjs";
import { decodePng } from "../skills/rda/scripts/lib/browser.mjs";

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

/** Which of these colours appear anywhere in the PNGs. */
const coloursIn = (files, colours) => colours.filter(([r, g, b]) => files.some((f) => {
  const { data } = decodePng(readFileSync(f));
  for (let i = 0; i < data.length; i += 4) if (data[i] === r && data[i + 1] === g && data[i + 2] === b) return true;
  return false;
}));
const solid = (r, g, b) => page(`body{background:rgb(${r},${g},${b})}`);

test("--sheet puts every capture on one contact sheet", async (t) => {
  const colours = [[200, 40, 40], [40, 160, 60], [50, 70, 210]];
  const site = await serve(t, Object.fromEntries(colours.map((c, i) => [`/p${i}`, solid(...c)]))), out = folder(t);
  const r = await run("look.mjs", ...colours.map((_, i) => `${site}/p${i}`), "--sheet", ...QUICK, "--out", out.dir);
  assert.equal(r.code, 0, r.stderr);
  const sheets = images(out.dir).filter((f) => f.startsWith("contact-sheet"));
  assert.equal(sheets.length, 1);
  assert.match(r.stdout, new RegExp(sheets[0]));
  assert.deepEqual(coloursIn(sheets.map((f) => join(out.dir, f)), colours), colours);
});

test("many captures spread over several sheets small enough to read, and old sheets go", async (t) => {
  const colours = Array.from({ length: 20 }, (_, i) => [20 + i * 11, 90, 230 - i * 11]);
  const site = await serve(t, Object.fromEntries(colours.map((c, i) => [`/p${i}`, solid(...c)]))), out = folder(t);
  out.write("contact-sheet-9.png", "left over from a longer run");
  const r = await run("look.mjs", ...colours.map((_, i) => `${site}/p${i}`), "--sheet", ...QUICK, "--out", out.dir);
  assert.equal(r.code, 0, r.stderr);
  const sheets = images(out.dir).filter((f) => f.startsWith("contact-sheet")).map((f) => join(out.dir, f));
  assert.ok(sheets.length > 1 && !sheets.some((f) => f.endsWith("-9.png")), sheets.join());
  for (const f of sheets) { const { width, height } = decodePng(readFileSync(f)); assert.ok(width <= 1600 && height <= 1600, `${width}x${height}`); }
  assert.deepEqual(coloursIn(sheets, colours), colours);
});

test("a page that sends you on just after loading is captured where it ends up", { timeout: 30000 }, async (t) => {
  // Like an app that checks the sign-in, or a dev server that reloads: loaded, still fetching a font, then gone.
  const slowFont = (res) => setTimeout(() => { res.writeHead(404); res.end(); }, 1500);
  const site = await serve(t, { "/f.woff2": slowFont, "/end": solid(0, 170, 0),
    "/start": page("body{background:#c00}", `<script>addEventListener("load", () => {
      const f = new FontFace("Slow", "url(/f.woff2)"); document.fonts.add(f); f.load().catch(() => {});
      setTimeout(() => location.replace("/end"), 300); })</script>`) });
  const out = folder(t);
  const r = await run("look.mjs", `${site}/start`, ...QUICK, "--out", out.dir);
  assert.equal(r.code, 0, r.stderr);
  assert.deepEqual(pixel(join(out.dir, images(out.dir)[0]), 5, 5), GREEN);
});

test("a desktop capture has a mouse and a phone capture has a finger, as on real devices", async (t) => {
  // Many apps put their hover styles inside @media (hover: hover); without a mouse they never switch on.
  const site = await serve(t, { "/p": page("body{background:#c00}@media(hover:hover) and (pointer:fine){body{background:#0a0}}@media(hover:none) and (pointer:coarse){body{background:#00c}}") });
  const out = folder(t);
  const r = await run("look.mjs", `${site}/p`, "--widths", "1200,390", "--parts", "0", "--wait", "50", "--out", out.dir);
  assert.equal(r.code, 0, r.stderr);
  const [desktop, phone] = images(out.dir);
  assert.deepEqual(pixel(join(out.dir, desktop), 5, 5), [0, 170, 0]);
  assert.deepEqual(pixel(join(out.dir, phone), 5, 5), [0, 0, 204]);
});

test("each picture is named as soon as it is saved, so a run that is stopped still tells you what it has", async (t) => {
  const never = () => {}, site = await serve(t, { "/ready": solid(0, 170, 0), "/never": never }), out = folder(t);
  const child = spawn(process.execPath, [fileURLToPath(new URL("../skills/rda/scripts/look.mjs", import.meta.url)), `${site}/ready`, `${site}/never`, ...QUICK, "--out", out.dir]);
  let said = "";
  child.stdout.on("data", (d) => { said += d; });
  for (let i = 0; i < 150 && !/ready-800\.png/.test(said); i++) await new Promise((r) => setTimeout(r, 100));
  child.kill("SIGTERM");
  await new Promise((r) => child.on("exit", r));
  assert.match(said, /ready-800\.png/);
});
