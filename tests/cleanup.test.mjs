// Every run starts a browser with a throwaway profile (13 MB or more). None may be left behind,
// or the temporary disk fills up. Run from the repo root with: node --test
import assert from "node:assert/strict";
import { execFileSync, spawn } from "node:child_process";
import { existsSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { describe, test } from "node:test";
import { fileURLToPath } from "node:url";
import { folder, page, serve } from "./helpers.mjs";

const script = (name) => fileURLToPath(new URL(`../skills/rda/scripts/${name}`, import.meta.url));
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

/** Start a script with its own temporary folder, so whatever it leaves there is its own. */
function start(tmp, name, ...args) {
  const child = spawn(process.execPath, [script(name), ...args], { env: { ...process.env, TMPDIR: tmp, TEMP: tmp, TMP: tmp }, stdio: "ignore" });
  return { child, ended: new Promise((ok) => child.on("exit", ok)) };
}
const profiles = (tmp) => readdirSync(tmp).filter((f) => f.startsWith("rda-browser-"));
const browsers = (tmp) => execFileSync("ps", ["-eo", "args"], { encoding: "utf8" }).split("\n").filter((l) => l.includes(`--user-data-dir=${tmp}`));

describe("cleaning up", { concurrency: 3, skip: process.platform === "win32" && "uses ps" }, () => {
  for (const [name, ...more] of [["look.mjs", "--widths", "800", "--wait", "50"], ["audit_page.mjs"]]) {
    test(`${name} leaves no browser and no profile behind`, async (t) => {
      const site = await serve(t, { "/": page("") }), tmp = folder(t).dir, out = folder(t).dir;
      await start(tmp, name, `${site}/`, ...more, "--out", out).ended;
      assert.ok(readdirSync(out).length > 0, "it ran");
      await wait(300);
      assert.deepEqual(profiles(tmp), []);
      assert.deepEqual(browsers(tmp), []);
    });
  }

  test("nor when it is stopped halfway", async (t) => {
    const site = await serve(t, { "/": () => {} }), tmp = folder(t).dir;
    const run = start(tmp, "look.mjs", `${site}/`, "--out", folder(t).dir);
    for (let i = 0; i < 100 && !profiles(tmp).some((p) => existsSync(join(tmp, p, "DevToolsActivePort"))); i++) await wait(50);
    assert.equal(profiles(tmp).length, 1, "the browser had started");
    run.child.kill("SIGTERM");
    await run.ended;
    await wait(300);
    assert.deepEqual(profiles(tmp), []);
    assert.deepEqual(browsers(tmp), []);
  });
});
