# The slop gate

Generated design drifts toward the most common patterns it has seen: the purple gradient, the glowing button, the pill badge above a centred headline, three identical feature cards. Each is harmless alone. Together they make a page that feels assembled rather than designed, and people recognise it instantly.

The fix is not a longer list of bans. It's making every visible choice for a reason that comes from this brief. RDA guards against slop in three layers: prevent it while designing, measure it in what was built, and look for what measurement can't catch. The user decides what stays.

## 1. Prevent: design from the brief, not from habit

- **Name the character in concrete words.** "Calm, exact, a little warm" or "loud, handmade, late-night". Words like clean, modern, sleek, minimal and premium describe nearly every generated page, so they don't count as a direction.
- **Find the world.** Every product belongs near some place or material: a note app near paper and ink, a monitoring tool near instruments and night shifts, a ceramics studio near clay, glaze and kilns. Take colour, texture and imagery from that world instead of from the default palette.
- **Structure follows the content.** Sections exist because the content needs them. If there are no testimonials, there is no testimonials section; the stock sequence (hero, logos, features, how it works, testimonials, pricing, FAQ, final call to action) is a template, not a story.
- **Spend boldness once.** One signature move per page; everything else quiet. Slop is often many small "make it pop" decisions with nothing leading.
- **The test.** Before showing anything, ask: "Would I have produced this for any similar brief?" Change whatever answers yes.

The opposite failure is real too: white background, thin grey borders, one default sans, no colour, no point of view. That isn't slop, but it isn't design either. The cure for it is a stronger direction, not more restraint.

## 2. Measure: the slop parser

`scripts/audit_page.mjs` checks every page and board for these measurable tells. Three or more fail the audit; any one is a warning to fix or justify. **The four taboos fail on their own**, whoever had the idea, and only the user can lift one. Glass and stripes from the subject's own culture may be offered once, with a picture (`references/senior-review.md`).

| Tell (id) | What it detects | Usual fix |
|---|---|---|
| `card-gradient` | **Taboo.** Any visible gradient, in any colour, on a card, panel or button, or a gradient line or sheen inside one | A flat colour from DESIGN.md. Depth from surface steps, borders or a real shadow; richness from a photo, texture or drawing |
| `em-dash` | **Taboo.** An em dash in any visible text, field hint or page title, or a spaced short dash or double hyphen used the same way | Two sentences, a comma, a colon or brackets |
| `generic-icons` | **Taboo.** Lucide, Heroicons, Feather, Material, Font Awesome or Bootstrap Icons; emoji used as icons in navigation, buttons, headings | A family chosen by comparing many (`references/icons.md`), or words |
| `accent-stripe` | **Taboo.** Coloured stripes along the top or left edge of two or more cards | A label, a small mark, or the category's name; or nothing. Woven or painted stripes from the subject's own culture can stay, with the user's yes |
| `ai-gradient` | Blue, purple or pink gradient fills on page-wide bands or headings | A palette from DESIGN.md; a gradient only when it is real light (a sky, a scene) |
| `gradient-text` | Text filled with a gradient | Solid text in an ink colour |
| `glow` | Coloured glows on three or more elements | Depth from surface steps, borders, real shadows |
| `glass` | Frosted-glass blur on three or more surfaces | Solid surfaces, or one pane over something worth seeing (`references/glass.md`) |
| `blobs` | Blurred blobs or orbs behind content | Remove; or one real visual of the product or its world |
| `background-grid` | Decorative grid or dot pattern behind the page | Remove, or a texture that comes from the brand's world |
| `pill-everything` | Nearly every box a pill or bubble | Two or three radii, used by size and role |
| `uppercase-labels` | Small, widely tracked uppercase labels above sections | Sentence case, or let the heading stand alone |
| `heavy-headings` | Headings at weight 800-900 | Hierarchy from size and space; heavy weight only as a deliberate signature |
| `dot-accent` | A headline or name closed with a coloured full stop. In December 2026 two different models, working apart, both gave the same person the same first screen: name with a coloured dot on the left, portrait on the right, two buttons below | Plain punctuation. Then ask whether the first screen could belong to anyone else |
| `sparkle` | The ✨ character | Remove |
| `icon-tiles` | Every icon sitting in its own tinted square | Bare icons in the text colour, or no icons |
| `identical-cards` | Three or more equal cards, each icon + title + line | Vary by importance; prose; a list; one feature given room |
| `badge-above-headline` | A pill badge above the main headline | Remove, or a quiet text link if the news is real |
| `template-sections` | Four or more of the stock landing-page sections | Structure from the actual content and story |
| `hype-copy` | Words like supercharge, seamless, unlock, elevate, effortless | Say plainly what it does, for whom |
| `vague-social-proof` | "Trusted by 10,000+ teams" with no source | Ask whether it's real; then specific and sourced, or removed |
| `placeholder-content` | Lorem ipsum, John Doe, $123,456 | Real or plausible content |
| `default-font` | One default sans (Inter, Roboto, Poppins...) for everything, unchosen | A pairing chosen for the brief (`references/typography.md`) |
| `rainbow-palette` | Five or more saturated hues at once | Neutrals plus one accent, used where it means something |
| `transition-all` | `transition: all` on many elements | Transition only the properties that change |
| `stock-warm-palette` | A cream page, a serif display and a terracotta accent together: the default "warm, crafted" look | A palette from the brief's own world |
| `arrow-ctas` | Arrows tacked onto three or more links and buttons ("Learn more →") | Button text that says what happens; no ornament |
| `mono-labels` | Four or more small monospace labels | Monospace only where the content is code or tabular data |
| `dot-meta` | Three or more meta strings joined with middle dots ("Studio · Est. 2026") | Plain sentences, or separate lines that carry real information |

The audit also catches the same failures from other angles: off-palette colours, too many font sizes, animation that ignores reduced motion, and icons that don't belong together.

**No gradients on cards, buttons or panels.** Not purple, not gold, not a faint one. The one way in is glass the user chose, as the feel or from your one offer (`references/glass.md`). It's the first thing people name when they call a design "vibe coded", and a flat colour does the job every time. What isn't a gradient here: shading that keeps text readable over a photo, two flat colours meeting at a hard edge, the light in a photo or 3D scene, and a loading shimmer. The audit allows those.

## 3. Look: what measurement can't catch

Open the screenshots and check these by eye (or, without vision, ask the user to):

- **A point of view.** Can you say in one sentence what makes this page belong to this brand and no other?
- **The hero.** Centred headline, subline, two buttons, image below: the most generated composition there is. Is there a reason for it here?
- **Imagery.** Stock-feeling photos, glossy 3D shapes, robots and glowing brains for anything "AI", or generated images with mangled hands and text. Real product, real material, real people, or nothing.
- **Equal weight.** If everything is the same size and emphasis, nothing leads.
- **Copy.** Read the headline aloud. Could it sit on a competitor's page unchanged?
- **Other defaults.** A near-black page with one acid-green or vermilion accent; a broadsheet layout of hairline rules and dense columns for a brief that isn't editorial; numbered markers (01, 02, 03) on content that isn't a sequence; one word of a headline picked out in italic or colour.
- **3D.** Iridescent blobs, particle nebulae, random floating shapes, auto-rotation for its own sake.

## 4. The user decides

Some tells are right for some brands: glass for a weather app's sky, heavy headlines for a sports brand, a gradient that is the product's actual light. So the gate reports; it doesn't overrule.

1. When you show boards (checkpoint 3) and the final build, give the slop result in one line: "No generic tells" or "Two tells: glass (navigation, cards), heavy headings. I'd remove the glass; the heavy headings are the signature move."
2. The user chooses: fix it, or keep it.
3. Kept tells go into DESIGN.md as a comment, with the reason in Do's and Don'ts:
   ```md
   <!-- rda-allow: heavy-headings -->
   - Do set headlines in the 900 weight: it is the brand's voice (accepted slop tell).
   ```
   The audit then stops flagging them for this project.
4. If the user says it's a lasting preference ("I always like heavy headlines"), offer to record it in their taste profile (`references/taste.md`). Never record it without asking.

## Companion skills

The scout gives anti-slop skills a guaranteed slot when a good one exists, because they add craft RDA doesn't carry: detailed fix passes, critique rubrics, redesign workflows. Strong examples in December 2026 included leonxlnx's taste-skill, heydamir's unslop, miqdadbadjuber's anti-slop and pbakaus's impeccable (critique, audit and its detector). Scout for what's current; follow the conflict order in `references/companions.md`. RDA's audit stays the measurement either way.
