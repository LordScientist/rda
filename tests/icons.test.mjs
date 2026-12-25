// icons.mjs: put many icon families side by side. Run from the repo root with: node --test
// A small stand-in for the icon index answers here, so these tests need no internet.
import assert from "node:assert/strict";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { createServer } from "node:http";
import { join } from "node:path";
import { describe, test } from "node:test";
import { folder, pixel, runWith } from "./helpers.mjs";

const line = '<path fill="none" stroke="currentColor" stroke-width="2" d="M4 4h16v16H4z"/>', solid = '<path fill="currentColor" d="M2 2h20v20H2z"/>', thin = '<circle cx="12" cy="12" r="8" fill="none" stroke="currentColor"/>';
const FAMILIES = {
  plain: { license: "MIT", icons: { home: line, search: line, "home-bold": solid, "search-bold": solid, "home-check": thin } },
  copycat: { license: "ISC", icons: { home: line, search: line } },
  round: { license: "Apache-2.0", icons: { "house-light": thin, "search-light": thin } },
  credit: { license: "CC-BY-4.0", icons: { home: solid, search: thin } },
  viral: { license: "GPL-3.0", icons: { home: thin, search: thin } },
  brands: { license: "MIT", category: "Logos", icons: { home: thin, search: thin } },
  half: { license: "MIT", icons: { "home-check": thin, search: solid } },
};
async function index(t, families = FAMILIES, status = 200) {
  const asked = [];
  const server = createServer((req, res) => {
    asked.push(req.url);
    const send = (o) => { res.writeHead(status, { "content-type": "application/json" }); res.end(JSON.stringify(o)); };
    if (req.url.startsWith("/@iconify/collections@")) return send(Object.fromEntries(Object.entries(families).map(([p, f]) => [p, { name: p[0].toUpperCase() + p.slice(1), total: 900, license: { spdx: f.license, title: f.license }, author: { url: `https://${p}.example` }, category: f.category || "UI 24px", palette: false }])));
    const p = req.url.match(/^\/@iconify-json\/([\w-]+)@/)[1];
    if (!families[p]) { res.writeHead(404); return res.end(); }
    send({ prefix: p, width: 24, height: 24, icons: Object.fromEntries(Object.entries(families[p].icons).map(([n, body]) => [n, { body }])), aliases: families[p].aliases || {} });
  });
  await new Promise((ok) => server.listen(0, "127.0.0.1", ok));
  t.after(() => { server.closeAllConnections(); server.close(); });
  return Object.defineProperty({ RDA_ICON_BASE: `http://127.0.0.1:${server.address().port}` }, "asked", { value: asked });
}
const icons = async (t, env, ...args) => { const out = folder(t); return { out, ...(await runWith(env, "icons.mjs", ...args, "--out", out.dir)) }; };

describe("icons", { concurrency: 3 }, () => {
  test("shows families side by side, numbered, with licence and style", async (t) => {
    const r = await icons(t, await index(t), "home,house", "search");
    assert.equal(r.code, 0, r.stderr);
    assert.ok(readdirSync(r.out.dir).includes("icons.png"));
    assert.match(r.stdout, /\d+ = Plain, base.*2 of 2.*MIT/);
    assert.match(r.stdout, /\d+ = Plain, bold/);
    assert.match(r.stdout, /\d+ = Round, light.*2 of 2.*Apache/, "a second word for the same thing is searched too");
    assert.match(r.stdout, /\d+ = Credit.*CC-BY.*credit/i);
  });

  test("leaves out logos and licences that would bind the user's own work, and says so", async (t) => {
    const r = await icons(t, await index(t), "home,house", "search");
    assert.doesNotMatch(r.stdout, /= (Viral|Brands)/);
    assert.match(r.stdout, /1 left out for their licence/i);
  });

  test("the sets every generated page uses are not offered, but can be asked for by name", async (t) => {
    const env = await index(t, { ...FAMILIES, lucide: { license: "ISC", icons: { home: thin, search: thin } }, "fa7-solid": { license: "MIT", icons: { home: solid, search: solid } } });
    const sheet = await icons(t, env, "home,house", "search");
    assert.doesNotMatch(sheet.stdout, /= (Lucide|Fa7)/);
    assert.match((await icons(t, env, "home", "search", "--family", "lucide")).stdout, /Lucide.*taboo/i);
  });

  test("a taboo set under another name is left out, whether it copied the drawings or the whole list of names", async (t) => {
    const names = ["home", "search", "bell", "star", "clock"], all = (body) => Object.fromEntries(names.map((n) => [n, body]));
    const drawn = '<path fill="none" stroke="currentColor" stroke-width="2" d="M14 18V6a2 2 0 0 0-2-2H4"/>';
    const renamed = Object.fromEntries(names.map((n) => [`${n}-line`, drawn.replace('width="2"', 'width="1.75"')]));
    const env = await index(t, { lucide: { license: "ISC", icons: all(drawn) }, tracing: { license: "MIT", icons: renamed }, relisted: { license: "MIT", icons: all(thin) }, honest: { license: "MIT", icons: { ...all(solid), kiln: solid, pot: solid } } });
    const sheet = await icons(t, env, ...names);
    assert.doesNotMatch(sheet.stdout, /= (Tracing|Relisted)/);
    assert.match(sheet.stdout, /= Honest/);
    assert.match(sheet.stdout, /near-copies of a taboo set.*(Relisted.*Tracing|Tracing.*Relisted)/);
    assert.match((await icons(t, env, ...names, "--family", "tracing")).stdout, /Tracing.*near-copy of Lucide/);
  });

  test("if the taboo sets can't be fetched, the sheet is still made and says what wasn't checked", async (t) => {
    const r = await icons(t, await index(t), "home,house", "search");
    assert.equal(r.code, 0);
    assert.match(r.stdout, /not checked for copies/i);
  });

  test("a family drawn the same as another is shown last, so the first rows really differ", async (t) => {
    const r = await icons(t, await index(t), "home,house", "search", "--show", "4");
    const rows = r.stdout.match(/\d+ = \w+, \w+/g).join(" ");
    assert.equal(rows.includes("Plain, base") && rows.includes("Copycat"), false, rows);
  });

  test("an icon with another meaning isn't passed off as the one asked for", async (t) => {
    const r = await icons(t, await index(t), "home", "search", "--family", "half");
    assert.match(r.stdout, /Half, base.*1 of 2.*missing: home/i);
  });

  test("a family under a closed licence is refused even when asked for by name", async (t) => {
    const r = await icons(t, await index(t), "home", "--family", "viral");
    assert.equal(r.code, 1);
    assert.match(r.stderr, /GPL/);
  });

  test("--family shows every style of one family; --style and --save write its icons with their source", async (t) => {
    const env = await index(t), all = await icons(t, env, "home", "search", "--family", "plain");
    assert.deepEqual(all.stdout.match(/= Plain, (\w+)/g), ["= Plain, base", "= Plain, bold"]);
    const to = join(folder(t).dir, "set"), r = await icons(t, env, "home", "search", "--family", "plain", "--style", "bold", "--save", to);
    assert.equal(r.code, 0, r.stderr);
    assert.match(readFileSync(join(to, "home.svg"), "utf8"), /^<svg[^>]*viewBox="0 0 24 24"[^>]*>.*currentColor.*M2 2h20/);
    assert.match(readFileSync(join(to, "SOURCE.md"), "utf8"), /Plain[^]*plain\.example[^]*MIT/);
  });

  test("--save never overwrites an icon that is already there", async (t) => {
    const env = await index(t), dir = folder(t), mine = dir.write("home.svg", "mine");
    const r = await icons(t, env, "home", "search", "--family", "plain", "--style", "bold", "--save", dir.dir);
    assert.equal(readFileSync(mine, "utf8"), "mine");
    assert.match(r.stdout, /kept.*home\.svg/i);
    assert.ok(existsSync(join(dir.dir, "search.svg")));
  });

  test("the sheet uses the page's own colours", async (t) => {
    const r = await icons(t, await index(t), "home", "search", "--bg", "#102030", "--ink", "#ffffff");
    assert.deepEqual(pixel(join(r.out.dir, "icons.png"), 3, 3), [16, 32, 48]);
  });

  test("a second run uses the kept copy, and closed licences are never fetched", async (t) => {
    const env = await index(t), out = folder(t);
    for (let i = 0; i < 2; i++) assert.equal((await runWith(env, "icons.mjs", "home", "search", "--out", out.dir)).code, 0);
    assert.equal(env.asked.length, new Set(env.asked).size, env.asked.join("\n"));
    assert.ok(!env.asked.some((u) => /viral|brands/.test(u)));
  });

  test("pages cover every family once between them", async (t) => {
    const many = Object.fromEntries(Array.from({ length: 20 }, (_, i) => [`set${i}`, { license: "MIT", icons: { home: `<path fill="currentColor" d="M0 ${i}h24v4H0z"/>` } }]));
    const env = await index(t, many), out = folder(t), fams = [];
    for (const n of ["1", "2"]) fams.push(...((await runWith(env, "icons.mjs", "home", "--page", n, "--show", "20", "--out", out.dir)).stdout.match(/--family set\d+/g) || []));
    assert.equal(fams.length, 20); assert.equal(new Set(fams).size, 20);
    assert.equal((await runWith(env, "icons.mjs", "home", "--page", "3", "--out", out.dir)).code, 1);
  });

  test("nothing found, and an index that can't be reached, are different answers", async (t) => {
    const none = await icons(t, await index(t), "zebra");
    assert.equal(none.code, 1);
    assert.match(none.stderr, /zebra/);
    const down = await icons(t, await index(t, FAMILIES, 503), "home");
    assert.equal(down.code, 3);
    assert.match(down.stderr, /couldn't be reached/i);
  });
});
