# Directions: building, presenting, recording

A direction is a complete, buildable proposal that starts from a moment (`references/spark.md`), not from a layout. The user should be able to look at a board for ten seconds and know whether it's right.

## What a direction contains

- **Name**: two or three words that capture the idea ("Quiet Ledger", "Night Market").
- **Type**: display and body faces (verified with `scripts/check_fonts.py`), with the weights used and a sample of the scale.
- **Palette**: 4 to 6 colours with hex values and roles: background, surface, ink (text), muted text, accent, and optionally a second accent. Check text and accent contrast against the background (WCAG AA: 4.5:1 for body text, 3:1 for large text and UI elements).
- **Layout**: the concept in one sentence, plus a rough wireframe of the hero and one content section.
- **Icons**: the family, size and stroke, chosen to match the type (`references/icons.md`), or "none" if the direction doesn't need them.
- **For 3D directions**: a still of the hero shot, material swatches and a three-to-five-shot camera storyboard (`references/3d.md`).
- **Signature move**: the direction's moment, the thing that happens which people would describe to a friend. An oversized headline or a bold colour can carry it, but isn't one on its own. Spend boldness here and keep everything else calm.
- **Reason**: one line linking the direction to the brief and the references ("Built for trust: a sober serif and plenty of space, borrowing the restraint of Reference 2.").

## Make the directions genuinely different

Three directions should be three different answers, not one answer three times. Vary at least two of: type personality (serif or sans, quiet or loud), colour temperature and contrast, density and layout structure. A useful pattern:

- **A: Clear.** The answer that is easiest to understand and trust, with a moment that makes the clarity itself memorable. Clear isn't plain: if A would suit any similar brief, it isn't done.
- **B: Character.** Leans into the brand's personality: more expressive type, bolder colour.
- **C: Unexpected.** A real stretch the user wouldn't have thought to ask for, still on-brief.

These all grow out of the references. **After them comes "My imagination"**: one extra option, two at most, built on an idea of your own that no reference gave you, and labelled as yours. `references/imagination.md` says how to find it and what it may never do.

If the user has a taste profile (`references/taste.md`), build one direction from it and make at least one step deliberately outside it, and label which is which.

Different means different first screens, not different paint. If two have the headline, the picture and the list in the same places, they are one direction: `node scripts/compare_boards.mjs` says so.

Before presenting, look at each direction and ask: "Is this what I'd produce for any similar brief?" If so, change the part that's generic.

## Making the board

Each board is a single image, roughly 1600x1000px, containing:

1. The direction name and its one-line reason.
2. A type specimen: the display face at headline size on a real headline from the brief, and the body face on a real paragraph, with font names and weights labelled.
3. Palette swatches with hex values and roles.
4. The first screen, using the real fonts, colours and content, **at least two-thirds of the board**, in an element marked `data-first-screen`. It is what the user judges; the rest is notes. The moment works in it when the file is opened live, and two or three small frames show it happening.
5. A row of the real icons at size beside a line of body text, if the direction uses icons.

### Rendering a board

Write each board as a self-contained HTML file in `.rda/directions/` (`a.html`, `b.html`, `c.html`) that loads its fonts from the libraries' CSS links. Then render and check it in one step with the audit script:

```bash
node scripts/audit_page.mjs .rda/directions/a.html --board --fonts "Zodiak,Switzer" --out .rda/directions/a
```

`--board` renders the board once at 1600x1000 and saves it as `.rda/directions/a/board.png`. It skips the checks that only make sense for a real page (overflow, line length, type scale, headings, tap targets) and confirms what you'd otherwise have to judge by eye:

- **fonts**: the named fonts really loaded, so the image doesn't show a fallback. A FAIL here means a wrong font name or URL.
- **contrast**: every piece of text on the board, including the hero mock-up, meets WCAG AA. A FAIL means the palette needs adjusting before the user sees it. Label each swatch in whichever of ink or white passes on it.
- **slop**: the hero mock-up carries no generic tells (`references/anti-slop.md`). Fix any before showing; a direction that fails here is a default, not a direction.

Then open the board image and look at it (`references/looking.md`).

Without Node, render with the browser directly and check the fonts by eye:

```bash
chromium --headless --disable-gpu --hide-scrollbars \
  --window-size=1600,1000 --virtual-time-budget=5000 \
  --screenshot=.rda/directions/a.png .rda/directions/a.html
```

(`--virtual-time-budget` gives web fonts time to load.)

With a Figma connection, you can instead lay the boards out as frames in a Figma file, which suits users who want to tweak them by hand. Without any way to render, give the user the HTML files to open and say so.

### Presenting

Send them through the senior review first (`references/senior-review.md`). Then show all boards together, with a short summary:

> **A: Quiet Ledger.** Zodiak and Switzer on warm paper white with an ink-blue accent. For readers who want to trust you before they buy.
> **B: Night Market.** Clash Display on deep aubergine with a saffron accent. Loud and festive, matching the late-night menu.
> **C: Hand Drawn.** Fraunces at full softness with hand-cut shapes. The most personal, closest to your sketches.
>
> **My imagination: The Reading Lamp.** My own idea, not from any reference. The page starts dim and the part you're reading is lit; the rest waits. What I'm unsure of: people who skim may want it all bright, so there is a switch.
>
> Slop check: no generic tells on any board.
>
> Pick one, mix parts ("A's type with B's colours"), or tell me what's missing.

Then stop. This is checkpoint 3.

## Recording the choice: DESIGN.md

Once the user picks, write the final direction as `DESIGN.md` at the project root, following Google's open DESIGN.md format (github.com/google-labs-code/design.md): YAML tokens at the top, prose rationale below.

```md
---
version: alpha
name: Quiet Ledger
description: Warm, sober and trustworthy; built for readers deciding whether to buy.
colors:
  background: "#F6F3EE"
  surface: "#FFFFFF"
  ink: "#1C2230"
  muted: "#5E6573"
  accent: "#2F4B8F"
typography:
  display:
    fontFamily: Zodiak
    fontWeight: 700
    fontSize: 4.5rem
    lineHeight: 1.05
    letterSpacing: -0.02em
  h2:
    fontFamily: Zodiak
    fontWeight: 600
    fontSize: 2.5rem
    lineHeight: 1.15
  body-md:
    fontFamily: Switzer
    fontWeight: 400
    fontSize: 1.125rem
    lineHeight: 1.6
spacing:
  xs: 4px
  sm: 8px
  md: 16px
  lg: 32px
  xl: 64px
  2xl: 128px
rounded:
  sm: 4px
  md: 8px
---

## Overview
<What this direction is and who it serves, in two or three sentences. Name the
signature move, and the references that shaped it and what was borrowed from each.>

## Colors
<Each colour's role, and where the accent is allowed to appear.>

## Typography
<Faces, sources and licences, the scale ratio, how headings and body behave.>

## Layout
<Grid, max widths, section rhythm, alignment.>

## Components
<Icons: family, size, stroke, where they're allowed. Buttons, links, cards.>

## Do's and Don'ts
<The restraint that protects the signature move: what must stay quiet, and
which tempting defaults this direction rejects. Any slop tell the user chose
to keep, with its reason, plus the matching allow comment described in
references/anti-slop.md.>
```

The format fixes the order of sections: Overview, Colors, Typography, Layout, Elevation & Depth, Shapes, Motion, Voice & Content Strategy, Components, Do's and Don'ts. Leave out the ones you don't need, but keep the rest in that order, or the linter will flag it.

If the DESIGN.md linter is available, validate the file (it also checks contrast):

```bash
npx @google/design.md lint DESIGN.md
```

Keep the chosen board in `.rda/directions/`. The self-check measures against DESIGN.md and compares screenshots with the board.
