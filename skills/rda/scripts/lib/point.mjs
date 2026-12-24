// Outline and number things on the open page, and take a close-up, so the user can say which one they meant.
import { evaluate, screenshot } from "./browser.mjs";

const MARGIN = 80;

/** Outline everything visible that matches each selector, numbered by selector. Returns each one's area on the page. */
const outline = (b, selectors) => evaluate(b, (selectors) => {
  const root = document.documentElement;
  const page = { width: root.clientWidth, height: Math.max(root.scrollHeight, document.body?.scrollHeight || 0) };
  const found = selectors.map((selector) => {
    let all;
    try { all = [...document.querySelectorAll(selector)]; } catch { return { selector, invalid: true }; }
    const boxes = all.filter((e) => e.checkVisibility({ opacityProperty: true, visibilityProperty: true })).map((e) => {
      const r = e.getBoundingClientRect();
      return { x: r.x + scrollX, y: r.y + scrollY, right: r.right + scrollX, bottom: r.bottom + scrollY };
    }).filter((r) => r.right > r.x && r.bottom > r.y && r.right > 0 && r.bottom > 0 && r.x < page.width && r.y < page.height);
    return { selector, boxes };
  });
  // In the top layer, so an open dialog can't cover the marks.
  const layer = document.createElement("div");
  layer.popover = "manual";
  layer.style.cssText = `all:initial;position:absolute;left:0;top:0;width:${page.width}px;height:${page.height}px;pointer-events:none;overflow:hidden`;
  found.forEach(({ boxes = [] }, i) => boxes.forEach((r) => {
    const mark = document.createElement("div"), badge = document.createElement("div");
    // Just outside the thing, so it is still seen as it is.
    mark.style.cssText = `all:initial;position:absolute;box-sizing:border-box;left:${r.x - 7}px;top:${r.y - 7}px;width:${r.right - r.x + 14}px;height:${r.bottom - r.y + 14}px;border:3px solid #ff00aa;outline:2px solid #fff`;
    badge.style.cssText = `all:initial;position:absolute;left:${Math.max(0, r.x - 7)}px;top:${r.y < 40 ? r.y : r.y - 37}px;min-width:30px;height:30px;box-sizing:border-box;padding:0 8px;background:#ff00aa;color:#fff;font:700 19px/30px sans-serif;text-align:center;outline:2px solid #fff`;
    badge.textContent = i + 1;
    layer.append(mark, badge);
  }));
  root.append(layer);
  layer.showPopover();
  return { page, found };
}, selectors);

/**
 * One close-up holding every candidate when they fit on a screen together, otherwise one each.
 * Returns { shots: [{ png, numbers }], notes, missing, invalid }.
 */
export async function pointAt(b, selectors, screenHeight) {
  const { page, found } = await outline(b, selectors);
  const invalid = found.filter((f) => f.invalid).map((f) => f.selector);
  const missing = found.filter((f) => !f.invalid && !f.boxes.length).map((f) => f.selector);
  const seen = found.map((f, i) => ({ ...f, number: i + 1 })).filter((f) => f.boxes?.length);
  const notes = seen.map((f) => `${f.number} = ${f.selector}${f.boxes.length > 1 ? ` (${f.boxes.length} of them)` : ""}`);
  const around = (boxes) => {
    const x = Math.max(0, Math.min(...boxes.map((r) => r.x)) - MARGIN), y = Math.max(0, Math.min(...boxes.map((r) => r.y)) - MARGIN);
    return { x, y, width: Math.min(page.width, Math.max(...boxes.map((r) => r.right)) + MARGIN) - x, height: Math.min(page.height, Math.max(...boxes.map((r) => r.bottom)) + MARGIN) - y };
  };
  const together = seen.length ? around(seen.flatMap((f) => f.boxes)) : null;
  const groups = !seen.length ? [] : together.height <= screenHeight ? [seen] : seen.map((f) => [f]);
  const shots = [];
  for (const group of groups) {
    const clip = around(group.flatMap((f) => f.boxes));
    clip.height = Math.min(clip.height, screenHeight * 1.5); // a long list of matches: its start is enough to recognise it
    shots.push({ png: await screenshot(b, { clip }), numbers: group.map((f) => f.number) });
  }
  return { shots, notes, missing, invalid };
}
