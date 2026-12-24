# Typography

Type sets the voice before anyone reads a word. Most generic-looking pages are generic because of their type: one safe sans-serif, one size jump, default spacing.

## Where fonts come from

Use fonts the user can legally load in production:

- **Google Fonts** (fonts.google.com): nearly 2,000 families under open licences (mostly SIL OFL). Free for commercial use, self-hostable.
- **Fontshare** (fontshare.com, by Indian Type Foundry): a smaller, high-quality catalogue under the ITF Free Font License, free for personal and commercial use.
- **Fonts the user already owns or licenses** (brand fonts, Adobe Fonts, foundry licences). Ask before assuming.

Never put a font in a direction unless `scripts/check_fonts.py` reports it as OK and you have looked at it in a specimen. Font names from memory are often slightly wrong ("Instrument Sans Display" doesn't exist), and a font that doesn't load means the page falls back to a system font and the design quietly collapses.

```bash
python3 scripts/check_fonts.py "Fraunces" "General Sans"
```

The script reports the source, the font's exact name (use that spelling in CSS; it corrects "dm sans" to "DM Sans"), the available weights and whether italics exist. Plan around what actually exists: don't design a 300-weight headline in a family that starts at 400.

## Look at every font before choosing it

A name tells you nothing about how a face feels. Render the candidates on the brief's real words and look:

```bash
node scripts/specimen.mjs "Fraunces" "Hanken Grotesk" --text "Hand-thrown stoneware" --paragraph "<a real paragraph>" --out .rda/fonts
```

The specimen shows each face at display size, every weight, a size ladder, the character set, the letters people confuse (Il1, O0, rn and m), the real italic, and the pair working together as a headline over body text. It checks in the browser that each face really loaded, so the image never shows a fallback. Start from at least eight candidate faces drawn from both libraries and from what the field's leaders use, not from the first names that come to mind; cut to two or three pairs that differ clearly in voice. Compare those pairs this way, and write what you see in `.rda/looks.md` (`references/looking.md`). Choose from the images, not from the names.

If a scouted typography skill is installed, use its rules for setting the text. It may tell the agent not to propose new typefaces unless asked; in RDA, choosing typefaces is part of the job the user asked for.

## Pairing method

A pair is a heading (display) face and a body face. Decide in this order:

1. **Start from the brief's voice.** Pick three adjectives (for example "warm, precise, unhurried") and choose the display face that says them. The display face carries personality; the body face carries reading comfort.
2. **Contrast one thing clearly.** Pair faces that differ in an obvious way: serif against sans, condensed against wide, heavy against light, geometric against humanist. Two faces that are almost the same look like a mistake.
3. **Share something underneath.** Similar x-height, similar proportions, or a shared era keeps the contrast from fighting. Set a heading above a paragraph and look: they should feel like one voice in two registers.
4. **Consider one family.** A superfamily, or a single variable font used at very different sizes and weights, is often the strongest choice. Two faces is the usual maximum; a third (often a monospace for data or code) needs a job.
5. **Check the body face at body size.** Generous x-height, open counters, clear distinction between `Il1` and `O0`, and real italics if the content needs emphasis.

### Examples of the method, not a menu

These show the reasoning, and every font was verified on its library. Don't reuse them by default; a pairing chosen for every project becomes the new cliché.

| Display | Body | Why it works |
|---|---|---|
| Fraunces (Google) | Hanken Grotesk (Google) | A soft, characterful serif over a plain grotesk: warmth up top, quiet reading below. |
| Clash Display (Fontshare) | Satoshi (Fontshare) | A tight display sans with a geometric body: same family of shapes, very different presence. |
| Instrument Serif (Google) | DM Sans (Google) | A narrow, elegant serif (one weight plus italic) against a sturdy sans that covers every other weight. |
| Zodiak (Fontshare) | Switzer (Fontshare) | An editorial serif with a neutral Swiss-style sans; suits long reading. |
| Bricolage Grotesque (Google) | Newsreader (Google) | Inverted roles: an expressive grotesk for headings, a book serif for body text. |

### Defaults to avoid unless the brief asks for them

These aren't bad fonts; they're the ones an agent reaches for without thinking, so they make a page look generated. What counts as overused shifts over time (a font becomes a cliché once every generated page uses it), so treat this as the late-2026 list and notice which faces keep showing up in current galleries and generated work:

- Inter, Roboto, Open Sans, Poppins or Montserrat as the only typeface on a page that should have a personality.
- Playfair Display paired with any sans as the shortcut to "elegant".
- Space Grotesk or a monospace as the shortcut to "techy".
- The system font stack on a marketing page.

If a brand already uses one of these, keep it and get the personality from scale, weight and spacing instead.

## Scale

Pick a ratio and derive every size from it, rather than choosing sizes one by one.

- **Body size**: 16-18px on screens; 18-20px for reading-heavy pages.
- **Ratio**: about 1.2-1.25 for dense interfaces, 1.333 for most sites, 1.5 or more for expressive, editorial pages.
- **Range**: on a marketing page the largest heading is often 4-8x the body size on desktop. Timid jumps (body 16px, heading 24px) flatten the hierarchy.
- **Fluid sizes**: use `clamp()` so large headings shrink gracefully on mobile instead of wrapping into towers.

Use few sizes. Five or six steps (small, body, large body, h3, h2, h1 or display) cover most sites.

## Setting the text

- **Line length**: 45-75 characters for body text. Long lines tire the eye; very short ones break the rhythm. Don't trust `max-width: 65ch` to deliver this: `ch` is the width of the digit zero, which in many fonts is far wider than an average letter, so 65ch can give 100 characters per line. Start around `max-width: 32em` for body text, then measure with `scripts/audit_page.mjs`, which reports real characters per line.
- **Line height**: 1.4-1.6 for body text (more for serifs and long lines), 1.0-1.2 for large headings. Big type with body line-height looks loose and broken.
- **Tracking**: tighten large display type slightly (around -0.01 to -0.03em), leave body text at 0, and add tracking to small uppercase text if you use it at all.
- **Weights**: two or three per page. Hierarchy comes from size and space first, weight second, colour last.
- **Alignment**: left-align body text. Centre only short pieces (a headline, a short call to action). Avoid justified text on the web.
- **Details**: real apostrophes and quotes (’ “ ”), en dashes for ranges, no orphans in headlines where avoidable (`text-wrap: balance` for headings, `text-wrap: pretty` for paragraphs).

## Loading fonts

- Load only the weights and styles you use.
- Use `font-display: swap` (both libraries' CSS links accept `display=swap`).
- Preload the display face if it's above the fold.
- Prefer a variable font when you need more than about three weights of one family.
- For production, consider self-hosting (both libraries allow it) to avoid a third-party request.
- Set a sensible fallback stack with similar metrics so the page doesn't jump when the font arrives.
