#!/usr/bin/env node
// Renders the PNGs from the SVGs, with RDA's own browser helper: node docs/logo/render.mjs
import { copyFileSync, readFileSync, writeFileSync } from "node:fs";
import { evaluate, launch, open, screenshot } from "../../skills/rda/scripts/lib/browser.mjs";

const here = new URL("./", import.meta.url), b = await launch();
await open(b, "about:blank", { settle: 0 });
await b.send("Emulation.setDefaultBackgroundColorOverride", { color: { r: 0, g: 0, b: 0, a: 0 } });
async function render(svg, png, width, height = width) {
  const source = readFileSync(new URL(`svg/${svg}.svg`, here), "utf8").replace("<svg ", `<svg width="${width}" height="${height}" style="display:block" `);
  await b.send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: false });
  await evaluate(b, (s) => { document.documentElement.style.background = "transparent"; document.body.style.cssText = "margin:0;background:transparent"; document.body.innerHTML = s; }, source);
  writeFileSync(new URL(`png/${png}.png`, here), await screenshot(b, { clip: { x: 0, y: 0, width, height } }));
}
for (const colour of ["light", "dark", "black", "white"]) {
  for (const size of [16, 32, 64, 128, 256, 512, 1024]) await render(`symbol-${size < 24 ? "small-" : ""}${colour}`, `symbol-${colour}-${size}`, size);
  const [, , w, h] = readFileSync(new URL(`svg/logo-${colour}.svg`, here), "utf8").match(/viewBox="([^"]+)"/)[1].split(" ").map(Number);
  for (const height of [96, 384]) await render(`logo-${colour}`, `logo-${colour}-${height}`, Math.round((w * height) / h), height);
}
await render("icon", "icon-512", 512);
await render("icon", "icon-1024", 1024);
await render("social", "social-preview", 1280, 640);
copyFileSync(new URL("png/icon-1024.png", here), new URL("../../.claude-plugin/icon.png", here));
b.close();
