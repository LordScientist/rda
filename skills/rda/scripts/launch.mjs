#!/usr/bin/env node
// What people forget before a site goes public, measured on the site itself. For launch day only.
//
//   node launch.mjs https://the-site.com --out .rda
//   node launch.mjs http://localhost:3000 --out .rda            a first pass, before it is online
//
// Visits like a new visitor who touches nothing: a clean browser, no clicks, no choices. Walks up to
// --pages of the site's own pages, and writes launch.json for gate.py launch. Checks:
//
//   tracking    analytics or advertising that starts before the visitor has chosen
//   choice      a cookie notice with "accept" and no equally easy "reject", or one nobody needs
//   policies    a privacy page linked from the start page when the site collects anything, and whether it
//               says who to write to, how long things are kept, how to have them deleted, and which
//               outside services receive them; terms and a refund policy when the site sells
//   leftovers   [brackets], lorem ipsum, example.com, TODO, links to localhost, broken links
//   secrets     private keys in the site's scripts; /.env or /.git open to anyone
//   being found noindex or robots.txt left over from testing, title, description, language, favicon, the
//               picture shown when the link is shared, a real 404 page
//   safety      http instead of https, and files loaded over http
//
// It measures. It can't tell whether a policy is true, or enough for the law where the visitors live:
// the user reads it, and a lawyer does when there is money, health, children or much personal data
// (references/launch.md). Use it on the user's own site only.
//
// Options:
//   --out DIR     where launch.json goes (default .rda)
//   --pages N     how many pages to visit (default 12)
//   --sells       the site takes money, even if this can't be seen
//   --private     it is meant to stay out of search engines
//
// Exit codes: 0 no FAIL, 1 some FAIL, 2 usage or browser error. Needs Node 22+ and Chrome, Chromium or Edge.

import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { evaluate, launch, open } from "./lib/browser.mjs";
import { isWeb } from "./lib/local.mjs";

const args = process.argv.slice(2), VALUED = ["--out", "--pages"];
const opt = (n, d) => { const i = args.indexOf(n); return i === -1 ? d : args[i + 1]; };
const [target] = args.filter((a, i) => !a.startsWith("--") && !VALUED.includes(args[i - 1]));
if (!target || !/^https?:/i.test(target) || !isWeb(target)) { console.error("Usage: node launch.mjs <address of the site> [--out .rda] [--pages 12] [--sells] [--private]\nServe a local site first: a file on disk has no cookies, no 404 and no links to follow."); process.exit(2); }

const start = new URL(target), outDir = opt("--out", ".rda"), most = Math.max(1, Number(opt("--pages", 12)) || 12);
const local = /^(localhost|127\.0\.0\.1|\[::1\])$/.test(start.hostname);
// Names that are only ever used to follow or count people. Anything else is listed, not judged.
const TRACK_COOKIE = /^(_ga|_gid|_gat|_gcl_|_fbp|_fbc|_hj|_clck|_clsk|_uet|_ttp|_tt_|_pin_|_scid|ajs_|mp_|amplitude|optimizely|ph_phc|IDE$|MUID$|NID$|fr$|li_sugr|bcookie)/i;
const TRACK_HOST = /(google-analytics|googletagmanager|doubleclick|googlesyndication|googleadservices|hotjar|clarity\.ms|segment\.(io|com)|mixpanel|amplitude|fullstory|ads-twitter|analytics\.tiktok|snap\.licdn|bat\.bing)|^connect\.facebook\.net$|^(www\.)?facebook\.com$/i;
const PAY_HOST = /(paystack|flutterwave|stripe|hubtel|paypal|expresspay|checkout\.com|gumroad|lemonsqueezy|paddle)\./i;
const SECRETS = [["a live Stripe or Paystack secret key", /\bsk_live_[0-9a-z]{16,}/i], ["an Anthropic key", /\bsk-ant-[\w-]{20,}/], ["an OpenAI key", /\bsk-(?=[\w-]*\d)(?=[\w-]*[A-Z])(proj-)?[\w-]{32,}/], ["an AWS key", /\bAKIA[0-9A-Z]{16}\b/],
  ["a GitHub token", /\b(ghp|gho|ghs)_[A-Za-z0-9]{36}\b|\bgithub_pat_\w{50,}/], ["a private key", /-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----/], ["a Resend key", /\bre_[A-Za-z0-9]{8,}_[A-Za-z0-9]{16,}/], ["a Supabase secret key", /\bsb_secret_[\w-]{16,}/]];
const LEFT = [["lorem ipsum", /\blorem ipsum\b/i], ["a placeholder in [brackets]", /\[(your|company|name|email|address|date|insert|add|business|owner|country|phone|number|todo|fill)[^\]\n]{0,60}\]/i], ["example.com", /@example\.(com|org)\b|\bwww\.example\./i], ["TODO", /\b(TODO|TBD|FIXME)\b/], ["John or Jane Doe", /\b(John|Jane) Doe\b/]];
const site = (host) => host.replace(/^www\./, "");
const own = (u) => site(u.hostname) === site(start.hostname) && u.port === start.port;
const label = (host) => { const p = host.split("."); return p[Math.max(0, p.length - (/^(co|com|org|gov|edu|net)$/.test(p.at(-2)) ? 3 : 2))]; };
const at = (u) => { const x = new URL(u); return x.pathname + x.search; };

const found = [], add = (level, check, text) => { if (!found.some((f) => f.text === text)) found.push({ level, check, text }); };

/** In the page: what a visitor is told, asked for and offered. */
function read() {
  const seen = (e) => e.checkVisibility?.({ checkOpacity: true, checkVisibilityCSS: true }) !== false && e.getBoundingClientRect().width > 0;
  const meta = (n) => document.querySelector(`meta[name="${n}" i],meta[property="${n}" i]`)?.content?.trim() || "";
  const words = (e) => (e.innerText || e.value || e.getAttribute("aria-label") || "").replace(/\s+/g, " ").trim();
  const asks = new Set();
  for (const e of document.querySelectorAll("input,textarea,select")) {
    if (/^(hidden|submit|button|reset|search|checkbox|radio|range|color|image)$/.test(e.type)) continue;
    const hint = [e.type, e.name, e.id, e.autocomplete, e.placeholder, e.labels?.[0]?.innerText].join(" ");
    for (const [what, re] of [["password", /passw/i], ["email", /e-?mail/i], ["phone number", /\btel\b|phone|mobile|whatsapp/i], ["name", /name/i], ["address", /address|city|postcode/i], ["date of birth", /birth|\bdob\b/i], ["a file", /^file\b/i], ["a message", /textarea|message/i]]) if (re.test(hint)) { asks.add(what); break; }
  }
  return { url: location.href, title: document.title.trim(), description: meta("description"), robots: meta("robots"), lang: document.documentElement.lang, icon: !!document.querySelector('link[rel~="icon" i]'),
    share: meta("og:image"), shareTitle: meta("og:title"), asks: [...asks], text: (document.body?.innerText || "").slice(0, 200000),
    links: [...document.querySelectorAll("a[href]")].map((a) => ({ href: a.href, text: words(a) })), buttons: [...document.querySelectorAll("button,[role=button],input[type=submit],a")].filter(seen).map(words).filter((t) => t && t.length < 50),
    scripts: [...document.querySelectorAll("script[src]")].map((s) => s.src), inline: [...document.querySelectorAll("script:not([src])")].map((s) => s.textContent).join("\n").slice(0, 2e6),
    stored: (() => { try { return [...Object.keys(localStorage), ...Object.keys(sessionStorage)]; } catch { return []; } })() };
}

const get = async (url, kind = "text") => {
  try {
    const r = await fetch(url, { signal: AbortSignal.timeout(20000), redirect: "follow" });
    return { status: r.status, url: r.url, type: r.headers.get("content-type") || "", body: kind === "text" ? (await r.text()).slice(0, 8e6) : "" };
  } catch { return { status: 0, url, type: "", body: "" }; }
};

function secretsIn(text, where) {
  for (const [name, re] of SECRETS) if (re.test(text)) add("FAIL", "secrets", `${name} can be read by anyone in ${where}. Cancel that key now, make a new one, and keep it on the server.`);
  // A Supabase key is a token that says its own role. "anon" is made to be public; "service_role" opens everything.
  for (const m of text.matchAll(/\beyJ[\w-]+\.(eyJ[\w-]+)\.[\w-]+/g)) {
    try { if (/"role"\s*:\s*"service_role"/.test(Buffer.from(m[1], "base64url").toString())) add("FAIL", "secrets", `a Supabase service_role key, which skips every rule on your database, can be read by anyone in ${where}. Replace it now, and keep it on the server.`); } catch {}
  }
}

let b;
try {
  b = await launch();
  const hosts = new Set(), plain = new Set();
  await b.send("Network.enable");
  b.on((m) => {
    if (m.method !== "Network.requestWillBeSent" || !/^https?:/i.test(m.params.request.url)) return;
    const u = new URL(m.params.request.url);
    if (!own(u)) hosts.add(u.hostname);
    if (u.protocol === "http:" && start.protocol === "https:") plain.add(u.hostname);
  });
  const pages = [], queue = [start.href], known = new Set([start.href.split("#")[0]]), broken = new Map();
  const POLICY = /privacy|cookie|terms|refund|return|legal|impressum|imprint/i;
  while (queue.length && pages.length < most) {
    const url = queue.shift();
    if (pages.length) { // the start page is opened whatever it answers; others only when they are pages
      const r = await get(url);
      if (r.status >= 400) { broken.set(url, r.status); continue; }
      if (!/html/i.test(r.type) || !own(new URL(r.url))) continue;
    }
    try { await open(b, url, { settle: 2500 }); } catch (e) { if (!pages.length) throw e; add("WARN", "leftovers", `${at(url)} could not be opened: ${e.message.split("\n")[0]}`); continue; }
    const page = await evaluate(b, read);
    pages.push(page);
    for (const l of page.links) {
      let u; try { u = new URL(l.href); } catch { continue; }
      if (!local && /^(localhost|127\.0\.0\.1)$/.test(u.hostname)) add("FAIL", "leftovers", `${at(page.url)} links to ${u.host}, which only exists on your computer.`);
      const clean = u.href.split("#")[0];
      if (!/^https?:$/.test(u.protocol) || !own(u) || known.has(clean) || /log-?out|sign-?out|delete|unsubscribe/i.test(clean)) continue;
      known.add(clean);
      POLICY.test(l.text + " " + u.pathname) ? queue.unshift(clean) : queue.push(clean);
    }
  }
  const { cookies } = await b.send("Storage.getCookies");
  const home = pages[0], stored = [...new Set(pages.flatMap((p) => p.stored))], outside = [...hosts].sort();
  const text = pages.map((p) => p.text).join("\n"), buttons = pages.flatMap((p) => p.buttons), asks = [...new Set(pages.flatMap((p) => p.asks))];
  const link = (re) => home.links.find((l) => re.test(l.text) || re.test(l.href.split("/").slice(3).join("/")));
  const sells = args.includes("--sells") || outside.some((h) => PAY_HOST.test(h)) || buttons.some((t) => /^(add to (cart|bag|basket)|buy now|check ?out|pay now|place order|subscribe for)/i.test(t));

  // Before any choice
  const followers = [...cookies.map((c) => c.name).filter((n) => TRACK_COOKIE.test(n)).map((n) => `cookie ${n}`), ...stored.filter((k) => TRACK_COOKIE.test(k)).map((k) => `saved ${k}`), ...outside.filter((h) => TRACK_HOST.test(h))];
  if (followers.length) add("FAIL", "tracking", `it follows visitors before they have chosen: ${followers.join(", ")}. Hold it back until they say yes, or use statistics that save nothing on their device.`);
  const quiet = [...cookies.map((c) => c.name).filter((n) => !TRACK_COOKIE.test(n)), ...stored.filter((k) => !TRACK_COOKIE.test(k))];
  if (quiet.length) add("CHECK", "tracking", `saved on the visitor's device: ${quiet.slice(0, 12).join(", ")}. Say what each is for. Only what the site can't work without may come before a choice.`);
  const yes = home.buttons.find((t) => /^(accept|allow|agree|i agree|got it|ok(ay)?)( all)?( cookies?)?[.!]?$/i.test(t)), notice = yes && /cookie|consent|tracking/i.test(home.text);
  const no = home.buttons.find((t) => /^(reject|decline|refuse|deny|no,? thanks|only (necessary|essential)|necessary only|essential only)/i.test(t));
  if (notice && !no) add("FAIL", "choice", `the notice has "${yes}" and no button to say no. Put "Reject" beside it, just as big.`);
  if (notice && !followers.length && !quiet.length) add("CHECK", "choice", "nothing was saved and no tracker was seen before a choice. If nothing starts after \"accept\" either, this site needs no cookie notice: take it away.");

  // What visitors have to be told
  const privacy = link(/privacy|data protection/i), page = privacy && pages.find((p) => p.url.split("#")[0] === privacy.href.split("#")[0]);
  const collects = asks.length || followers.length;
  if (collects && !privacy) add("FAIL", "policies", `it collects ${[...asks, ...(followers.length ? ["visits"] : [])].join(", ")}, and the start page has no link to a privacy page.`);
  if (!collects && !privacy) add("CHECK", "policies", "nothing was seen being collected. If that is true everywhere, a short privacy page saying so is still a kindness, and most hosts keep visit logs.");
  if (privacy && !page) add(own(new URL(privacy.href)) ? "FAIL" : "CHECK", "policies", `the privacy link leads to ${privacy.href}, which could not be read here. Open it.`);
  if (page) {
    const says = [["who to write to", /[\w.+-]+@[\w-]+\.[a-z]{2,}|contact (us|me) (at|on|by)|\+\d[\d ]{7,}/i], ["how long things are kept", /\b(keep|kept|retain|retention|store[sd]?|delete[sd]? after|days|months|years)\b/i], ["how to see or delete your data", /\b(delet|eras|remov|correct|access)\w*/i], ["when it was last changed", /\b20\d\d\b/]];
    for (const [what, re] of says) if (!re.test(page.text)) add("FAIL", "policies", `the privacy page doesn't say ${what}.`);
    const unnamed = [...new Set(outside.map(label))].filter((n) => !page.text.toLowerCase().replace(/[^a-z0-9]/g, "").includes(n.toLowerCase().replace(/[^a-z0-9]/g, "")));
    if (unnamed.length) add("CHECK", "policies", `outside services the site talks to, not named on the privacy page: ${unnamed.join(", ")} (${outside.join(", ")}). Each one sees the visitor's address. Name it, or bring its files home.`);
  }
  if (sells && !link(/terms|conditions/i)) add("FAIL", "policies", "it sells something, and the start page has no link to its terms.");
  if (sells && !link(/refund|return|cancel/i) && !/refund|return policy|cancellation/i.test(text)) add("FAIL", "policies", "it sells something, and nothing says how refunds, returns or cancelling work.");
  if (asks.includes("password") && !/delete (your|my|the|this)? ?account|close (your|my) account/i.test(text)) add("CHECK", "policies", "people can make an account. Tell them how to delete it.");

  // What was left behind
  for (const p of pages) {
    for (const [name, re] of LEFT) { const m = p.text.match(re); if (m) add("FAIL", "leftovers", `${at(p.url)} still has ${name}: "${m[0].slice(0, 60)}".`); }
    if (/noindex/i.test(p.robots) && !args.includes("--private")) add(p === home ? "FAIL" : "CHECK", "being found", `${at(p.url)} tells search engines to stay away (noindex).`);
    if (!p.title || /^(vite( \+ \w+)*|react app|create next app|next\.js( app)?|document|untitled( document)?|home|index)$/i.test(p.title)) add("FAIL", "being found", `${at(p.url)} has ${p.title ? `the title "${p.title}"` : "no title"}. That is what the browser tab and the search result show.`);
    secretsIn(p.inline, `the page ${at(p.url)}`);
  }
  for (const [url, status] of broken) add("FAIL", "leftovers", `a link leads to ${at(url)}, which answers ${status}.`);
  for (const src of [...new Set(pages.flatMap((p) => p.scripts))].filter((s) => own(new URL(s))).slice(0, 60)) secretsIn((await get(src)).body, at(src));
  const env = await get(new URL("/.env", start)), git = await get(new URL("/.git/HEAD", start));
  if (env.status === 200 && /^\s*[A-Z][A-Z0-9_]+\s*=/m.test(env.body) && !/<html/i.test(env.body)) add("FAIL", "secrets", "anyone can open /.env. Take it down and replace every key in it.");
  if (git.status === 200 && /^ref: refs\//.test(git.body)) add("FAIL", "secrets", "anyone can download the project's history from /.git. Take it down.");

  // Being found, and arriving
  if (!home.description) add("WARN", "being found", "no description: search engines will pick a random sentence.");
  if (!home.lang) add("FAIL", "being found", "the page doesn't say what language it is in, so screen readers guess (<html lang>).");
  if (!home.icon && (await get(new URL("/favicon.ico", start), "head")).status !== 200) add("WARN", "being found", "no favicon: the browser tab shows a blank page.");
  if (!home.share || !home.shareTitle) add("WARN", "being found", "no picture or title for when the link is shared on WhatsApp, X or LinkedIn (og:image, og:title).");
  else if (!/^https:\/\//i.test(home.share) && !local) add("FAIL", "being found", `the sharing picture needs a full https address: ${home.share.slice(0, 80)}`);
  const robots = await get(new URL("/robots.txt", start));
  if (robots.status === 200 && /^user-agent:\s*\*\s*(?:\r?\n(?!\s*user-agent).*)*?\r?\ndisallow:\s*\/\s*$/im.test(robots.body) && !args.includes("--private")) add("FAIL", "being found", "robots.txt still tells every search engine to stay away.");
  const lost = await get(new URL("/rda-no-such-page-" + Date.now(), start));
  if (lost.status === 200) add("WARN", "being found", "a page that doesn't exist answers as if it did (200, not 404).");
  else if (lost.status === 404 && !/<a\b/i.test(lost.body)) add("WARN", "being found", "the 404 page has no way back to the site.");
  if (start.protocol === "http:" && !local) add("FAIL", "safety", "the address is http. Turn on https before anyone types anything into it.");
  if (plain.size) add("FAIL", "safety", `loaded over http: ${[...plain].join(", ")}.`);

  const ORDER = ["FAIL", "WARN", "CHECK"], count = (l) => found.filter((f) => f.level === l).length;
  found.sort((x, y) => ORDER.indexOf(x.level) - ORDER.indexOf(y.level));
  mkdirSync(outDir, { recursive: true });
  writeFileSync(join(outDir, "launch.json"), JSON.stringify({ address: start.href, local, when: new Date().toISOString(), pages: pages.map((p) => at(p.url)), collects: asks, sells, outside, fails: count("FAIL"), found }, null, 2) + "\n");
  console.log(`LAUNCH CHECK  ${start.href}  (${pages.length} page${pages.length === 1 ? "" : "s"}, as a new visitor who touched nothing)\n`);
  console.log(`Asks for: ${asks.join(", ") || "nothing"}.  Sells: ${sells ? "yes" : "not that I can see"}.  Talks to: ${outside.join(", ") || "nobody else"}.\n`);
  for (const f of found) console.log(`${f.level.padEnd(5)} ${f.check}: ${f.text}`);
  console.log(`\n${count("FAIL")} FAIL, ${count("WARN")} WARN, ${count("CHECK")} to check by hand.`);
  if (queue.length) console.log(`Not visited: ${queue.length} more page${queue.length === 1 ? "" : "s"}. Use --pages ${pages.length + queue.length} to see them all.`);
  if (local) console.log("This was the copy on your computer. Run it again on the real address as soon as it is online: https, 404 and trackers often differ there.");
  process.exitCode = count("FAIL") ? 1 : 0;
} catch (e) {
  console.error("Could not check it: " + e.message);
  process.exitCode = 2;
} finally { b?.close(); }
