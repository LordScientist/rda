# Build and self-check

## Build principles

`DESIGN.md` is the spec. When you're unsure about a choice, check it there rather than improvising.

**Tokens first.** Before writing components, turn DESIGN.md into CSS custom properties (or the project's theme system, such as a Tailwind theme). Every colour, font, size and space in the code should come from a token. Hard-coded one-off values are where a build drifts from its direction.

**A spacing scale.** Use the scale from DESIGN.md (for example 4, 8, 16, 32, 64, 128). Space communicates grouping: related things sit close together, separate sections get much more room. Generous, consistent section spacing is the cheapest way to look designed.

**One focal point per screen.** Each viewport should have one thing that's clearly first. Make it first through size, position and space, not by making everything else grey. If two things compete, shrink one.

**Hierarchy through size and space before colour.** Get the page readable in a single colour first, then add colour where it means something (actions, status, the signature move).

**Contrast that passes.** WCAG AA at minimum: 4.5:1 for body text, 3:1 for large text, icons and input borders. Check the real colour pairs, including text on images and on the accent colour.

**Real content.** Write real headlines and copy from the brief, in plain language from the reader's point of view. Lorem ipsum hides layout problems, and generic marketing copy makes a page feel templated however good the design. Buttons say what they do ("Book a table", not "Submit").

**Restraint outside the signature move.** No decoration without a job. One orchestrated motion moment beats an animation on every section. Don't wrap content in cards by reflex; use a card only when the content really is a separate object.

**Quality floor, every time.** Responsive down to 360px wide, visible keyboard focus, `prefers-reduced-motion` respected, images with `alt` text and set dimensions, semantic headings in order, fonts loaded with `display=swap`.

**Companions.** Use the skills you scouted where they fit: a typography skill while setting type, a critique or polish skill once the page exists. If the project uses a component system (Astryx, shadcn/ui, a house library), theme it from the DESIGN.md tokens instead of fighting it.

## Self-check

The point of the self-check is to catch the gap between what was chosen and what was built before the user does. Be honest about differences; a self-check that always passes is useless.

There are two layers. The audit script measures everything that can be measured, so it works for any model, including one that can't see images. The visual comparison catches what only eyes can judge: the signature move, the mood, the hierarchy.

### The loop

1. **Audit** the running page against DESIGN.md:
   ```bash
   node scripts/audit_page.mjs http://localhost:3000 --design DESIGN.md --out .rda/audit
   ```
   It loads the page at desktop (1440px) and mobile (390px) widths, saves full-page screenshots to `.rda/audit/`, and reports PASS, WARN or FAIL for:

   | Check | FAIL or WARN when |
   |---|---|
   | fonts | a DESIGN.md font didn't load (FAIL), or text uses a font that wasn't loaded as a web font (WARN) |
   | contrast | text is below WCAG AA: 4.5:1, or 3:1 for large text (FAIL); text over images or gradients can't be measured (WARN) |
   | overflow | anything is wider than the screen (FAIL) |
   | measure | body text runs over 85 characters per line, or under 35 on desktop (WARN) |
   | scale | more than 9 font sizes, or a heading smaller than a lower-level one (WARN) |
   | headings | not exactly one h1, or levels skip (WARN) |
   | palette | text or background colours that aren't in DESIGN.md; pure white and black are allowed (WARN) |
   | targets | on mobile, tap targets under 24px (FAIL) or under 44px (WARN); links inside sentences are exempt |
   | images | missing alt text or width/height (WARN) |
   | small text | text under 12px (WARN) |

   Each finding names the element (for example `main > p.lede`) and the measured value, so you can fix it in code without seeing the page.
2. **Fix** every FAIL. Fix every WARN too, or write down why it's deliberate (a WARN for a decorative 11px caption may be fine).
3. **Compare** the screenshots in `.rda/audit/` with the chosen direction board, if you can see images. Work through the checklist below and list the differences that matter, most visible first. For example: "hero is 30% shorter than the board, so the headline wraps to four lines", "accent used on six elements, board uses it only on the main button".
4. **Run the audit again** after fixing. **Stop** at 0 FAIL with every WARN fixed or justified and the visual list empty, or after three rounds. If something still can't be matched, tell the user what and why.

If you can't see images, say so in your report and rely on the audit. Don't claim a visual match you couldn't check.

### Checklist

For the visual comparison, go through this on the screenshots, not from memory (the audit already covers fonts, contrast, overflow, line length, palette and tap targets):

- **Fonts**: the real display and body fonts render (no fallback), at the weights in DESIGN.md.
- **Scale**: heading sizes and the gap between levels match the board. Mobile headings don't wrap into tall towers.
- **Colour**: only palette colours appear, and the accent is used where DESIGN.md allows it.
- **Spacing**: sections share a consistent rhythm, and nothing is cramped against an edge.
- **Hierarchy**: squint at the screenshot. The focal point is still obvious.
- **Contrast**: text is readable on every background, including over images.
- **Line length**: body text stays roughly between 45 and 75 characters per line.
- **Signature move**: present and as strong as on the board. This is what the user chose; diluting it is the commonest failure.
- **Generic tells**: no leftover template habits (identical card grids, gradient washes, an uppercase label above every heading, fade-up animation on every section) unless DESIGN.md asks for them.
- **Mobile**: nothing overflows horizontally, tap targets are at least about 44px, and the layout is designed for mobile rather than just squashed.

If a scouted critique skill ships a checker that can scan the running page, run it too. For example, impeccable's detector checks contrast and text size on the rendered result:

```bash
npx impeccable detect http://localhost:3000
```

### Reporting

Show the user the final desktop and mobile screenshots next to the chosen board, the final audit summary line (for example "0 FAIL, 1 WARN"), what you fixed during the check, and plainly anything that still differs and why.
