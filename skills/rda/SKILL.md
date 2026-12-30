---
name: rda
description: Reverse Design Anything. Finds the best work people have already made, measures how it is built, matches its quality with the user's own content, then makes it theirs. For websites, landing pages, portfolios, app screens, restyles and logos. It goes to the big inspiration sites instead of the model's memory, finds, installs and uses the best current skills and plugins for the job, asks the few questions that matter, takes an award-level reference apart, builds beside it until the two hold up next to each other, and checks the result with scripts and reviewers. Use it whenever the user asks to design, build, redesign or restyle anything people will look at - "build me a website", "make a landing page", "make me a logo", "make this look better", "design something like this", "audit my design" - even if they never say "design". Skip it for small, already-specified tweaks such as changing one colour.
license: MIT
---

# RDA: Reverse Design Anything

Great design already exists, and somebody had to work it out. RDA goes to it, measures how it's done, matches it with the user's own content, and then makes it theirs. What it prevents: inventing from memory, and getting something new, tidy and dull.

Run the scripts **from the project root**, with the full path to this folder (`python3 <this folder>/scripts/gate.py start`): they read and write `.rda/` where you run them. Any script with `--help` shows the exact format it expects. Scripts need Python 3, Node 22+ and Chrome.

## Fixed, and free

**Fixed.** Scripts or the user decide these, and you don't skip them:

| | Checked by |
|---|---|
| Go to every source before designing, and go back to each inspiration while building | `gate.py start`, then `finish` |
| Have the core tools: apple-design, impeccable, frontend-design, the Playwright browser, find-skills, and the SpaceX and Meta studies | `core.py`, inside both gates |
| Install what the job needs, read it, and use it | `gate.py start`, then `finish` |
| Subagents who didn't make it check the work before the user sees it | `gate.py finish` |
| Hold up beside a great target | `dissect.mjs --beside` |
| Real content and true claims. No gradients on cards, coloured edge stripes, em dashes or generic icons | `audit_page.mjs` |
| A blend: not the user's old site again, nor the target's twin | `same.mjs`, inside `gate.py finish` |
| Ask before installing, paying, publishing or deleting | the user |

**No gate, no work.** Run `python3 scripts/gate.py start` before you make anything and `python3 scripts/gate.py finish` before you call it finished, and paste what each one prints into your message. A closed gate lists what's missing: do it, don't explain it away. If something truly can't be done, tell the user and let them decide; `gate.py` shows how to record it in their own words. A precise change or a known job doesn't need the gates.

**Free.** Everything else: the idea, composition, colour, type, motion, how you build it, in what order. The guides in `references/` are help for when you're stuck, not rules to obey. Open one when you need it. If your judgement says otherwise, follow it and say why in a line. You know a great deal; use all of it.

## How big is it?

- **A precise change**: just do it.
- **A known job** (a cart, a settings page): state your assumptions, skip the questions, still match the best example of its kind.
- **"Take this one and..."**: copy the whole thing, movement included, before changing anything. Then change one thing at a time while they watch. Carrying over only its fonts and colours is starting again. Their site is the target, as in step 1.
- **Taste decides it** (a portfolio, a launch, a brand): all the steps below.
- **A 3D scene**: not RDA's work. A separate plugin will make those. Tell the user, design the page around it here, and leave the scene to them or to a 3D skill they choose.
- **A redesign with many screens**: these steps for the first screen, then `references/full-pipeline.md`.

## The steps

**1. Understand.** Ask the two to four questions that would change the design, in one message: what people should feel, what has moved them, how far to go, and any example they love (`references/questions.md`). Say back what you understood. Open what they already have, past its entrance screen, and write down the one thing people remember about it and what they want to keep. If they bring an example, it is the target: do step 2, then go to step 4. There is no need to visit the sources; note it in `.rda/waived.md` as `- sources: the user brought the target. User: "<their words>"`, and put `- wall: they brought it` in `.rda/target.md`.

**2. Equip.** **The core tools come first, before anything else, and they aren't yours to drop**: find-skills, apple-design, impeccable, frontend-design, Microsoft's Playwright browser, and two studies to learn from, SpaceX and Meta. This says which are missing and how to install each:

```bash
python3 scripts/core.py .rda/skills.md
```

Then find what this job needs besides, whatever it is: a website, an app, a logo.

```bash
python3 scripts/scout.py --brief "<the request>" --save .rda/scout.json
```

It searches skills.sh, awesomeclaudeplugins.com, Anthropic's official and community directories, and GitHub. It also looks for **code libraries**, which those directories don't list, and always names five: `paper-design/liquid-logo`, `meta/astryx`, `vercel-labs/skills`, `ruucm/shadergradient` and `dashersw/liquid-glass-js`. Those that fit the brief need a decision like any other pick.

Open the picks, drop the misfits, ask for one yes to everything (the core tools and the picks, with anything their security checks warn about), install them yourself, and read their instructions **before** you build. In the same message, tell the user you'll send subagents to check the work, and ask if your setup needs their yes for that. If you can't install one, bring the user the exact commands. If a tool needs an account or credits, ask (`references/companions.md`).

**3. Go to the source.** `study.py` prepares the searches and shows what earlier projects learned. Open **every** source in the Playwright browser or another the user can see (many refuse a hidden one, or show it only a loading screen), several tabs at once, and go through the best site of every live gallery to its end. Save a picture of each in `.rda/refs/`, with your browser tool or `node scripts/look.mjs <url> --out .rda/refs`; if neither can save one, ask the user for a screenshot. Keep short notes, and show the user a wall. Let them choose **one target**: the site or piece they wish were theirs. **Stop and wait for their answer.** "Surprise me" or "continue", said before they saw pictures, isn't a choice. Record it in `.rda/target.md` (`gate.py --help` shows how). Do this early: show pictures before you spend long on anything else.

```bash
python3 scripts/study.py "<the subject>" --feeling "<light, gesture, material, space>"
python3 scripts/gate.py start
```

**4. Take it apart.** Measure the target: its tools, type scale, colours, length, what stays pinned, what moves and how fast. Then look at every frame and write down what happens at each moment.

```bash
node scripts/dissect.mjs <target url> --out .rda/match
```

**5. Match it.** Build the first screen and its main movement with the user's own content, at the target's level: as many layers, as much depth, media as real, timing as good. Put them side by side, fix the biggest gap, and repeat until you'd be proud to show both. **Build with the pictures open, never from what you remember of them.** Smaller parts may come from other sources: a project page from one, a transition from another. **Go back to each inspiration at least twice**: put your part next to its picture, fix the biggest gap, and compare again. Keep the record in `.rda/inspired.md` (`looked.py --help` shows the table).

```bash
node scripts/pair.mjs .rda/refs/<picture>.png <your page or picture> --out .rda/pairs/<part>-1.png
```

This is where the quality comes from, so spend your time here (`references/match.md`).

```bash
node scripts/dissect.mjs <target url> --beside <your url> --out .rda/match
```

**6. Make it theirs.** Now change what carries identity: the subject, the main object, the words, the pictures, the colours, the signature moment. It should pass six quick tests: a stranger sees what it is, what this person does, and wants it; it fits nobody else; the moment matters; there is something to tell a friend (`references/spark.md`). **Blend in this order**: the target gives the bones, other references give one part each, what they already have gives one thing worth keeping, made better, and you add the idea none of them had (`references/match.md`). Then check that no single source shows through:

```bash
node scripts/same.mjs <your url> --with <their current site> --with <target url>
```

**7. Show it live, early.** One screen that moves beats ten that don't. Take the reaction, change **one thing at a time**, and keep what they liked. Don't start over unless they say the direction itself is wrong; then change the target, not the details. If something doesn't land, ask which part missed.

**8. Finish.** Build the rest to the same level. Run the audit, look at every screen on desktop and phone, and compare. **Then send subagents to check it**: two specialists on different subjects (design, and motion, type or use), each new to the work, and after your fixes a third for the last word (`references/specialists.md`). Each writes its review in `.rda/reviews/`, and you answer every point (`reviewed.py --help` shows the format). Then keep what you learned.

```bash
node scripts/audit_page.mjs <url> --out .rda/audit
python3 scripts/gate.py finish
python3 scripts/study.py "<the subject>" --keep .rda/learned.md
```

Say plainly what you skipped, what isn't finished, and what you're unsure of. 0 FAIL means nothing is broken; it doesn't mean it's good.

## Other jobs

- **Logo**: `references/logo.md`, with its own sources; the gates are for screens.
- **Audit only**: capture every screen, run the audit, then `references/specialists.md`.

## Guides, for when you need one

`questions.md` asking well. `companions.md` finding and installing. `research.md` and `niche.md` sources and leaders. `match.md` matching a target. `spark.md` moments and tests. `imagination.md` ideas of your own. `directions.md` boards and `DESIGN.md`. `typography.md`, `icons.md`, `imagery.md` choosing them. `anti-slop.md` generic tells. `build-and-check.md` building. `looking.md` judging pictures, and what unclear feedback points at. `taste.md` why they love things, never one fixed style. `full-pipeline.md` every stage in detail.
