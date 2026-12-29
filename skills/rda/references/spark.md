# The spark: aim for something, don't only avoid mistakes

Most of RDA stops bad work: taboos, contrast, slop, broken layouts. A design can pass all of it and still leave people cold. **0 FAIL means nothing is broken. It doesn't mean anybody will care.** This guide is the other half: what the work is reaching for.

It was written after a run that did everything "right". Four options, every check passed, and the user said none of them had any spark. They were four tidy pages: a headline, a portrait, a list of projects. Three were the same layout in different colours.

## 1. Set the ambition, in the brief

| Ambition | Fits | What it means |
|---|---|---|
| **Quiet tool** | admin pages, forms, things used all day | the pleasure is in speed and care; the spark is small and useful |
| **Confident** | most products, shops, services | calm pages with one thing people remember |
| **Showpiece** | portfolios, launches, studios, events, artists, anything whose job is to impress | the experience *is* the argument; be bold |

Three habits make agents aim too low:

- **"Official", "professional", "clean" and "simple" describe the tone, not the ceiling.** They ask you not to be silly or messy. They don't ask you to be plain. A museum, a watchmaker and a space agency are all serious, and their best work stops you.
- **Don't rule things out on the user's behalf.** If you think 3D, film, sound or heavy motion would hurt, say so in one line, and still show one direction that uses it well. They decide.
- **A busy audience isn't a reason to be dull.** People who see fifty of something remember the one that was different. Put the facts they need on the first screen *and* give them a reason to remember it.

## 2. Find out what moves this user

Before looking at anyone else's work, look at what this person already loves. Write two lines in the brief:

- **They light up at:** the past work they're proudest of, anything they praised in this project, their saved inspiration, their taste profile.
- **They turned down:** anything they called boring, generic or not them.

Look in the project and wherever they point you; ask before opening their other projects. Then ask what's missing (`references/questions.md`).

**Copy the reason, never the look.** Ask why that work moves them and what it makes them feel, and find a new way there. A second version of the thing they already have is not a gift. The opposite mistake is as common: a run with 3D, bold colour and plenty of motion was turned down, because it was a clever pun and the person wanted a mood. Movement isn't feeling.

## 3. See work that moves you

Capture at least **three expressive references while they move** (`look.mjs --frames 6`, or a browser tool), from award galleries or the user's world. For each, write the second it got you, and how that second was made.

A thumbnail in a gallery doesn't count: it shows the colours, not the experience. Neither does a leader's page that is only plain text. When sites don't load, try them in a browser tool, give them longer, or choose others. **A slow connection makes this step slower; it doesn't make it optional.** If you truly can't reach three, tell the user before you design, not after.

Best of all, take the one the user chooses as your target and match it first (`references/match.md`). This is a second, closer look, once the takes have shown which way to go. The first look (`references/questions.md`, step 4) comes before any idea.

## 4. Give every direction a moment

A moment is the thing that happens which people would describe to somebody else. Decide it *before* the layout, and let the layout grow around it. For each direction, write in `.rda/directions/moments.md`:

```
What happens: <one sentence with a verb>
Why only here: <what about this subject makes it belong to them and nobody else>
When: <within ten seconds, without hunting for it>
What they feel: <the feeling in the brief; if it's only "that's clever", keep looking>
What they'd tell a friend: "You have to see this, it ..."
How it's made: <technique, download size, and which found skill or plugin helps>
On a phone, and with reduced motion: <what they get instead; still good>
```

**These are not moments:** a big headline, one bold colour, a large photo, things fading in, cards that lift on hover, a dark mode switch, a control placed on top of an ordinary page. They can be part of good work. On their own they are what every generated page has.

The moment serves the job; it never stands in front of it. Nobody waits through it to find an address or a price, and it can be skipped, repeated visits included.

## 5. Six tests, before the reviewer sees it

1. **Eye.** Hide every word and look at one still for a second. Can a stranger say what they're looking at, and is it beautiful before it means anything? People see first and think afterwards, so an idea that has to be explained has already failed, however clever it is. In one run a seamless steel block was meant to say "care you can't see"; the user asked "what is this box?" What they sent instead was a hand holding up a folder. What the eye takes in at once: a person or a hand, one familiar object that carries the meaning, one light that makes it feel real, and space around it. If your tools can't make it look real, choose a photograph or an illustration, or another idea.
2. **Sell.** Show the still to somebody who knows nothing. Can they say **what this person or product does**, and do they want it? A picture can be clear, beautiful and about the wrong thing. In one run a hand drew a bridge that became real, for a software engineer: lovely, and a civil engineer's portfolio. A tiny lit room in a hand was charming and sold nobody. What worked was the person's own software glowing in the place it was made for. So: their real work visible on the first screen, in their real world, with the right tools of the right trade. Metaphors come second.
3. **Swap.** Put another person's or company's name, photo and words on it. If it works just as well, it's a template. Start again from what is true only of them.
4. **Squint.** `node scripts/compare_boards.mjs .rda/directions/*.html` maps where things sit on each first screen. Options marked ALIKE are one option: change one, or drop it.
5. **Remove.** Take the moment away. If the page is nearly the same, it was decoration.
6. **Friend.** Read your "You have to see this" sentence aloud. If it describes a style ("it's really clean") and not something that happens, there is no moment yet.

A direction that fails any of these isn't ready, whatever the audit says.

## 6. Depth before breadth

Before the user picks, finish **the first screen and the moment**, and nothing else. No inner pages, no filters, no extra examples. An hour spent on twenty ordinary pages is an hour not spent on the one idea, and three-quarters of those pages get thrown away.

Show it moving: give the live page, and a strip of frames (`look.mjs --frames`) for the message. A still picture of a moving idea sells it short.

## 7. When the answer is "meh"

"Not impressive", "no spark", "looks like everything else": the idea is wrong, not the details. Don't adjust colours or spacing. Ask which part missed: the idea, the feeling, the look, or that it isn't them (`references/questions.md`, step 5). Then start from a new moment. Keep only the facts and the content.
