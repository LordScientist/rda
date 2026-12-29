// look.mjs --enter: sites that wait behind a door are judged by what is inside. Run with: node --test
import assert from "node:assert/strict";
import { readdirSync } from "node:fs";
import { join } from "node:path";
import { describe, test } from "node:test";
import { folder, page, pixel, run, serve } from "./helpers.mjs";

const door = (label, ready = 0) => page("body{background:#000}body.in{background:#102030}", `<button id="b" ${ready ? "disabled" : ""}>${ready ? "Loading" : label}</button>
<script>b.onclick=()=>{b.remove();document.body.className="in"};${ready ? `setTimeout(()=>{b.disabled=false;b.textContent=${JSON.stringify(label)}},${ready})` : ""}</script>`);
const look = async (t, html, ...more) => {
  const site = await serve(t, { "/home": html }), out = folder(t);
  return { ...(await run("look.mjs", `${site}/home`, "--widths", "800", "--parts", "0", "--wait", "50", "--out", out.dir, ...more)), out: out.dir };
};
const corner = (r) => pixel(join(r.out, readdirSync(r.out).find((f) => f.endsWith(".png"))), 5, 5);

describe("entrances", { concurrency: 3 }, () => {
  test("presses the named entrance, even when it needs time to load", async (t) => {
    const r = await look(t, door("View Portfolio", 1500), "--enter", "view portfolio");
    assert.equal(r.code, 0, r.stderr);
    assert.deepEqual(corner(r), [16, 32, 48]);
  });

  test("says so when there is no such entrance, and doesn't call it a success", async (t) => {
    const r = await look(t, door("Start"), "--enter", "View Portfolio", "--enter-wait", "600");
    assert.equal(r.code, 1);
    assert.match(r.stdout + r.stderr, /View Portfolio/);
    assert.deepEqual(corner(r), [0, 0, 0]);
  });

  test("never presses consent buttons", async (t) => {
    for (const label of ["Accept all cookies", "I agree"]) {
      const r = await look(t, door(label), "--enter", label);
      assert.equal(r.code, 2, label);
      assert.match(r.stderr, /consent/i);
    }
  });
});
