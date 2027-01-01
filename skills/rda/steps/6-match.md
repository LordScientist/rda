# 6. Match it

*Eyes: the designer writes the movement, the developer builds it, the designer watches.*

**The movement starts with the designer**: "Here is the version they chose, and the site they love. Open both and watch. Write the movement in plain words: what it says, what leads, what stays still, and what shouldn't move at all." Put it in `DESIGN.md`. Then build it as a developer, with emil-design-eng open.

**Then the designer watches it** in the Playwright browser, at normal speed, and again on a phone: "Did you feel it, or did you only notice it? What would you take out?" Two rounds at most.

Take the version they chose to the target's level, its main movement included: as many layers, as much depth, media as real, timing as good. Put them side by side, fix the biggest gap, and repeat until you'd be proud to show both. **Build with the pictures open, never from what you remember of them.** Do this for at least three parts, **each compared at least twice**: put your part next to its picture, fix the biggest gap, and compare again. Keep the record in `.rda/inspired.md` (`looked.py --help` shows the table).

```bash
node scripts/pair.mjs .rda/refs/<picture>.png <your page or picture> --out .rda/pairs/<part>-1.png
```

This is where the quality comes from, so spend your time here (`references/match.md`).

```bash
node scripts/dissect.mjs <target url> --beside <your url> --out .rda/match
```

**Done when** `.rda/inspired.md` has three parts, each compared twice, and the designer would sign the movement. Next: `steps/7-theirs.md`.
