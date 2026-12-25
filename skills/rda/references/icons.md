# Icons

Icons are small, but they're everywhere, and generated pages give themselves away through them: an emoji in every heading, a random icon above every feature, three icon families on one page, a 40px icon next to 16px text. This guide draws on the published icon guidance of Material Design 3, Apple's Human Interface Guidelines and Lucide's design and accessibility guides.

## 1. Decide whether to use icons at all

Icons help people scan and recognise things they meet often: navigation, common actions (search, close, menu, share), status. They don't replace words; text is understood more reliably than any symbol. Many of the best editorial and portfolio sites use almost none.

Don't add an icon just because a slot exists. A list of features does not need an icon per item, and three equal cards each topped with an icon in a tinted square is one of the most recognisable generated layouts. If an icon wouldn't help someone find or recognise something faster, leave it out.

## 2. Choose one family, chosen for the type

Use one icon family per project. Pick it the way you pick a body face: by how it sits next to the text. There are over a hundred good open families, most in several styles, so the first one that comes to mind is almost never the best one.

- **Stroke weight matches the text weight.** Apple and Material both advise matching icon weight to adjacent text. Light type wants a light stroke; a heavy grotesk can carry a bolder one.
- **Corners match the brand's shapes.** Rounded icons suit rounded type, curved logos and soft UI; sharp icons suit rectilinear type and square details (Material offers both styles for this reason).
- **Detail level matches the density.** Simple, low-detail icons for small sizes and dense UI.

**Search wide, then deep. Don't stop at the first set that works.**

1. **List the 8-12 icons the project really needs**, the hard ones included (the ones for its own subject: a kiln, a streak, a skill map), not only home and search. Hard icons are what separate the families.
2. **Go wide.** Draw them in many families side by side:

   ```bash
   node scripts/icons.mjs home,house search calendar "settings,gear" "flame,fire" --text "<a real label>" --font "<body font>" --out .rda/icons
   node scripts/icons.mjs home,house search calendar "settings,gear" "flame,fire" --page 2 --out .rda/icons    # 16 other families
   ```

   Separate an icon's common names with commas. Only families whose licence allows use and changes in any project are shown. Open the sheet and look at at least two pages before you shortlist.
3. **Go deep.** For the best two or three, see every style they come in (`--family <id>`): light, line, solid, two-tone.
4. **Show the user two or three real choices** that differ clearly, with a line on what each says ("1 is light and drawn, 2 is solid and loud"). For a full redesign, each direction carries its own family.
5. **Save the chosen style**: `--family <id> --style <name> --save <folder>`, or install the family's own package if the project uses one (ask first).

Judge the drawings, not the name. Look for: one stroke and one corner radius throughout; shapes you recognise at 16px without the label; no icon that looks heavier than its neighbours; and enough icons left in the family for what the project will need next. An index can also be wrong: check that each icon shows what its name says.

Families seen everywhere (Lucide, Heroicons, Feather, Material, Font Awesome, Bootstrap Icons) are well made, but they're what every generated page uses, so they're **taboo** in RDA and the audit fails them. The user can still ask for one, or keep the one their product already has.

**Credit where it's asked.** `CC-BY` families want their author named somewhere in the product. Keep the `SOURCE.md` that `--save` writes.

## 3. Size, stroke and alignment

- **Base size 24px**, or 20px in dense desktop UI. Material's optical sizes are 20, 24, 40 and 48; use the larger ones only for primary actions or display.
- **One or two sizes per page.** The audit warns at more than three.
- **Icons beside text** roughly match the text: Material advises the same size and weight as the adjacent text, with the icon nudged down about 11.5% of the font size to sit on the line optically. Aim for 1-1.5 times the font size; the audit warns outside 0.8-1.8.
- **One stroke weight.** Scaling an SVG icon scales its stroke, so a 40px icon drawn for 24px looks heavy. Use the library's fixed-stroke option (Lucide's `absoluteStrokeWidth`) or Material's optical size axis. The audit measures rendered stroke widths and warns when there are more than two.
- **Not too thin.** Material advises against its lightest weights at 24px.
- **Live area.** Keep artwork inside the padding the family's grid defines (Material: a 20px live area inside the 24px box; Lucide: at least 1px clear). Don't crop icons by squeezing them.
- **Optical centring.** Asymmetric icons (play, download, arrows) can look off-centre when centred mathematically. Nudge them a pixel or two until they look centred, as Apple's guidelines describe.

## 4. Style and colour

- **Outlined by default, filled for "selected".** Material uses its fill axis to show a selected or active state. Otherwise don't mix outlined and filled icons; the audit warns when both appear.
- **Colour follows the text role.** An icon takes the colour of the text it belongs to. The accent goes on an icon only when the icon is the action or shows an active state.
- **Contrast.** Icons that carry meaning need at least 3:1 against their background (WCAG 1.4.11, non-text contrast); small icons need more.
- **No decoration jobs.** Emoji are not icons. Don't put every icon in its own tinted rounded square. Don't add sparkles to anything about AI.

## 5. Accessibility

From Lucide's accessibility guide and WCAG:

- **Decorative icons are hidden** from screen readers (`aria-hidden="true"`; Lucide does this by default). An icon next to the word it illustrates is decorative.
- **Icon-only buttons are named on the button**, not the icon: `<button aria-label="Close">` or visually hidden text inside the button. The audit fails icon-only controls without a name.
- **Targets of at least 44 by 44px** for the clickable wrapper; the icon itself can be smaller.
- **Never colour alone** to show state, status or validity; add shape, text or fill.
- **Same meaning, same icon; different meaning, different icon**, everywhere on the site.
- **Universal symbols over clever ones.** Avoid puns, idioms and culture-specific metaphors. Label abstract icons, especially in navigation.

## 6. When no family has the icon

Work down this list, and stop at the first step that gives a good answer:

1. **Look again under other names.** A streak is `flame`, `fire`, `bolt` or `trending`; a skill map is `network`, `tree`, `hierarchy` or `graph`. Try the next page of families too.
2. **Combine two icons from the chosen family**: a book with its star, a calendar with its flame. Take the real shapes, shrink the second to about half, and cut a clear gap (2px on a 24px grid) where they meet.
3. **Adapt an icon from another open family** to the chosen one: redraw it on the same grid with the same stroke, corner radius, line ends and amount of detail. Its licence must allow changes (every family `icons.mjs` shows does). List it in `SOURCE.md` with where it came from.
4. **Draw a new one** from the family's own parts: its circle, its rounded box, its stroke. Start from the plainest silhouette of the real object.

Never place an outside icon beside the family unchanged, never settle for a near miss with the wrong meaning, and never trace a brand's or an artist's icon that isn't openly licensed.

**Prove that it belongs.** Put each new or adapted icon in a row between four from the family, at 16, 24 and 48px, capture it and look. If you can tell which one is new, it isn't finished. If it still stands out after three tries, use a word instead of an icon, and tell the user.

A whole set drawn from nothing is a last resort, because hurried sets look amateur. Do it only if the user asks for their own set, and show five finished icons for approval before drawing the rest.

When the brand needs its own icons (or iconography is the signature move), draw them on the grid of the family they sit beside, so custom and stock icons match. Lucide's published rules make a good default grid:

- a 24px canvas;
- a 2px stroke, centred, with round joins and caps;
- at least 1px clear of the edge, and at least 2px between separate elements;
- a 2px corner radius on shapes 8px or larger, and 1px on smaller ones.

Export SVGs that use `currentColor`, and look at them at 16px and 24px next to the type before using them.

## In the pipeline

- **Research**: note each reference's icon style in its teardown (or that it uses none).
- **Directions**: each board shows the icon family on a few real icons, at size, beside the type.
- **DESIGN.md**: record the family, size, stroke and where icons are allowed (in Components or Do's and Don'ts).
- **Self-check**: `scripts/audit_page.mjs` reports mixed families, too many sizes or strokes, mixed outline and fill, icons out of scale with their text, unnamed icon-only controls, emoji used as icons and icon tiles.
