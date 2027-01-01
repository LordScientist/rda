---
name: rda
description: Reverse Design Anything. Finds the best work people have already made, measures how it is built, matches its quality with the user's own content, then makes it theirs. For websites, landing pages, portfolios, app screens, restyles and logos. It goes to inspiration sites, not the model's memory, shows pictures one gallery at a time until the user finds the feel they love, does the same with open source design systems and fonts, builds the first screen four ways to choose from, and checks the result with scripts and reviewers. At the very end, if wanted, it checks policies, cookies and what gets forgotten before launch. Use it whenever the user asks to design, build, redesign or restyle anything people will look at - "build me a website", "make a landing page", "make me a logo", "make this look better", "design something like this", "audit my design", "is my site ready to launch" - even if they never say "design". Skip it for small, already-specified tweaks such as changing one colour.
license: MIT
---

# RDA: Reverse Design Anything

Great design already exists, and somebody had to work it out. RDA goes to it, lets the user choose, measures how it's done, matches it with the user's own content, and then makes it theirs. What it prevents: inventing from memory, and getting something new, tidy and dull.

Run the scripts **from the project root**, with the full path to this folder (`python3 <this folder>/scripts/gate.py start`): they read and write `.rda/` where you run them. Any script with `--help` shows the exact format it expects. Scripts need Python 3, Node 22+ and Chrome.

## Fixed, and free

**Fixed.** Scripts or the user decide these, and you don't skip them:

| | Checked by |
|---|---|
| The user chooses the feel, the design system and the font from pictures, in as many rounds as it takes | `gate.py start` |
| The user sees the first screen made four ways, and chooses, before the rest is built | `gate.py build` |
| Go back to what inspired each part while building | `gate.py finish` |
| Have the core tools: emil-design-eng, apple-design, impeccable, frontend-design, antialgorithm, the Playwright browser, find-skills | `core.py`, inside `start` and `finish` |
| Install what the job needs, and use it | `gate.py start`, then `finish` |
| Subagents who didn't make it check the work before the user sees it | `gate.py finish` |
| Hold up beside a great target | `dissect.mjs --beside` |
| Real content and true claims. No gradients on cards, coloured edge stripes, em dashes or generic icons | `audit_page.mjs` |
| A blend: not the user's old site again, nor the target's twin | `same.mjs`, inside `gate.py finish` |
| On launch day, if the user wants the check: honest policies, no public keys, and their yes | `gate.py launch` |
| Ask before installing, paying, publishing or deleting | the user |

**No gate, no work.** Run `python3 scripts/gate.py start` before you make anything, `gate.py build` before you go past the first screen, and `gate.py finish` before you call it finished, and paste what each one prints into your message. A closed gate lists what's missing: do it, don't explain it away. If something truly can't be done, tell the user and let them decide; `gate.py` shows how to record it in their own words. A precise change or a known job doesn't need the gates.

**Quick.** The user should see the first pictures within minutes, not after an hour. Never make them wait for something they haven't asked to see: one gallery, show it, listen. Let slow work (the scout, `dissect.mjs`) run in the background while they look. If a step takes more than ten minutes with nothing to show, stop and say what is holding it up.

**Light.** What you read at the start, you carry to the end. Open a guide or a skill when its step comes, not before, and never read design systems: scripts draw them, the user chooses, and you read the few lines that were chosen. If your setup has a smaller, faster model, let it open galleries and take pictures; keep the strongest one for designing.

**If `.rda/` already exists, start with `python3 scripts/gate.py where`.** It says what was chosen, what comes next, and what took long. A new chat or a lost connection never starts again from nothing.

**Two pairs of eyes.** You are a designer and a developer, never both at once. The designer chooses, composes and judges what it feels like; the developer builds it and keeps it fast, safe and usable. Left alone you drift to the developer, and the result is "fine". `references/eyes.md` says who holds each step: read it before step 3.

**Free.** Everything else: the idea, composition, colour, type, motion, how you build it, in what order. The guides in `references/` are help for when you're stuck, not rules to obey. Open one when you need it. If your judgement says otherwise, follow it and say why in a line. You know a great deal; use all of it.

## How big is it?

- **A precise change**: just do it.
- **A known job** (a cart, a settings page): state your assumptions, skip the questions, still match the best example of its kind.
- **"Take this one and..."**: copy the whole thing, movement included, before changing anything. Then change one thing at a time while they watch. Carrying over only its fonts and colours is starting again. Their site is the target, as in step 1.
- **Taste decides it** (a portfolio, a launch, a brand): all the steps below.
- **A 3D scene**: not RDA's work. A separate plugin will make those. Tell the user, design the page around it here, and leave the scene to them or to a 3D skill they choose.
- **A redesign with many screens**: these steps for the first screen, then `references/full-pipeline.md`.

## The steps

**1. Understand.** Ask the two to four questions that would change the design, in one message: what people should feel, what has moved them, how far to go, and any example they love (`references/questions.md`). Say back what you understood. Open what they already have, past its entrance screen, and write down the one thing people remember about it and what they want to keep. If they bring an example, it is the target: skip the gallery rounds, put `- wall: they brought it` in `.rda/target.md`, and go on with the design system.

**2. Equip.** **The core tools come first, before anything else, and they aren't yours to drop**: find-skills, emil-design-eng, apple-design, impeccable, frontend-design, antialgorithm, and Microsoft's Playwright browser. This says which are missing and how to install each:

```bash
python3 scripts/core.py .rda/skills.md
```

Then find what this job needs besides, whatever it is: a website, an app, a logo. This takes up to four minutes, so **start it in the background and go on to step 3**.

```bash
python3 scripts/scout.py --brief "<the request>" --save .rda/scout.json
```

It searches skills.sh, awesomeclaudeplugins.com, Anthropic's official and community directories, and GitHub. It also looks for **code libraries**, which those directories don't list, and always names five: `paper-design/liquid-logo`, `meta/astryx`, `vercel-labs/skills`, `ruucm/shadergradient` and `dashersw/liquid-glass-js`. Those that fit the brief need a decision like any other pick.

Open the picks, drop the misfits, ask for one yes to everything (the picks, and any core tool still missing, with anything their security checks warn about), and install them yourself. Read each one **just before the step it serves**: `core.py` says which step that is. In the same message, tell the user you'll send subagents to check the work, and ask if your setup needs their yes for that. If you can't install one, bring the user the exact commands. If a tool needs an account or credits, ask (`references/companions.md`).

**3. Choose, in rounds.** Three choices, each made from pictures: the feel, the design system, the font. One round is: look in one place, show a few pictures, ask, wait. If nothing lands, look somewhere else and show new ones, as often as it takes. Write every round in `.rda/rounds.md` (`rounds.py --help`) and every choice in `.rda/target.md` (`gate.py --help`), in the user's own words. They may mix: "the light of this one, the menu of that one". "Surprise me" or "continue", said before they saw pictures, isn't a choice.

*The feel.* **Designer's eyes only**: how a site is built, or how hard it would be, is no reason to show it or to leave it out. `study.py` ranks the galleries for this job: what suits this kind of site, and where this user chose something before. Open the first in the Playwright browser or another the user can see (many refuse a hidden one). Look at about twelve designs there and rank those too: does it fit the job, does it match what they love (their words, `.rda/taste.md`, `~/.rda/taste.md`), do people admire it (awards, likes, saves). Save the best three to six in `.rda/refs/`, and show them numbered, best first, each with a line on why it's for them. They can pick, mix, say "somewhere else" for the next gallery, **take the browser and look for themselves**, or send a link or a picture. When one lands, open that site, go through it to its end, and start step 4 in the background.

```bash
python3 scripts/study.py "<the subject>" --feeling "<light, gesture, material, space>"
```

*The design system.* The feel says how it looks; the system gives the parts a steady hand: type scale, spacing, buttons, fields, access. `systems.py` names three that suit the job, and draws the user's own headline in each, so they compare systems and not famous websites. An app chooses one library of real components (Astryx, shadcn/ui, Carbon and others), a portfolio or a landing page usually needs only a written study. **One system for each project**: feels can be mixed, two component libraries clash.

```bash
python3 scripts/systems.py "<the brief>"
python3 scripts/systems.py --draw <one> <two> <three> --headline "<theirs>" --text "<theirs>" --button "<theirs>"
node scripts/look.mjs .rda/systems/*.html --widths 1440 --parts 0 --out .rda/systems
```

*One part at a time, if they like.* "How does SpaceX make a card, next to Meta and Apple?" puts the same part from up to four systems on one sheet, from their real numbers. They may take the card of one and the button of another: one system stays the base for colour and type, the others lend shape, spacing and arrangement. Offer it when the page is mostly cards, prices or forms.

```bash
python3 scripts/systems.py --compare spacex meta apple --part card button --headline "<theirs>"
python3 scripts/systems.py --take <chosen>                  # the system in short, instead of thousands of words
python3 scripts/systems.py --take apple --part card         # only that part
```

*The font.* It usually comes with the system: ask whether to keep it. A typeface that isn't free, or one they don't love, gets a round of its own with `specimen.mjs` (`references/typography.md`).

```bash
python3 scripts/gate.py start
```

**4. Take it apart.** Measure the site they chose: its tools, type scale, colours, length, what stays pinned, what moves and how fast. Then look at every frame and write down what happens at each moment. If it refuses, do the same by hand in the Playwright browser.

```bash
node scripts/dissect.mjs <target url> --out .rda/match
```

Then write `DESIGN.md` from the three choices (`references/directions.md` has the format): **where they disagree, the feel decides how it looks, and the system decides how it works.**

**5. Build the first screen four ways.** Only the first screen, live, with the user's own content:

1. **Faithful**: the chosen feel and system, as they chose them.
2. **More of the feel**: bolder, closer to the moment they loved.
3. **More of the system**: calmer, clearer, quicker to use.
4. **My imagination**: an idea of your own that no reference gave you, labelled as yours (`references/imagination.md`). Start it from antialgorithm's seed, not from your own taste.

**In all four, say the default before you choose.** Wherever the user left something open (the layout, the headline, the signature moment, how the work is shown), write one line in `.rda/imagination.md`: "the default here is ...; instead ..., because ...". The reason has to be a fact about this user. What they chose isn't open: antialgorithm never changes their feel, system, font or words.

If you can start subagents, build them at the same time. They must be four different screens, not four colours: `compare_boards.mjs` says so. Save a picture of each in `.rda/versions/`, show all four together, and **stop and wait**. They may mix: "two, with the type of four". If none lands, ask which part missed; don't build on the least bad one. Write the round and the choice, then:

```bash
python3 scripts/gate.py build
```

**6. Match it.** Write the movement first as a designer, in plain words: what it says, what leads, what stays still (`references/eyes.md`). Then build it as a developer, with emil-design-eng open, and watch it as a designer again. Take the version they chose to the target's level, its main movement included: as many layers, as much depth, media as real, timing as good. Put them side by side, fix the biggest gap, and repeat until you'd be proud to show both. **Build with the pictures open, never from what you remember of them.** Do this for at least three parts, **each compared at least twice**: put your part next to its picture, fix the biggest gap, and compare again. Keep the record in `.rda/inspired.md` (`looked.py --help` shows the table).

```bash
node scripts/pair.mjs .rda/refs/<picture>.png <your page or picture> --out .rda/pairs/<part>-1.png
```

This is where the quality comes from, so spend your time here (`references/match.md`).

```bash
node scripts/dissect.mjs <target url> --beside <your url> --out .rda/match
```

**7. Make it theirs.** Now change what carries identity: the subject, the main object, the words, the pictures, the colours, the signature moment. It should pass six quick tests: a stranger sees what it is, what this person does, and wants it; it fits nobody else; the moment matters; there is something to tell a friend (`references/spark.md`). **Blend in this order**: the target gives the bones, other references give one part each, what they already have gives one thing worth keeping, made better, and you add the idea none of them had (`references/match.md`). Then check that no single source shows through:

```bash
node scripts/same.mjs <your url> --with <their current site> --with <target url>
```

**8. Show it live, again.** One screen that moves beats ten that don't. Take the reaction, change **one thing at a time**, and keep what they liked. Don't start over unless they say the direction itself is wrong; then change the target, not the details. If something doesn't land, ask which part missed.

**9. Finish.** Build the rest to the same level. Run the audit, look at every screen on desktop and phone, and compare. **Then send subagents to check it**: two specialists on different subjects (design, and motion, type or use), each new to the work, and after your fixes a third for the last word (`references/specialists.md`). Each writes its review in `.rda/reviews/`, and you answer every point (`reviewed.py --help` shows the format). If this project taught you something, keep it for the next (`study.py --keep`).

```bash
node scripts/audit_page.mjs <url> --out .rda/audit
python3 scripts/gate.py finish
```

Say plainly what you skipped, what isn't finished, and what you're unsure of. 0 FAIL means nothing is broken; it doesn't mean it's good.

**10. Going live: last, and optional.** Not a word about policies or cookies before step 9 is done. When the finished site is about to meet real visitors (their domain, customers, "make it official"), ask once: **"Before it goes live, do you want policies and a launch check, only the check, or neither?"** Then do what they said (`references/launch.md`). For sketches, class exercises, demos and previews, don't bring it up; if "put it online" could mean either, ask which.

```bash
node scripts/launch.mjs <address> --out .rda
python3 scripts/gate.py launch
```

## Other jobs

- **Logo**: `references/logo.md`, with its own sources; the gates are for screens.
- **Audit only**: capture every screen, run the audit, then `references/specialists.md`.
- **Launch only**: a site RDA didn't make, ready to go public. Step 10 alone.

## Guides, for when you need one

`eyes.md` when to be the designer, and when the developer. `questions.md` asking well. `companions.md` finding and installing. `research.md` and `niche.md` galleries and leaders. `match.md` matching a target. `spark.md` moments and tests. `imagination.md` ideas of your own. `directions.md` boards and `DESIGN.md`. `typography.md`, `icons.md`, `imagery.md` choosing them. `anti-slop.md` generic tells. `build-and-check.md` building. `looking.md` judging pictures, and what unclear feedback points at. `launch.md` policies, cookies and launch day. `taste.md` why they love things, never one fixed style. `full-pipeline.md` every stage in detail.
