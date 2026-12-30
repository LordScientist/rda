# The 3D design

Read this when a page has a real 3D scene. `3d.md` decides whether 3D belongs and keeps it fast; this is about making it beautiful. It holds reasons and starting points, not a style: the user's target always comes first.

## What we saw

Visited in December 2026, in a visible browser (a hidden one only got loading screens):

| Site | What you see | Why it works |
|---|---|---|
| igloo.inc | One stone igloo in a cold valley. On scroll its blocks lift apart and light comes out from between them | One object, one hue. Haze melts the horizon into the page, so there is no edge where the 3D stops. The movement **reveals** something |
| oryzo.ai | A cork coaster on a green cutting mat, in warm light. On scroll the room goes dark and the coaster comes forward | An ordinary thing given a film star's light. You can almost feel the cork. The words step around it |
| lusion.co | Matt and glossy jacks in black, white and blue, packed tight and cropped by a frame on a pale page | Three colours, two finishes, one shape. Cropping makes it feel bigger than the screen. The headline is plain text above it |
| messenger.abeto.co | A tiny town wrapped round a planet, in ink outlines and flat colour. The title is built of blocks in the same ink | No realism at all: a drawing you can walk through. The loader is drawn by the same hand |

Two other famous sites still showed only a loader after 16 to 20 seconds. Nobody waits that long for a stranger's page.

## What they share

1. **One subject.** You could name it in two words: stone igloo, cork coaster.
2. **Few colours**, and the scene and the page share them.
3. **Material before shape.** Simple forms with a surface you want to touch beat complex forms in grey plastic.
4. **Light with a direction**, so one side is darker and the object sits on something.
5. **Scroll changes the state**, not just the angle: closed to open, day to dark, far to near.
6. **Words stay out of the way**, in real HTML, with quiet space kept for them.

## Four worlds to start from

Pick the one closest to the user's subject, or mix, or invent a fifth. The numbers are our own starting points: render, look, and change them.

| World | Good for | Material and light | Camera and movement |
|---|---|---|---|
| **The weathered place** | a story, an institution, a brand with a home | Rough surfaces (roughness 0.8 to 1) with real texture maps; one low, soft light; fog in the page's own colour | Wide, slightly above (35 to 45° view). Slow push in; the thing opens |
| **The hero object** | a product, a craft, a tool | One scanned or carefully modelled object; an HDRI for reflections, one warm key light from the side, a soft shadow where it touches | Close, long lens (20 to 30°). It turns to show what each line of text says |
| **The kit of parts** | a studio, a system, a playful brand | One shape repeated, matt (0.7) and gloss (0.15), three flat colours; a big soft light above | Tight crop, no horizon. Pieces settle and move aside for the pointer |
| **The living drawing** | learning, games, warmth, a local story | Flat colour, ink outlines, two or three steps of shade, no reflections | High and tilted like a model village. Small lives going on in it |

## Make it in this order

1. **A still first.** Render one frame of the first shot and put it beside the target with `pair.mjs`. If the still isn't beautiful, movement won't save it.
2. **Light before detail.** Start in one grey material. When the light alone looks good, add the materials.
3. **Real texture.** Photographed or scanned surfaces with a licence you can name; ask before downloading. Break up perfect edges: a small bevel, uneven roughness.
4. **Colour that stays true.** Choose the tone mapping by eye (neutral keeps product colours; filmic adds contrast), and compare the result with the page's own colours.
5. **One change of state**, tied to scroll or touch, that shows what the text is saying.
6. **Then the phone**, `prefers-reduced-motion`, and the poster still for everyone without WebGL.

## Before you show it

- Can someone name the subject in two words from a still?
- Cover the words: is it still about this user and no one else?
- Is there a first picture within two seconds, while the rest loads? The loader belongs to the same world.
- Does the canvas edge disappear into the page?
- Would a photograph have done it better? Then use the photograph.
