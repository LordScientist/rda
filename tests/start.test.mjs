// A browser can need more than ten seconds the first time it starts, or on a busy computer. One that died is not worth waiting for.
import assert from "node:assert/strict";
import { chmodSync } from "node:fs";
import { test } from "node:test";
import { evaluate, findChrome, launch } from "../skills/rda/scripts/lib/browser.mjs";
import { folder } from "./helpers.mjs";

const unix = { skip: process.platform === "win32" };
const real = findChrome();

/** Use a small shell script as the browser. */
function browser(t, text) {
  const file = folder(t).write("browser.sh", "#!/bin/sh\n" + text);
  chmodSync(file, 0o755);
  process.env.CHROME_PATH = file;
}

test("waits for a browser that starts slowly", unix, async (t) => {
  browser(t, `sleep 11\nexec "${real}" "$@"\n`);
  const b = await launch();
  t.after(() => b.close());
  assert.equal(await evaluate(b, () => 1 + 1), 2);
});

test("says so at once when the browser quits", unix, async (t) => {
  browser(t, "exit 7\n");
  const began = Date.now();
  await assert.rejects(launch(), /did not start.*7/);
  assert.ok(Date.now() - began < 5000, "no waiting for a browser that is gone");
});
