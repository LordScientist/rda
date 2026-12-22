---
name: rda
description: Reverse Design Anything. A design-first workflow for visual work - websites, landing pages, portfolios, app screens, restyles, and logos or brand marks. Instead of jumping straight to code, it scouts the skills ecosystem for the best current design skills, gathers references, reverse-engineers what makes good designs work, picks real fonts with proper pairings, shows the user 2-3 visual directions to choose from, and only then builds and checks the result against the chosen direction. Use this skill whenever the user asks to design, build, redesign or restyle anything people will look at - "build me a website", "make a landing page with cool fonts", "make me a logo", "make this look better", "design something like this screenshot" - even if they never say the word "design". Skip it for small, already-specified tweaks such as changing one colour or fixing a margin.
license: MIT
---

# RDA: Reverse Design Anything

Good design is rarely invented from nothing. Designers study work that already succeeds, figure out *why* it succeeds, and design forward from those reasons. RDA makes an agent work the same way: look before you build, reverse-engineer what works, let the user choose a direction, then build to that direction and check the result honestly.

The failure this skill exists to prevent is the agent that hears "build me a website" and immediately writes code with the same default font, the same gradient and the same card grid it uses for every project. The pipeline below is slower to start and much faster to finish, because the user agrees on the direction before any code exists.

Paths such as `references/...` and `scripts/...` are relative to the folder containing this `SKILL.md`.

## Pick the right weight

Match the process to the request:

- **Full pipeline**: a new website or page, a redesign, a new logo or identity. Run every stage below.
- **Light pass**: restyling one section, choosing fonts for an existing site, "make this look better". Skip discovery and research if the project already has a clear direction (an existing `DESIGN.md`, brand files, an established style), then go straight to presenting options for the part being changed.
- **No pipeline**: a precise instruction ("make the button #1A73E8", "add 16px padding"). Just do it.

If the user says to skip ahead ("just build it", "no options, surprise me"), respect that. Say in one line which stages you're skipping, make the choices yourself, and still run the self-check at the end.

## The three checkpoints

Stop and wait for the user at exactly these points. Everything else, proceed on your own judgment.

1. **Before installing anything.** Installing a skill or package changes the user's setup. Say what it is, who publishes it, what it adds, and the install command, then wait for a yes.
2. **When there are no references.** Ask once whether they have sketches, screenshots, brand files, sites they like, or a Figma file. If they have none, say you'll research examples yourself and carry on.
3. **Before building.** The user picks a direction. Nothing gets built before this, because building the wrong direction well is still building the wrong direction.

## Website pipeline

### 1. Scout for the best skills available today

RDA's taste comes from two places: its own principles, and the best specialist skills in the ecosystem *right now*. That ecosystem changes constantly, so don't rely on a fixed list. For each job this brief involves (typography, layout, critique, logos, the stack), scout for current skills and rank them: relevance first, then installs and GitHub stars.

```bash
python3 scripts/scout.py --save .rda/scout.json "typography" "landing page design" "design critique"
```

Use find-skills alongside it when installed, and offer to install it the first time if it isn't, so the agent always has a lookout. Reuse `.rda/scout.json` if it's under 30 days old and covers the same needs. Read `references/companions.md` for how to turn a brief into search queries, choose between candidates, verify them, and what to do when scouting is impossible.

Don't install anything without checkpoint 1. If the user declines, carry on without it. Every stage below works without companions; they make it better, not possible. RDA owns the process and the checkpoints; companions supply craft inside the stages.

### 2. Check for references

Look in the project for anything that shows intent: images or PDFs in folders such as `references/`, `inspiration/`, `design/`, `brand/` or `assets/`; logo files; an existing `DESIGN.md`, `PRODUCT.md`, style guide or Tailwind theme; screenshots the user attached to the conversation. If a Figma connection is available and the user mentions a Figma file, read it (frames, text styles, colour variables, sketches).

Also extract the brief itself: what the thing is, who it's for, the one job the page must do, and any hard constraints (existing brand colours, framework, content). If the brief is thin, fill the gaps with sensible assumptions and state them in one short message; the user can correct them at checkpoint 3, so this isn't a reason to stop.

If there are no references, use checkpoint 2.

### 3. Reverse-design the references

This is the heart of RDA. For each reference (the user's, or ones you find), work out what makes it work, not just what it looks like. Read `references/research.md` for where to find strong examples (Awwwards, Godly, Land-book, Minimal Gallery, Typewolf and others) and the teardown template: type system, grid and spacing, colour logic, the one signature move, and what to borrow versus what to leave behind.

Borrow principles, never identities. A reference teaches you "huge condensed headline over a quiet two-column body". It doesn't license copying another brand's logo, illustrations, copy or exact layout.

### 4. Choose fonts

Typography carries most of a page's personality, so choose it deliberately. Use only real fonts from libraries the user can actually load and license (Google Fonts and Fontshare by default, or fonts the user already owns). Never invent a font name or assume one exists from memory. Check every candidate with `scripts/check_fonts.py` before showing it to the user.

Read `references/typography.md` for the pairing method (a heading font plus a body font, contrasted on purpose), the type scale, line length and leading rules, and the overused defaults to avoid unless the brief asks for them.

### 5. Build 2-3 directions

Each direction is a complete, coherent proposal: fonts, a 4-6 colour palette with hex values, a layout concept, and the one signature move. Make the directions genuinely different (not one idea in three colourways), and make each one traceable to the brief and the references.

Present each direction as an image, a "direction board", with a one-line reason for each. Read `references/directions.md` for how to build boards (render an HTML board to PNG, or lay it out in Figma when connected) and how to present the choice.

### 6. Checkpoint 3: the user picks

Wait. The user may pick one, mix parts ("A's fonts with C's colours"), or reject all three. If they reject all three, ask what felt wrong and make new directions; don't build a compromise nobody chose.

Once they pick, write the chosen direction down as a `DESIGN.md` at the project root (the format is in `references/directions.md`). This makes the choice durable, so later sessions and other agents build to the same spec.

### 7. Build

Implement the chosen direction, with `DESIGN.md` as the source of truth. Read `references/build-and-check.md` for the build principles: tokens first, a spacing scale, a hierarchy with one clear focal point per screen, contrast that passes WCAG AA, real copy, and restraint everywhere except the signature move. Apply the companion skills you scouted where they fit (a typography skill while setting type, a critique skill while polishing).

### 8. Self-check

Don't call the work done until you've looked at it. Screenshot the result at desktop and mobile widths, compare it side by side with the chosen direction board, list every difference that matters, fix them, and screenshot again. `references/build-and-check.md` has the checklist and the loop. Show the user the final screenshots alongside the board, and say plainly anything you couldn't match.

## Logo pipeline

Same spirit, different stages:

0. **Scout** for current logo and SVG skills, as in stage 1 of the website pipeline. A strong dedicated logo skill can supply its own test and export tools; RDA's checkpoints still apply.
1. **Brief.** The name, what the organisation does, who it's for, three words for how it should feel, where the logo will live (favicon, app icon, signage, print), and any colours or symbols that must or must not appear.
2. **References.** Read the user's sketches (files, attachments, Figma), or use checkpoint 2. Reverse-design a few strong marks in the same space for principles, never for shapes to copy.
3. **6-8 SVG concepts.** Spread them across different approaches (wordmark, lettermark, symbol, combination mark, emblem) rather than variations of one idea. Use real fonts for any lettering (check them with `scripts/check_fonts.py`), and convert lettering to outlines in the final files.
4. **Test every concept.** Render each one at 16px and 32px, in solid black on white, in white on a dark background, and in its colour version. A concept that turns to mush at 16px or depends on colour to make sense fails.
5. **Shortlist 3**, presented as a test sheet image, each with a reason it passed and what it says about the brand.
6. **The user picks** (checkpoint 3). Then refine: optical balance, spacing, stroke weights, a simplified small-size variant if needed.
7. **Export** SVG (colour, black, white) and PNG at 16, 32, 64, 128, 256, 512 and 1024px, plus a short usage note.

Full details, the test sheet layout and export steps are in `references/logo.md`.

## Tools, and what to do without them

RDA is meant to run in any agent, so treat every tool as optional and fall back gracefully:

| Need | Preferred | Fallback |
|---|---|---|
| Browse galleries and sites | A browser tool | Web search and page fetch; ask the user for screenshots |
| Read sketches and designs | Figma connection, image attachments | Ask the user to export frames as PNG |
| Find current skills | `scripts/scout.py`, find-skills | `npx skills find <query>`; web search; the snapshot in `references/companions.md` |
| Render boards and screenshots | Headless Chromium or Chrome (Playwright, Puppeteer, or the browser's own `--headless --screenshot`; the binary may be `chromium`, `google-chrome`, `chrome` or `msedge`) | Present HTML files for the user to open; describe what to check |
| Verify fonts | `scripts/check_fonts.py` (needs internet) | Open the font's Google Fonts or Fontshare page in a browser |
| Design critique and slop checks | The best critique skill the scout found | The checklist in `references/build-and-check.md` |

Tell the user once when a missing tool limits a stage (for example "no browser here, so I worked from search results and your screenshots"), then carry on.
