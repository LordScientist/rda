# 4. Take it apart

*Eyes: designer, then developer.*

Measure the site they chose: its tools, type scale, colours, length, what stays pinned, what moves and how fast. Then look at every frame and write down what happens at each moment. If it refuses, do the same by hand in the Playwright browser.

```bash
node scripts/dissect.mjs <target url> --out .rda/match
```

Then write `DESIGN.md` from the three choices (`references/directions.md` has the format): **where they disagree, the feel decides how it looks, and the system decides how it works.**

**Done when** `.rda/match/build-sheet.md` and `DESIGN.md` exist. Next: `steps/5-four-versions.md`.
