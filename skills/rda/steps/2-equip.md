# 2. Equip

*Eyes: developer.*

**The core tools come first, before anything else, and they aren't yours to drop**: find-skills, emil-design-eng, apple-design, impeccable, frontend-design, antialgorithm, and Microsoft's Playwright browser. This says which are missing and how to install each:

```bash
python3 scripts/core.py .rda/skills.md
```

**Connect the Playwright browser first.** It is the designer's eyes: without it, nobody sees a site move, scroll or answer a touch, and design gets judged from code and memory. It only appears after a restart or in a new chat, so ask the user for that now, once, and carry on from `.rda/` (`gate.py where`). Then open one page and take one picture, which proves that it works here. If a subagent can't reach it, take the pictures yourself and hand them over.

Then find what this job needs besides, whatever it is: a website, an app, a logo. This takes up to four minutes, so **start it in the background and go on to step 3**.

```bash
python3 scripts/scout.py --brief "<the request>" --save .rda/scout.json
```

It searches skills.sh, awesomeclaudeplugins.com, Anthropic's official and community directories, and GitHub. It also looks for **code libraries**, which those directories don't list, and always names five: `paper-design/liquid-logo`, `meta/astryx`, `vercel-labs/skills`, `ruucm/shadergradient` and `dashersw/liquid-glass-js`. Those that fit the brief need a decision like any other pick.

Open the picks, drop the misfits, ask for one yes to everything (the picks, and any core tool still missing, with anything their security checks warn about), and install them yourself. Read each one **just before the step it serves**: `core.py` says which step that is. In the same message, tell the user you'll send subagents to check the work, and ask if your setup needs their yes for that. If you can't install one, bring the user the exact commands. If a tool needs an account or credits, ask (`references/companions.md`).

**Done when** the scout is running, and you know which core tools are missing. Next: `steps/3-choose.md`.
