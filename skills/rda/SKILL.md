---
name: rda
description: Reverse Design Anything. A design-first workflow for visual work - websites, landing pages, portfolios, app screens, restyles, and logos or brand marks. Instead of jumping straight to code, it scouts hundreds of skills in the open ecosystem and uses the best-rated ones that fit the request, reverse-engineers strong references, picks real fonts with proper pairings, shows the user 2-3 visual directions to choose from, and only then builds, measuring the result with scripted checks. Use this skill whenever the user asks to design, build, redesign or restyle anything people will look at - "build me a website", "make a landing page with cool fonts", "make me a logo", "make this look better", "design something like this screenshot" - even if they never say the word "design". Skip it for small, already-specified tweaks such as changing one colour or fixing a margin.
license: MIT
---

# RDA: Reverse Design Anything

Good design is rarely invented from nothing. Designers study work that already succeeds, work out *why* it succeeds, and design forward from those reasons. RDA makes an agent work the same way, and backs every judgement it can with a script, so the result is strong even when the model running it is not.

The failure RDA prevents: the agent hears "build me a website" and immediately writes code with the same default font, gradient and card grid it uses for every project. The stages below are slower to start and faster to finish, because the user agrees on a direction before any code exists, and every claim about the result is measured.

Paths such as `references/...` and `scripts/...` are relative to the folder containing this `SKILL.md`. Work files go in `.rda/` at the project root.

## How to follow this skill

- Do the stages in order. Each one ends with a file; a stage is done when its file exists and its "done when" is true.
- If `.rda/` already exists, read it first and resume at the first stage whose file is missing.
- Prefer a script's result over your own impression. Scripts measure; impressions drift.
- Keep messages to the user short: what you found, what you need from them, nothing else.

## Pick the right weight

- **Full pipeline**: a new website or page, a redesign, a new logo or identity. Run every stage.
- **Light pass**: restyling one section, choosing fonts, "make this look better". If the project already has a clear direction (`DESIGN.md`, brand files, an established style), skip stages 2-4 and present 2-3 options for the part being changed.
- **No pipeline**: a precise instruction ("make the button #1A73E8"). Just do it.

If the user says to skip ahead ("just build it", "surprise me"), say in one line which stages you're skipping, choose for them, and still run stage 9.

## The three checkpoints

Stop and wait for the user at exactly these points. Everywhere else, proceed.

1. **Before installing anything** (a skill or a package): name it, its publisher, its numbers (installs, stars, audits), what it adds, and the install command. Wait for a yes.
2. **When there are no references**: ask once whether they have sketches, screenshots, brand files, sites they like or a Figma file. If not, say you'll research examples yourself, and continue.
3. **Before building**: the user picks a direction. Building the wrong direction well is still building the wrong direction.

## Website pipeline

### 1. Brief

Write `.rda/brief.md` with these headings, filling gaps with sensible assumptions marked "(assumed)":

```
What: <the thing, in one line>
For: <who uses it>
Job: <the one thing the page must achieve>
Feel: <three adjectives>
Content: <what real content exists, or what you'll write>
Constraints: <brand colours, fonts, framework, deadlines>
```

Tell the user your assumptions in one short message; they can correct them at checkpoint 3, so don't wait here.
**Done when** every heading has an answer.

### 2. Scout skills

Find the best skills in the ecosystem *today* for this exact brief. The ecosystem changes weekly, so never rely on a remembered list.

```bash
python3 scripts/scout.py --brief "<the user's request, in their words>" --save .rda/scout.json
```

The script runs dozens of searches, sees hundreds of skills, reads the most promising ones, and scores each for each need: relevance to the brief first, then installs, GitHub stars, recent updates and security audits. It prints a RECOMMENDED list (at most 4). Add `--need "<word>"` for anything the brief needs that the defaults miss (for example `--need tailwind`). Reuse `.rda/scout.json` instead if it's under 30 days old and for the same brief.

Then, for each recommended skill: open its page and SKILL.md, confirm it really fits this brief, and drop any that don't. Use find-skills too when it's installed; if it isn't, include it in the checkpoint 1 offer. Ask once for all installs (checkpoint 1). Full method, fallbacks and the rules for when skills disagree: `references/companions.md`.
**Done when** `.rda/scout.json` exists and the user has answered the install question (or nothing was worth installing).

### 3. References

Look in the project for intent: images or PDFs in `references/`, `inspiration/`, `design/`, `brand/` or `assets/`; logo files; an existing `DESIGN.md`, `PRODUCT.md`, style guide or theme; screenshots the user attached. If a Figma connection is available and the user mentions a file, read its frames, text styles and colour variables. If there are none, use checkpoint 2.
**Done when** you have the user's references, or their answer that there are none.

### 4. Reverse-design

For 5-8 strong references (the user's, plus ones you find in the galleries in `references/research.md`), write a teardown in `.rda/research.md` using the template there: type, grid and space, colour, hierarchy, signature move, what to borrow, what to leave. End with 3-5 principles, each traced to a reference. Borrow principles, never identities.
**Done when** `.rda/research.md` ends with the principles list.

### 5. Fonts

Choose a display and a body face for each direction from Google Fonts or Fontshare (or fonts the user owns), using the pairing method in `references/typography.md`. Never use a font name from memory without checking it:

```bash
python3 scripts/check_fonts.py "Font One" "Font Two"
```

Use the exact names and weights the script reports.
**Done when** every font you'll show reports `OK`.

### 6. Directions

Make 2-3 genuinely different directions (fonts, a 4-6 colour palette with hex values, layout idea, one signature move, one-line reason). Build each as an HTML board in `.rda/directions/`, as described in `references/directions.md`, then render and check it:

```bash
node scripts/audit_page.mjs .rda/directions/a.html --fonts "Display Font,Body Font" --out .rda/directions/a
```

This saves the board image and proves the fonts loaded and the palette's text passes contrast. Fix any fonts or contrast FAIL before the user sees the board.
**Done when** each board has an image and no fonts or contrast FAIL.

### 7. Checkpoint 3: the user picks

Show the boards with their one-line reasons, then stop. The user may pick one, mix parts, or reject all; if they reject all, ask what felt wrong and make new directions. Then write the chosen direction as `DESIGN.md` at the project root (format in `references/directions.md`).
**Done when** `DESIGN.md` exists and matches what the user chose.

### 8. Build

Build from `DESIGN.md`, following `references/build-and-check.md`: tokens first, a spacing scale, one focal point per screen, WCAG AA contrast, real copy, restraint everywhere except the signature move. Apply the scouted skills where they fit.
**Done when** the page runs locally.

### 9. Self-check

Measure the result against `DESIGN.md`:

```bash
node scripts/audit_page.mjs http://localhost:3000 --design DESIGN.md --out .rda/audit
```

The audit checks fonts, contrast, overflow, line length, type scale, headings, palette, tap targets, images and small text at desktop and mobile sizes, and saves full-page screenshots. Fix every FAIL, fix or justify every WARN, and run it again, up to three rounds. If you can see images, also compare `.rda/audit/*.png` with the chosen board and fix visible differences (the checklist is in `references/build-and-check.md`). If you can't, say so, and rely on the audit.
**Done when** the audit shows 0 FAIL. Report to the user: the screenshots, the final audit summary, and anything you couldn't match.

## Logo pipeline

1. **Brief** in `.rda/brief.md`: the exact name, what the organisation does, for whom, three feeling words, where the logo will live, colours or symbols that must or mustn't appear.
2. **Scout**: `python3 scripts/scout.py --brief "<request>" --kind logo --save .rda/scout.json`. A strong logo skill may bring its own test and export tools; RDA's checkpoints still apply.
3. **References**: the user's sketches (files, attachments, Figma), or checkpoint 2. Reverse-design strong marks for principles, never shapes.
4. **6-8 SVG concepts** across different approaches (wordmark, lettermark, symbol, combination, emblem). Check lettering fonts with `scripts/check_fonts.py`.
5. **Test** every concept at 16px and 32px, black on white, white on dark, and in colour. Cut any that fail at 16px or in one colour.
6. **Shortlist 3** on a test-sheet image, each with why it passed and what it says.
7. **Checkpoint 3**: the user picks. Refine optical balance, spacing and stroke weights; add a small-size variant if needed.
8. **Export** SVG (colour, black, white, text outlined) and transparent PNGs at 16-1024px, plus `USAGE.md`.

Details, test-sheet layout and export commands: `references/logo.md`.

## Tools, and what to do without them

| Need | Preferred | Fallback |
|---|---|---|
| Find current skills | `scripts/scout.py`, find-skills | `npx skills find <query>`; web search; the snapshot in `references/companions.md` |
| Verify fonts | `scripts/check_fonts.py` (Python 3, internet) | The font's Google Fonts or Fontshare page |
| Measure a page | `scripts/audit_page.mjs` (Node 22+, Chrome/Chromium/Edge; set `CHROME_PATH` if not found) | The checklist in `references/build-and-check.md`, applied to screenshots |
| Render boards and screenshots | Headless Chrome/Chromium (`--headless --screenshot`), Playwright or Puppeteer | Give the user the HTML files to open |
| Browse galleries | A browser tool | Web search and page fetch; ask for screenshots |
| Read sketches and designs | Figma connection, image attachments | Ask the user to export frames as PNG |

When a missing tool limits a stage, tell the user once, then carry on.
