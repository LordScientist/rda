# Imagery: photos and art behind and beside the page

A photograph or picture can give a product its world faster than anything else, and it is also the quickest way to make a page look like a template. This guide covers when imagery earns its place, where to find it, how award-level sites treat it, and how to check it.

## 1. Does it earn a place?

Use imagery when it carries the user's world (the place, material or subculture from the brief) better than type and colour alone. Leave it out when it would only fill space. Dense working screens (tables, timetables, forms) are almost never the place for it.

## 2. Find the images: Pinterest first

People keep their visual taste on Pinterest, and the best mood and subject images live there, not on bare stock sites, whose pictures look like stock. Search Pinterest before anything else:

1. **Start from the user's own boards and inspiration folder.** If they already saved images, those are the strongest signal: read the subjects and treatments from them (in `inspiration/`, `references/`, or the board they share).
2. **Search Pinterest by subject and mood together**, in a browser tool: "marble statue reading dark", "desk lamp night study aesthetic", "architectural blueprint black and white". Use the words from the brief's World line. Pinterest often blocks headless scripts and may ask for a sign-in: use a browser the user can see, and if the user would rather pick images themselves, let them.
3. **Show candidates, don't decide alone.** Put 6-12 candidates on one sheet with the subject each one would serve (one per page or section), and let the user choose. Look at every candidate before proposing it (`references/looking.md`).
4. **Ask before downloading**: name each file, the pin it comes from and its size. Or ask the user to save the pins they chose into the project's inspiration folder.
5. **Record sources.** Keep a `CREDITS.md` beside the images with each pin's URL and, where known, the original creator.

**When the idea is a scene nobody has photographed.** Code draws light, type and simple shapes well; it doesn't draw a convincing hand or room. If the takes need one and there is an image generator among your tools, ask to use it: what it's for, what it costs, how many pictures. Look at the price before you start, begin with two or three, and never send it the user's face, name or private details without a yes. Write the prompt like a photographer's brief: who or what, the one light and where it comes from, the material, the lens, where the empty space for words is, and what must not appear. Vary the *world* between pictures (dark and warm, bright and plain, vast and silent), not only the colour. Then look at each one closely: hands, straight lines, and any stray lettering. Tell the user which pictures are generated.

**Licences.** A pin is a copy of someone else's picture, and most carry no licence to reuse. Tell the user once, in plain words, when images from Pinterest will ship in a product, especially a public repository or site; it's their call. If they want images they're free to ship, the same subjects are often in museum open-access collections (The Met, the Rijksmuseum and the Art Institute of Chicago release public-domain works under CC0) or on Unsplash. Never ship images with someone's watermark, a brand's logo, or text baked into them.

## 3. How award-level sites use images

Patterns from shipped work, each worth borrowing as a principle, never as a copy:

- **The image belongs to the page head, not under the data.** One strong picture behind the title, then plain surfaces for everything people read and use. (Opal, a focus app: one dark photo behind the hero only.)
- **The image has an edge.** A frame, a skewed panel, or a hard band that ends in a line. Soft fades and vignettes into the page read as template. (Anime official sites set key art in skewed or framed panels; editorial magazines treat a photo as an object on the paper.)
- **The image is printed in the page's own colours.** A two-tone (duotone) map from the palette's darkest colour to its lightest, a halftone screen, or black and white with grain. That ties photos from different sources into one set, keeps text contrast predictable, and lets light and dark themes share the files.
- **One subject per section.** Each space or section gets its own picture from the same world, so the pictures also help people know where they are.

## 4. Treatments, and how to make them

Prepare images at build time with a small script (Python and Pillow are enough), never by filtering in the browser on every visit:

| Treatment | How | Notes |
|---|---|---|
| Two-tone | Greyscale, then map black to the palette's darkest colour and white to its lightest | Clear and photographic. Mapping black to exactly the band's colour makes the photo meet the band with no seam. |
| Halftone screen | Greyscale, sample on a rotated grid, draw a dot per cell sized by darkness; save the dots as alpha so CSS can print them in any colour (`mask-image` over a `background-color`) | Strong print feel, but reads as a mosaic at large sizes; ask before using it big. On a dark background, make the screen from the inverted image, or the photo prints as a negative. |
| Black and white with grain | Greyscale, raise contrast, blend in a little noise | Closest to the original; good in frames. |

Export WebP around 1600px wide for full-width bands (800px for framed images), aiming under 200 KB each. Set width and height on every `<img>`, give meaningful images alt text and decorative ones `alt=""`.

## 5. Check it

- **The audit can't judge contrast over a photo.** It lists each text that sits on one, as a WARN to check by eye. Open the capture, look at every one it names, and keep text over the darkest, quietest part of the image. Crush the shadows in the treatment if needed.
- **Link images as ordinary files** in boards (`img/desk.webp`), masks included. `look.mjs` and `audit_page.mjs` open boards through a small local server, so they load as they would online, and any file that's missing is named. Someone who double-clicks the board gets it from disk, where Chrome won't load CSS masks: show them the captured image instead.
- **Look at every page that has an image**, in each theme and at phone width. The phone crop is where a subject gets cut off or a title lands on a bright patch.
