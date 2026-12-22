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

### The loop

1. **Screenshot** the built page at desktop (1440px wide) and mobile (390px wide), full page:
   ```bash
   chromium --headless --disable-gpu --hide-scrollbars \
     --window-size=1440,900 --virtual-time-budget=5000 \
     --screenshot=check-desktop.png http://localhost:3000
   ```
   For a full-page capture, set a tall window height or use Playwright's `fullPage: true`.
2. **Compare** the screenshots with the chosen direction board and DESIGN.md, side by side. Look at them; don't reason from the code.
3. **List the differences that matter**, most visible first. For example: "headline renders in a fallback serif, not Zodiak", "hero is 30% shorter than the board, so the headline wraps to four lines", "accent used on six elements, board uses it only on the main button".
4. **Fix them**, then screenshot again.
5. **Stop** when the list contains only deliberate differences, or after three rounds. If something still can't be matched, tell the user what and why.

### Checklist

Go through this on the screenshots, not from memory:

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

Show the user the final desktop and mobile screenshots next to the chosen board, list what you fixed during the check, and state plainly anything that still differs and why.
