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

**Icons from one family.** Use the family, size and stroke DESIGN.md names, beside text at roughly the text's size, with a name on every icon-only button (`references/icons.md`).

**3D to a budget.** If the direction has a 3D scene, build it to the budgets in `references/3d.md`: poster first, the scene loaded after the text, pixel density capped at 2, nothing rendering while idle or off screen, a still scene with reduced motion, and a working page without WebGL.

**Quality floor, every time.** Responsive down to 360px wide, visible keyboard focus, `prefers-reduced-motion` respected, images with `alt` text and set dimensions, semantic headings in order, fonts loaded with `display=swap`.

**The project's own tools.** Install with the package manager the project already uses, which its lockfile names: `pnpm-lock.yaml` means pnpm, `yarn.lock` yarn, `bun.lock` or `bun.lockb` bun, `package-lock.json` npm. Running a different one rewrites `node_modules` under the user's running dev server and can break it, and it leaves a second lockfile behind. With no lockfile, ask. In a separate worktree of the user's repository, use the same manager as their main checkout, because the worktree's lockfile and theirs have to agree.

**Every screen, not just the hero.** In a redesign, work through `.rda/screens.md` (`references/full-pipeline.md`, stage 3). The boards show two or three screens; the user will open all of them. Restyle the shared parts first (buttons, fields, badges, tabs, cards, notices, charts), because that changes every page at once. Then the brand assets and entry screens (logo, favicon, splash, sign-in), which are the first and most-seen things. Then each page, removing the old look's own devices (colour stripes, soft tints, rounded pills, glows) rather than recolouring them.

**Commit what you meant to.** When the user asks for commits in phases, check what each commit holds before making it (`git diff --cached --name-status`); earlier `git rm` or `git add` calls stay staged and slip into the next commit. Each phase should build on its own: check it by checking the commit out into a temporary worktree and running the type-check or build there.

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
   | files | a local page or board asks for a file that doesn't exist, or that sits outside the project (FAIL) |
   | content | the page shows no text, even on a second try (FAIL); nothing else is checked then |
   | fonts | a DESIGN.md font didn't load, after two tries (FAIL), or text uses a font that wasn't loaded as a web font (WARN) |
   | contrast | text is below WCAG AA: 4.5:1, or 3:1 for large text (FAIL); measured against the pixels really behind the letters. Text over photos, gradients or 3D is listed to check by eye (WARN) |
   | overflow | anything is wider than the screen (FAIL) |
   | measure | body text runs over 85 characters per line, or under 35 on desktop (WARN) |
   | scale | more than 9 font sizes, or a heading smaller than a lower-level one (WARN) |
   | headings | not exactly one h1, or levels skip (WARN) |
   | palette | text or background colours that aren't in DESIGN.md; pure white and black are allowed (WARN) |
   | targets | on mobile with touch on, tap targets under 24px (FAIL) or under 44px (WARN); links inside sentences are exempt |
   | images | missing alt text or width/height (WARN) |
   | small text | text under 12px (WARN) |
   | errors | JavaScript errors while loading (WARN) |
   | motion | animation that keeps looping with reduced motion requested (WARN) |
   | icons | icon-only controls without a name (FAIL); mixed families, too many sizes or strokes, mixed outline and fill, icons out of scale with text (WARN) |
   | slop | each generic-design tell (WARN); three or more (FAIL). See `references/anti-slop.md` |
   | 3d | only for WebGL pages: blank scene or no fallback without WebGL (FAIL); draw calls, triangles, idle or off-screen rendering, reduced motion, pixel density, asset weight and compression, text alternative (WARN or FAIL). See `references/3d.md` |

   Each finding names the element (for example `main > p.lede`) and the measured value, so you can fix it in code without seeing the page.
2. **Fix** every FAIL. Fix every WARN too, or write down why it's deliberate (a WARN for a decorative 11px caption may be fine).
3. **Cover every screen.** For a redesign, capture every line of `.rda/screens.md` too, not only the audited page. One command does it: `node scripts/look.mjs --screens .rda/screens.md --base http://localhost:3000 --theme light,dark --sheet --parts 0 --out .rda/after`. Start with the contact sheets, which put each screen's themes and widths on one row, then open the full images for detail. `look.mjs` exits 1 and says how many captures failed when some didn't load, and 2 when none did. Never report a run with SKIP lines as complete.
4. **Look.** Open the screenshots in `.rda/audit/` and compare them with the chosen direction board, writing what you see in `.rda/looks.md` (`references/looking.md`). For scroll-driven pages and 3D, capture frames down the page with `node scripts/look.mjs <url> --frames 8 --out .rda/look` and compare them with the storyboard. Work through the checklist below and list the differences that matter, most visible first. For example: "hero is 30% shorter than the board, so the headline wraps to four lines", "accent used on six elements, board uses it only on the main button".
5. **Run the audit again** after fixing. **Stop** at 0 FAIL with every WARN fixed or justified and the visual list empty, or after three rounds. If something still can't be matched, tell the user what and why.

6. **Send the specialists**, then the final auditor (`references/specialists.md`). They judge what the script can't: whether the flow makes sense, the spacing groups things, the motion helps.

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

Show the user the final desktop and mobile screenshots next to the chosen board, the final audit summary line (for example "0 FAIL, 1 WARN"), the slop result in one line, what you fixed during the check, and plainly anything that still differs and why. If any slop tell remains, ask whether to fix or keep it (`references/anti-slop.md`), then offer the taste-profile entries you noticed (`references/taste.md`).
