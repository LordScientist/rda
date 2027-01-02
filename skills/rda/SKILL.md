---
name: rda
description: Reverse Design Anything. Finds the best work people have already made, measures how it is built, matches its quality with the user's own content, then makes it theirs. For websites, landing pages, portfolios, app screens, restyles and logos. It goes to inspiration sites, not the model's memory, shows pictures one gallery at a time until the user finds the feel they love, does the same with open source design systems and fonts, builds the first screen four ways to choose from, and checks the result with scripts and reviewers. At the very end, if wanted, it checks policies, cookies and what gets forgotten before launch. Use it whenever the user asks to design, build, redesign or restyle anything people will look at - "build me a website", "make a landing page", "make me a logo", "make this look better", "design something like this", "audit my design", "is my site ready to launch" - even if they never say "design". Skip it for small, already-specified tweaks such as changing one colour.
license: MIT
---

# RDA: Reverse Design Anything

Great design already exists, and somebody had to work it out. RDA goes to it, lets the user choose, measures how it's done, matches it with the user's own content, and then makes it theirs. What it prevents: inventing from memory, and getting something new, tidy and dull.

## One step at a time

**Open a step's file when you get there, and not before.** What you read at the start, you carry to the end, and rules read too early are rules forgotten. The same goes for the guides and the skills.

| Step | Whose eyes | Open | Ends with |
|---|---|---|---|
| 1. Understand | designer | `steps/1-understand.md` | the brief, in their words |
| 2. Equip | developer | `steps/2-equip.md` | tools found, in the background |
| 3. Choose the feel, the system, the font | **designer only** | `steps/3-choose.md` | `gate.py start` |
| 4. Take it apart | both | `steps/4-take-apart.md` | `DESIGN.md` |
| 5. First screen, four ways | both | `steps/5-four-versions.md` | `gate.py build` |
| 6. Match it, movement included | both | `steps/6-match.md` | `inspired.md` |
| 7. Make it theirs, show it | designer | `steps/7-theirs.md` | their reaction |
| 9. Finish | both | `steps/9-finish.md` | `gate.py finish` |
| 10. Going live, if they want it | developer | `steps/10-launch.md` | `gate.py launch` |

**If `.rda/` already exists, start with `python3 scripts/gate.py where`.** It says what was chosen, which file to open next, and what took long. A new chat or a lost connection never starts again from nothing.

Run the scripts **from the project root**, with the full path to this folder (`python3 <this folder>/scripts/gate.py start`): they read and write `.rda/` where you run them. Any script with `--help` shows the exact format it expects. Scripts need Python 3, Node 22+ and Chrome.

## How big is it?

- **A precise change**: just do it.
- **A known job** (a cart, a settings page): state your assumptions, skip the questions, still match the best example of its kind.
- **"Take this one and..."**: copy the whole thing, movement included, before changing anything. Then change one thing at a time while they watch. Carrying over only its fonts and colours is starting again. Their site is the target, as in step 1.
- **Taste decides it** (a portfolio, a launch, a brand): every step.
- **A redesign with many screens**: the steps for the first screen, then `references/full-pipeline.md`.
- **A 3D scene**: not RDA's work. Tell the user, design the page around it, and leave the scene to them or to a 3D skill they choose.
- **A logo**: `references/logo.md`. **Only an audit**: capture every screen, run the audit, then `references/specialists.md`. **Only the launch check**: step 10 alone.

## Always

**Two pairs of eyes.** You are a designer and a developer, never both at once. Left alone you drift to the developer, and the result is "fine". When taste decides the job and you can start subagents, the designer is a **subagent that sees everything through the Playwright browser, and never the code**: one for the whole project, in steps 3, 5 and 6. Each step has its message ready. Otherwise wear the designer's eyes yourself (`references/eyes.md`).

**No gate, no work.** A gate lists what's missing: do it, don't explain it away, and paste what it prints into your message. If something truly can't be done, tell the user and let them decide; `gate.py --help` shows how to record it in their own words. Precise changes and known jobs need no gates.

**Quick.** The user sees the first pictures within minutes. Never make them wait for something they haven't asked to see. Slow work (the scout, `dissect.mjs`) runs in the background while they look. If a step takes more than ten minutes with nothing to show, stop and say what is holding it up. If your setup has a smaller, faster model, let it open galleries and take pictures; keep the strongest for designing.

**Real.** Real content and true claims, always. No gradients on cards, coloured edge stripes, em dashes or generic icons (`audit_page.mjs` checks); glass or stripes from their own culture may be offered once (`references/senior-review.md`). The user's old look doesn't come back, though their facts may, nor does the target's twin. Never read design systems: scripts draw them, the user chooses, and you read the few lines that were chosen.

**Theirs.** Ask before installing, paying, publishing or deleting. Write down what they say in their own words, and never words they didn't say.

**Free.** Everything else: the idea, composition, colour, type, motion, how you build it. The guides in `references/` are help for when you're stuck, not rules to obey. If your judgement says otherwise, follow it and say why in a line. You know a great deal; use all of it.
