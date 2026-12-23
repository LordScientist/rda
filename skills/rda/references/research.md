# Research and reverse design

The goal of research is understanding, not a mood board. For every reference, you should be able to say why it works in terms you can reuse.

## Where to look

Pick sources that fit the brief. Spend minutes, not hours: 5 to 8 strong references beat 30 skimmed ones.

Galleries come and go, and taste moves. The list below was current in December 2026. If one has closed or gone stale, skip it, and search for the galleries designers are using now. Prefer recent entries (the last year or so) so the references reflect current craft rather than last decade's trends.

**Websites**
- [Awwwards](https://www.awwwards.com): award-judged sites, strong on ambitious and interactive work. Filter by category.
- [Godly](https://godly.website): curated, very current web design, browsable by style.
- [Land-book](https://land-book.com): landing pages, portfolios and product sites by category.
- [Minimal Gallery](https://minimal.gallery): restrained, typography-led sites.
- [SiteInspire](https://www.siteinspire.com): long-running gallery, filterable by style, type and subject.
- [Lapa Ninja](https://www.lapa.ninja): landing pages by industry.

**3D, WebGL and motion**
- [Awwwards](https://www.awwwards.com): filter by technology (WebGL, Three.js) for award-judged 3D work.
- [mesh3d.gallery](https://mesh3d.gallery): a curated showcase of real-time 3D, WebGL and Three.js sites.
- [Codrops](https://tympanus.net/codrops/): experiments and tutorials behind many 3D and shader effects, with source.
- [One Page Love, WebGL tag](https://onepagelove.com/tag/webgl): single-page sites using WebGL, with notes on what stands out.
- [Lapa Ninja, 3D category](https://www.lapa.ninja/category/3d-websites): broader 3D landing pages, many of them marketing sites.

Most galleries build their pages with JavaScript, so fetching them as plain HTML returns nothing. Browse them with a browser tool and use the gallery's own search box (search terms in the URL are often ignored). The field itself is a good source: search the gallery for the subject ("bicycle", "bakery") as well as the style.

For 3D references, study the scene as a film, not a picture: camera moves, lighting, materials, pacing across the scroll. Use `--frames` (below) to see it move.

**Typography**
- [Typewolf](https://www.typewolf.com): fonts in real use on live sites, with pairing notes.
- [Fonts In Use](https://fontsinuse.com): an archive of typography across media, searchable by typeface.

**Apps and UI**
- [Mobbin](https://mobbin.com): real app screens and flows (account required for most content).
- [Refero](https://refero.design) and [Page Flows](https://pageflows.com): app and web screens and flows, searchable by category and pattern.
- [Apple Design Awards](https://developer.apple.com/design/awards/): winners and finalists, the strongest signal of app craft.

**Logos and identity**
- [Brand New](https://www.underconsideration.com/brandnew/): identity redesigns with critique.
- [Logobook](https://www.logobook.com): a catalogue of marks organised by shape and concept.

Also look at the best real organisations in the user's own field. A bakery site should learn from great bakery and food sites as much as from award winners. `references/niche.md` covers how to find a niche's leaders (product awards, store editorial, app galleries) and how to mix them with award winners.

## Look at every reference

Never describe or borrow from a reference you haven't seen. Memory of a famous site is out of date and usually wrong in the details. Capture each one:

```bash
node scripts/look.mjs https://example-reference.com https://another.com --out .rda/refs
node scripts/look.mjs https://a-3d-site.com --frames 6 --widths 1440 --out .rda/refs
```

This saves a full-page image of each site at desktop and mobile widths, cut into screen-sized parts you can read (tall full-page images shrink to illegibility when viewed), and prints the fonts each site really uses (and, with `--frames`, screens down the page, for scroll-driven and 3D work). Open the images and write the teardown from what you see. If you can't see images, read the pages' text and computed styles with a browser tool, and say in the teardown that it's based on measurements, not on looking.

Some sites block headless browsers, show a cookie banner over part of the page, or are captured mid-animation. Judge around a banner, say when a capture may show an intro state, and try another reference rather than fighting a wall. If you have no browser at all, use web search and page fetching, or ask the user to share screenshots of sites they like.

## The teardown

For each reference, write a short teardown. Keep notes; you'll cite them when presenting directions.

```
Reference: <name and URL>
Why it's here: <what in the brief it relates to>

Type: <display and body faces, if identifiable; scale contrast; weight; case; tracking>
Grid and space: <columns, margins, density, how much whitespace and where>
Colour: <base, ink, accent; how many colours; where the accent is spent>
Hierarchy: <what you see first, second, third, and what makes it so>
Imagery: <photo, illustration, 3D, none; treatment>
Icons: <family and style (line, filled, duotone, custom), stroke weight against the type, or none>
Motion: <none, one moment, or everywhere; what triggers it>
Signature move: <the one thing you'd remember a day later>
Feel: <three words for what it's like to be on the page, e.g. "slow, warm, tactile">

Borrow: <the principle, phrased so it can apply to a different brand>
Leave: <what's specific to them, or what wouldn't fit this brief>
```

A good "Borrow" line is transferable: "one enormous serif headline, everything else small and quiet" or "the accent colour appears only on things you can click". A bad one is a copy: "use their hero layout".

## Identifying fonts on a reference site

- `scripts/look.mjs` prints the computed heading and text fonts of every page it captures. With a browser tool, you can also check which font files the page loads.
- Typewolf and Fonts In Use often document well-known sites.
- If the font is commercial, note it, then find a real free alternative with similar structure (see `typography.md`). Don't tell the user a free font is "the same" as a commercial one; say it's a close alternative.

## Originality

Reverse design means learning from a reference's decisions, not reproducing its identity. Never reproduce another brand's logo, illustrations, photography, copy, or a page layout so close it could be mistaken for theirs. If the user asks for something "exactly like" a specific site, build in that site's spirit (its type logic, density and tone) and say so.

## Summarise before moving on

End research with 3 to 5 principles that will steer the directions, each traced to a reference. For example:

> 1. Type does the work: a single oversized display face, no decorative imagery (from References 1 and 3).
> 2. Warm off-white base with one saturated accent reserved for actions (Reference 2).
> 3. Generous vertical rhythm; sections breathe (References 1 and 4).
