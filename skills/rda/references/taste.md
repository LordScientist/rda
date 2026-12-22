# The taste profile

Over a project, the agent learns things about what the user likes: they picked the warm serif direction, rejected gradients twice, asked for "less busy" three times. Remembering that makes the next round better. But a profile that quietly steers every design toward the same look would make RDA one-sided, and the user's taste is not the same thing as what their audience needs. So the profile is the user's, written only with their approval, and used in a way that keeps exploration open.

## Where it lives

- **`.rda/taste.md`** in the project: preferences for this project. The default.
- **`~/.rda/taste.md`** in the user's home folder: preferences that carry across projects. Use it only if the user asks for their taste to follow them everywhere.

Read both at the start of a project if they exist (project entries win where they disagree). Tell the user in one line that you're using them, and what's in them.

## The approval rule

**Never write to a taste profile without asking.** At the end of a project, or after a pattern has shown itself, propose what you noticed. Give your evidence in a short message and let the user accept, edit or decline each point:

> I noticed a few things about your taste. Should I remember them for next time?
> 1. You prefer warm serif display faces (chose Fraunces over Clash Display and Satoshi, and said the sans felt "cold").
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

## Likes
- Warm serif display faces with soft character. (2026-12-22; chose Fraunces over two sans options; confirmed)
- Generous spacing; sections that breathe. (2026-12-22; said twice)

## Dislikes
- Gradient fills. (2026-12-22; removed on both boards)

## Open to
- Bold colour, when it comes from the product itself. (said 2026-12-22)
```

Each entry is one plain sentence, followed by a date and the evidence. Keep the profile short: twenty lines is plenty. Merge entries that repeat; drop ones the user retires.

## Using it without narrowing the work

1. **Always and never are hard rules.** Follow them unless the user overrides them for a project.
2. **Likes and dislikes shape one direction, not all of them.** When making 2-3 directions, make one direction "for your taste", built from the profile. At least one other must deliberately step outside it (still respecting always and never), and say so: "B ignores your usual preference for serifs; it's here because the brief's audience is young and fast." People's taste grows when they see good work they wouldn't have asked for.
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
