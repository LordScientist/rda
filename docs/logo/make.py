#!/usr/bin/env python3
"""Draws every RDA logo file from one set of shapes. Run it from anywhere: python3 docs/logo/make.py
Then render the PNGs with: node docs/logo/render.mjs"""
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
INK, GOLD, WHITE = "#15140F", "#F2B705", "#FFFFFF"


def bird(tip, back, egg, eye):
    """Sankofa in one outline: tail, breast, neck, crown, beak, throat, back. The eye is a hole.
    `tip` is where the beak ends, `back` how deep the hollow of the back is."""
    r, hx, hy = 28, 124, 82                      # the head
    ux, uy = hx - 96, hy - tip                   # the beak's second edge mirrors its first
    k = 2 * (hy - tip) * uy / (ux * ux + uy * uy)
    px, py = 96 + k * ux, tip + k * uy - (hy - tip)
    ri, d = 25, 155 - hx                         # where the head meets the inside of the neck
    a = (r * r - ri * ri + d * d) / (2 * d)
    ix, iy = hx + a, hy - math.sqrt(r * r - a * a)
    path = (f"M16 64V126A100 100 0 0 0 216 126V82A60 60 0 0 0 96 82V{tip}L{px:.2f} {py:.2f}"
            f"A{r} {r} 0 0 0 {ix:.2f} {iy:.2f}A{ri} {ri} 0 0 1 180 82V112A64 {back} 0 0 1 52 112Z")
    if eye:
        path += "M111.5 78a7.5 7.5 0 1 0 15 0a7.5 7.5 0 1 0 -15 0Z"
    return path, egg


FULL = bird(121, 54, (111, 141, 15.5), True)
SMALL = bird(108, 64, (101, 142, 19), False)     # below 24px: no eye, a bigger egg on whole pixels

# Capitals as heavy as the bird's neck, drawn for this mark
LETTERS = [(("M0 0H94A64 64 0 0 1 94 128H54V200H0ZM54 44V84H92A20 20 0 0 0 92 44Z", "M60 116L112 200H176L120 112Z"), 0),
           (("M0 0H74A100 100 0 0 1 74 200H0ZM54 48V152H72A52 52 0 0 0 72 48Z",), 192),
           (("M0 200L70 0H134L204 200H146L134 162H70L58 200ZM85 118H119L102 62Z",), 374)]
WORD_WIDTH = 578


def symbol(shape, ink, egg_colour, move=""):
    path, (x, y, r) = shape
    body = f'<path fill-rule="evenodd" d="{path}" fill="{ink}"/><circle cx="{x}" cy="{y}" r="{r}" fill="{egg_colour}"/>'
    return f'<g transform="{move}">{body}</g>' if move else body


def word(ink, x, y, scale):
    parts = "".join(f'<path fill-rule="evenodd" transform="translate({dx} 0)" d="{d}"/>' for paths, dx in LETTERS for d in paths)
    return f'<g transform="translate({x} {y}) scale({scale})" fill="{ink}">{parts}</g>'


def save(name, box, body, style=""):
    with open(os.path.join(HERE, "svg", name + ".svg"), "w") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}" role="img" aria-label="RDA">{style}{body}</svg>\n')


BOX, SMALL_BOX = "-4 4 240 240", "-4 7 240 240"
COLOURS = {"light": (INK, GOLD), "dark": (WHITE, GOLD), "black": ("#000000", "#000000"), "white": (WHITE, WHITE)}
for name, (ink, egg) in COLOURS.items():
    save(f"symbol-{name}", BOX, symbol(FULL, ink, egg))
    save(f"symbol-small-{name}", SMALL_BOX, symbol(SMALL, ink, egg))
    save(f"logo-{name}", f"0 0 {272 + WORD_WIDTH * 0.74 + 16:g} 236", symbol(FULL, ink, egg, "translate(0 -6)") + word(ink, 272, 64, 0.74))
# The square icon: hosts round the corners themselves
save("icon", "0 0 512 512", f'<rect width="512" height="512" fill="{INK}"/>' + symbol(FULL, WHITE, GOLD, "translate(256 256) scale(1.55) translate(-116 -124)"))
# The browser tab follows the tab's own light or dark
save("favicon", SMALL_BOX, symbol(SMALL, "currentColor", GOLD), f"<style>:root{{color:{INK}}}@media(prefers-color-scheme:dark){{:root{{color:{WHITE}}}}}</style>")
# The picture shown when the repository is shared
save("social", "0 0 1280 640", f'<rect width="1280" height="640" fill="{INK}"/>' + symbol(FULL, WHITE, GOLD, "translate(192 171) scale(1.2)") + word(WHITE, 522, 247, 0.945))
