// Sites that refuse automated visits must be named as such. Run from the repo root with: node --test
import assert from "node:assert/strict";
import { readdirSync } from "node:fs";
import { describe, test } from "node:test";
import { launch, open, refusal } from "../skills/rda/scripts/lib/browser.mjs";
import { folder, page, run, serve } from "./helpers.mjs";

const CHALLENGE = "<!doctype html><title>Just a moment...</title><h1>example.com</h1><p>Verifying you are human. This may take a few seconds.</p>";

describe("blocked sites", { concurrency: 3 }, () => {
  test("look.mjs says the site is blocked, saves nothing and doesn't keep knocking", async (t) => {
    let visits = 0;
    const site = await serve(t, { "/": (res) => { visits++; res.writeHead(200, { "content-type": "text/html" }); res.end(CHALLENGE); }, "/ok": page("") });
    const out = folder(t);
    const r = await run("look.mjs", `${site}/`, `${site}/ok`, "--widths", "1440,390", "--parts", "0", "--wait", "50", "--out", out.dir);
    assert.equal(r.code, 1);
    assert.match(r.stderr, /BLOCKED.*Just a moment/);
    assert.match(r.stderr, /browser tool/);
    assert.equal(visits, 1);
    assert.equal(readdirSync(out.dir).length, 2); // the other page, at both widths
    assert.match(r.stdout, /2 of 4 capture\(s\) failed/);
  });

  test("the audit refuses to grade a challenge page", async (t) => {
    const site = await serve(t, { "/": CHALLENGE }), out = folder(t);
    const r = await run("audit_page.mjs", `${site}/`, "--out", out.dir);
    assert.equal(r.code, 2);
    assert.match(r.stderr, /blocked/i);
  });

  test("a site that never answers is given up on, and the browser still works after", { timeout: 20000 }, async (t) => {
    const site = await serve(t, { "/": () => {}, "/ok": page("") });
    const b = await launch();
    t.after(() => b.close());
    await assert.rejects(open(b, `${site}/`, { settle: 0, patience: 1000 }), /no answer.*1s/);
    await open(b, `${site}/ok`, { settle: 0 });
  });

  const seen = (over) => refusal({ status: 200, title: "", text: "", local: false, ...over });
  test("a refusal page is recognised by its status and wording", () => {
    // What unsplash.com really answers to a headless browser.
    assert.match(seen({ status: 403, title: "Something went wrong", text: "Something went wrong Access Denied: error code 4d1dbaddfcc0f385. Try again" }), /403/);
    assert.ok(seen({ status: 429, title: "Too many requests" }));
  });
  test("ordinary pages are not called blocked", () => {
    assert.equal(seen({ title: "Example Domain", text: "This domain is for use in documentation examples." }), "");
    assert.equal(seen({ title: "Why you see Access denied errors", text: "A long article. ".repeat(200) }), "");
    // The user's own app may have a designed "no access" page.
    assert.equal(seen({ status: 403, title: "No access", text: "Ask your team owner for access.", local: true }), "");
  });
});
