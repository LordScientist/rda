# Scouting companion skills

The skills ecosystem changes every week: new skills appear, good ones improve, others are abandoned. So RDA doesn't rely on a fixed list. Every project starts by scouting for the best skills available **today** for the jobs this brief involves, and uses the strongest relevant ones.

The one fixed list in this file is a snapshot for when scouting is impossible (no internet, directory down). Treat it as out of date.

## 1. Turn the brief into needs

Name the specific jobs where outside expertise would help. Typical needs:

- **Website**: `typography`, `landing page design` (or `portfolio`, `dashboard`, `ecommerce`), `design critique`, `accessibility`, the stack (`tailwind`, `react`, `astro`), `motion` if the brief wants it.
- **Logo**: `logo design`, `svg`, `brand identity`.
- **Anything else**: the medium and the technique (`email template`, `color palette`, `icon set`, `illustration`).

Use short, specific queries. Words like "design" or "skill" on their own match everything.

## 2. Check the scouting cache

Scouting results are saved in the project at `.rda/scout.json`. If that file exists, is less than 30 days old, and covers the needs you just listed, reuse it. Otherwise scout again. Stale results are how a tool quietly falls behind.

## 3. Scout

Run the bundled script with one query per need:

```bash
python3 scripts/scout.py --save .rda/scout.json "typography" "landing page design" "design critique"
```

It searches the skills.sh directory, looks up each skill's GitHub repository, drops archived or deleted ones, and ranks each need separately:

- **Relevance first**: skills named for the job (marked `*`) come before general-purpose ones.
- **Popularity second**: within each group, higher installs and more GitHub stars rank higher, and a year without updates counts against a skill.

If **find-skills** (from `vercel-labs/skills`) is installed, use it alongside the script. It's the ecosystem's own search tool and knows about the skills.sh leaderboard. If it isn't installed, offer to install it (checkpoint 1) the first time you scout: `npx skills add vercel-labs/skills --skill find-skills`. With it in place, the agent can look out for new skills whenever a project needs one, not only at the start.

If the script can't reach skills.sh, use `npx skills find <query>`, then a web search of skills.sh and GitHub, and only then the snapshot at the end of this file.

## 4. Choose, with relevance before popularity

For each need, go down the ranked list:

1. **Drop what doesn't fit.** Search results include popular skills that only brush against the query: a video-editing skill under "typography", a logo-animation skill under "logo design". Judge from the skill's name, its repository description and, for anything you might pick, its `SKILL.md`.
2. **Among what fits, prefer the higher score.** More installs and stars mean more people rely on it, and problems get found and fixed. When two candidates are close, prefer the one updated more recently, with a clear licence.
3. **Check what's already installed.** If the user already has a good skill for this need, use it rather than adding another. Look in the agent's skill folders (for example `~/.claude/skills`, `.claude/skills`, `.agents/skills`) and the skills the agent lists as available.

Pick at most one skill per need, and usually no more than three or four in total. Every skill adds instructions, and too many pull in different directions.

## 5. Verify before recommending

For each pick, open its `SKILL.md` and repository (the `page` and GitHub links in the scout output):

- **It does what it claims**, at the depth this brief needs.
- **Licence**: open source, or at least clearly free to use. Never copy another skill's text into a project.
- **Nothing surprising**: install scripts that do more than install, network calls, hooks that run on every edit. Mention these when asking.
- **It's the original**, not a re-upload. Many skills exist as forks; prefer the original author's repository.

## 6. Ask, install, use (checkpoint 1)

Present the picks in one message, with the numbers that justify them:

> For this site I'd like to add two skills:
> - **better-typography** (`jakubkrehel/skills`, 58k installs, 14k stars, MIT): focused type-setting rules, for stage 4.
> - **impeccable** (`pbakaus/impeccable`, 506k installs, 130k stars, Apache-2.0): design critique and a detector for generic-looking UI, for stages 7-8.
>
> Install both? (`npx skills add jakubkrehel/skills --skill better-typography`, `npx impeccable install`)

Use the `install` command from the scout output unless the skill's README gives its own installer, as impeccable does. If the user declines, carry on without it. Every stage of RDA works without companions.

## When skills disagree

RDA owns the process: the stages and the three checkpoints. Companion skills supply craft knowledge inside those stages. When instructions conflict, follow this order:

1. The user's own words.
2. The chosen direction in `DESIGN.md`.
3. RDA's stages and checkpoints.
4. The companion skill's guidance.

For example, if a companion skill wants to build straight away, still show directions and wait for the user to pick. If it recommends a font the user rejected, the user wins.

## Snapshot: strong picks as of December 2026

Use only when scouting is impossible, and tell the user the list may be out of date.

| Need | Skill | Why it stood out | Licence |
|---|---|---|---|
| Finding skills | `vercel-labs/skills` find-skills | The ecosystem's own search and install tool | MIT |
| General design direction | `anthropics/skills` frontend-design | Most-installed design skill (1.2M+) | See its LICENSE.txt |
| Design critique and polish | `pbakaus/impeccable` | 24 design commands and a 63-rule detector for generic UI; ~130k stars | Apache-2.0 |
| Typography | `jakubkrehel/skills` better-typography | Highest-ranked dedicated typography skill: type scale, spacing, font loading, wrapping and punctuation rules | MIT |
| Palettes, pairings, styles | `nextlevelbuilder/ui-ux-pro-max-skill` | Large searchable catalogue; treat results as candidates, not answers | MIT |
| Logos | `kaankiziltug/logo-design-skill` logo-design | Highest-ranked dedicated logo skill: brief-to-files process with dependency-free test and export scripts | MIT |
| Recording the direction | Google DESIGN.md (`google-labs-code/design.md`) | Open format and linter for design tokens; not a skill | Apache-2.0 |
| React component system | Meta Astryx (`meta/astryx`) | Agent-ready React design system; beta | MIT |
