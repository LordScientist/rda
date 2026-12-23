# Logo pipeline

A logo is a tool before it's art: it has to work at the size of a browser tab, in one colour, on any background. Test that early, so beautiful concepts that fail in use are cut before the user falls for them.

## 1. Brief

Collect, or propose and confirm in one message:

- The exact name as it should appear, including capitalisation.
- What the organisation does, and for whom.
- Three words for how it should feel.
- Where it will live: favicon, app icon, social avatar, website header, signage, print, merchandise. This decides how much detail it can carry.
- Constraints: existing colours, symbols that must or must not appear, cultural sensitivities, competitors it must not resemble.

## 2. References and sketches

Read the user's sketches first (image files, attachments, Figma frames). A rough sketch is the strongest signal you'll get; respect its idea even if you refine its form. If there are none, use checkpoint 2 and then research (see `research.md`, especially Brand New and Logobook).

Reverse-design a few strong marks in the same field: what kind of mark each is, how it simplifies its idea, how it behaves small. Borrow principles only. A new logo must never resemble an existing brand's mark closely enough to confuse people.

## 3. Concepts: 6 to 8 SVGs

Spread the concepts across different approaches, so the user sees a real range:

- **Wordmark**: the name in distinctive lettering (start from a real, verified font, then customise letterforms).
- **Lettermark or monogram**: initials, for long names or small spaces.
- **Symbol**: an abstract or pictorial mark that can stand alone.
- **Combination mark**: symbol plus wordmark, designed as one unit.
- **Emblem**: the name inside a shape (strong on signage, usually weak at small sizes).

Rules for the SVG files:

- Draw with simple geometry and as few nodes as possible. Clean paths render crisply at every size.
- Use a consistent `viewBox` with breathing room, so concepts compare fairly.
- Use flat fills; no gradients, shadows or effects in the core mark. They can come later as optional variants.
- For lettering, use real fonts while exploring, and convert text to outlined paths in the final files so the logo doesn't depend on an installed font. One way: download the font's `.ttf` (the Google Fonts and Fontshare CSS links list `.ttf` URLs when fetched by a script) and use the fontTools Python library (`fontTools.pens.svgPathPen.SVGPathPen`) to turn each glyph into an SVG path. fontTools is a package, so ask before installing it (checkpoint 1). If a scouted logo skill has its own outlining tool, use that instead.
- Give each concept a short name and a one-line idea ("a bowl drawn as a smile; the business is about comfort food").

Avoid the marks generators reach for first: a glossy orb or gradient ball, a gradient tile with a sparkle, a lightning bolt or rocket for anything fast, a globe or swoosh for anything global, a brain or circuit for anything AI, and initials in a plain circle. They're the logo version of slop (`references/anti-slop.md`). A good mark comes from something specific to this organisation: its name, its craft, its place, its story.

## 4. Test every concept

Build one HTML test sheet that shows every concept in each of these conditions, then capture it:

```bash
node scripts/look.mjs .rda/logo/test-sheet.html --widths 1600 --out .rda/logo
```

| Test | How | Fails if |
|---|---|---|
| Favicon size | Rendered at 16x16 and 32x32px | Details merge, the idea becomes unreadable, or text is illegible |
| One colour | Solid black on white | It relies on colour to make sense |
| Reversed | Solid white on a near-black background | Shapes close up or the mark loses its balance |
| Colour | The intended colours, on white and on a dark background | Colours vibrate, clash or lose contrast on either background |
| Large | Around 512px | Clumsy curves, uneven stroke weights or poor optical balance show up |

Open the image and look at the 16px renders zoomed in: that's where most concepts fail. Note results per concept in `.rda/looks.md` (`references/looking.md`). Cut any concept that fails the one-colour or 16px test, unless it has a small-size variant that passes.

## 5. Shortlist 3

Present a test sheet image showing the three strongest concepts under all five tests. For each, give:

- The concept name and one-line idea.
- Why it passed: what makes it hold up small and in one colour.
- What it says about the brand, tied back to the three feeling words.

Mention briefly which concepts were cut and why; it builds trust in the shortlist.

Then stop for checkpoint 3: the user picks one, or asks for changes.

## 6. Refine

Work on the chosen concept:

- Optical adjustments: round shapes slightly larger than square ones, stroke weights evened by eye, the visual centre (not the mathematical one) aligned.
- Letter spacing in the wordmark, adjusted pair by pair.
- A simplified small-size variant if the full mark loses detail at 16-32px.
- Lockups if needed: horizontal (symbol beside name) and stacked (symbol above name).
- The final colour palette for the logo, with hex values.

Re-run the tests on the refined version.

## 7. Export

Produce a `logo/` folder:

```
logo/
├── svg/
│   ├── logo-color.svg
│   ├── logo-black.svg
│   ├── logo-white.svg
│   └── (lockup and small-size variants, if any)
├── png/
│   ├── logo-color-16.png ... logo-color-1024.png   (16, 32, 64, 128, 256, 512, 1024)
│   ├── logo-black-*.png
│   └── logo-white-*.png
├── favicon.svg
└── USAGE.md
```

- SVGs: text converted to paths, no hidden layers, no embedded raster images, tidy markup.
- PNGs: transparent background, rendered from the SVG. With headless Chromium, put the SVG in an HTML page with a transparent body, set the window to the target size and add `--default-background-color=00000000` to the screenshot command. Any SVG rasteriser works too (`rsvg-convert`, `resvg`, Inkscape, ImageMagick).
- `USAGE.md`: colours with hex values, minimum size, clear space around the mark, and which version to use on light and dark backgrounds.

For a full app icon set (Windows .ico, macOS .icns, web favicons), use a dedicated icon skill if one is installed, starting from the final SVG.
