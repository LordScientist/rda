// launch.mjs: what a stranger meets before a site is ready. Run with: node --test
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, test } from "node:test";
import { folder, run, serve } from "./helpers.mjs";

const head = '<link rel="icon" href="data:,"><meta name="description" content="Bread in Accra"><meta property="og:title" content="Ama"><meta property="og:image" content="/p.png">';
const html = (body, { title = "Ama's bread", extra = "", lang = ' lang="en"' } = {}) => `<!doctype html><html${lang}><meta charset="utf-8"><title>${title}</title>${head}${extra}${body}</html>`;
const form = '<form><label>Email <input type="email" name="email"></label><button>Send</button></form>';
const policy = html("<h1>Privacy</h1><p>Ama Mensah, ama@amabread.com. We keep your email for 12 months to answer you, then it is deleted. Ask us to correct or delete it at any time. Changed 1 January 2027.</p><a href='/'>Home</a>", { title: "Privacy at Ama's" });
const check = async (t, pages, ...args) => {
  const at = await serve(t, pages), { dir } = folder(t), r = await run("launch.mjs", at + "/", "--out", dir, ...args);
  return { ...r, saved: (() => { try { return JSON.parse(readFileSync(join(dir, "launch.json"), "utf8")); } catch { return null; } })() };
};

describe("launch", { concurrency: 2 }, () => {
  test("an honest small site passes, and is told it needs no cookie notice", async (t) => {
    const r = await check(t, { "/": html(`<h1>Bread</h1>${form}<a href="/privacy">Privacy</a>`), "/privacy": policy });
    assert.equal(r.code, 0, r.stdout + r.stderr);
    assert.equal(r.saved.fails, 0);
    assert.deepEqual(r.saved.pages, ["/", "/privacy"]);
    assert.match(r.stdout, /Run it again on the real address/);
    const shy = await check(t, { "/": html('<p>We use cookies</p><button>Accept</button><button>Reject</button>') });
    assert.match(shy.stdout, /needs no cookie notice/);
  });

  test("collecting without a privacy page, and a policy that leaves things out", async (t) => {
    assert.match((await check(t, { "/": html(form) })).stdout, /FAIL\s+policies: it collects email/);
    const thin = await check(t, { "/": html(`${form}<a href="/privacy">Privacy</a>`), "/privacy": html("<p>We care about your privacy.</p>") });
    assert.equal(thin.code, 1);
    for (const gap of [/who to write to/, /how long/, /delete your data/, /last changed/]) assert.match(thin.stdout, gap);
  });

  test("a tracker that runs before the visitor chose, and a notice without a no", async (t) => {
    const r = await check(t, { "/": html('<p>We use cookies</p><button>Accept all</button><script>document.cookie="_ga=GA1.1.1";localStorage.setItem("theme","dark")</script>') });
    assert.match(r.stdout, /FAIL\s+tracking: .*cookie _ga/);
    assert.match(r.stdout, /no button to say no/);
    assert.match(r.stdout, /CHECK tracking: .*theme/);
  });

  test("a shop has to show its terms and how refunds work", async (t) => {
    const shop = { "/": html("<h1>Bread</h1><button>Add to cart</button>") };
    const r = await check(t, shop);
    assert.match(r.stdout, /no link to its terms/);
    assert.match(r.stdout, /refunds, returns or cancelling/);
    assert.match((await check(t, { "/": html("<h1>Bread</h1>") }, "--sells")).stdout, /no link to its terms/);
    assert.doesNotMatch((await check(t, { "/": html('<h1>Bread</h1><button>Add to cart</button><a href="/terms">Terms</a><a href="/refunds">Refunds</a>'), "/terms": html("Terms"), "/refunds": html("Refunds") })).stdout, /^FAIL/m);
  });

  test("what was left over from building it", async (t) => {
    const r = await check(t, { "/": html('<p>Lorem ipsum dolor</p><p>Call [your phone]</p><a href="/gone">Gone</a>', { title: "Vite + React", lang: "", extra: '<meta name="robots" content="noindex">' }), "/robots.txt": "User-agent: *\nDisallow: /\n" });
    for (const line of [/lorem ipsum/, /\[your phone\]/, /\/gone, which answers 404/, /title "Vite \+ React"/, /what language/, /noindex/, /robots\.txt still/]) assert.match(r.stdout, line);
    const hidden = await check(t, { "/": html("<p>Hello</p>", { extra: '<meta name="robots" content="noindex">' }) }, "--private");
    assert.doesNotMatch(hidden.stdout, /noindex/);
  });

  test("keys anyone can read are found, and never printed", async (t) => {
    const part = (o) => Buffer.from(JSON.stringify(o)).toString("base64url"), jwt = (role) => `${part({ alg: "HS256" })}.${part({ role })}.c2lnbmF0dXJl`;
    const key = "sk_live_" + "a1B2".repeat(6);
    const r = await check(t, { "/": html(`<script src="/app.js"></script><script>const a="${jwt("service_role")}"</script>`), "/app.js": `const k="${key}"`, "/.env": "DB_PASSWORD=x\n", "/.git/HEAD": "ref: refs/heads/main\n" });
    assert.equal(r.saved.found.filter((f) => f.check === "secrets").length, 4, r.stdout);
    assert.ok(!r.stdout.includes(key) && !JSON.stringify(r.saved).includes(key));
    const fine = await check(t, { "/": html(`<script>const a="${jwt("anon")}";const c="sk-loading-container-with-a-very-long-class-name"</script>`) });
    assert.doesNotMatch(fine.stdout, /secrets/);
  });

  test("an app that answers every address the same way isn't accused of leaking", async (t) => {
    const same = (res) => { res.writeHead(200, { "content-type": "text/html" }); res.end(html("<p>App</p>")); };
    const r = await check(t, { "/": same, "/.env": same, "/.git/HEAD": same });
    assert.doesNotMatch(r.stdout, /secrets/);
  });

  test("a file, and a site that isn't there", async () => {
    assert.equal((await run("launch.mjs", "./index.html")).code, 2);
    assert.equal((await run("launch.mjs", "http://localhost:9")).code, 2);
  });
});
