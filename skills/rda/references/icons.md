# Icons

Icons are small, but they're everywhere, and generated pages give themselves away through them: an emoji in every heading, a random icon above every feature, three icon families on one page, a 40px icon next to 16px text. This guide draws on the published icon guidance of Material Design 3, Apple's Human Interface Guidelines and Lucide's design and accessibility guides.

## 1. Decide whether to use icons at all

Icons help people scan and recognise things they meet often: navigation, common actions (search, close, menu, share), status. They don't replace words; text is understood more reliably than any symbol. Many of the best editorial and portfolio sites use almost none.

Don't add an icon just because a slot exists. A list of features does not need an icon per item, and three equal cards each topped with an icon in a tinted square is one of the most recognisable generated layouts. If an icon wouldn't help someone find or recognise something faster, leave it out.

## 2. Choose one family, chosen for the type

Use one icon family per project. Pick it the way you pick a body face: by how it sits next to the text.

- **Stroke weight matches the text weight.** Apple and Material both advise matching icon weight to adjacent text. Light type wants a light stroke; a heavy grotesk can carry a bolder one.
- **Corners match the brand's shapes.** Rounded icons suit rounded type, curved logos and soft UI; sharp icons suit rectilinear type and square details (Material offers both styles for this reason).
- **Detail level matches the density.** Simple, low-detail icons for small sizes and dense UI.

| Family | Licence | Character |
|---|---|---|
| [Lucide](https://lucide.dev) | ISC | 24px grid, 2px stroke, round joins and caps; the default in many component kits |
| [Phosphor](https://phosphoricons.com) | MIT | Six weights (thin, light, regular, bold, fill, duotone) from one design; designed at 16px |
| [Tabler Icons](https://tabler.io/icons) | MIT | 24px grid, adjustable stroke, large set |
| [Heroicons](https://heroicons.com) | MIT | Outline, solid and mini sets, from the makers of Tailwind CSS |
| [Material Symbols](https://fonts.google.com/icons) | Apache 2.0 | Variable font: weight, fill, grade and optical size axes; outlined, rounded and sharp styles |
| [Iconoir](https://iconoir.com) | MIT | Clean 1.5px line style |

Check the licence on the family's own site before shipping. Lucide's popularity means it can read as a default; that's fine when it fits, but consider adjusting its stroke to match the type, or choosing a family with more character for a brand that needs it.

**Look before choosing.** Build a small sheet with the 6-10 icons the project needs, in two or three candidate families, each at its real size beside a line of the chosen body text, and capture it:

```bash
node scripts/look.mjs .rda/icons.html --widths 900 --out .rda/icons
```

Open the image. Pick the family whose line feels like the text's line.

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

## 6. Custom icons

Draw a custom set only when the user asks for one, or brings a designer's set to extend. Agent-drawn icon sets read as amateur next to a mature family, and users notice. Otherwise use an established family, with a few custom icons drawn to its grid where it has gaps.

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
