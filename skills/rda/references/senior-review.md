# The senior review: before the user sees anything

You made the boards, so you're the worst person to judge them. Before you show them, hand them to a **senior design engineer**: a new subagent with high standards who made none of it and owes it nothing. The user should only ever see work that has survived a hard look.

This covers every board, and "My imagination" most of all: free ideas are where taste slips.

## Taboos

These are never acceptable, in any direction, whoever had the idea. Imagination doesn't lift them. The audit fails a board or page for any one of them:

| Taboo (audit id) | Do this instead |
|---|---|
| Gradients on cards, buttons or panels, and gradient lines or sheens inside them (`card-gradient`) | a flat colour |
| Coloured stripes along the edges of cards (`accent-stripe`) | say the category in words, or leave the card plain |
| Em dashes in any text people read, or a spaced short dash or double hyphen in their place (`em-dash`) | two sentences, a comma, a colon or brackets |
| Generic icons: the sets every generated page uses (Lucide, Heroicons, Feather, Material, Font Awesome, Bootstrap Icons), or emoji as icons (`generic-icons`) | a family chosen by comparing many (`references/icons.md`), adapted where it has gaps |

**Two have a place, so you may offer each of them once.** Say that RDA normally bans it, show a picture of it on their own screen beside one without it, and let the user decide. Everything else on the list is never offered.

- **Glass, with its shine**, when something worth seeing stays behind it (`references/glass.md`).
- **Stripes that belong to the subject's own culture or craft**: the woven ends of a kete cloth, a flag, a team's sleeve. Name the source in `DESIGN.md`, draw them as the real thing looks, and let them mean something. A plain coloured line on the edge of a card stays banned.

Only the user can lift a taboo, for this project: by asking for it themselves, or by saying yes to one of these two. Silence isn't a yes. Record it in `DESIGN.md` with `rda-allow:`, their words, and what it covers; it lifts nothing else. **Choosing a glass reference as the feel counts as asking**, because light inside the surface is what makes glass look like glass: tell them so in a line, write `rda-allow: glass, card-gradient`, and keep it to the surfaces that are glass in that reference. Plain cards stay flat, and text on glass still has to pass contrast over everything that can scroll behind it. An existing product that already uses one of these icon sets is told so, and the choice to change is the user's.

The user's own dislikes count as taboos too: everything under "never" in the taste profile, and anything they have turned down in this project.

## The review

Render and audit every board first, so nobody spends judgement on what a script can catch. **Save a copy of every board before each round** (`.rda/directions/round-1/`), so the changes can be seen. Then send one subagent:

> You are a senior design engineer. You've shipped products people love, and you've sent back more work than you've approved. Review these design boards before the client sees them. You made none of them. Be direct and specific; praise only what earns it.
>
> Read `.rda/brief.md`, everything the user has said about what they want and don't want: [their words], the taboos in `references/senior-review.md`, and `references/anti-slop.md`. Then open each board picture: [files]. Look before you read the notes that explain them.
>
> For each board, answer:
> 1. **First three seconds:** cover the words. What is this a picture of, and is it beautiful? If you have to work out what the thing is, stop there: drop it. Then: what do you notice, and is it the right thing? Do you want to see more? Say it honestly: moved, interested or unmoved.
> 2. **Would you put your name on it?** If not, what stops you?
> 3. **Taboos and the user's own dislikes:** any at all, however small? Read every word on the board, too. Say how you checked. For icons, ask which family it is and whether it's a redraw of a banned one.
> 4. **Does it look generated?** Name the exact part that gives it away.
> 5. **Craft:** spacing, alignment, type, colour, icons, image crops. Where is it careless?
> 6. **Can it be built** well, for phones, both themes, long names, missing pictures and slow connections? What breaks first? One still board can't show all of that: mark each point **fix on the board** or **decide before building**.
> 7. **Are the facts right?** Names, prices, counts, dates and labels, against the product's own data.
> 8. **Does it do the job** in the brief better than what exists now?
> 9. **Does it sell the right thing?** Say what this person or product does, from the picture alone. If you'd guess another trade, or can't see any of their real work, it's **drop**.
> 10. **What is the moment?** Say in one sentence what happens that you'd tell a colleague about, from the picture and the live page, not the notes. If you can't, there isn't one. Then swap in another name and photo: is it still just as good? Then it's a template.
>
> For "My imagination", judge the idea and the execution apart. **Don't mark an idea down for being strange, unfamiliar or without a reference: that's its purpose.** Mark it down if it works against the brief, breaks something the user said, tires on the tenth visit, or is only decoration.
>
> Then compare them all: are they really different answers, or one answer in different clothes?
>
> Write `.rda/directions/review.md`. For each board give a verdict, **show**, **fix first** or **drop**. A board that is correct but leaves you unmoved, or has no moment, is **drop**, not "show": the client is paying for more than tidy. Give at most five points, the most serious first. Each point names the place on the board, what's wrong, and one concrete fix. Change nothing yourself.

## After it

1. **Check each point on the picture.** The reviewer can be wrong. Where you disagree, write one line saying why. "I like it" isn't a reason.
2. **Fix** everything marked "fix first", then render and audit again.
3. **Send the same reviewer the new pictures once**, to confirm the fixes and catch anything they broke. Two rounds at most. Expect "fix first" or "drop" in the first round: that's a strict reviewer, not a failure. Fixing details doesn't rescue a board dropped for having no moment; give it a new one. After the second round make only small fixes, and tell the user that nobody else has seen them. Keep the points marked "decide before building" for stage 8.
4. **Dropped** boards are replaced or left out. A dropped imagination board goes back to the list of ideas in `.rda/imagination.md` for the next best one. If that falls too, show none and say so.
5. **Then show the user**, with one line on what the review changed: "A senior reviewer sent B back once: the prices were too small to read outdoors. Fixed." If something was left unfixed, say that too.

A taboo is never shown to the user as an open question. It's fixed, or the board isn't shown. The one exception is the single offer of glass or cultural stripes above, on its own picture and named as an offer.

**If you may not start subagents without being asked**, ask in your first questions. Don't decide for the user that no review is needed.

**Without subagents at all**, take a real break from the work: open the pictures fresh, without your notes, and answer the ten questions in writing as if someone else had made them. You'll be too kind, so drop your weakest board and replace it. Say in the message that shows the boards that no separate reviewer saw them.

## Later

The same reviewer isn't needed for every small change. Call for one again when a screen is redesigned after the build, or before new imagery or a logo goes to the user. The finished product gets the full specialist audit (`references/specialists.md`).
