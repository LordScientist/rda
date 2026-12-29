---
name: rda
description: Reverse Design Anything. Finds the best work people have already made, measures how it is built, matches its quality with the user's own content, then makes it theirs. For websites, landing pages, portfolios, 3D and WebGL sites, app screens, restyles, logos and motion graphics. It goes to the big inspiration sites instead of the model's memory, finds, installs and uses the best current skills and plugins for the job, asks the few questions that matter, takes an award-level reference apart, builds beside it until the two hold up next to each other, and checks the result with scripts and reviewers. Use it whenever the user asks to design, build, redesign or restyle anything people will look at - "build me a website", "make a landing page", "make a 3D site", "make me a logo", "make motion graphics", "make this look better", "design something like this", "audit my design" - even if they never say "design". Skip it for small, already-specified tweaks such as changing one colour.
license: MIT
---

# RDA: Reverse Design Anything

Great design already exists, and somebody had to work it out. RDA goes to it, measures how it's done, matches it with the user's own content, and then makes it theirs. What it prevents: inventing from memory, and getting something new, tidy and dull.

Paths are relative to this folder. Work files go in `.rda/` at the project root. Scripts need Python 3, Node 22+ and Chrome.

## Fixed, and free

**Fixed.** Scripts or the user decide these, and you don't skip them:

| | Checked by |
|---|---|
| Go to the source before designing, and show that it reached the work | `looked.py` |
| Install what the job needs, and use it | `equipped.py` |
| Hold up beside a great target | `dissect.mjs --beside` |
| Real content and true claims. No gradients on cards, coloured edge stripes, em dashes or generic icons | `audit_page.mjs` |
| Ask before installing, paying, publishing or deleting | the user |

**Free.** Everything else: the idea, composition, colour, type, motion, how you build it, in what order. The guides in `references/` are help for when you're stuck, not rules to obey. Open one when you need it. If your judgement says otherwise, follow it and say why in a line. You know a great deal; use all of it.

## How big is it?

- **A precise change**: just do it.
- **A known job** (a cart, a settings page): state your assumptions, skip the questions, still match the best example of its kind.
- **"Take this one and..."**: copy the whole thing, movement included, before changing anything. Then change one thing at a time while they watch. Carrying over only its fonts and colours is starting again.
- **Taste decides it** (a portfolio, a launch, a brand): all the steps below.
- **A redesign with many screens**: these steps for the first screen, then `references/full-pipeline.md`.

## The steps

**1. Understand.** Ask the two to four questions that would change the design, in one message: what people should feel, what has moved them, how far to go, and any example they love (`references/questions.md`). Say back what you understood. If they bring an example, it is the target: go to step 4.

**2. Equip.** Find what this job needs, whatever it is: a website, 3D, a logo, motion graphics.

```bash
python3 scripts/scout.py --brief "<the request>" --save .rda/scout.json
python3 scripts/equipped.py .rda/skills.md
```

Open the picks, drop the misfits, ask once, install them yourself, and read their instructions **before** you build. If you can't install one, bring the user the exact commands. If a tool needs an account or credits, ask (`references/companions.md`).

**3. Go to the source.** `study.py` prepares the searches and shows what earlier projects learned. Open at least ten sources in a browser tool, go inside at least three live sites to the end, keep a picture of each and short notes, and show the user a wall. Let them choose **one target**: the site, film or piece they wish were theirs.

```bash
python3 scripts/study.py "<the subject>" --feeling "<light, gesture, material, space>"
python3 scripts/looked.py .rda/research.md
```

**4. Take it apart.** Measure the target: its tools, type scale, colours, length, what stays pinned, what moves and how fast. Then look at every frame and write down what happens at each moment.

```bash
node scripts/dissect.mjs <target url> --out .rda/match
```

**5. Match it.** Build the first screen and its main movement with the user's own content, at the target's level: as many layers, as much depth, media as real, timing as good. Put them side by side, fix the biggest gap, and repeat until you'd be proud to show both. **Build with the pictures open, never from what you remember of them.** Smaller parts may come from other sources: a project page from one, a transition from another. Write down which picture gave you which part in `.rda/inspired.md`. This is where the quality comes from, so spend your time here (`references/match.md`).

```bash
node scripts/dissect.mjs <target url> --beside <your url> --out .rda/match
```

**6. Make it theirs.** Now change what carries identity: the subject, the main object, the words, the pictures, the colours, the signature moment. It should pass six quick tests: a stranger sees what it is, what this person does, and wants it; it fits nobody else; the moment matters; there is something to tell a friend (`references/spark.md`).

**7. Show it live, early.** One screen that moves beats ten that don't. Take the reaction, change **one thing at a time**, and keep what they liked. Don't start over unless they say the direction itself is wrong; then change the target, not the details. If something doesn't land, ask which part missed.

**8. Finish.** Build the rest to the same level. Run the audit, look at every screen on desktop and phone, and send the reviewers if the user agreed to them (`references/senior-review.md`, `references/specialists.md`). Then keep what you learned.

```bash
node scripts/audit_page.mjs <url> --out .rda/audit
python3 scripts/looked.py .rda/research.md --used
python3 scripts/equipped.py .rda/skills.md --final
python3 scripts/study.py "<the subject>" --keep .rda/learned.md
```

Say plainly what you skipped, what isn't finished, and what you're unsure of. 0 FAIL means nothing is broken; it doesn't mean it's good.

## Other jobs

- **Logo**: `references/logo.md`. **3D**: `references/3d.md`.
- **Motion graphics**: the same steps. The target is a film: watch it frame by frame, and list each shot's length, movement, easing and cut. Match one shot, then make it theirs. Render it, look at the frames, and check it with the sound off.
- **Audit only**: capture every screen, run the audit, then `references/specialists.md`.

## Guides, for when you need one

`questions.md` asking well. `companions.md` finding and installing. `research.md` and `niche.md` sources and leaders. `match.md` matching a target. `spark.md` moments and tests. `imagination.md` ideas of your own. `directions.md` boards and `DESIGN.md`. `typography.md`, `icons.md`, `imagery.md` choosing them. `anti-slop.md` generic tells. `build-and-check.md` building. `looking.md` judging pictures, and what unclear feedback points at. `taste.md` why they love things, never one fixed style. `full-pipeline.md` every stage in detail.
