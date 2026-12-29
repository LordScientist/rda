// specimen.mjs: the picture must show the real font, or say that it doesn't. Run with: node --test
import assert from "node:assert/strict";
import { readdirSync } from "node:fs";
import { createServer } from "node:http";
import { describe, test } from "node:test";
import { BOX_FONT, folder, runInWith } from "./helpers.mjs";

/** A stand-in for Google Fonts with two families, and a Fontshare that knows none. */
async function fonts(t, { broken = false, down = false } = {}) {
  const server = createServer((req, res) => {
    const u = new URL(req.url, "http://x"), end = (code, type, body) => { res.writeHead(code, { "content-type": type, "access-control-allow-origin": "*" }); res.end(body); };
    if (down) return end(500, "text/plain", "");
    if (u.pathname === "/metadata/fonts") return end(200, "application/json", JSON.stringify({ familyMetadataList: [{ family: "Boxy Sans", fonts: { 400: {}, 700: {} } }, { family: "Thin Serif", fonts: { 300: {} } }] }));
    if (u.pathname === "/css2") {
      const [family, axes = ""] = u.searchParams.get("family").split(":");
      return end(200, "text/css", [...axes.matchAll(/([01]),(\d+)/g)].map(([, i, w]) => `@font-face{font-family:'${family}';font-style:${i === "1" ? "italic" : "normal"};font-weight:${w};src:url(/font.woff2)}`).join(""));
    }
    if (u.pathname === "/font.woff2") return broken ? end(404, "text/plain", "") : end(200, "font/ttf", BOX_FONT);
    end(200, "text/css", ""); // Fontshare answers 200 with no faces for a font it doesn't have
  });
  await new Promise((ok) => server.listen(0, "127.0.0.1", ok));
  t.after(() => { server.closeAllConnections(); server.close(); });
  const at = `http://127.0.0.1:${server.address().port}`;
  return { RDA_GOOGLE_CSS: at, RDA_GOOGLE_LIST: at, RDA_FONTSHARE: at };
}
const specimen = async (t, env, ...names) => { const out = folder(t); return { ...(await runInWith(folder(t).dir, env, "specimen.mjs", ...names, "--text", "Hello", "--out", out.dir)), files: readdirSync(out.dir) }; };

describe("specimen", { concurrency: 3 }, () => {
  test("draws a pair and confirms both really loaded", async (t) => {
    const r = await specimen(t, await fonts(t), "boxy sans", "Thin Serif");
    assert.equal(r.code, 0, r.stderr);
    assert.match(r.stdout, /OK\s+Boxy Sans: 2 face/);
    assert.match(r.stdout, /OK\s+Thin Serif: 1 face/, "a family without a regular weight works too");
    assert.ok(r.files.some((f) => f.endsWith(".png")));
  });

  test("a font file that doesn't arrive is a FAIL, because the picture shows another font", async (t) => {
    const r = await specimen(t, await fonts(t, { broken: true }), "Boxy Sans");
    assert.equal(r.code, 1);
    assert.match(r.stdout, /FAIL\s+Boxy Sans.*fallback/);
  });

  test("an invented font draws nothing and offers near names", async (t) => {
    const r = await specimen(t, await fonts(t), "Boxy Sanz");
    assert.equal(r.code, 1);
    assert.match(r.stderr, /Boxy Sanz.*Boxy Sans\?/);
    assert.deepEqual(r.files, []);
  });

  test("a service that is down is not the same as a missing font", async (t) => {
    const r = await specimen(t, await fonts(t, { down: true }), "Boxy Sans");
    assert.equal(r.code, 3);
    assert.match(r.stderr, /Couldn't check/);
  });
});
