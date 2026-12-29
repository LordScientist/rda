# Looking

Design is judged with the eyes. A model that calls a font "elegant" from its name, or says a page "matches the board" without comparing them, is guessing, and guesses are where generic results come from. In RDA, every visual judgement is made from a fresh image, and every look is written down.

## The rule

**No visual claim without a current image of the thing.** Render it, open the image, then judge. This applies at every stage:

| Judging | Render with | Then look at |
|---|---|---|
| A reference site | `node scripts/look.mjs <url> --out .rda/refs` (`--frames 6` for scroll and 3D sites) | `.rda/refs/*.png` |
| Fonts and pairings | `node scripts/specimen.mjs "Display" "Body" --text "<real headline>" --out .rda/fonts` | `.rda/fonts/*.png` |
| Icon families | `node scripts/icons.mjs home,house search calendar --text "<a real label>" --out .rda/icons` | `.rda/icons/*.png` |
| Direction boards | `node scripts/audit_page.mjs .rda/directions/a.html --board --fonts "..." --out .rda/directions/a` | `.rda/directions/a/board.png` |
| The built page | `node scripts/audit_page.mjs <url> --design DESIGN.md --out .rda/audit` | `.rda/audit/*.png` |
| Scroll stories and 3D | `node scripts/look.mjs <url> --frames 8 --out .rda/look` | `.rda/look/*-frame*.png` |
| A site that waits behind an entrance ("Enter", a loading screen with a button) | `node scripts/look.mjs <url> --enter "View site" --frames 8 --out .rda/refs` | the frames; without `--enter` you'd be judging the door |
| App screens behind a sign-in | `node scripts/look.mjs <url> --storage .rda/state.json --out .rda/look` (the audit takes `--storage` too) | `.rda/look/*.png` |
| Every screen of an app | `node scripts/look.mjs --screens .rda/screens.md --base <url> --theme light,dark --sheet --parts 0 --out .rda/after` | `contact-sheet-*.png` first, then the full images |
| What a comment points at | `node scripts/look.mjs <url> --point "<selector>" --point "<selector>" --out .rda/which` | `.rda/which/*-point*.png` |
| Logos | the test sheet (`references/logo.md`) | the rendered sheet |

When a script prints `BLOCKED`, the site refuses automated visits. Never try to get around the check: open the site in a browser tool the user can see, or ask them for a screenshot.

Open each image with your image-reading tool. If a browser tool is available (Playwright, Chrome DevTools or a built-in browser), use it as well to see states a still image can't show: hover, focus, open menus, the scene moving as you scroll.

## The looks log

Write one entry in `.rda/looks.md` for every image you judge. Entries are short and concrete:

```md
- .rda/fonts/fraunces+hanken-grotesk.png: Fraunces at 104px is soft and warm, with
  ball terminals; it says "handmade" more than "precise". Hanken at 17px is even and
  open; numerals clear. Pair reads as one voice. Keep for direction A.
- .rda/audit/mobile.png: headline wraps to five lines at 390px and pushes the
  button below the fold. Reduce clamp() minimum to 2.5rem.
```

Name what you actually see (sizes, shapes, colours, what draws the eye first) before saying what it means. "Looks good" is not an entry. The log is evidence: the user can read it, and a stage isn't done while its images have no entry.

## How to look

For any page, board or specimen:

1. **First glance.** What do you see first, second, third? Is that the order the brief needs?
2. **Squint.** Blur your attention: does the hierarchy hold, and does one thing lead?
3. **Type.** The texture of the text block, the rhythm of lines, the contrast between heading and body.
4. **Colour.** Where the accent appears and how much of it; whether the palette feels like the brief's world.
5. **Space.** Consistent rhythm between sections; nothing cramped against an edge; grouping you can see.
6. **Details.** Alignment, icon consistency, image edges, the quality of small things.
7. **Feel.** Three words for what it's like. Do they match the brief's three feeling words?
8. **Against intent.** Put the build next to the chosen board and list every difference.

## Which one did they mean?

People describe what they see, not what it's called in the code. "The gradient lines" can be a sheen on a card, or a row of flat coloured stripes that merely looks like one. Change the wrong thing and the user loses something they liked, keeps what they didn't, and has to explain it twice. So, before acting on a comment about something on the screen:

1. **Look at a current capture of the screen they mean**, in the theme and size they use. If they sent a screenshot, start from that.
2. **List everything the words could fit**, going by appearance. Search the picture, not the code: the name you'd use for it may not be the one they used.
3. **Only one thing fits?** Change it, and don't ask. Name it in your reply ("I removed the stripes on the day strip"), so a wrong guess is caught at once.
4. **Two or more?** Outline and number them, open the picture to check each mark is on the right thing, then send it with one short question:

   ```bash
   node scripts/look.mjs <url> --widths 1440 --point ".card .sheen" --point ".day-strip .stripe" --out .rda/which
   ```

   > Which lines did you mean: **1**, the sheen on the card, or **2**, the coloured stripes on the day strip? Or both?

   Put your best guess first, describe each in the user's kind of words (never the selector), and offer "both" when that makes sense. Change nothing until they answer.
5. **Afterwards, show the same spot again**, and check that the other candidates haven't changed.

Candidates close together share one picture; those far apart get one each. `--point` takes any CSS selector and outlines every match; it works with `--storage` and `--theme`. If it reports `Not found or not visible`, fix the selector rather than leaving that candidate out. If you can't ask (nobody is there to answer), change only the likeliest one, and say what else it could have been.

This covers *where*. When the place is clear but the wish isn't ("make it pop"), show two or three options for that part instead (the light pass in `SKILL.md`).

## Without vision

Some models can't see images. That doesn't excuse guessing:

- Say so plainly, once: "I can't view images, so I've checked this by measurement."
- Rely on what scripts measure: the audit, the specimen's loading check, `look.mjs`'s blank-page warning.
- Read the DOM and computed styles with a browser tool to describe layout, sizes and colours factually.
- At each checkpoint, give the user the image paths and ask them to look; their eyes are the check.
- Never write "looks great", "elegant" or "matches the board" about something you haven't seen.

## Screens behind a sign-in

Apps keep their signed-in state in the browser. Save it once as `.rda/state.json`: `{ "origin": "http://localhost:5173", "localStorage": { ... }, "sessionStorage": { ... } }`. Get it by signing in with a test profile in a browser tool and copying `localStorage` and `sessionStorage`, or by scripting the sign-in with `scripts/lib/browser.mjs`. Use test accounts and demo data only, never a real password. Then pass `--storage .rda/state.json` to `look.mjs` and `audit_page.mjs`. The state is restored before the page runs, on that origin only; state saved on one localhost port works on every other. If a one-time dialog (a welcome, a rank-up, a cookie notice) covers the screen, set the flag that dismisses it in the saved state.

**Light and dark.** `--theme light,dark` sets the system preference, which is enough for an app that follows it. An app that saves its own theme ignores that, so put its setting in the same file: `"themes": { "dark": { "localStorage": { "theme": "dark" } }, "light": { "localStorage": { "theme": "light" } } }`. If `look.mjs` reports that light and dark look the same, that section is missing or wrong, or the page has only one theme.
