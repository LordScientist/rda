#!/usr/bin/env node
// Measure a page against its design, so problems can be found and fixed even
// by a model that cannot see the page. Screenshots are saved for those that can.
//
// Usage:
//   node audit_page.mjs http://localhost:3000 --design DESIGN.md --out .rda/audit
//   node audit_page.mjs .rda/directions/a.html --board --fonts "Zodiak,Switzer" --out .rda/directions/a
//   node audit_page.mjs ./index.html --json
//
// Options:
//   --design FILE   DESIGN.md: its fonts and palette become expectations, and a
//                   line "rda-allow: glass, heavy-headings" accepts those slop tells
//   --fonts "A,B"   fonts that must load (instead of, or as well as, DESIGN.md's)
//   --allow "a,b"   slop tells the user has accepted for this project
//   --storage FILE  restore saved localStorage/sessionStorage first (pages behind a sign-in)
//   --out DIR       where to save screenshots (default .rda/audit)
//   --board         a direction board, not a page: one 1600x1000 render saved as
//                   board.png, checking only fonts, contrast, palette, slop and icons
//   --json          print JSON instead of text
//
// Checks, at desktop (1440x900) and mobile (390x844):
//   fonts       the expected fonts really loaded (no silent fallback); retried once before failing
//   files       a local page or board asks for files that don't exist
//   content     the page shows text at all (an app that never rendered fails here)
//   contrast    every visible text element against the pixels really behind it (WCAG AA);
//               text over a photo or other varied background is listed to check by eye
//   overflow    nothing wider than the screen
//   measure     body text line length, in characters per line
//   scale       number of font sizes; headings shrink by level
//   headings    one h1, no skipped levels
//   palette     text and background colours not in DESIGN.md
//   targets     tap targets on mobile, with touch on so (pointer: coarse) styles apply
//   images      missing alt text or width/height
//   small text  text under 12px
//   errors      JavaScript errors while loading
//   motion      animation that ignores prefers-reduced-motion
//   icons       one icon family, few sizes, one stroke, icon-only controls named
//   slop        the tells of generic, generated-looking design (see SLOP below)
//   3d          only when the page draws with WebGL: blank scenes, draw calls,
//               triangles, rendering while off screen or idle, reduced motion,
//               behaviour without WebGL, pixel ratio on phones, model weight
//
// Exit code: 0 no FAIL, 1 some FAIL, 2 usage or browser error.
// Needs Node 22+ and Chrome, Chromium or Edge (set CHROME_PATH if not found).

import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { decodePng, imageDifference, imageVariety, launch, open, screenshot, sleep, storageScript } from "./lib/browser.mjs";
import { openable } from "./lib/local.mjs";


// ------------------------------------------------------------------ arguments

const args = process.argv.slice(2);
const VALUED = ["--design", "--out", "--fonts", "--allow", "--storage"];
const BOARD = args.includes("--board");
const opt = (name) => { const i = args.indexOf(name); return i === -1 ? null : args[i + 1]; };
const target = args.find((a, i) => !a.startsWith("--") && !VALUED.includes(args[i - 1]));
const RESTORE = storageScript(opt("--storage", ""));
if (!target) {
  console.error('Usage: node audit_page.mjs <url-or-file> [--design DESIGN.md] [--fonts "A,B"] [--allow "tell,tell"] [--out DIR] [--json]');
  process.exit(2);
}
if (typeof WebSocket === "undefined") {
  console.error("This script needs Node 22 or newer (for the built-in WebSocket). Found " + process.version + ".");
  process.exit(2);
}
const outDir = opt("--out") || ".rda/audit";
const asJson = args.includes("--json");

let palette = [], expectedFonts = [], allowed = [];
if (opt("--design")) {
  const text = readFileSync(opt("--design"), "utf8");
  const front = (text.match(/^---\n([\s\S]*?)\n---/) || [, text])[1];
  palette = [...front.matchAll(/#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b/g)].map((m) => m[0]);
  expectedFonts = [...new Set([...front.matchAll(/fontFamily:\s*["']?([^"'\n]+)/g)].map((m) => m[1].trim()))];
  for (const m of text.matchAll(/rda-allow:\s*([^\n>]+)/gi)) allowed.push(...m[1].split(/[,\s]+/));
}
if (opt("--fonts")) expectedFonts.push(...opt("--fonts").split(",").map((s) => s.trim()).filter(Boolean));
if (opt("--allow")) allowed.push(...opt("--allow").split(/[,\s]+/));
allowed = allowed.map((s) => s.trim().toLowerCase()).filter(Boolean);

// ------------------------------------------------------------------ in-page helpers
// These functions run inside the page; they must not use anything from outside.

function helpers() {
  // Colours such as oklch() and color-mix() aren't reported as rgb: paint one pixel to convert them.
  const converted = new Map();
  let paint;
  const convert = (c) => {
    if (!CSS.supports("color", c)) return null;
    paint ||= document.createElement("canvas").getContext("2d", { willReadFrequently: true });
    paint.clearRect(0, 0, 1, 1); paint.fillStyle = c; paint.fillRect(0, 0, 1, 1);
    const [r, g, b, a] = paint.getImageData(0, 0, 1, 1).data;
    return { r, g, b, a: a / 255 };
  };
  const parse = (c) => {
    const m = String(c).match(/^rgba?\(([^)]+)\)/);
    if (!m) { if (!converted.has(c)) converted.set(c, convert(String(c))); return converted.get(c); }
    const p = m[1].split(/[ ,/]+/).filter(Boolean).map(Number);
    return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 };
  };
  const colours = (s) => (String(s).match(/rgba?\([^)]+\)/g) || []).map(parse);
  const lum = ({ r, g, b }) => {
    const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
  };
  const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  const hex = ({ r, g, b }) => "#" + [r, g, b].map((v) => Math.round(v).toString(16).padStart(2, "0")).join("");
  const hsl = ({ r, g, b }) => {
    r /= 255; g /= 255; b /= 255;
    const max = Math.max(r, g, b), min = Math.min(r, g, b), l = (max + min) / 2, d = max - min;
    if (!d) return { h: 0, s: 0, l };
    const s = d / (1 - Math.abs(2 * l - 1));
    const h = max === r ? ((g - b) / d) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4;
    return { h: (h * 60 + 360) % 360, s, l };
  };
  const blend = (top, under) => ({
    r: top.r * top.a + under.r * (1 - top.a), g: top.g * top.a + under.g * (1 - top.a),
    b: top.b * top.a + under.b * (1 - top.a), a: 1,
  });
  const where = (el) => {
    const parts = [];
    for (let e = el; e && e !== document.body && parts.length < 4; e = e.parentElement) {
      let s = e.tagName.toLowerCase();
      if (e.id) { s += "#" + e.id; parts.unshift(s); break; }
      const cls = typeof e.className === "string" ? e.className.split(/\s+/).filter(Boolean) : [];
      if (cls.length) s += "." + cls.slice(0, 2).join(".");
      parts.unshift(s);
    }
    return parts.join(" > ");
  };
  const snippet = (el) => (el.innerText || el.textContent || "").trim().replace(/\s+/g, " ").slice(0, 50);
  const visible = (el) => {
    const r = el.getBoundingClientRect(), s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== "hidden" && s.display !== "none" && +s.opacity > 0.05;
  };
  const background = (el) => {
    const layers = [];
    for (let e = el; e; e = e.parentElement) {
      const s = getComputedStyle(e);
      if (s.backgroundImage && s.backgroundImage !== "none") return null;
      const c = parse(s.backgroundColor);
      if (c && c.a > 0) { layers.push(c); if (c.a >= 1) break; }
    }
    let base = { r: 255, g: 255, b: 255, a: 1 };
    for (const c of layers.reverse()) base = blend(c, base);
    return base;
  };
  const textEls = () => [...document.body.querySelectorAll("*")].filter((el) =>
    !["SCRIPT", "STYLE", "NOSCRIPT", "SVG", "PATH", "TEMPLATE"].includes(el.tagName.toUpperCase()) &&
    [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim().length > 1) && visible(el));
  return { parse, colours, lum, ratio, hex, hsl, blend, where, snippet, visible, background, textEls };
}

function pageChecks(H, isMobile) {
  const { parse, hex, where, snippet, visible, background } = H;
  const textEls = H.textEls();

  const loaded = [...document.fonts].filter((f) => f.status === "loaded").map((f) => f.family.replace(/["']/g, ""));
  const used = {};
  for (const el of textEls) {
    const fam = getComputedStyle(el).fontFamily.split(",")[0].replace(/["']/g, "").trim();
    const r = el.getBoundingClientRect();
    used[fam] = (used[fam] || 0) + r.width * r.height;
  }

  const texts = [], small = [], textColors = {}, bgColors = {};
  for (const el of textEls) {
    const s = getComputedStyle(el);
    const fg = parse(el.ownerSVGElement ? s.fill : s.color), size = parseFloat(s.fontSize), weight = parseInt(s.fontWeight) || 400;
    const bg = background(el);
    if (fg) textColors[hex(fg)] = (textColors[hex(fg)] || 0) + 1;
    if (bg) bgColors[hex(bg)] = (bgColors[hex(bg)] || 0) + 1;
    if (size < 12) small.push({ where: where(el), text: snippet(el), size });
    if (!fg) continue;
    // Where the letters are drawn, in page coordinates, so the pixels behind them can be read.
    const range = document.createRange(), rects = [];
    for (const n of el.childNodes) if (n.nodeType === 3 && n.textContent.trim()) {
      range.selectNodeContents(n);
      for (const q of range.getClientRects()) rects.push([q.left + scrollX, q.top + scrollY, q.right + scrollX, q.bottom + scrollY]);
    }
    const large = size >= 24 || (size >= 18.66 && weight >= 700);
    texts.push({ where: where(el), text: snippet(el), fg, bg, rects, need: large ? 3 : 4.5 });
  }

  const vw = document.documentElement.clientWidth;
  // Content past the right edge counts unless an ancestor clips it (overflow hidden or clip),
  // as with a background image scaled up inside a fixed, clipped frame.
  const clipped = (el) => {
    for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
      const s = getComputedStyle(p);
      if (/hidden|clip/.test(s.overflowX) && p.getBoundingClientRect().right <= vw + 1) return true;
    }
    return false;
  };
  const overflow = [...document.body.querySelectorAll("*")].filter((el) => {
    const r = el.getBoundingClientRect();
    return visible(el) && r.right > vw + 1 && getComputedStyle(el).position !== "fixed" && !clipped(el);
  }).slice(0, 10).map((el) => ({ where: where(el), right: Math.round(el.getBoundingClientRect().right), viewport: vw }));
  const pageWider = document.documentElement.scrollWidth > vw + 1;

  const ctx = document.createElement("canvas").getContext("2d");
  const measure = [];
  for (const el of document.querySelectorAll("p, li, blockquote, dd")) {
    const text = (el.innerText || "").trim();
    if (text.length < 120 || !visible(el)) continue;
    const s = getComputedStyle(el);
    ctx.font = `${s.fontStyle} ${s.fontWeight} ${s.fontSize} ${s.fontFamily}`;
    const avg = ctx.measureText(text.slice(0, 400)).width / Math.min(400, text.length);
    const width = el.getBoundingClientRect().width - parseFloat(s.paddingLeft) - parseFloat(s.paddingRight);
    measure.push({ where: where(el), cpl: Math.round(width / avg), text: snippet(el) });
  }

  const sizes = {};
  for (const el of textEls) { const z = Math.round(parseFloat(getComputedStyle(el).fontSize)); sizes[z] = (sizes[z] || 0) + 1; }
  const headings = [...document.querySelectorAll("h1,h2,h3,h4,h5,h6")].filter(visible).map((h) => ({
    level: +h.tagName[1], size: parseFloat(getComputedStyle(h).fontSize), text: snippet(h), where: where(h),
  }));

  const targets = [];
  if (isMobile) {
    for (const el of document.querySelectorAll("a[href], button, input, select, textarea, [role=button]")) {
      if (!visible(el)) continue;
      const r = el.getBoundingClientRect();
      if (r.width <= 1 && r.height <= 1) continue; // visually hidden (a skip link until focused)
      if (getComputedStyle(el).display === "inline" && el.closest("p, li")) continue; // links inside a sentence are exempt
      if (r.width < 44 || r.height < 44) targets.push({ where: where(el), text: snippet(el) || el.getAttribute("aria-label") || "", w: Math.round(r.width), h: Math.round(r.height) });
    }
  }

  const images = [...document.images].filter(visible).map((img) => ({
    where: where(img), src: (img.currentSrc || img.src).split("/").pop().slice(0, 40),
    alt: img.hasAttribute("alt"), sized: img.hasAttribute("width") && img.hasAttribute("height"),
  })).filter((i) => !i.alt || !i.sized);

  const infinite = document.getAnimations().filter((a) => a.effect?.getTiming?.().iterations === Infinity &&
    a.playState === "running" && a.effect.target && visible(a.effect.target)).map((a) => ({ where: where(a.effect.target) }));

  return { loaded: [...new Set(loaded)], used, texts, small, overflow, pageWider, measure,
    sizes, headings, targets, images, textColors, bgColors, textCount: textEls.length, infinite };
}

// The slop parser: measurable tells of generic, generated-looking design.
// Each returns a list of offending places; an empty list means the tell is absent.
function slopChecks(H, expectedFonts) {
  const { colours, hsl, where, snippet, visible } = H;
  const all = [document.body, ...document.body.querySelectorAll("*")].filter((el) => !["SCRIPT", "STYLE", "NOSCRIPT", "TEMPLATE"].includes(el.tagName.toUpperCase()) && visible(el));
  const textEls = H.textEls();
  const area = innerWidth * innerHeight;
  const cs = new Map(all.map((el) => [el, getComputedStyle(el)]));
  const st = (el) => cs.get(el) || getComputedStyle(el);
  const rect = (el) => el.getBoundingClientRect();
  const saturated = (c) => c && c.a >= 0.15 && hsl(c).s >= 0.35 && hsl(c).l > 0.12 && hsl(c).l < 0.92;
  const tells = {};
  const add = (id, el, extra = {}) => { (tells[id] ||= []).push({ where: el ? where(el) : "", ...(el ? { text: snippet(el) } : {}), ...extra }); };
  const shadows = (s) => String(s).split(/,(?![^(]*\))/).map((p) => {
    const c = colours(p)[0], nums = (p.replace(/rgba?\([^)]+\)/, "").match(/-?[\d.]+px/g) || []).map(parseFloat);
    return { c, x: nums[0] || 0, y: nums[1] || 0, blur: nums[2] || 0 };
  });

  // Does this background blend from one colour to another, where a person would see it? Flat colours that
  // meet at a hard edge, tiny repeated patterns and differences too small to notice don't count.
  const layers = (v) => { const out = [""]; let depth = 0; for (const ch of v) { if (ch === "(") depth++; if (ch === ")") depth--; if (ch === "," && !depth) out.push(""); else out[out.length - 1] += ch; } return out.map((x) => x.trim()); };
  const blends = (s) => layers(s.backgroundImage || "none").some((layer, i) => {
    if (!/^(linear|radial|conic)-gradient\(/.test(layer)) return false;
    const size = layers(s.backgroundSize), px = (size[i % size.length].match(/[\d.]+px/g) || []).map(parseFloat);
    if (px.length && px.every((v) => v <= 40)) return false;
    const stops = layers(layer.slice(layer.indexOf("(") + 1, -1)).flatMap((part) => {
      const c = colours(part)[0];
      if (!c) return [];
      const at = part.replace(/rgba?\([^)]+\)/, "").match(/-?[\d.]+(%|px|deg)/g) || [null];
      return at.map((a) => ({ c, at: a }));
    });
    return stops.slice(1).some(({ c, at }, k) => {
      const { c: d, at: from } = stops[k], step = at && from && at.replace(/[-\d.]+/, "") === from.replace(/[-\d.]+/, "") ? parseFloat(at) - parseFloat(from) : null;
      if (step !== null && step <= (/px/.test(at) ? 2 : 1)) return false;
      return Math.max(...["r", "g", "b"].map((k) => Math.abs(c[k] * c.a - d[k] * d.a)), Math.abs(c.a - d.a) * 255) > 12;
    });
  });
  // Shading over a photo, video or scene (one colour, or all dark, or all light) is there to keep text readable.
  const scrim = (el, s) => {
    const cs = colours(s.backgroundImage).filter((c) => c.a > 0);
    const all = (test) => cs.every((c) => ["r", "g", "b"].every((k) => test(c[k], k)));
    if (!all((v, k) => Math.abs(v - cs[0][k]) <= 12) && !all((v) => v <= 100) && !all((v) => v >= 200)) return false;
    if (/url\(/.test(s.backgroundImage)) return true;
    const r = rect(el), over = (m) => { const q = rect(m); return q.width * q.height > 0 && q.left < r.right && q.right > r.left && q.top < r.bottom && q.bottom > r.top; };
    if ([...document.querySelectorAll("img, video, canvas")].some((m) => visible(m) && over(m))) return true;
    for (let e = el; e && e !== document.body; e = e.parentElement) if (/url\(/.test(getComputedStyle(e).backgroundImage)) return true;
    return false;
  };
  const moving = new Set(document.getAnimations().filter((a) => a.effect?.getTiming?.().iterations === Infinity).map((a) => a.effect.target));

  // Coloured stripes along the top or left edge of cards
  const stripe = (el, s, r) => {
    if (r.width < 120 || r.height < 56 || el.matches("blockquote, nav *, [role=tab], [role=tablist] *, [role=progressbar], [aria-current], [aria-selected]")) return false;
    const w = (side) => parseFloat(s[`border${side}Width`]) || 0, c = (side) => H.parse(s[`border${side}Color`]);
    const boxy = (H.parse(s.backgroundColor)?.a || 0) > 0.05 || ["Top", "Right", "Bottom", "Left"].some((x) => w(x) > 0);
    for (const [side, other] of [["Top", "Bottom"], ["Left", "Right"]]) if (w(side) >= 3 && w(side) >= w(other) * 2 && saturated(c(side))) return true;
    return boxy && [...el.children].some((k) => {
      const ks = getComputedStyle(k), q = rect(k);
      if (!visible(k) || k.matches("[role=progressbar], progress, meter") || !saturated(H.parse(ks.backgroundColor))) return false;
      return (q.width >= r.width * 0.9 && q.height >= 2 && q.height <= 8 && Math.abs(q.top - r.top) <= 3) || (q.height >= r.height * 0.9 && q.width >= 2 && q.width <= 8 && Math.abs(q.left - r.left) <= 3);
    });
  };

  for (const el of all) {
    const s = st(el), r = rect(el), big = r.width * r.height >= area * 0.02;
    const bgImg = s.backgroundImage || "none";
    // Gradient text
    if ((s.webkitBackgroundClip === "text" || s.backgroundClip === "text") && /gradient/.test(bgImg)) add("gradient-text", el);
    // Any visible gradient on a card, a button, or a line or sheen inside one. Bands as wide as the page are judged below.
    if (r.width < innerWidth * 0.95 && r.width >= 24 && r.height >= 2 && !/^(H\d|HTML|BODY|MAIN)$/.test(el.tagName) && !moving.has(el)) {
      for (const [part, ps] of [["", s], ["::before", getComputedStyle(el, "::before")], ["::after", getComputedStyle(el, "::after")]]) {
        if (part && (ps.content === "none" || ps.display === "none")) continue;
        if (/text/.test(ps.webkitBackgroundClip || ps.backgroundClip) || !blends(ps) || scrim(el, ps)) continue;
        add("card-gradient", el, { ...(part && { drawn_with: part }), colours: colours(ps.backgroundImage).map(H.hex).join(" ") });
        break;
      }
    }
    if (stripe(el, s, r)) add("accent-stripe", el);
    // Blue/purple/pink gradients: the most over-used colour treatment in generated UI
    if (/gradient/.test(bgImg) && (big || /^(BUTTON|A|H1|H2)$/.test(el.tagName))) {
      const stops = colours(bgImg).filter(saturated).map(hsl);
      if (stops.length >= 2) {
        const hs = stops.map((x) => x.h), spread = Math.max(...hs) - Math.min(...hs);
        if (spread >= 30 && hs.every((h) => h >= 170 && h <= 345)) add("ai-gradient", el, { colours: colours(bgImg).map(H.hex).join(" ") });
      }
    }
    // Coloured glows
    for (const prop of ["boxShadow", "textShadow"]) {
      if (s[prop] && s[prop] !== "none" && shadows(s[prop]).some((sh) => sh.blur >= 12 && Math.abs(sh.x) <= 4 && Math.abs(sh.y) <= 4 && saturated(sh.c))) { add("glow", el); break; }
    }
    if (/drop-shadow/.test(s.filter) && shadows(s.filter.replace(/drop-shadow\(|\)$/g, "")).some((sh) => sh.blur >= 8 && saturated(sh.c))) add("glow", el);
    // Glass
    if (/blur/.test(s.backdropFilter || s.webkitBackdropFilter || "")) add("glass", el);
    // Blurred blobs and orbs
    const blur = parseFloat((s.filter.match(/blur\(([\d.]+)px/) || [])[1] || 0);
    const noText = !(el.innerText || "").trim();
    if (noText && r.width >= 120 && (blur >= 30 || (/radial-gradient/.test(bgImg) && /absolute|fixed/.test(s.position) && parseFloat(s.borderRadius) >= r.width / 3))) add("blobs", el);
    // Background grids and dot patterns
    if (r.width * r.height >= area * 0.2 && (/repeating-(linear|radial)-gradient/.test(bgImg) ||
      ((bgImg.match(/linear-gradient/g) || []).length >= 2 || /radial-gradient/.test(bgImg)) && (s.backgroundSize.match(/[\d.]+px/g) || []).some((v) => parseFloat(v) <= 100))) add("background-grid", el);
    // Transition on every property
    if (/\ball\b/.test(s.transitionProperty) && parseFloat(s.transitionDuration) > 0 && s.transitionProperty.split(",").length === 1) (tells["_transition-all"] ||= []).push(el);
  }
  if ((tells["_transition-all"] || []).length >= 6) tells["transition-all"] = tells["_transition-all"].slice(0, 8).map((el) => ({ where: where(el) }));
  delete tells["_transition-all"];
  for (const [id, min] of [["glow", 3], ["glass", 3], ["accent-stripe", 2]]) if ((tells[id] || []).length < min) delete tells[id];

  // Pill or bubble shapes on everything
  const boxed = all.filter((el) => {
    const s = st(el), r = rect(el);
    if (r.height < 28 || r.width < 28) return false;
    const filled = (H.parse(s.backgroundColor)?.a || 0) > 0.05 || parseFloat(s.borderTopWidth) > 0;
    return filled && el !== document.body && el !== document.documentElement && r.width < innerWidth * 0.95;
  });
  const rounded = boxed.filter((el) => { const r = rect(el), rad = parseFloat(st(el).borderTopLeftRadius) || 0; return rad >= Math.min(r.height, r.width) / 2 - 1 || (r.height > 120 && rad >= 20); });
  if (boxed.length >= 6 && rounded.length / boxed.length >= 0.7) tells["pill-everything"] = [{ where: `${rounded.length} of ${boxed.length} boxed elements are pills or bubbles` }];

  // Small uppercase labels with wide tracking ("eyebrows")
  for (const el of textEls) {
    const s = st(el), size = parseFloat(s.fontSize), t = (el.innerText || "").trim();
    const upper = s.textTransform === "uppercase" || (t.length >= 4 && t === t.toUpperCase() && /[A-Z]{3}/.test(t));
    if (upper && size <= 15 && (parseFloat(s.letterSpacing) || 0) / size >= 0.05 && t.length <= 40) add("uppercase-labels", el);
  }
  if ((tells["uppercase-labels"] || []).length < 3) delete tells["uppercase-labels"];

  // A coloured full stop closing the headline
  for (const h of document.querySelectorAll("h1,h2")) {
    const dot = [...h.querySelectorAll("*")].filter((e) => e.textContent.trim() === "." && !e.children.length).pop();
    if (dot && visible(h) && h.textContent.trim().endsWith(".") && st(dot).color !== st(h).color) add("dot-accent", h);
  }

  // Very heavy headings
  for (const h of document.querySelectorAll("h1,h2,h3")) if (visible(h) && parseInt(st(h).fontWeight) >= 800) add("heavy-headings", h, { weight: st(h).fontWeight });
  if ((tells["heavy-headings"] || []).length < 2) delete tells["heavy-headings"];

  // Emoji as icons, and the AI sparkle
  const EMOJI = /\p{Extended_Pictographic}/u, NOT_EMOJI = /^[©®™↗→←↑↓↔]$/;
  for (const el of document.querySelectorAll("nav *, button, a, li, h1, h2, h3, h4, [class*=badge], [class*=pill], [class*=chip], [class*=tag]")) {
    if (!visible(el)) continue;
    const own = [...el.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent).join("").trim();
    const first = [...own][0] || "", last = [...own].slice(-1)[0] || "";
    if ((EMOJI.test(first) && !NOT_EMOJI.test(first)) || (EMOJI.test(last) && !NOT_EMOJI.test(last))) add("emoji-icons", el);
  }
  if ((tells["emoji-icons"] || []).length < 2) delete tells["emoji-icons"];

  // Em dashes, and the short dash or double hyphen used in their place. Ranges (07:00 - 09:00) and code are fine.
  const DASH = /\u2014|(?<![\d:])\s\u2013\s|\s\u2013\s(?!\d)|[a-z,.]\s?--\s?[a-z]/i;
  const dashed = new Set(), walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = walk.nextNode(); n; n = walk.nextNode()) {
    const el = n.parentElement;
    if (DASH.test(n.textContent) && el && !el.closest("pre, code, kbd, samp, script, style, noscript, template, textarea") && visible(el)) dashed.add(el);
  }
  for (const el of document.querySelectorAll("[placeholder], [title], [aria-label], img[alt]")) {
    if (["placeholder", "title", "aria-label", "alt"].some((a) => DASH.test(el.getAttribute(a) || "")) && visible(el)) dashed.add(el);
  }
  for (const el of dashed) add("em-dash", el, { text: snippet(el) || el.getAttribute("placeholder") || el.getAttribute("title") || el.getAttribute("aria-label") || el.getAttribute("alt") });
  if (/\u2014/.test(document.title)) (tells["em-dash"] ||= []).push({ where: "the page title", text: document.title.slice(0, 60) });
  if (/✨/.test(document.body.innerText)) tells["sparkle"] = [{ where: "the ✨ character appears in the page" }];

  // Copy
  const text = document.body.innerText.toLowerCase();
  const HYPE = ["supercharge", "seamless", "unlock", "unleash", "revolutioniz", "game-chang", "game chang", "next-level", "next level",
    "cutting-edge", "cutting edge", "elevate your", "empower", "effortless", "transform your", "world-class", "best-in-class",
    "lightning-fast", "blazing", "10x", "all-in-one", "skyrocket", "harness the power", "reimagin", "your journey", "magic"];
  const hype = HYPE.filter((w) => text.includes(w));
  if (hype.length >= 2) tells["hype-copy"] = [{ where: "page copy", words: hype.join(", ") }];
  const proof = text.match(/(trusted|loved|used|chosen) by (over |more than )?[\d,.]+k?\+?\s*\w+|[\d,]{2,}\+ (teams|companies|customers|users|developers|businesses)/);
  if (proof) tells["vague-social-proof"] = [{ where: "page copy", text: proof[0] }];
  const ph = text.match(/lorem ipsum|dolor sit amet|john doe|jane doe|\$123,?456|\[x\]|acme (inc|corp)|your company|placeholder/);
  if (ph) tells["placeholder-content"] = [{ where: "page copy", text: ph[0] }];

  // The template landing page: features, how it works, testimonials, pricing, FAQ, final CTA
  const heads = [...document.querySelectorAll("h1,h2,h3")].filter(visible).map((h) => h.innerText.toLowerCase());
  const SECTIONS = { features: /feature|why choose|benefits/, "how it works": /how it works|in \d+ (easy |simple )?steps/, testimonials: /testimonial|what (our )?(customers|clients|people|users) (say|think)|loved by/,
    pricing: /pricing|plans/, faq: /faq|frequently asked|questions/, "final cta": /ready to|get started|start (your|for) free|join (us|thousands)/ };
  const found = Object.entries(SECTIONS).filter(([, re]) => heads.some((h) => re.test(h))).map(([k]) => k);
  if (found.length >= 4) tells["template-sections"] = [{ where: "section headings", sections: found.join(", ") }];

  // A pill badge above the main headline ("✨ Introducing ...")
  const h1 = [...document.querySelectorAll("h1")].find(visible);
  if (h1) {
    let prev = h1.previousElementSibling;
    if (!prev && h1.parentElement) prev = h1.parentElement.previousElementSibling;
    if (prev && visible(prev)) {
      const r = rect(prev), s = st(prev), t = (prev.innerText || "").trim();
      const pill = (parseFloat(s.borderTopLeftRadius) || 0) >= r.height / 2 - 1 && ((H.parse(s.backgroundColor)?.a || 0) > 0.05 || parseFloat(s.borderTopWidth) > 0);
      if (pill && t && t.length <= 48 && r.height <= 44) add("badge-above-headline", prev);
    }
  }

  // Identical cards in a row, each with an icon, a title and a line of text
  const iconish = (el) => el.querySelector("svg, img, i[class], span[class*=icon]") || EMOJI.test((el.innerText || "").trim()[0] || "");
  for (const parent of new Set(all.map((el) => el.parentElement).filter(Boolean))) {
    const kids = [...parent.children].filter(visible);
    if (kids.length < 3) continue;
    const rs = kids.map(rect), w = rs[0].width, h = rs[0].height;
    if (w < 140 || h < 100) continue;
    const same = rs.every((r) => Math.abs(r.width - w) <= w * 0.03 && Math.abs(r.height - h) <= h * 0.06);
    const shaped = kids.every((k) => iconish(k) && k.querySelector("h2,h3,h4,h5,strong,b,[class*=title]") && (k.innerText || "").trim().length < 260);
    if (same && shaped) add("identical-cards", parent, { cards: kids.length });
  }

  // Each icon in its own tinted rounded square
  const tiles = [...document.querySelectorAll("svg")].filter((svg) => {
    const p = svg.parentElement; if (!p || !visible(svg)) return false;
    const r = rect(p), s = getComputedStyle(p);
    return r.width <= 72 && r.height <= 72 && r.width >= 28 && (H.parse(s.backgroundColor)?.a || 0) > 0.05 && parseFloat(s.borderTopLeftRadius) >= 6;
  });
  if (tiles.length >= 3) tells["icon-tiles"] = tiles.slice(0, 8).map((s) => ({ where: where(s.parentElement) }));

  // One generic font for everything
  const fam = {};
  for (const el of textEls) { const f = st(el).fontFamily.split(",")[0].replace(/["']/g, "").trim(); const r = rect(el); fam[f] = (fam[f] || 0) + r.width * r.height; }
  const totalArea = Object.values(fam).reduce((a, b) => a + b, 0) || 1;
  const [topFam, topArea] = Object.entries(fam).sort((a, b) => b[1] - a[1])[0] || ["", 0];
  const DEFAULTS = /^(inter|roboto|open sans|poppins|montserrat|arial|helvetica|helvetica neue|system-ui|-apple-system|segoe ui|lato|sans-serif)$/i;
  if (DEFAULTS.test(topFam) && topArea / totalArea >= 0.85 && !expectedFonts.some((f) => f.toLowerCase() === topFam.toLowerCase()))
    tells["default-font"] = [{ where: `${Math.round((topArea / totalArea) * 100)}% of text is set in ${topFam}` }];

  // Many saturated hues at once
  const buckets = new Set();
  for (const el of all) {
    const s = st(el), r = rect(el);
    for (const c of [H.parse(s.color), H.parse(s.backgroundColor)]) if (saturated(c) && r.width * r.height > 400) buckets.add(Math.round(hsl(c).h / 30) % 12);
  }
  if (buckets.size >= 5) tells["rainbow-palette"] = [{ where: `${buckets.size} different saturated hues in use` }];

  // The stock "warm" palette: cream page, high-contrast serif display, terracotta accent.
  const pageBg = H.parse(st(document.body).backgroundColor)?.a ? H.parse(st(document.body).backgroundColor) : H.parse(st(document.documentElement).backgroundColor);
  const cream = pageBg && (() => { const x = hsl(pageBg); return x.l >= 0.88 && x.l <= 0.97 && x.s >= 0.15 && x.h >= 30 && x.h <= 55; })();
  const clay = all.some((el) => { const s = st(el); return [H.parse(s.color), H.parse(s.backgroundColor)].some((c) => {
    if (!c || !c.a) return false; const x = hsl(c); return x.h >= 8 && x.h <= 24 && x.s >= 0.45 && x.l >= 0.5 && x.l <= 0.68; }); });
  const serifHead = [...document.querySelectorAll("h1,h2")].some((h) => visible(h) && /serif/i.test(st(h).fontFamily) && !/sans/i.test(st(h).fontFamily.split(",").pop()));
  if (cream && clay && serifHead) tells["stock-warm-palette"] = [{ where: `cream page ${H.hex(pageBg)} with a terracotta accent and a serif display` }];

  // Arrows tacked onto links and buttons ("Learn more →")
  const arrows = [...document.querySelectorAll("a, button")].filter((el) => visible(el) && /(→|->|⟶|↗)\s*$/.test((el.innerText || "").trim()));
  if (arrows.length >= 3) tells["arrow-ctas"] = arrows.slice(0, 6).map((el) => ({ where: where(el), text: snippet(el) }));

  // Small monospace labels standing in for design
  const mono = textEls.filter((el) => { const s = st(el); return parseFloat(s.fontSize) <= 14 && /mono|courier|consolas|menlo|code/i.test(s.fontFamily.split(",")[0]) && (el.innerText || "").trim().length <= 40; });
  if (mono.length >= 4) tells["mono-labels"] = mono.slice(0, 6).map((el) => ({ where: where(el), text: snippet(el) }));

  // Meta strings joined with middle dots ("Design · Research · 2026")
  const dots = textEls.filter((el) => (((el.innerText || "").match(/\s·\s/g) || []).length >= 1) && (el.innerText || "").trim().length <= 80);
  if (dots.length >= 3) tells["dot-meta"] = dots.slice(0, 6).map((el) => ({ where: where(el), text: snippet(el) }));

  for (const k of Object.keys(tells)) tells[k] = tells[k].slice(0, 6);
  return tells;
}

// Icons: one family, few sizes, one stroke weight, sized with their text, named when alone.
function iconChecks(H) {
  const { where, visible } = H;
  const icons = [];
  const FONT_ICON = /(^|\s)(material-symbols[\w-]*|material-icons[\w-]*|fa[srlbd]?|fa-[\w-]+|bi|bi-[\w-]+|ph|ph-[\w-]+|ri-[\w-]+|ti|ti-[\w-]+|icon-[\w-]+)(\s|$)/;
  const family = (el) => {
    const c = (typeof el.className === "string" ? el.className : el.className?.baseVal || "") + " " + (el.getAttribute("data-icon") || "");
    if (/lucide/.test(c)) return "Lucide"; if (/tabler/.test(c) || /(^|\s)ti(\s|-)/.test(c)) return "Tabler";
    if (/(^|\s)ph(\s|-)/.test(c) || /phosphor/.test(c)) return "Phosphor"; if (/heroicon/.test(c)) return "Heroicons";
    if (/feather/.test(c)) return "Feather"; if (/material/.test(c)) return "Material"; if (/(^|\s)fa[srlbd]?(\s|-)/.test(c)) return "Font Awesome";
    if (/(^|\s)bi(\s|-)/.test(c)) return "Bootstrap Icons"; if (/(^|\s)ri-/.test(c)) return "Remix"; if (/iconify/.test(c)) return "Iconify";
    return null;
  };
  for (const el of document.querySelectorAll("svg, i, span, img")) {
    if (!visible(el)) continue;
    const r = el.getBoundingClientRect();
    if (r.width > 64 || r.height > 64 || r.width < 8 || r.height < 8) continue;
    const tag = el.tagName.toLowerCase();
    let kind = null;
    if (tag === "svg" && !el.closest("svg:not(:scope)")) kind = "svg";
    else if ((tag === "i" || tag === "span") && FONT_ICON.test(typeof el.className === "string" ? el.className : "")) kind = "font";
    else if (tag === "img" && /\.svg(\?|$)/.test(el.currentSrc || el.src)) kind = "img";
    if (!kind) continue;
    let stroke = null, filled = false;
    if (kind === "svg") {
      const vb = el.viewBox?.baseVal, scale = vb && vb.width ? r.width / vb.width : 1;
      // measure a drawn shape, not the <svg> (it only passes stroke settings down); a shape with
      // vector-effect: non-scaling-stroke draws its stroke at the same width whatever the icon's size
      const shapes = [...el.querySelectorAll("path, circle, rect, line, polyline, polygon, ellipse")];
      const parts = [el, ...shapes];
      const isStroked = (p) => { const s = getComputedStyle(p); return s.stroke && s.stroke !== "none" && parseFloat(s.strokeWidth) > 0; };
      const stroked = shapes.find(isStroked) || (shapes.length ? null : (isStroked(el) ? el : null));
      if (stroked) {
        const fixed = getComputedStyle(stroked).vectorEffect === "non-scaling-stroke" || stroked.getAttribute("vector-effect") === "non-scaling-stroke";
        stroke = +(parseFloat(getComputedStyle(stroked).strokeWidth) * (fixed ? 1 : scale)).toFixed(2);
      }
      filled = !stroked && parts.some((p) => { const f = getComputedStyle(p).fill; return f && f !== "none"; });
    }
    const host = el.parentElement;
    const hostText = host ? [...host.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent).join("").trim() : "";
    icons.push({ el, kind, family: family(el), size: Math.round(Math.max(r.width, r.height)), stroke, filled,
      textRatio: hostText ? +(r.height / parseFloat(getComputedStyle(host).fontSize)).toFixed(2) : null });
  }
  // Icon-only buttons and links with no accessible name
  const unnamed = [];
  for (const c of document.querySelectorAll("button, a[href], [role=button]")) {
    if (!visible(c) || (c.innerText || "").trim()) continue;
    const hasIcon = c.querySelector("svg, img, i, span");
    const named = c.getAttribute("aria-label") || c.getAttribute("aria-labelledby") || c.getAttribute("title") ||
      [...c.querySelectorAll("img[alt]")].some((i) => i.alt.trim()) || [...c.querySelectorAll("svg title")].some((t) => t.textContent.trim()) ||
      (c.textContent || "").trim();
    if (hasIcon && !named) unnamed.push({ where: where(c) });
  }
  return {
    count: icons.length,
    families: [...new Set(icons.map((i) => i.family).filter(Boolean))],
    kinds: [...new Set(icons.map((i) => i.kind))],
    sizes: [...new Set(icons.map((i) => i.size))].sort((a, b) => a - b),
    strokes: [...new Set(icons.map((i) => i.stroke).filter((s) => s !== null).map((s) => Math.round(s * 4) / 4))].sort((a, b) => a - b),
    outlined: icons.filter((i) => i.stroke !== null).length, filled: icons.filter((i) => i.filled).length,
    offScale: icons.filter((i) => i.textRatio !== null && (i.textRatio < 0.8 || i.textRatio > 1.8)).slice(0, 6).map((i) => ({ where: where(i.el), iconToText: i.textRatio })),
    unnamed: unnamed.slice(0, 8),
  };
}

// Installed before any page script: counts WebGL draw calls and triangles per frame.
const GL_PROBE = `(() => {
  if (window.__rda3d) return;
  const S = window.__rda3d = { contexts: 0, calls: 0, tris: 0, frames: [] };
  const per = (mode, count, inst) => (mode === 4 ? count / 3 : mode === 5 || mode === 6 ? Math.max(0, count - 2) : 0) * (inst || 1);
  const wrap = (proto) => {
    if (!proto) return;
    const hook = (name, fn) => { const orig = proto[name]; if (!orig) return; proto[name] = function (...a) { S.calls++; S.tris += fn(a) || 0; return orig.apply(this, a); }; };
    hook("drawArrays", (a) => per(a[0], a[2]));
    hook("drawElements", (a) => per(a[0], a[1]));
    hook("drawArraysInstanced", (a) => per(a[0], a[2], a[3]));
    hook("drawElementsInstanced", (a) => per(a[0], a[1], a[4]));
    hook("drawRangeElements", (a) => per(a[0], a[3]));
  };
  wrap(window.WebGLRenderingContext && WebGLRenderingContext.prototype);
  wrap(window.WebGL2RenderingContext && WebGL2RenderingContext.prototype);
  const gc = HTMLCanvasElement.prototype.getContext;
  HTMLCanvasElement.prototype.getContext = function (t, ...a) {
    const c = gc.call(this, t, ...a);
    if (c && /webgl|webgpu/i.test(t) && !this.__rdaGL) { this.__rdaGL = true; this.setAttribute("data-rda-gl", ""); S.contexts++; }
    return c;
  };
  const loop = () => { S.frames.push([S.calls, Math.round(S.tris)]); S.calls = 0; S.tris = 0; if (S.frames.length > 900) S.frames.shift(); requestAnimationFrame(loop); };
  requestAnimationFrame(loop);
})();`;

// ------------------------------------------------------------------ contrast, from the pixels

// Working the background out from the page's structure goes wrong when a band, photo or canvas is
// positioned behind the text. So take the page twice, with and without its letters: the pixels that
// change are the letters, and the second picture shows what is really behind each of them.
async function measureContrast(b, texts) {
  const shown = decodePng(await screenshot(b, { full: true }));
  await js(b, `(() => { const s = document.createElement("style"); s.id = "rda-no-text";
    s.textContent = "*,*::before,*::after{-webkit-text-fill-color:transparent!important;text-decoration-color:transparent!important;text-shadow:none!important;transition:none!important}svg text,svg tspan{fill:transparent!important}";
    document.documentElement.append(s); })()`);
  const bare = decodePng(await screenshot(b, { full: true }));
  await js(b, `document.getElementById("rda-no-text").remove()`);
  const { ratio, blend, hex } = helpers();
  const low = [], byEye = [];
  let measured = 0;
  for (const t of texts) {
    const seen = shown.data.length === bare.data.length ? behindLetters(shown, bare, t.rects) : null;
    // No letters found (covered by a fixed bar, scrolled out of a box): use the page's structure.
    const bg = seen ? (seen.even ? (t.bg && close(t.bg, seen.colour) ? t.bg : seen.colour) : null) : t.bg;
    if (!bg) { byEye.push({ where: t.where, text: t.text }); continue; }
    measured++;
    const got = ratio(blend(t.fg, bg), bg);
    if (got < t.need) low.push({ where: t.where, text: t.text, ratio: +got.toFixed(2), need: t.need, fg: hex(t.fg), bg: hex(bg) });
  }
  return { low, byEye, measured };
}

const close = (a, b) => Math.abs(a.r - b.r) <= 12 && Math.abs(a.g - b.g) <= 12 && Math.abs(a.b - b.b) <= 12;

/** The commonest colour behind the letters in these boxes, and whether nearly all of it is that colour. */
function behindLetters(shown, bare, rects) {
  const counts = new Map(), { width, height } = shown;
  for (const [l, t, r, bottom] of rects) {
    for (let y = Math.max(0, Math.floor(t)); y < Math.min(height, Math.ceil(bottom)); y++) {
      for (let x = Math.max(0, Math.floor(l)); x < Math.min(width, Math.ceil(r)); x++) {
        const o = (y * width + x) * 4, A = shown.data, B = bare.data;
        if (Math.abs(A[o] - B[o]) + Math.abs(A[o + 1] - B[o + 1]) + Math.abs(A[o + 2] - B[o + 2]) < 6) continue;
        const k = (B[o] << 16) | (B[o + 1] << 8) | B[o + 2];
        counts.set(k, (counts.get(k) || 0) + 1);
      }
    }
  }
  if (!counts.size) return null;
  const rgb = (k) => ({ r: k >> 16, g: (k >> 8) & 255, b: k & 255 });
  const colour = rgb([...counts].reduce((a, c) => (c[1] > a[1] ? c : a))[0]);
  let near = 0, total = 0;
  for (const [k, n] of counts) { total += n; if (close(rgb(k), colour)) near += n; }
  return { colour, even: near / total >= 0.95 };
}

// ------------------------------------------------------------------ judging

function near(a, b) {
  const p = (h) => [1, 3, 5].map((i) => parseInt(h.length === 4 ? h[Math.ceil(i / 2)].repeat(2) : h.slice(i, i + 2), 16));
  const [x, y] = [p(a.toLowerCase()), p(b.toLowerCase())];
  return Math.hypot(x[0] - y[0], x[1] - y[1], x[2] - y[2]) < 18;
}

const findings = [];
const add = (viewport, check, level, summary, items = []) => findings.push({ viewport, check, level, summary, items: items.slice(0, 8) });

// Layout checks that only make sense for a real page, not for a direction board.
function pageLayoutChecks(name, r, isMobile) {
  if (r.pageWider || r.overflow.length) add(name, "overflow", "FAIL", `content wider than the ${name} screen`, r.overflow);
  else add(name, "overflow", "PASS", "nothing wider than the screen");

  const long = r.measure.filter((m) => m.cpl > 85), short = r.measure.filter((m) => m.cpl < 35);
  if (long.length) add(name, "measure", "WARN", `${long.length} paragraph(s) over 85 characters per line (aim for 45-75)`, long);
  if (short.length && !isMobile) add(name, "measure", "WARN", `${short.length} paragraph(s) under 35 characters per line`, short);
  if (!long.length && !(short.length && !isMobile)) add(name, "measure", "PASS", r.measure.length ? `paragraphs at ${r.measure.map((m) => m.cpl).join(", ")} characters per line` : "no long paragraphs to measure");

  const sizeList = Object.keys(r.sizes).map(Number).sort((a, b) => a - b);
  if (sizeList.length > 9) add(name, "scale", "WARN", `${sizeList.length} different font sizes (${sizeList.join(", ")}px); a tight scale uses 5-7`);
  else add(name, "scale", "PASS", `${sizeList.length} font sizes: ${sizeList.join(", ")}px`);
  const inverted = [];
  for (const a of r.headings) for (const b of r.headings) if (a.level < b.level && a.size < b.size - 0.5) inverted.push({ where: `${a.where} (h${a.level}, ${a.size}px) smaller than ${b.where} (h${b.level}, ${b.size}px)` });
  if (inverted.length) add(name, "scale", "WARN", "some headings are smaller than lower-level headings", inverted);

  const levels = r.headings.map((h) => h.level), h1s = levels.filter((l) => l === 1).length;
  const skips = levels.filter((l, i) => i > 0 && l > levels[i - 1] + 1);
  if (h1s !== 1) add(name, "headings", "WARN", `${h1s} h1 element(s); a page should have exactly one`);
  if (skips.length) add(name, "headings", "WARN", `heading levels skip (e.g. h2 to h4): ${levels.join(" ")}`);
  if (h1s === 1 && !skips.length) add(name, "headings", "PASS", `order: ${levels.join(" ") || "none"}`);

}

const missingFonts = (r) => [...new Set(expectedFonts)].filter((f) => !r.loaded.some((l) => l.toLowerCase() === f.toLowerCase()));

function judgePage(name, r, isMobile) {
  if (!r.textCount) return add(name, "content", "FAIL", "the page shows no text, even on a second try, so nothing else could be checked: see that the app really renders here (a sign-in, an error, a slow start)");
  const usedFams = Object.entries(r.used).sort((a, b) => b[1] - a[1]).map(([f]) => f);
  const notLoaded = usedFams.filter((f) => !r.loaded.includes(f) && !/^(-apple-system|system-ui|ui-|serif|sans-serif|monospace|cursive|fantasy|emoji|math)/i.test(f));
  const missingExpected = missingFonts(r);
  if (missingExpected.length) add(name, "fonts", "FAIL", `expected fonts not loaded, after two tries: ${missingExpected.join(", ")} (loaded: ${r.loaded.join(", ") || "none"})`);
  else if (notLoaded.length) add(name, "fonts", "WARN", `text set in fonts that were not loaded as web fonts (may fall back): ${notLoaded.join(", ")}`);
  else add(name, "fonts", "PASS", `loaded: ${r.loaded.join(", ") || "none"}; most text in ${usedFams.slice(0, 2).join(", ")}`);

  const { low, byEye, measured } = r.contrast;
  if (low.length) add(name, "contrast", "FAIL", `${low.length} text element(s) below WCAG AA`, low);
  else if (measured) add(name, "contrast", "PASS", `all ${measured} text elements on an even background meet WCAG AA`);
  if (byEye.length) add(name, "contrast", "WARN", `${byEye.length} text element(s) sit on images, gradients or 3D, which can't be measured; check them by eye in the screenshot`, byEye);

  if (!BOARD) pageLayoutChecks(name, r, isMobile);
  if (palette.length) {
    const ok = [...palette, "#ffffff", "#000000"];
    const off = (colors) => Object.entries(colors).filter(([c]) => !ok.some((p) => near(c, p))).map(([c, n]) => ({ color: c, uses: n }));
    const offText = off(r.textColors), offBg = off(r.bgColors);
    if (offText.length || offBg.length) add(name, "palette", "WARN", `colours not in DESIGN.md: text ${offText.map((o) => o.color).join(", ") || "none"}; backgrounds ${offBg.map((o) => o.color).join(", ") || "none"}`, [...offText, ...offBg]);
    else add(name, "palette", "PASS", "all text and background colours come from DESIGN.md");
  }

  if (isMobile) {
    const tiny = r.targets.filter((t) => t.w < 24 || t.h < 24);
    if (tiny.length) add(name, "targets", "FAIL", `${tiny.length} tap target(s) under 24px (WCAG 2.2 minimum)`, tiny);
    else if (r.targets.length) add(name, "targets", "WARN", `${r.targets.length} tap target(s) under the recommended 44px`, r.targets);
    else add(name, "targets", "PASS", "all tap targets at least 44px");
  }
  if (r.images.length) add(name, "images", "WARN", `${r.images.length} image(s) missing alt text or width/height`, r.images);
  if (r.small.length) add(name, "small text", "WARN", `${r.small.length} text element(s) under 12px`, r.small);
}

// Never acceptable, whoever had the idea. Any one of these fails the page by itself.
const TABOO = {
  "card-gradient": "use a flat colour from DESIGN.md; for glass over something worth seeing, see references/glass.md",
  "accent-stripe": "name the category in words, or leave the card plain; stripes from the subject's own culture need the user's yes",
  "em-dash": "write two sentences, or use a comma, a colon or brackets",
  "generic-icons": "compare families with scripts/icons.mjs and choose one that suits the type",
};
// Icon sets that arrive by default in component kits and generated pages.
const GENERIC_ICONS = ["Lucide", "Heroicons", "Feather", "Material", "Font Awesome", "Bootstrap Icons"];

const SLOP_LABELS = {
  "em-dash": "em dashes in the text", "generic-icons": "the default icon sets, or emoji used as icons",
  "card-gradient": "gradients on cards, buttons or panels", "accent-stripe": "coloured stripes along the edge of cards",
  "gradient-text": "gradient-filled text", "ai-gradient": "blue/purple/pink gradient fills", glow: "coloured glows on 3+ elements",
  glass: "frosted glass on 3+ surfaces", blobs: "blurred blobs or orbs behind content", "background-grid": "decorative grid or dot pattern background",
  "transition-all": "transition: all on many elements", "pill-everything": "pill or bubble shapes on nearly everything",
  "uppercase-labels": "small tracked uppercase labels (eyebrows)", "heavy-headings": "headings at weight 800-900", "dot-accent": "a coloured full stop after the headline",
  sparkle: "the ✨ sparkle", "hype-copy": "hype words in the copy",
  "vague-social-proof": "unsourced social proof", "placeholder-content": "placeholder content",
  "template-sections": "the stock landing-page section sequence", "badge-above-headline": "pill badge above the headline",
  "identical-cards": "identical icon-title-text cards", "icon-tiles": "every icon in its own tinted tile",
  "default-font": "one default font for everything", "rainbow-palette": "many saturated hues at once",
  "stock-warm-palette": "cream page, serif display and terracotta accent (the stock 'warm' look)",
  "arrow-ctas": "arrows tacked onto links and buttons", "mono-labels": "small monospace labels",
  "dot-meta": "meta strings joined with middle dots",
};

function judgeSlop(tells) {
  const ids = Object.keys(tells), active = ids.filter((id) => !allowed.includes(id)), accepted = ids.filter((id) => allowed.includes(id));
  for (const id of active) add("page", "slop", "WARN", `${id}: ${SLOP_LABELS[id] || id}`, tells[id]);
  for (const id of active.filter((x) => TABOO[x])) add("page", "slop", "FAIL", `taboo, ${id}: ${TABOO[id]}. Only the user can lift this (references/senior-review.md; then record "rda-allow: ${id}")`, tells[id]);
  if (active.length >= 3) add("page", "slop", "FAIL", `${active.length} tells of generic, generated design (${active.join(", ")}). Rework them, or record the ones the user accepts with "rda-allow:" in DESIGN.md`);
  else if (!active.length) add("page", "slop", "PASS", accepted.length ? `no tells beyond those the user accepted (${accepted.join(", ")})` : "no generic-design tells found");
}

function judgeIcons(r) {
  if (!r.count && !r.unnamed.length) return add("page", "icons", "PASS", "no icons");
  if (r.unnamed.length) add("page", "icons", "FAIL", `${r.unnamed.length} icon-only button(s) or link(s) with no accessible name (add aria-label or hidden text on the control)`, r.unnamed);
  const issues = [];
  if (r.families.length > 1) issues.push(`mixes icon families: ${r.families.join(", ")}`);
  if (r.kinds.length > 1 && r.kinds.includes("font")) issues.push(`mixes icon fonts with SVG icons`);
  if (r.sizes.length > 3) issues.push(`${r.sizes.length} icon sizes (${r.sizes.join(", ")}px); use one or two`);
  if (r.strokes.length > 2) issues.push(`${r.strokes.length} rendered stroke widths (${r.strokes.join(", ")}px); keep one`);
  if (r.outlined >= 2 && r.filled >= 2) issues.push(`mixes outlined (${r.outlined}) and filled (${r.filled}) icons; keep fill for selected states`);
  for (const i of issues) add("page", "icons", "WARN", i);
  if (r.offScale.length) add("page", "icons", "WARN", "icons out of scale with the text beside them (aim for 1-1.5x the font size)", r.offScale);
  if (!issues.length && !r.offScale.length && !r.unnamed.length)
    add("page", "icons", "PASS", `${r.count} icons: ${r.families.join(", ") || "custom/unknown family"}, sizes ${r.sizes.join(", ")}px${r.strokes.length ? `, stroke ${r.strokes.join(", ")}px` : ""}`);
}

// ------------------------------------------------------------------ run

const inPage = (b, fn, ...a) => b.send("Runtime.evaluate", {
  expression: `(() => { const H = (${helpers.toString()})(); return (${fn.toString()})(H, ...${JSON.stringify(a)}); })()`,
  returnByValue: true, awaitPromise: true,
}).then((res) => { if (res.exceptionDetails) throw new Error("Page check failed: " + (res.exceptionDetails.exception?.description || res.exceptionDetails.text)); return res.result.value; });
const js = (b, expression) => b.send("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true }).then((r) => r.result?.value);

const shots = [];
let b;
try {
  const site = await openable(target), { url } = site;
  b = await launch();
  mkdirSync(outDir, { recursive: true });
  await b.send("Network.enable");
  const errors = [], net = new Map();
  b.on((m) => {
    if (m.method === "Runtime.exceptionThrown") errors.push((m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text || "").split("\n")[0].slice(0, 160));
    if (m.method === "Network.responseReceived") net.set(m.params.requestId, { url: m.params.response.url, mime: m.params.response.mimeType, bytes: 0 });
    if (m.method === "Network.loadingFinished" && net.has(m.params.requestId)) net.get(m.params.requestId).bytes = m.params.encodedDataLength;
  });

  let gl = null;
  const views = BOARD ? [["board", 1600, 1000, false]] : [["desktop", 1440, 900, false], ["mobile", 390, 844, true]];
  for (const [name, w, h, mobile] of views) {
    errors.length = 0;
    if (name !== "mobile") net.clear();
    await open(b, url, { width: w, height: h, mobile, settle: 1000, beforeLoad: RESTORE + GL_PROBE });
    let r = await inPage(b, pageChecks, mobile);
    if (!r.textCount || missingFonts(r).length) {
      // One dropped request or a slow first start isn't a design fault: load it once more, with longer to settle.
      errors.length = 0;
      await open(b, url, { width: w, height: h, mobile, settle: 3000, beforeLoad: RESTORE + GL_PROBE });
      r = await inPage(b, pageChecks, mobile);
    }
    r.contrast = await measureContrast(b, r.texts);
    judgePage(name, r, mobile);
    if (errors.length) add(name, "errors", "WARN", `${errors.length} JavaScript error(s) while loading`, [...new Set(errors)].map((e) => ({ error: e })));
    if (name !== "mobile") {
      const tells = await inPage(b, slopChecks, expectedFonts), icons = await inPage(b, iconChecks);
      const generic = [...icons.families.filter((f) => GENERIC_ICONS.includes(f)).map((f) => ({ where: `${f} icons` })), ...(tells["emoji-icons"] || [])];
      delete tells["emoji-icons"];
      if (generic.length) tells["generic-icons"] = generic;
      judgeSlop(tells);
      judgeIcons(icons);
      if (await js(b, "window.__rda3d ? window.__rda3d.contexts : 0")) gl = await measure3d(b, net);
      const iframes = await js(b, `[...document.querySelectorAll("iframe")].map(f => f.src).filter(s => /spline|sketchfab|vectary|shapediver|playcanvas/i.test(s))`);
      if (iframes?.length) add("page", "3d", "WARN", `3D embedded in an iframe can't be measured here; check its weight and fallback by hand: ${iframes.join(", ")}`);
    }
    const file = join(outDir, `${name}.png`);
    writeFileSync(file, await screenshot(b, { full: true }));
    shots.push(file);
  }

  // Reduced motion: does motion stop for people who ask for less of it?
  await open(b, url, { width: 1440, height: 900, reducedMotion: true, settle: 1000, beforeLoad: RESTORE + GL_PROBE });
  const still = (await inPage(b, pageChecks, false)).infinite;
  let canvasMoves = null;
  if (gl?.clip) {
    await js(b, `scrollTo(0, ${gl.clip.y - 20})`); await sleep(300);
    const a = await screenshot(b, { clip: gl.clip }); await sleep(1000);
    canvasMoves = imageDifference(a, await screenshot(b, { clip: gl.clip }));
  }
  if (still.length) add("page", "motion", "WARN", `${still.length} animation(s) keep looping with prefers-reduced-motion: reduce`, still);
  if (canvasMoves !== null && canvasMoves > 0.01) add("page", "3d", "WARN", `the 3D scene keeps moving with prefers-reduced-motion (${Math.round(canvasMoves * 100)}% of its pixels changed in 1s); stop auto-rotation, camera drift and parallax`);
  if (!still.length && !(canvasMoves > 0.01)) add("page", "motion", "PASS", "nothing keeps moving when reduced motion is requested");

  if (gl) await check3dFallbacks(b, url, gl, errors);
  if (site.missing.size) add("page", "files", "FAIL", `${site.missing.size} file(s) the page asks for don't exist or are outside the project, so it shows gaps`, [...site.missing].map((file) => ({ file })));
  site.close();
  b.close();
} catch (e) {
  console.error((e.blocked ? "BLOCKED: " : "Audit failed: ") + `${target}: ${e.message}`);
  if (b) b.close();
  process.exit(2);
}

async function measure3d(b, net) {
  const canvas = await js(b, `(() => {
    const cs = [...document.querySelectorAll("canvas[data-rda-gl]")].map(c => ({ c, r: c.getBoundingClientRect() })).filter(x => x.r.width > 40 && x.r.height > 40);
    if (!cs.length) return null;
    const { c, r } = cs.sort((a, b) => b.r.width * b.r.height - a.r.width * a.r.height)[0];
    let fixed = false; for (let e = c; e; e = e.parentElement) if (/fixed|sticky/.test(getComputedStyle(e).position)) fixed = true;
    const label = c.getAttribute("aria-label") || c.getAttribute("aria-labelledby") || (c.getAttribute("role") === "img" && c.getAttribute("aria-label")) || c.textContent.trim();
    return { x: Math.round(r.left + scrollX), y: Math.round(r.top + scrollY), width: Math.round(r.width), height: Math.round(r.height), fixed,
      hidden: c.getAttribute("aria-hidden") === "true", label: !!label, docHeight: document.documentElement.scrollHeight, vh: innerHeight };
  })()`);
  if (!canvas) { add("page", "3d", "WARN", "a WebGL context exists but no visible canvas was found"); return null; }
  const clip = { x: canvas.x, y: canvas.y, width: canvas.width, height: Math.min(canvas.height, 900) };
  const frames = async (ms) => { await js(b, "window.__rda3d.frames = []"); await sleep(ms); return js(b, "window.__rda3d.frames"); };
  const stats = (f) => {
    const active = f.filter((x) => x[0] > 0), calls = active.map((x) => x[0]).sort((a, b) => a - b), tris = active.map((x) => x[1]).sort((a, b) => a - b);
    const med = (a) => a.length ? a[Math.floor(a.length / 2)] : 0;
    return { fps: f.length, activeShare: f.length ? active.length / f.length : 0, calls: med(calls), maxCalls: calls.at(-1) || 0, tris: med(tris), maxTris: tris.at(-1) || 0 };
  };

  // Blank or empty scene, and whether it re-renders a picture that doesn't change.
  await js(b, `scrollTo(0, ${Math.max(0, canvas.y - 20)})`); await sleep(400);
  const viewClip = { ...clip };
  const a = await screenshot(b, { clip: viewClip });
  const s1 = stats(await frames(1000));
  const bImg = await screenshot(b, { clip: viewClip });
  writeFileSync(join(outDir, "3d-scene.png"), a); shots.push(join(outDir, "3d-scene.png"));
  const variety = imageVariety(a), changed = imageDifference(a, bImg);
  if (variety.variedShare < 0.005) add("page", "3d", "FAIL", "the 3D canvas shows nothing (a flat, single-colour area): check the scene loaded, the camera points at it and lights exist");
  else add("page", "3d", "PASS", `the scene renders: ${s1.calls} draw call(s) and ${s1.tris.toLocaleString("en")} triangles per frame (median), ${s1.fps} frames in 1s on a software renderer (not representative of real devices)`);
  if (s1.maxCalls > 1000) add("page", "3d", "FAIL", `${s1.maxCalls} draw calls in one frame; keep it to a few hundred (merge meshes, use instancing, share materials)`);
  else if (s1.maxCalls > 300) add("page", "3d", "WARN", `${s1.maxCalls} draw calls in one frame; aim for under 300 on phones (merge meshes, instancing, texture atlases)`);
  if (s1.maxTris > 1_000_000) add("page", "3d", "WARN", `${s1.maxTris.toLocaleString("en")} triangles in one frame; simplify models or add levels of detail for phones`);
  if (s1.activeShare > 0.8 && changed < 0.002) add("page", "3d", "WARN", "the scene redraws every frame though the picture doesn't change; render on demand (frameloop=\"demand\" in React Three Fiber, or draw only on change)");

  // Still rendering when scrolled out of view?
  if (!canvas.fixed && canvas.y + canvas.height + 20 < canvas.docHeight - canvas.vh) {
    await js(b, `scrollTo(0, ${canvas.y + canvas.height + 20})`); await sleep(400);
    const off = stats(await frames(1000));
    if (off.activeShare > 0.5) add("page", "3d", "WARN", "keeps rendering while scrolled out of view; pause the loop when the canvas isn't visible (IntersectionObserver, or frameloop control)");
    await js(b, "scrollTo(0, 0)");
  }

  // Accessible name, and asset weight and compression.
  if (!canvas.label && !canvas.hidden) add("page", "3d", "WARN", "the 3D canvas has no text alternative: add role=\"img\" and an aria-label describing it, or aria-hidden=\"true\" if it is decoration and the page text carries the meaning");
  const assets = [...net.entries()].filter(([, r]) => /\.(glb|gltf|bin|hdr|exr|ktx2|basis|drc|usdz|fbx|obj|splat|ply)(\?|$)/i.test(r.url));
  const total = assets.reduce((s, [, r]) => s + r.bytes, 0), mb = (n) => (n / 1048576).toFixed(1) + " MB";
  if (total > 20 * 1048576) add("page", "3d", "FAIL", `3D assets weigh ${mb(total)}; phones on mobile data will wait or give up (aim under 5 MB)`, assets.map(([, r]) => ({ file: r.url.split("/").pop(), size: mb(r.bytes) })));
  else if (total > 5 * 1048576) add("page", "3d", "WARN", `3D assets weigh ${mb(total)}; aim under 5 MB (Draco or Meshopt for geometry, KTX2 for textures)`, assets.map(([, r]) => ({ file: r.url.split("/").pop(), size: mb(r.bytes) })));
  for (const [id, r] of assets.filter(([, r]) => /\.(glb|gltf)(\?|$)/i.test(r.url))) {
    try {
      const body = await b.send("Network.getResponseBody", { requestId: id });
      const buf = Buffer.from(body.body, body.base64Encoded ? "base64" : "utf8");
      const json = buf.toString("utf8", 0, 4) === "glTF" ? buf.toString("utf8", 20, 20 + buf.readUInt32LE(12)) : buf.toString("utf8");
      const used = (JSON.parse(json).extensionsUsed || []).join(" ");
      const name = r.url.split("/").pop().split("?")[0];
      if (r.bytes > 1048576 && !/KHR_draco_mesh_compression|EXT_meshopt_compression/.test(used)) add("page", "3d", "WARN", `${name} (${mb(r.bytes)}) has uncompressed geometry; compress it with Draco or Meshopt (gltf-transform optimize)`);
      if (r.bytes > 2 * 1048576 && !/KHR_texture_basisu/.test(used) && /"images"/.test(json)) add("page", "3d", "WARN", `${name} embeds uncompressed textures; convert them to KTX2 (gltf-transform etc1s/uastc)`);
    } catch {}
  }
  const big = assets.filter(([, r]) => /\.(hdr|exr)(\?|$)/i.test(r.url) && r.bytes > 2 * 1048576);
  if (big.length) add("page", "3d", "WARN", "large HDR environment maps; use a smaller or compressed environment (1k is usually enough for reflections)", big.map(([, r]) => ({ file: r.url.split("/").pop(), size: mb(r.bytes) })));
  return { clip, canvas };
}

async function check3dFallbacks(b, url, gl, errors) {
  // Pixel ratio on a typical phone (3x): uncapped canvases render 9x the pixels.
  await open(b, url, { width: 390, height: 844, mobile: true, scale: 3, settle: 1200, beforeLoad: RESTORE + GL_PROBE });
  const dpr = await js(b, `(() => { const c = [...document.querySelectorAll("canvas[data-rda-gl]")].sort((a, b) => b.clientWidth * b.clientHeight - a.clientWidth * a.clientHeight)[0];
    return c && c.clientWidth ? +(c.width / c.clientWidth).toFixed(2) : null; })()`);
  if (dpr && dpr > 2.05) add("mobile", "3d", "WARN", `the canvas renders at ${dpr}x pixel density on a 3x phone; cap it at 2 (dpr={[1, 2]} in React Three Fiber, or renderer.setPixelRatio(Math.min(devicePixelRatio, 2)))`);
  else if (dpr) add("mobile", "3d", "PASS", `pixel density capped at ${dpr}x on a 3x phone`);

  // Without WebGL (old devices, blocked GPUs, some privacy settings): does the page still work?
  errors.length = 0;
  await open(b, url, { width: 1440, height: 900, noWebGL: true, settle: 1200, beforeLoad: RESTORE });
  const page = await js(b, `(() => { const h1 = document.querySelector("h1"); const v = h1 && h1.getBoundingClientRect().height > 0 && getComputedStyle(h1).visibility !== "hidden";
    return { h1: !!v, text: document.body.innerText.trim().length }; })()`);
  const view = imageVariety(await screenshot(b));
  const blankView = view.variedShare < 0.01;
  const errNote = errors.length ? ` It also throws ${errors.length} error(s); check for WebGL support before creating the scene.` : "";
  if (!page.h1 && page.text < 40) add("page", "3d", "FAIL", "without WebGL the page shows nothing useful; keep headings and copy in the HTML and show a poster image or a 2D version when WebGL isn't available." + errNote);
  else if (blankView) add("page", "3d", "FAIL", "without WebGL the first screen is empty: the scene's space is left blank. Show a poster image (a still of the scene) there when WebGL isn't available." + errNote);
  else if (errors.length) add("page", "3d", "WARN", `without WebGL the page stays readable but throws ${errors.length} error(s); detect WebGL support before creating the scene`, [...new Set(errors)].slice(0, 4).map((e) => ({ error: e })));
  else add("page", "3d", "PASS", "without WebGL the page still shows its content and throws no errors");
}

// ------------------------------------------------------------------ report

const fails = findings.filter((f) => f.level === "FAIL").length;
const warns = findings.filter((f) => f.level === "WARN").length;
if (asJson) {
  console.log(JSON.stringify({ url: target, screenshots: shots, allowed, fails, warns, findings }, null, 2));
} else {
  console.log(`Audit of ${target}`);
  console.log(`Screenshots: ${shots.join(", ")}\n`);
  for (const f of findings) {
    console.log(`${f.level.padEnd(4)}  ${f.viewport.padEnd(7)}  ${f.check.padEnd(10)}  ${f.summary}`);
    for (const i of f.items) console.log("                               - " + Object.entries(i).map(([k, v]) => `${k}: ${v}`).join("; "));
  }
  console.log(`\n${fails} FAIL, ${warns} WARN. Fix every FAIL; fix or justify every WARN.`);
  console.log(`Then open the screenshots and look: measurements can't judge mood, hierarchy or the signature move.`);
}
process.exit(fails ? 1 : 0);
