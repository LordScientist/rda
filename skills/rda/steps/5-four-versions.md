# 5. The first screen, four ways

*Eyes: the designer decides, the developer builds.*

Only the first screen, live, with the user's own content:

1. **Faithful**: the chosen feel and system, as they chose them.
2. **More of the feel**: bolder, closer to the moment they loved.
3. **More of the system**: calmer, clearer, quicker to use.
4. **My imagination**: an idea of your own that no reference gave you, labelled as yours (`references/imagination.md`). Start it from antialgorithm's seed, not from your own taste.

**In all four, say the default before you choose.** Wherever the user left something open (the layout, the headline, the signature moment, how the work is shown), write one line in `.rda/imagination.md`: "the default here is ...; instead ..., because ...". The reason has to be a fact about this user. What they chose isn't open: antialgorithm never changes their feel, system, font or words.

**Ask the designer first**, in one message: "They chose [feel, system, font, in their words]. For each of the four, tell me in three lines: what people see first, what is silent, and the one decision a careful person wouldn't dare." Build what it says. If you can start subagents, build the four at the same time. They must be four different screens, not four colours: `compare_boards.mjs` says so. Save a picture of each in `.rda/versions/`. If glass, or stripes from their own culture, would truly help, this is the moment for the one offer (`references/senior-review.md`).

**Then the designer looks at them** in the Playwright browser, at desktop and phone size, before the user does: "Three seconds each. What did you feel, what did you see first, and what looks as if a developer decided it? Go through 'It works, but...' in `references/eyes.md`. For each: show, fix this one thing, or drop." Fix it, once. Then show all four together, and **stop and wait**. They may mix: "two, with the type of four". If none lands, ask which part missed; don't build on the least bad one. Write the round and the choice, then:

```bash
python3 scripts/gate.py build
```

**Done when** `gate.py build` is open. Next: `steps/6-match.md`.
