# Glass

![One right way and two wrong ways to use glass](../assets/glass.png)

**Look at `assets/glass.png` before you offer or build glass.** Glass is a way to keep looking at something good while you read. When there is nothing good behind it, it is a grey box.

## When to offer it

You may offer glass **once** in a project, without being asked, when all three are true:

1. Something worth seeing stays behind it: a print, a photo, a map, a 3D object, the page sliding under a bar.
2. Words or controls have to lie over it, and a solid box would hide what people came for.
3. The user has never turned glass down, and the chosen feel isn't flat paper or print.

**Show it, don't describe it.** Put the glass on the user's own screen and take a picture of it beside the same screen with a solid box. Say where it would go, and that RDA normally bans its shine:

> Here is your jersey with a solid card, and with a glass one. RDA normally keeps glass and its shine off cards, because most sites lay it over nothing. Here it lets people keep seeing the print. Do you want it, or the solid card?

A yes, or picking the glass picture, lifts the ban: write `rda-allow: card-gradient` in `DESIGN.md` with their words, and add `glass` if one page has three panes or more. A no, or no answer, means solid, and it isn't offered again.

## What makes it right

- **You can still tell what is behind it.** Little blur: 2 to 6px over a picture, more only under a bar. If it turns to fog, it's wrong.
- **The words win.** Put a tint behind them, dark under white words, and let the rest of the pane stay clear. Measure 4.5 to 1 against the lightest thing that can pass behind it, not against an average.
- **A rim.** A thin bright edge, lit from one side, and in Chrome a bend of what lies behind it. That is most of what makes it look like glass.
- **Few panes.** One that leads. Never glass on glass, a whole page of it, or a pane over a plain colour.
- **It steps aside.** A weak phone, and someone who asks for less see-through (`prefers-reduced-transparency`), gets the same box in a solid colour.

`assets/glass.html` is the picture's source, and a working recipe for the rim.
