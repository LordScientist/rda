# My imagination: the option nobody asked for

Everything else in RDA is strict. Every choice traces back to a reference, a rule or a measurement. That keeps bad work out, but on its own it can only rearrange what already exists. This is the part where you think freely and add something of your own.

**Free in how you think, strict about what it's for.** Be as strange as you like while looking for ideas. What you finally show must serve the same goal as the other directions.

It becomes an extra option after the usual two or three, labelled **"My imagination"**. Make one; make a second only if it is a truly different idea and just as strong. **Never more than two.**

## When

Your free ideas from stage 1 are a good place to start: the wildest one that nobody leaned towards may only have been badly shown. Do this after the usual directions are drafted, so you know what the sensible answers look like and can go somewhere else. Close the references first: no galleries, no leaders, no scouted skills, no taste profile likes. The one skill that stays open is **antialgorithm**, because it takes ideas away instead of handing you some. You already know the subject. Now use it.

## 1. Leave the average first

Your first idea feels right because it has been made a thousand times. So has its famous opposite. With antialgorithm, before the list:

1. **Name the default**: "the default portfolio here is a dark page, a huge name, three cards." Write it at the top of `.rda/imagination.md`. None of it may be your main move.
2. **Start from outside your own taste.** Facts about this user come first: their city, their work, what they said moved them. When those are thin, roll a seed from the skill's folder (`python3 scripts/seed.py idea` or `visual`), and tie it to the subject with a reason. Never use a place as a postcard.
3. **See what you did last time** (`python3 scripts/moves.py`), and don't do it again. An escape used twice is the new default: cream paper, small numbered labels, a fake terminal, a wobbly line.

Odd without a reason is as empty as safe. If you can't say in one sentence why it belongs to this user, it doesn't.

## 2. Go wide

Write at least twelve ideas in `.rda/imagination.md`, one line each. Don't judge them yet, and don't stop at the first good one: the first few are what anybody would say. If they all look alike, you haven't left home. Try several of these ways in:

- **Turn the limit into the best part.** What is the product short of (money, time, signal, attention)? What if the design made that limit felt, or even beautiful?
- **Flip what everyone does.** Take a habit every leader shares. What if the opposite were true?
- **Borrow from a far-off world.** How would a tailor, a referee, a radio host, a night bus or a market stall solve this?
- **Take away the main thing.** No menu, no home page, no numbers. What takes its place?
- **Give it a body.** If this product were an object on the table, what would it weigh, what sound would it make, how would it age?
- **Change it with time.** What is different at six in the morning, on the last day of term, on the hundredth visit?
- **Start from the feeling.** What does the person feel ten seconds before opening it? What should they feel ten seconds after?
- **Ask what they would tell a friend.** "You have to see this, it..." Finish the sentence.

An idea is about how the thing works, behaves or speaks to people. A different colour or font is a style, not an idea.

## 3. Then be strict

Test the best few properly. The others need only a few words on why they were dropped. An idea has to pass every line:

| Ask | It fails when |
|---|---|
| Does it help with the job in the brief? | it slows down, hides or competes with what people came for |
| Does it agree with everything the user said? | it breaks any wish, "always", "never" or taboo, even slightly |
| Does it keep the product's rules and content? | it needs invented facts, new data, or features the product doesn't have |
| Can everyone use it? | it depends on colour, sound, motion, speed or a perfect hand alone |
| Is the idea the page itself? | it's a switch, a mode or a widget on top of an ordinary page: without it you'd have one of the other directions |
| Is it still good on the hundredth visit? | it's a joke that gets old, or a wait that can't be skipped |
| Can it be built here, by us, within the project's limits? | it needs a budget, download size or technology the project can't carry |
| Is it really yours? | you can name the product it came from; then it's a reference, and belongs in the other directions |

**Aligned, not tame.** It may break design habits, what the leaders do, what the references suggest, and your own first plan. It may not break the user's words, the goal, the product's rules, or people's ability to use it.

For example, for a lighthouse museum's site whose job is to get people to plan a visit:

- *Passes:* the page is lit by a beam that sweeps once as you arrive and stops on today's opening times, so the first thing the light shows is the thing you came for.
- *Fails:* the whole site is dark until you drag the beam around to find things. It's atmospheric, but it hides the opening times and shuts out anyone who can't drag.

(Examples stick in the mind. If yours starts to look like one on this page, drop it.)

**Then check that it's really new.** Once you've chosen, and not before, search once or twice for a product that already does it. If you find one, it's a reference: choose again, or say plainly where it exists. If you don't, say "I searched and didn't find it", not "nobody has done this".

If nothing passes, go back to step 2 once with different ways in. If still nothing does, say so plainly and show only the usual directions. A weak idea dressed up as imagination is worse than none.

## 4. Make it real

Build it as a full board like the others (`references/directions.md`), so the user can compare fairly. The idea comes from you, but its fonts and icons are chosen with the same care as any direction's (stage 5). It has two differences:

- **Show the idea happening.** One still picture rarely explains a behaviour: show two or three moments side by side (before, during, after).
- **Label it.** Put "My imagination" and one line on what the idea is at the top of the board, and name the file `imagination.html` (and `imagination-2.html`).

It passes the same font, contrast and slop checks. Being original doesn't excuse unreadable text, and it lifts no taboo: no gradients or gradient lines on cards, no stripes on card edges, no em dashes, no generic icons (`references/senior-review.md`).

Then the senior design engineer reviews it, before the user does. They judge the idea and the execution apart, and may not mark an idea down for being strange. If they drop it, try your next best idea.

## 5. Show it honestly

Present it last, apart from the others:

> **My imagination: The First Beam.** This one is my own idea, not from any reference. The lamp turns once when you arrive and stops on today's opening times. What I'm unsure of: people who come back every week may want to skip it, so it only plays once a day. You can take the idea into A, B or C instead of taking the whole board.

- Say it's yours, what it does for people, and one thing you're unsure of.
- Don't push it. Your recommendation can be any direction, and "my imagination" isn't the favourite just because it's yours.
- Once they have seen it, keep its main move for next time: `python3 scripts/moves.py add "<the move, without names or private details>"`.
- Offer the idea on its own: it can often be added to another direction.
- If the user refuses it, let it go. Don't slip it into the build later.

If it's picked, it goes into `DESIGN.md` like any direction, with the idea described under Overview and protected in the Do's and Don'ts.

## Logos and small jobs

For a logo, add one imagination mark to the shortlist. For a light pass, one extra option for that part. For a precise instruction, none: do what was asked.
