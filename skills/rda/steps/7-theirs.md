# 7. Make it theirs, and show it

*Eyes: designer.*

Now change what carries identity: the subject, the main object, the words, the pictures, the colours, the signature moment. It should pass six quick tests: a stranger sees what it is, what this person does, and wants it; it fits nobody else; the moment matters; there is something to tell a friend (`references/spark.md`). **Blend in this order**: the target gives the bones, other references give one part each, what they already have gives one thing worth keeping, made better, and you add the idea none of them had (`references/match.md`). Then check that no single source shows through:

```bash
node scripts/same.mjs <your url> --own <their current site> --with <target url>
```

`--own` is only for the site that belongs to the user. Their facts and sentences may stay; the old look may not.

## Then show it live

One screen that moves beats ten that don't. Take the reaction, change **one thing at a time**, and keep what they liked. Don't start over unless they say the direction itself is wrong; then change the target, not the details. If something doesn't land, ask which part missed.

**Done when** `same.mjs` finds no single source showing through, and the user has reacted to the live page. Next: `steps/9-finish.md`.
