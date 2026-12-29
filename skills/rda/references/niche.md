# Niche research: the best in the field, mixed with the best anywhere

Award galleries alone give pages that look impressive but don't fit the job. The leaders of a niche alone give competent copies. Use both:

- **The niche sets the floor**: what people in this field expect and need (structure, density, the core screen, the words they use).
- **Award winners set the ceiling**: what great design can do (type, art direction, colour, motion, 3D).
- **The user's own world gives it identity**: the images, subcultures and objects their audience already loves.

Run this in stage 3, before choosing references. Write everything to `.rda/niche.md`.

## 1. Name the niche

Write down, in the market's own words:

- **Category**: what the product is, as its users would search for it. "Student study planner with gamified progress", not "productivity solution".
- **Neighbours**: two to four nearby categories that solve part of the same job, or share its emotion. A study app's neighbours are habit trackers, focus timers, flashcard apps, calendars, and fitness apps with streaks and ranks.
- **Audience culture**: where its people get their taste. Read the user's inspiration folder, their screenshots, their copy. A student who saves anime editorial collages and stoic motivation posters wants something different from one who saves Scandinavian stationery.
- **Platform**: web app, mobile app, marketing site, portfolio, store.
- **Search terms**: six to ten phrases for the steps below.

**Done when** `.rda/niche.md` names the category, neighbours, audience culture and platform.

## 2. Find the leaders of the niche

Find four to six products that are **shipped, current and loved**. Signals, strongest first:

- Design awards for products: [Apple Design Awards](https://developer.apple.com/design/awards/) winners and finalists, Google Play's yearly "best of", [Webby Awards](https://www.webbyawards.com) apps and sites, [Red Dot](https://www.red-dot.org) interface design.
- Store editorial: App Store "App of the Day" and Editors' Choice, Play Store Editors' Choice.
- Real use: many ratings at a high average, a well-known brand, steady updates in the last year.
- Product galleries by category: [Mobbin](https://mobbin.com), [Refero](https://refero.design), [Page Flows](https://pageflows.com) and [ScreensDesign](https://screensdesign.com) for app screens; [Land-book](https://land-book.com) and [Lapa Ninja](https://www.lapa.ninja) for sites by industry.
- A web search: "best <category> app 2026", "<category> app design", "<neighbour> app UI". Prefer shipped products over Dribbble and Behance concepts. Concepts can't be used, so they never had to solve the real problem.

Capture and look at each one, as in `references/research.md`. For apps, use the product's own site, its store screenshots, or gallery screens through a browser tool. `look.mjs` prints the fonts each site really uses; note them.

Write a short teardown per leader, then two lists:

- **Conventions**: what three or more leaders do. These are what users expect: the core screen's layout, how progress is shown, navigation, density, onboarding, empty states. Keep them unless the brief says otherwise.
- **Differentiators**: what one leader does that the others don't, and that people praise it for.
- **Taken**: the colours, shapes and phrases a leader already owns in this market, so the user's product isn't mistaken for theirs. Check what colours mean where the audience lives, too: some belong to a political party, a bank or a football club.

## 3. Find award winners for expression

Pick three or four award-level references for the qualities the niche lacks: typography, art direction, colour, imagery, motion, 3D. They can come from any field. Use the galleries in `references/research.md`, plus [Awwwards](https://www.awwwards.com) Site of the Day and Year, [CSS Design Awards](https://www.cssdesignawards.com), [The FWA](https://thefwa.com) and [Godly](https://godly.website). Choose ones that share the brief's feel, not just ones that are famous.

Add the user's own inspiration as references too. It's the strongest evidence of their taste.

## 4. Mix them: the reference matrix

End `.rda/niche.md` with a table, one row per design dimension:

| Dimension | From the niche leaders (convention) | From award winners (expression) | From the user's world | Decision for this project |
|---|---|---|---|---|
| Structure and navigation | | | | |
| Core screen layout | | | | |
| Data and progress display | | | | |
| Typography | | | | |
| Colour | | | | |
| Icons | | | | |
| Imagery, art, 3D | | | | |
| Motion | | | | |
| Voice and copy | | | | |

Rules:
- Take structure and usability from the niche. Take expression from the award winners and the user's world.
- Matching one great target closely is how to reach its level (`references/match.md`). Finish by making it the user's: nobody should mistake it for the original.
- Every direction in stage 6 cites at least one niche leader and one award winner, by name, for what it borrows.

**Done when** the matrix is filled in and every cell traces to a reference you captured and looked at.

## 5. Check that it transforms

When the user asks for a redesign, or for a product to "look nice", "look polished" or "look sleek", a nicer version of the same look isn't enough. Before showing directions, put each board beside the current product and the best niche leader, at thumbnail size, and ask:

- Would someone who uses the leader find this at least as good?
- Is the change visible at thumbnail size? At least two of type, colour, layout and imagery should be clearly new.
- Would the user recognise their own taste in it, from their inspiration?

If a direction fails these questions, it's a polish, not a redesign. Push it further, or label it honestly as the "keep your current look" option beside bolder ones.

## Fonts and icons from the evidence

- **Fonts.** Note what the leaders and award winners actually use: `look.mjs` prints it. Many use commercial faces. Find free faces with the same qualities (skeleton, width, contrast, mood) on Google Fonts or Fontshare, and render them side by side with the original in a specimen (`references/typography.md`).
- **Icons.** Leaders use mature icon families or a professionally drawn set. Compare many open families on the icons this project needs (`scripts/icons.mjs`) and offer the user two or three that differ clearly. Where a family has a gap, combine or adapt open icons to match it (`references/icons.md`, section 6).
