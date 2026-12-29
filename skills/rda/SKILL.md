---
name: rda
description: Reverse Design Anything. A design-first workflow for visual work - websites, landing pages, portfolios, immersive 3D and WebGL sites, app screens, restyles, and logos. Instead of jumping to code, it scouts the open skills ecosystem for the best current skills, studies the leaders of the project's niche and award-winning work, picks real fonts and icons after rendering and looking at them, shows 2-3 visual directions to choose from plus an original idea of its own, then builds and checks the result with screenshots, scripted audits and specialist reviewers, including a gate against generic AI-looking design. Use it whenever the user asks to design, build, redesign or restyle anything people will look at - "build me a website", "make a landing page with cool fonts", "make a 3D site", "make me a logo", "make this look better", "design something like this screenshot", "audit my design" - even if they never say "design". Skip it for small, already-specified tweaks such as changing one colour.
license: MIT
---

# RDA: Reverse Design Anything

Good design is rarely invented from nothing. Designers study work that already succeeds, work out *why* it succeeds, and design forward from those reasons. RDA makes an agent work the same way: it scouts for the best current skills, learns from real references, looks at everything it judges, and backs every judgement it can with a script, so the result is strong even when the model running it is not.

The failure RDA prevents: the agent hears "build me a website" and immediately writes code with the same default font, purple gradient and card grid it uses for every project. The stages below are slower to start and faster to finish, because the user agrees on a direction before any code exists, and every claim about the result is seen or measured.

Paths such as `references/...` and `scripts/...` are relative to the folder containing this `SKILL.md`. Work files go in `.rda/` at the project root. The scripts need Python 3, Node 22+ and Chrome, Chromium or Edge.

## The rules that apply everywhere

1. **Do the stages in order.** Each ends with a file and a "done when" test. If `.rda/` exists, read it and resume at the first unfinished stage.
2. **Look, don't assume.** Never judge or describe anything visual (a font, a reference, an icon, a board, a page, a scene) without a current image of it. Render it with the scripts, open the image, and write what you see in `.rda/looks.md`. If you can't view images, say so, rely on measurements, and ask the user to look. Details: `references/looking.md`.
3. **Measure before claiming.** Prefer a script's result over your impression: the scout for skills, `check_fonts.py` for fonts, the audit for pages.
4. **No slop.** Make every visible choice for a reason from this brief. **Four things are taboo everywhere**, in your own ideas too: gradients (or gradient lines) on cards, coloured stripes on card edges, em dashes in the text, and generic icons (`references/senior-review.md`). Fonts and icons are chosen from many. The audit's slop gate flags generic tells; the user decides what stays. `references/anti-slop.md`.
5. **Not broken isn't good.** The checks only catch mistakes. Every direction also needs a moment: something that happens which people would describe to a friend. Aim for it from the brief onwards (`references/spark.md`).
6. **Never skip quietly.** When a stage can't be finished (sites didn't load, the scout was thin, no reviewer was sent), say so in the next message, before the user judges the result.
7. **Keep messages short**: what you found, what you need from the user, nothing else.

## Pick the right weight

- **Full pipeline**: a new website or page, a 3D site, a redesign, a new logo or identity. Run every stage. When the user asks for a whole product to look better ("make it look nice", "polished", "sleek", "modern"), that's a redesign, even if it already has a style: the current look becomes one option among the directions, not the answer. The result must transform it (`references/niche.md`, step 5).
- **Light pass**: one part of a page (a section, the fonts, a component) in a project whose direction the user is happy with (`DESIGN.md`, brand files, an established style). Skip stages 2-4 and present 2-3 options for that part, plus one from your imagination. Still look (capture the current screens first, with `--storage` if they sit behind a sign-in), and still run the audit. If unsure whether the user is happy with the current direction, ask in one line.
- **Audit only**: the user wants existing work reviewed, not changed. Write a short brief from the product itself, capture every screen, run the script audit, then the specialists (`references/specialists.md`, steps 1 to 3). Report what's good and what needs fixing, most important first, and ask what to fix.
- **No pipeline**: a precise instruction ("make the button #1A73E8"). Just do it, once you know which thing on the screen it means (see "Feedback" below).

If the user says to skip ahead ("just build it", "surprise me"), say in one line which stages you're skipping, choose for them, and still run stage 9.

## The three checkpoints

Stop and wait for the user only here, and only when the point applies: with nothing to install, or with references already in hand, there is nothing to stop for. Everywhere else, proceed.

1. **Before installing anything** (a skill, a plugin or a package): name it, its publisher, its numbers (installs, stars, audits), what it adds, and the install command. Wait for a yes. RDA also uses reviewers that didn't make the work (stages 6 and 9). If your setup starts subagents only when the user asks, ask for both in this one message, even when there is nothing to install.
2. **When there are no references**: ask once whether they have sketches, screenshots, brand files, sites they like or a Figma file. If not, say you'll research examples yourself, and continue.
3. **Before building**: the user picks a direction. Building the wrong direction well is still building the wrong direction.

**Feedback** is the one other reason to stop. When a comment could mean more than one thing on the screen ("remove the lines"), point at the candidates in a picture and ask which, before changing anything (`references/looking.md`, "Which one did they mean?"). When only one thing fits, just change it.

## Website pipeline

### 1. Brief

Write `.rda/brief.md`, filling gaps with sensible assumptions marked "(assumed)":

```
What: <the thing, in one line>
For: <who uses it>
Job: <the one thing the page must achieve>
Feel: <three concrete words; not clean, modern, sleek, minimal or premium>
Ambition: <quiet tool / confident / showpiece (references/spark.md)>
They light up at: <their own best work, what they've praised or saved>
They turned down: <what they've called boring, generic or not them>
World: <the place or material this belongs near, e.g. "clay, glaze and kilns">
Content: <what real content exists, or what you'll write>
Constraints: <brand colours, fonts, framework, deadlines>
3D: <yes / no / show one direction with it, and why (references/3d.md)>
```

Read `references/spark.md` now: it says how to set the ambition and find out what moves this user. "Official" or "professional" sets the tone, not a limit on how good it may look, and you don't rule out 3D, film or motion for them.

If a taste profile exists (`.rda/taste.md` or `~/.rda/taste.md`), read it and say in one line that you're using it (`references/taste.md`). Tell the user your assumptions in one short message; don't wait here.
**Done when** every heading has an answer.

### 2. Scout skills and plugins

Find the best skills and plugins *today* for this exact brief. Never rely on a remembered list.

```bash
python3 scripts/scout.py --brief "<the user's request, in their words>" --save .rda/scout.json
```

The scout searches two places: skills.sh for skills, and awesomeclaudeplugins.com for Claude Code plugins, which it lists apart. It runs dozens of searches (paced to skills.sh's limit of 30 a minute, so allow it a few minutes; start it in the background and carry on with references), reads the trending list, learns new vocabulary from the best results and searches it, then scores each skill for each need: relevance to the brief first, then installs, stars, updates, growth and security audits. It detects 3D briefs, always saves a slot for a good anti-slop skill, and lists NEW AND RISING skills separately. Each pick is marked as chosen for this project or as a usual pick that suits most projects; the usual ones take at most half the places when better-fitting skills exist. If it warns of THIN EVIDENCE (exit 4), run it again before trusting it, and tell the user if it stays thin. Describe what the product is and does in the brief ("offline", "checkout", "tracks progress"), because that's what brings in the skills made for it, and add `--need "<word>"` for anything the defaults miss. Reuse `.rda/scout.json` if it's under 30 days old and for the same brief.

For each recommended skill and plugin, open its page and its own instructions and confirm it fits; drop any that don't. For a plugin, read its hooks and servers too: they run on the user's machine. Keep `.rda/skills.md` with one line each: opened, what it's for and which stage will use it, or why it was dropped. A list nobody opened is the same as no scouting. Offer find-skills if it isn't installed. Ask once for all installs (checkpoint 1). Method, fallbacks and the conflict order: `references/companions.md`.
**Done when** `.rda/scout.json` exists and isn't thin, every pick has its line in `.rda/skills.md`, and the user has answered the install question (or nothing was worth installing).

### 3. References

Look in the project for intent: images or PDFs in `references/`, `inspiration/`, `design/`, `brand/` or `assets/`; logo files; an existing `DESIGN.md`, style guide or theme; screenshots the user attached. If a Figma connection is available and the user mentions a file, read its frames, text styles and colour variables. If there are none, use checkpoint 2.

For a redesign or restyle of something that already exists, take a screen inventory before anything else: every route and page, every dialog and drawer, the entry screens (splash, sign-in, sign-up, onboarding), the empty, loading and error states, the brand assets (logo, favicon, app icon, wordmark images), and the shared parts every page uses (buttons, fields, badges, tabs, toasts, charts). Find routes in the code (the router, the navigation list) rather than by clicking around. Write them in `.rda/screens.md`, one line each, starting with the route (`- [ ] /courses Course list`; use a real example for a route with a placeholder), and capture every one as it is now with `node scripts/look.mjs --screens .rda/screens.md --base <url> --theme light,dark --sheet --parts 0 --out .rda/before` (add `--storage` for screens behind a sign-in). It lists the lines a URL alone can't reach, such as dialogs and states: capture those yourself. This is the list the build has to cover.

Then name the project's niche and find its leaders: the best shipped products in the same field, judged by design awards, store editorial and real use (`references/niche.md`). Write `.rda/niche.md`.
**Done when** you have the user's references (or their answer that there are none), `.rda/niche.md` names the niche, its neighbours and four to six leaders, and, for a redesign, `.rda/screens.md` lists every screen with a current capture.

### 4. Reverse-design

Search at least three designer galleries of two kinds, one of them showing real app screens when the product is an app, and list every source you opened or skipped, with the reason (`references/research.md`, "Where I looked"). Then pick 7-10 strong references in three groups: the user's own, three or four niche leaders, and three or four award winners (from 3D galleries for 3D briefs), chosen for what the niche lacks. Capture every one and look at it:

```bash
node scripts/look.mjs <url> <url> ... --out .rda/refs          # add --frames 6 for scroll or 3D sites
```

At least three must be expressive work you have seen moving, not thumbnails; if sites won't load, use a browser tool or choose others (`references/spark.md`, step 3).

Write a teardown of each in `.rda/research.md` using the template there (type, grid, colour, hierarchy, imagery, icons, motion, signature move, feel, borrow, leave). End with 3-5 principles, each traced to a reference. Then fill in the reference matrix in `.rda/niche.md`: structure from the niche, expression from the award winners and the user's world. Borrow principles, never identities.
**Done when** every reference has an image and a teardown, three expressive ones were seen moving, "Where I looked" names three or more galleries that were really opened, `.rda/research.md` ends with the principles, and the matrix in `.rda/niche.md` is filled in.

### 5. Fonts and icons

Choose a display and a body face for each direction from Google Fonts or Fontshare (or fonts the user owns), using the pairing method in `references/typography.md`. Verify, then render and look:

```bash
python3 scripts/check_fonts.py "Font One" "Font Two"
node scripts/specimen.mjs "Font One" "Font Two" --text "<a real headline>" --out .rda/fonts
```

Use the exact names and weights reported. Choose from the specimen images, not the names. If the directions use icons, compare many families on the icons this project needs, and choose a different one per direction to match its type (`references/icons.md`):

```bash
node scripts/icons.mjs home,house search calendar "<the project's own subjects>" --text "<a real label>" --out .rda/icons
```

**Don't pick shallowly.** The first font or icon set that comes to mind is the one every generated page uses. Look at eight or more fonts and two sheets of icon families before you shortlist, and say in one line why each choice beat the runners-up. When nothing fits, combine or adapt open icons to match the family; don't settle.
**Done when** every font reports `OK`, every specimen shows `OK` loading, the shortlist says what was considered and why it lost, and each image has an entry in `.rda/looks.md`.

### 6. Directions

**Start each direction from its moment, not its layout** (`references/spark.md`, step 4), and write them in `.rda/directions/moments.md`. Then make 2-3 genuinely different directions: fonts, a 4-6 colour palette with hex values, icon family, layout idea, one signature move, one-line reason. A 3D direction adds a hero still, materials and a camera storyboard (`references/3d.md`). A direction with photos or art says where they sit and how they're treated, with real candidate images found on Pinterest first (`references/imagery.md`). If there's a taste profile, build one direction from it and make at least one step outside it. Build each as an HTML board in `.rda/directions/` (`references/directions.md`), then render and check it:

```bash
node scripts/audit_page.mjs .rda/directions/a.html --board --fonts "Display Font,Body Font" --out .rda/directions/a
```

Finish the first screen and the moment, and nothing else: no inner pages before the user has picked.

**Then add your own: "My imagination".** Close the references, think freely, and build one extra board on an idea of yours that nobody asked for (two at most, and the second only if it's just as strong). Write at least twelve ideas first, then keep only what serves the brief's job, agrees with everything the user said, keeps the product's rules and works for everyone. It may break habits; it may not break any of those. Label the board as your idea and say what you're unsure of. How: `references/imagination.md`.

Each direction, except your imagination, cites at least one niche leader and one award winner for what it borrows. Fix any fonts, contrast or slop FAIL. Open each board image and look: "Would I have made this for any similar brief?" Change whatever is generic. For a redesign, put each board beside the current product and the best niche leader and run the transformation check in `references/niche.md`.

Then check that they're really different, and look at the sheet it saves:

```bash
node scripts/compare_boards.mjs .rda/directions/a.html .rda/directions/b.html .rda/directions/c.html .rda/directions/imagination.html
```

Boards marked ALIKE are one layout in other colours: change one or drop it. Then run the swap, remove and friend tests in `references/spark.md`, step 5.

**Before the user sees any of it, send the senior review** (`references/senior-review.md`): one new subagent, acting as a senior design engineer, who made none of the boards. It criticises every one, your imagination most of all, looks for taboos and for anything the user has said they dislike, and marks each board show, fix first or drop. Fix what it finds, let it check once more, and only then show the boards.
**Done when** there are two or three directions and at least one "My imagination" board (or a plain note that no idea passed), each has a moment that passes the four tests, no two are ALIKE, each board has an image, no fonts, contrast or slop FAIL, an entry in `.rda/looks.md`, and a "show" from the senior review.

### 7. Checkpoint 3: the user picks

Show the boards with their one-line reasons and a one-line slop result, "My imagination" last and labelled, then stop. The user may pick one, mix parts, or reject all; if they reject all, don't adjust the boards: go back to `references/spark.md`, step 7, and start from a new moment. Then write the chosen direction as `DESIGN.md` at the project root (format in `references/directions.md`), including icons, and any slop tell the user chose to keep.
**Done when** `DESIGN.md` exists and matches what the user chose.

### 8. Build

Build from `DESIGN.md`, following `references/build-and-check.md`. Before installing anything, find the project's package manager from its lockfile and use only that one. For a redesign, the boards show a few hero screens but the job is every screen in `.rda/screens.md`: restyle the shared parts first, then the brand assets and entry screens, then each page in turn, and tick each line as it's done. Then: tokens first, a spacing scale, one focal point per screen, WCAG AA contrast, real copy, one icon family, restraint everywhere except the signature move. Build 3D scenes to the budgets in `references/3d.md`. Apply the scouted skills where they fit.
**Done when** the page runs locally.

### 9. Self-check

Measure the result, then look at it:

```bash
node scripts/audit_page.mjs http://localhost:3000 --design DESIGN.md --out .rda/audit
node scripts/look.mjs http://localhost:3000 --frames 8 --out .rda/look      # scroll-driven pages and 3D
```

The audit checks fonts, contrast, overflow, line length, type scale, headings, palette, tap targets, images, small text, script errors, reduced motion, icons and slop at desktop and mobile sizes, and, for WebGL pages, the 3D scene's rendering, budgets, fallbacks and assets. Fix every FAIL; fix or justify every WARN; run it again, up to three rounds. Open the screenshots and frames, compare them with the chosen board, and log what you see.
For a redesign, capture every screen in `.rda/screens.md` after the build, at desktop and phone width and in each theme (the stage 3 command, with `--out .rda/after`), and look at all of them, not only the screens on the board. The commonest way a redesign fails is a new hero page beside a dozen pages that only changed colour.

**Then send the specialists** (`references/specialists.md`). Once the script audit shows 0 FAIL, send three to five subagents, each with one subject: UX, type and spacing, motion, colour and icons, access, direction. Each studies its subject first, writes a card of 8 to 12 rules with their sources, and only then reviews the captures: what's good, what needs fixing, and how. They edit nothing. Check and fix their important findings, then send one new auditor to check the finished work against every rule on every card. Without subagents, do the same alone, one subject at a time. For a light pass, one or two are enough.
**Done when** the audit shows 0 FAIL, every screenshot has a looks entry, the final audit has no important rule unmet (or the user knows which and why), and, for a redesign, every line in `.rda/screens.md` is ticked with an after-capture. Report to the user: the screenshots, the audit summary, the slop result, how many of the specialists' rules are met, and anything you couldn't match. If a slop tell remains, ask: fix or keep?

### 10. Close: what you learned about their taste

If the project showed clear preferences (something the user said, or the same choice twice), propose up to three taste-profile entries with the evidence, and write only the ones the user approves (`references/taste.md`). Never write the profile without asking.
**Done when** the user has answered, or there was nothing worth proposing.

## Logo pipeline

1. **Brief** in `.rda/brief.md`: the exact name, what the organisation does, for whom, three feeling words, where the logo will live, colours or symbols that must or mustn't appear. Read the taste profile if there is one.
2. **Scout**: `python3 scripts/scout.py --brief "<request>" --kind logo --save .rda/scout.json`. A strong logo skill may bring its own test and export tools; RDA's checkpoints still apply.
3. **References**: the user's sketches (files, attachments, Figma), or checkpoint 2. Capture marks with `scripts/look.mjs` and reverse-design them for principles, never shapes.
4. **6-8 SVG concepts** across different approaches (wordmark, lettermark, symbol, combination, emblem), avoiding the stock marks listed in `references/logo.md`. Check and render lettering fonts with `scripts/check_fonts.py` and `scripts/specimen.mjs`.
5. **Test** every concept on one sheet at 16px and 32px, black on white, white on dark, and in colour; capture it with `scripts/look.mjs` and look. Cut any that fail at 16px or in one colour.
6. **Shortlist 3** on a test-sheet image, plus one mark from your imagination (`references/imagination.md`), each with why it passed and what it says.
7. **Checkpoint 3**: the user picks. Refine optical balance, spacing and stroke weights; add a small-size variant if needed.
8. **Export** SVG (colour, black, white, text outlined) and transparent PNGs at 16-1024px, plus `USAGE.md`. Then offer taste-profile entries as in stage 10.

Details, test-sheet layout and export commands: `references/logo.md`.

## 3D websites

A 3D site runs the website pipeline with these additions, all detailed in `references/3d.md`:

- **Brief**: write down why 3D earns its place. If a photo, illustration or video would do the job, offer that too.
- **Scout**: the scout detects 3D briefs and adds needs for Three.js and React Three Fiber, 3D performance, shaders and scroll storytelling.
- **References**: use the 3D galleries, and capture them with `--frames` to see the camera move.
- **Directions**: write a world bible (setting, materials, light, palette, camera shot list, the one moment) in `.rda/3d.md`. Each 3D board shows a hero still, materials and a storyboard.
- **Build**: keep to the budgets for draw calls, triangles, download size, pixel density and idle rendering. Show a poster first, keep all text in HTML, stop motion when reduced motion is requested, and provide a page that works without WebGL.
- **Self-check**: the audit measures the scene. Look at the `look.mjs` frames shot by shot against the storyboard.

## Tools, and what to do without them

| Need | Preferred | Fallback |
|---|---|---|
| Find current skills and plugins | `scripts/scout.py` (vocabulary in `scripts/scout_needs.json`), find-skills | `npx skills find <query>`; the search box on awesomeclaudeplugins.com; web search; the snapshot in `references/companions.md` |
| Verify fonts | `scripts/check_fonts.py` (Python 3, internet) | The font's Google Fonts or Fontshare page |
| See fonts | `scripts/specimen.mjs` | Each font's specimen page on its library, captured with a browser tool |
| See pages, references, boards, sheets | `scripts/look.mjs` (Node 22+, Chrome/Chromium/Edge; set `CHROME_PATH` if not found) | A browser tool (Playwright, Chrome DevTools); ask the user for screenshots |
| Tell whether options are really different | `scripts/compare_boards.mjs` | Small grey copies of the first screens, side by side |
| Measure a page or board | `scripts/audit_page.mjs` | The checklist in `references/build-and-check.md`, applied to screenshots |
| Review by subject | Subagents, one per specialist (`references/specialists.md`) | The same reviews done one after another by the lead agent |
| Browse galleries | A browser tool | Web search and page fetch; ask for screenshots |
| Find photos and art | Pinterest in a browser tool, the user's own boards and inspiration folder (`references/imagery.md`) | Museum open-access collections and Unsplash; ask the user to save pins they choose |
| Read sketches and designs | Figma connection, image attachments | Ask the user to export frames as PNG |

When a missing tool limits a stage, tell the user once, then carry on.

## Work files in `.rda/`

`brief.md`, `scout.json`, `skills.md` (each found skill or plugin: opened, used where, or dropped and why), `niche.md` (the niche, its leaders and the reference matrix), `screens.md` (redesigns: every screen, ticked as it's rebuilt), `refs/` and `research.md`, `fonts/`, `icons/`, `directions/`, `imagination.md` (your own ideas, and why each was kept or dropped), `directions/moments.md` (the moment behind each direction), `directions/review.md` (the senior review), `3d.md` (3D only), `audit/` (script results, the specialists' `cards/` and reports, `decisions.md`, `final.md`), `look/`, `looks.md` (every image you judged, and what you saw), `notes.md` (observations for the taste profile) and `taste.md` (only what the user approved).
