# Scouting companion skills

The skills ecosystem changes every week: new skills appear, good ones improve, others are abandoned. So RDA keeps no fixed list. Every project scouts for the best skills available **today** for this specific request, and uses the strongest ones that truly fit.

The one fixed list in this file is a snapshot for when scouting is impossible (no internet, directory down). Treat it as out of date.

## 1. Run the scout

```bash
python3 scripts/scout.py --brief "<the user's request, in their words>" --save .rda/scout.json
```

Useful options:

- `--kind website|logo` when the kind isn't obvious from the brief (the default, `auto`, looks for words like "logo").
- `--need "<word>"` for a need the defaults miss: a stack (`tailwind`, `astro`), a medium (`email template`), a technique (`scroll animation`). Repeatable.
- `--max-picks N` to change how many skills it recommends (default 4).

Reuse `.rda/scout.json` instead of scouting again when it's less than 30 days old and was made for the same brief. Older results are how a tool quietly falls behind.

A run takes one to three minutes. It prints progress figures ("Scouted 26 searches, saw 894 skills, read 83 in detail"), a ranked table per need, and a RECOMMENDED list.

## 2. How the scout scores skills

Knowing this lets you read its output critically.

**Volume.** The skills.sh directory returns nothing for long phrases, so the scout runs many short searches: a fixed set per kind of job (for a website: typography, visual design, layout, colour, critique, accessibility; for a logo: logo, vector, brand identity), optional ones the brief triggers (motion, design system, icons), and searches built from the brief's own words. Names in the brief ("Ember & Oak") are not searched.

**Reading.** For the most promising candidates per need, it reads the full description and the security-audit verdicts (Gen Agent Trust Hub, Socket, Snyk) from the skill's skills.sh page, and the repository's stars, last update and licence from GitHub. Re-uploaded copies of the same skill are dropped in favour of the most-installed one. Archived or deleted repositories are dropped.

**Relevance (0-1).** How well the skill's name and description match the need and the brief. A need word in the skill's name counts most. Skills about something else (video, audio, slides, mobile platforms for a website, animation or illustration for a logo, one company's "official brand") are cut down unless the brief asks for that.

**Quality (0-1).** Installs (1 million = full marks), GitHub stars (100,000 = full marks), minus a penalty for a year without updates or an audit warning, plus a little for passing every audit.

**Final** = 0.55 x relevance + 0.45 x quality. A skill is only eligible with relevance of at least 0.45 and no failed audit, and only recommended with a final score of at least 0.6. One skill that serves several needs is recommended once.

## 3. Check the recommendations

Scores are evidence, not verdicts. For each recommended skill:

1. **Open its page and SKILL.md** (links are in the output). Confirm it does what this brief needs, at the depth it needs. A high score can still be the wrong kind of skill: a skill for applying one company's own brand is useless for a new brand.
2. **Check what's already installed.** The scout marks skills it found installed. If the user already has a good skill for a need, use it rather than adding another.
3. **Look for anything surprising**: install scripts that do more than install, network calls, hooks that run on every edit. Mention them when asking.
4. **Keep the set small**: at most one skill per need and usually three or four in total. Every skill adds instructions, and too many pull in different directions.

If a need has no recommendation, RDA's own guidance covers it.

## 4. Ask once, install, use (checkpoint 1)

Present all the picks in one message with the numbers that justify them:

> For this site I'd like to add:
> - **better-typography** (`jakubkrehel/skills`, 58k installs, 14k stars, 3/3 audits passed): type scale, spacing and font loading rules, for fonts and build.
> - **frontend-design** (`anthropics/skills`, 1.3M installs, 211k stars, 3/3 audits): design direction, for the directions stage.
> - **find-skills** (`vercel-labs/skills`): lets me look for new skills whenever a later step needs one.
>
> Install them? (`npx skills add jakubkrehel/skills --skill better-typography`, ...)

Use the install command from the scout output, unless the skill's README gives its own installer. If the user declines any, carry on without it. Every stage of RDA works without companions.

**find-skills** is the ecosystem's own search and install tool (`npx skills add vercel-labs/skills --skill find-skills`). With it installed, the agent can look out for new skills at any point in a project, not only at the start. Offer it the first time you scout if it isn't installed.

## When skills disagree

RDA owns the process: the stages and the three checkpoints. Companion skills supply craft inside those stages. When instructions conflict, follow this order:

1. The user's own words.
2. The chosen direction in `DESIGN.md`.
3. RDA's stages and checkpoints.
4. The companion skill's guidance.

For example, if a companion skill wants to build straight away, still show directions and wait for the user to pick. If it says never to propose new typefaces, remember that choosing type is part of what the user asked RDA to do.

## If scouting is impossible

If the scout reports it can't reach skills.sh, try in order: `npx skills find <query>` (or find-skills), a web search of skills.sh and GitHub, then this snapshot. Tell the user the picks may be out of date.

### Snapshot: strong picks as of December 2026

| Need | Skill | Why it stood out | Licence |
|---|---|---|---|
| Finding skills | `vercel-labs/skills` find-skills | The ecosystem's own search and install tool | MIT |
| Design direction | `anthropics/skills` frontend-design | Most-installed design skill (1.3M) | See its LICENSE.txt |
| Typography | `jakubkrehel/skills` better-typography | Top dedicated typography skill: scale, spacing, font loading, punctuation | MIT |
| Colour | `jakubkrehel/skills` better-colors | Palettes, semantic tokens, contrast measurement | MIT |
| Layout | `pbakaus/impeccable` layout | Spacing, rhythm and hierarchy fixes, from the impeccable set | Apache-2.0 |
| Critique and polish | `pbakaus/impeccable` | 24 design commands and a 63-rule detector for generic UI | Apache-2.0 |
| Logos | `kaankiziltug/logo-design-skill` logo-design | Top dedicated logo skill: brief-to-files process with test and export scripts | MIT |
| Recording the direction | Google DESIGN.md (`google-labs-code/design.md`) | Open format and linter for design tokens; not a skill | Apache-2.0 |
| React component system | Meta Astryx (`meta/astryx`) | Agent-ready React design system; beta | MIT |
