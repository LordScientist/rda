# The taste profile

Over a project, the agent learns things about what the user likes: they picked the warm serif direction, rejected gradients twice, asked for "less busy" three times. Remembering that makes the next round better. But a profile that quietly steers every design toward the same look would make RDA one-sided, and the user's taste is not the same thing as what their audience needs. So the profile is the user's, written only with their approval, and used in a way that keeps exploration open.

## Learn the reason, never the style

A list of styles ("dark, cinematic, serif") turns into a machine that makes the same page for ever. What carries over from one project to the next is **why** something worked on this person.

For everything they love or reject, ask yourself "because...?" until you reach something that isn't about looks:

| They loved | The style (don't stop here) | The reason (keep this) |
|---|---|---|
| a watchmaker's site where parts float apart | dark background, 3D | they like seeing how a thing is really made |
| a hand-lettered bakery menu | cream paper, script type | they trust work that shows a human hand |
| a game's title screen | big type, red | they like the held breath before something starts |

- **A reason can be met in a hundred ways.** The love of "seeing how it's made" could become a cutaway drawing, a page that builds itself, or a film of hands. So a profile grows the number of things you can make for someone instead of shrinking it.
- **An entry that only names a colour, font, effect or layout isn't finished.** Hard rules ("never em dashes") are the exception: they need no reason.
- **Don't repeat yourself.** Before showing directions, list the palette, type, layout and main device of the last few designs made for this person. A new direction may share one of these with any of them, not two. The design they loved is proof of a reason, not a template.

## Predict, then check

A profile you never test is a guess. Before showing quick takes or boards, write in `.rda/predictions.md`:

```
| Shown | I expect | Because (which reason) | What happened | So |
|---|---|---|---|---|
| Take 2, the workshop | lands | sees how it's made | "it's fine" | that reason matters less for this project |
```

Fill in the last two columns from their own words. Then:

- **A hit** makes the reason stronger, most of all when the look was new to them.
- **A miss** teaches more. Rewrite the reason, or note where it doesn't apply.
- **Fewer than half right?** You don't know this person yet. Ask (`references/questions.md`) instead of guessing harder.
- **Always right?** You're playing safe. Make one of the next takes a real risk.

Keep one take in every set that the profile would *not* predict. It's the only way to find out something new about them.

## Where it lives

- **`.rda/taste.md`** in the project: preferences for this project. The default.
- **`~/.rda/taste.md`** in the user's home folder: preferences that carry across projects. Use it only if the user asks for their taste to follow them everywhere.

Read both at the start of a project if they exist (project entries win where they disagree). Tell the user in one line that you're using them, and what's in them.

## The approval rule

**Never write to a taste profile without asking.** At the end of a project, or after a pattern has shown itself, propose what you noticed. Give your evidence in a short message and let the user accept, edit or decline each point:

> I noticed a few things about your taste. Should I remember them for next time?
> 1. You like work that shows a human hand (chose the hand-cut lettering twice, and said the other one felt "cold").
> 2. You dislike gradient fills (asked to remove them on both boards).
> 3. You like generous spacing ("let it breathe", twice).

Only what the user approves goes in. If they say no, don't ask about the same thing again in this project.

What counts as evidence:
- something the user said about their taste, in their own words;
- or the same choice made at least twice.

A single choice is not a pattern: someone who picks a dark direction once may simply have liked that board.

## The format

```md
# Taste profile
<!-- Written only with the user's approval. Edit or delete anything. -->

## Always and never
<!-- Hard rules, only in the user's own words. -->
- Never dark mode as the default. (said 2026-12-22)

## What moves them, and why
- Work that shows a human hand, because it feels honest. Seen in: hand-cut lettering, visible brush marks. Not only: serif fonts. (2026-12-22; chose it twice; confirmed)
- Being given time, because crowding feels like being sold to. Seen in: wide spacing, one thing per screen. (2026-12-22; said twice)

## Dislikes
- Gradient fills. (2026-12-22; removed on both boards)

## Open to
- Bold colour, when it comes from the product itself. (said 2026-12-22)
```

Each entry is one plain sentence, followed by a date and the evidence. Keep the profile short: twenty lines is plenty. Merge entries that repeat; drop ones the user retires.

## Using it without narrowing the work

1. **Always and never are hard rules.** Follow them unless the user overrides them for a project.
2. **Reasons shape one direction, not all of them, and always in a new form.** When making 2-3 directions, make one "for your taste": take a reason from the profile and meet it in a way they haven't seen. At least one other must deliberately step outside the profile (still respecting always and never), and say so: "B has no trace of the human hand you usually like; it's here because the brief's audience is young and fast." People's taste grows when they see good work they wouldn't have asked for.
3. **The brief comes first.** The profile is what the user likes to look at; the brief says who the work is for. A children's charity site isn't moody and dark because the user likes moody and dark. When they conflict, follow the brief and say why in one line.
4. **Contradictions are information.** If the user picks against their profile, ask once, at the end: "You chose the sans this time; has your taste moved, or was it right for this project?" Update only if they say so.
5. **Age matters.** Offer to review entries older than about six months when you next read the profile; taste changes.

## Learning moments

Notice, don't record, at these points:

- **Checkpoint 3**: what they chose, what they rejected, and the words they used about each.
- **During the build**: corrections such as "less busy", "warmer", "the text is too small".
- **The slop gate**: tells they asked to remove, and tells they chose to keep (`references/anti-slop.md`).
- **The final review**: what they praised and what they changed.

Keep notes in `.rda/notes.md` as you go; propose profile entries from them at the end.

## Privacy

The profile holds design preferences only: no names, no personal details, no client information. It stays on the user's machine. The home-folder profile is never copied into a project repository; the project one is in `.rda/`, which the user may commit or ignore as they like.
