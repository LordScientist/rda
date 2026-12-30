<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/logo/svg/logo-dark.svg">
  <img src="docs/logo/svg/logo-light.svg" alt="RDA" height="96">
</picture>

# RDA: Reverse Design Anything

A design skill for AI coding agents. Ask for a website, a redesign or a logo, and instead of jumping straight to code, your agent works the way a designer does: it studies work that already succeeds, shows you a few real directions to choose from, builds the one you pick, then checks the result by measuring and looking at it.

| Before | After |
|---|---|
| ![The Today page before: a dark page of similar rounded boxes, with small text throughout](docs/today-before.webp) | ![The Today page after: the next study session in huge condensed letters with a slanted red band, beside a gold player card with the student's scores](docs/today-after.webp) |
| ![The Dashboard before: the rank shown as a small flower drawing in a plain box](docs/dashboard-before.webp) | ![The Dashboard after: the rank shown as a gold player card, with the next card to earn beside it](docs/dashboard-after.webp) |

| Today, in light | Dashboard, in light |
|---|---|
| ![The new Today page in the light theme: black condensed letters on white, the red band and the gold player card](docs/today-after-light.webp) | ![The new Dashboard in the light theme: white cards, with the gold player card on a dark panel](docs/dashboard-after-light.webp) |

*Two pages of Bloom, a study app, redesigned with RDA and then taken further with its owner over many rounds. Each before and after shows the same page at the same moment, in the same theme, with sample data. The app's background photos are left out here because their licence doesn't allow sharing.*

## Why

Ask an agent to "build me a website" and you usually get the same page: the default font, a purple gradient, three identical cards. RDA prevents that in two ways. You agree on a direction before any code exists, and every claim about the result is seen in a screenshot or measured by a script.

## Install

**In Claude Code**, install it as a plugin. Run these in your shell:

```bash
claude plugin marketplace add LordScientist/rda
```

```bash
claude plugin install rda@lordscientist
```

To get a newer version later:

```bash
claude plugin update rda@lordscientist
```

**In other agents**, such as Codex or Cursor, use the [skills](https://github.com/vercel-labs/skills) installer:

```bash
npx skills add LordScientist/rda
```

Choose one way, not both, or your agent will see the skill twice. To install by hand, copy the `skills/rda` folder into your agent's skills folder (for Claude Code, `~/.claude/skills/rda`).

You need Python 3, Node 22 or newer, and Chrome, Chromium or Edge. The scripts use no other packages. RDA has been run so far on Linux with Claude Code; if something breaks elsewhere, please open an issue.

## Use

Ask for what you want in your own words, and RDA starts by itself. As a plugin you can also call it with `/rda:rda`.

- "Build me a portfolio site for a ceramic artist"
- "Redesign this app, it looks generic"
- "Make a landing page for my game"
- "Design me a logo"
- "Audit my design and tell me what to fix"

A full redesign takes a while and uses a good part of your plan: it searches, opens many sites, draws several boards and sends reviewers. For something small, say so, and it does a light pass.

It helps to put things you like in an `inspiration/` folder first: screenshots, sketches, brand files, saved images. If you have none, RDA finds its own references.

## You make the decisions

RDA stops and waits for you at three points:

1. **Before installing anything.** It names the skill or package, who publishes it, and how widely it's used.
2. **When it has no references.** It asks once whether you have any.
3. **Before building.** It shows two or three directions, plus an idea of its own, and you pick one, mix them, or reject them all.

It also asks when your feedback could mean more than one thing. It outlines and numbers them on a picture, and you answer with a number.

Everything it finds and makes goes in a `.rda/` folder in your project: captures, notes, boards and reviews. Keep that folder out of public repositories, because it holds pictures of other people's sites.

## What happens, step by step

1. **Understand.** Asks the two to four questions that change the design, such as what people should feel in the first ten seconds. A plain job, like a shopping cart, gets none or one. It then goes to the sources, Pinterest, Cosmos, Behance, Dribbble, Awwwards, Mobbin and Figma Community (a script checks that it really did), writes down what it learned for this and later projects, and shows you a wall of pictures to react to. Only then does it invent, and it shows you a few rough, moving **quick takes**, so you can say "no" in seconds instead of after a full build.
2. **Scout.** Searches [skills.sh](https://skills.sh) for the best design skills available today, and [awesomeclaudeplugins.com](https://awesomeclaudeplugins.com), Anthropic's own directories and GitHub for plugins. Skills are scored by relevance, use, updates and security audits; plugins have no install counts or audits, so by relevance, stars and updates. A core set comes first in every project: find-skills, apple-design, impeccable, Anthropic's frontend-design, Microsoft's Playwright browser, and studies of how SpaceX and Meta design. It also searches GitHub for code libraries, and always knows five: liquid-logo, Astryx, skills, ShaderGradient and Liquid Glass JS. It asks once, installs what you approve, and a script checks that everything it installed was really used.
3. **References.** Collects yours, names your field and finds its leaders. For a redesign, it also lists and captures every screen, so none gets forgotten.
4. **Match.** You choose one great example. RDA measures how it's built, then builds yours beside it until the two hold up next to each other. Then it makes it yours: your content, your pictures, your own signature. It never takes someone's logo, words, pictures or code.
5. **Fonts and icons.** Compares many fonts and icon families side by side, and chooses from the pictures instead of the names. If an icon is missing, it adapts an open one to match.
6. **Directions.** Builds two or three different visual boards, each around a **moment**: something that happens which you'd describe to a friend. A script checks that they aren't one layout in different colours. Then it adds **"My imagination"**: one or two extra boards built on the agent's own idea. It can break design habits, but never your wishes, the goal or the product's rules. Before you see any board, a second agent reviews them all as a tough senior design engineer.
7. **You pick.** Your choice is written down in `DESIGN.md`.
8. **Build.** Builds from `DESIGN.md`, covering every screen on the list.
9. **Self-check.** Audits the result with a script, then sends specialists: subagents that each study one subject (UX, type and spacing, motion, and so on), then review the work against what they learned. A final auditor checks the finished design against every rule they wrote.
10. **Taste.** Offers to remember *why* you liked something, not only its style, so the next design can surprise you instead of repeating the last. It saves only what you approve.

Logos have their own version of these steps. A small, exact request, such as "make this button blue", skips all of it.

## The scripts also work on their own

Run these from the `skills/rda` folder.

**See a whole app at once**, in both themes, on desktop and phone, with contact sheets:

```bash
node scripts/look.mjs http://localhost:3000 http://localhost:3000/about \
  --theme light,dark --sheet
```

**Study before designing.** Prepares searches on sixteen inspiration sites, and starts from what earlier projects learned:

```bash
python3 scripts/study.py "portfolio website" --feeling "one light carving a face"
```

**Take a great site apart**, and put yours beside it:

```bash
node scripts/dissect.mjs https://an-award-site.com --beside http://localhost:3000
```

**Audit a page.** Checks contrast, fonts, tap targets, overflow, headings, icons and more, plus 29 signs of generic design. Four are never allowed: gradients on cards, coloured stripes on card edges, em dashes and generic icons:

```bash
node scripts/audit_page.mjs http://localhost:3000
```

**Compare fonts** in a real headline:

```bash
node scripts/specimen.mjs "Fraunces" "Mona Sans" --text "Your headline here"
```

**Compare icon families** on the icons you need. The first run fetches a few MB and keeps a copy:

```bash
node scripts/icons.mjs home,house search calendar --text "Start here"
```

**Check that your options really differ.** It maps where things sit on each first screen, ignoring colours and fonts:

```bash
node scripts/compare_boards.mjs a.html b.html c.html
```

**Find skills and plugins** for a job (takes up to four minutes):

```bash
python3 scripts/scout.py --brief "portfolio site for a ceramic artist"
```

The scout searches skills.sh and awesomeclaudeplugins.com with words from your brief, so leave out anything private.

## What it won't do

- Copy a site's identity. It matches how great work is built, then makes it yours; nobody should mistake one for the other.
- Get around a site that blocks automated visits. It tells you, and asks for a screenshot instead.
- Ship images without raising the licence question. Most pictures on Pinterest, for example, aren't free to reuse.

An audit can't judge taste. It catches what can be measured; you and the agent still have to look.

**Known limits.** This is an early version (0.4). Apps that keep their data in the browser's own database (IndexedDB), as many offline apps do, can only be captured signed out for now. Chrome won't start when it's run as an administrator, as in many containers.

## Contributing

Issues and pull requests are welcome. The skill is in [`skills/rda`](skills/rda): start with [`SKILL.md`](skills/rda/SKILL.md), which links to a guide for each step. The scripts have tests, which need Chrome and Python 3.11 or newer, but no packages and no internet. Run both, then check the plugin files:

```bash
node --test
```

```bash
python3 -m unittest discover tests
```

```bash
claude plugin validate .
```

When you release a change, raise `version` in `.claude-plugin/plugin.json`: people who installed the plugin stay on the old one until it changes.

## The logo

The bird is Sankofa, a symbol of the Akan people of Ghana. It turns its head back to fetch what it needs: "go back and get it". RDA does the same with great design. Files and rules are in [`docs/logo`](docs/logo/USAGE.md).

## Licence

[MIT](LICENSE)
