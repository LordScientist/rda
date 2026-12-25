# The RDA logo

The bird is **Sankofa**, a traditional symbol of the Akan people of Ghana: a bird that turns its head back to fetch what it needs. It stands for "go back and get it". RDA does the same with design: it goes back to great work, takes the good part, and moves on. The gold egg is what it brings back.

The symbol belongs to Akan culture, not to this project. Only this drawing of it is ours. If you talk about the logo, name the symbol and its meaning.

## Which file

| Use | File |
|---|---|
| Name and bird, on a light background | `svg/logo-light.svg` |
| Name and bird, on a dark background | `svg/logo-dark.svg` |
| Bird alone | `svg/symbol-light.svg`, `svg/symbol-dark.svg` |
| Smaller than 24px | `svg/symbol-small-*.svg`: no eye, and a bigger egg |
| Browser tab | `svg/favicon.svg`: follows the tab's light or dark |
| App or plugin icon | `png/icon-512.png`, `png/icon-1024.png` |
| One colour only (stamps, engraving) | `svg/*-black.svg`, `svg/*-white.svg` |
| Picture for shared links | `png/social-preview.png` |

The PNGs have a transparent background, except the icon and the picture for shared links.

## Colours

| Name | Value | Where |
|---|---|---|
| Ink | `#15140F` | the bird and the name on light; the background on dark |
| Gold | `#F2B705` | the egg, and nothing else |
| White | `#FFFFFF` | the bird and the name on dark |

## Rules

- Leave clear space around the logo: at least the width of the egg on every side.
- Smallest sizes: 16px for the bird alone, 72px wide with the name.
- The bird always looks back, to the left. Don't flip it: looking back is the meaning.
- Don't add gradients, shadows, outlines or other colours, and don't stretch or tilt it.
- On a photo or a busy background, use the square icon.

## Changing it

Every file comes from one set of shapes. Edit `make.py`, then run:

```bash
python3 docs/logo/make.py
```

```bash
node docs/logo/render.mjs
```
