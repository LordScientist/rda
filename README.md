<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/logo/svg/logo-dark.svg">
  <img src="docs/logo/svg/logo-light.svg" alt="RDA" height="96">
</picture>

# RDA: Reverse Design Anything

A design skill for AI coding agents. Ask for a website, a redesign or a logo, and instead of jumping straight to code, your agent works the way a designer does: it shows you work that already succeeds until you find the feel you love, lets you choose a design system and a font the same way, builds the first screen four ways, finishes the one you pick, then checks the result by measuring and looking at it.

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
- "Is my site ready to go live?"

You see the first pictures after one gallery, not after all of them. A full redesign still takes a while and uses a good part of your plan: it builds four versions and sends reviewers. For something small, say so, and it does a light pass.

It helps to put things you like in an `inspiration/` folder first: screenshots, sketches, brand files, saved images. If you have none, RDA finds its own references.

## You make the decisions

RDA stops and waits for you:

1. **Before installing anything.** It names the skill or package, who publishes it, and how widely it's used.
2. **The feel.** It shows a few pictures from one gallery. Not for you? It opens another, as often as you like.
3. **The design system and the font.** The same way: your own headline, drawn in three systems at a time.
4. **The first screen, four ways.** You pick one, mix them, or reject them all, before the rest is built.

5. **Going live, if you want it.** Once, after everything is finished, it asks whether you want policies and a launch check, only the check, or neither.

It also asks when your feedback could mean more than one thing. It outlines and numbers them on a picture, and you answer with a number.

Everything it finds and makes goes in a `.rda/` folder in your project: captures, notes, boards and reviews. Keep that folder out of public repositories, because it holds pictures of other people's sites.

## Designer first, then developer

A page can work perfectly and still be bad design. So RDA changes hats: it chooses references, composes screens and writes movement as a designer, and only then builds as a developer. The designer is a separate helper when your setup allows it: it sees everything through a real browser, and never the code. While it looks for the feel, "easy to build" is not allowed as a reason, and a script checks that.

## What happens, step by step

1. **Understand.** Asks the two to four questions that change the design, such as what people should feel in the first ten seconds. A plain job, like a shopping cart, gets none or one.
2. **Scout.** Searches [skills.sh](https://skills.sh) for the best design skills available today, and [awesomeclaudeplugins.com](https://awesomeclaudeplugins.com), Anthropic's own directories and GitHub for plugins. Skills are scored by relevance, use, updates and security audits; plugins have no install counts or audits, so by relevance, stars and updates. A core set comes first in every project: find-skills, emil-design-eng, apple-design, impeccable, Anthropic's frontend-design, antialgorithm, and Microsoft's Playwright browser. It also searches GitHub for code libraries, and always knows five: liquid-logo, Astryx, skills, ShaderGradient and Liquid Glass JS. It asks once, installs what you approve, and a script checks that everything it installed was really used.
3. **Feel.** Ranks the galleries for your kind of project, opens the first, and shows you the three to six designs that fit you best. You pick one, mix parts of several, ask for another gallery, take the browser and look yourself, or send your own link. It remembers which galleries worked for you. When one lands, RDA opens that site, goes through it to the end, and measures how it's built. For a redesign, it also lists and captures every screen, so none gets forgotten.
4. **Design system.** Draws your own words in three systems at a time, so you compare systems and not famous websites. For an app, these are open source component libraries such as Meta's Astryx, shadcn/ui and IBM's Carbon. For a portfolio or a landing page, they are written studies of type, colour and spacing. One system for each project. You can also compare a single part, such as the card of SpaceX, Meta and Apple side by side, and take the one you like.
5. **Font and icons.** The font usually comes with the system. If you don't love it, or it isn't free, you choose another from pictures. Icon families are compared the same way.
6. **Four versions.** Builds the first screen four ways: as you chose it, with more of the feel, with more of the system, and **"My imagination"**, the agent's own idea. Before each open choice, [antialgorithm](https://github.com/mankidev/antialgorithm) makes it name the average answer and move away from it for a reason that fits you. A script checks that they aren't one layout in different colours.
7. **You pick.** Your choice is written down in `DESIGN.md`, and the one you picked is built beside the site that inspired it until the two hold up next to each other. It never takes someone's logo, words, pictures or code.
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

**Find where to look next.** Names the galleries that suit the job and haven't been tried, with searches ready to open:

```bash
python3 scripts/study.py "portfolio website" --feeling "one light carving a face"
```

**Compare design systems.** Finds the ones that carry the feeling, leaves room for a surprise, then draws your words in them:

```bash
python3 scripts/systems.py "portfolio" --feeling "dark, cinematic"
python3 scripts/systems.py --draw resend suno runwayml --headline "Your headline here"
python3 scripts/systems.py --compare spacex meta apple --part card
```

**Before real visitors come**, look at your own site the way a stranger does: trackers that start by themselves, a missing privacy page, leftover text, keys in the code, a forgotten `noindex`, the 404 page and more:

```bash
node scripts/launch.mjs https://your-site.com
```

It is a careful check, not legal advice.

**Pick up where you left off**, in a new chat or after losing the connection. It also shows which steps took longest:

```bash
python3 scripts/gate.py where
```

**Take a great site apart**, and put yours beside it:

```bash
node scripts/dissect.mjs https://an-award-site.com --beside http://localhost:3000
```

**Audit a page.** Checks contrast, fonts, tap targets, overflow, headings, icons and more, plus 29 signs of generic design. Four fail on their own unless you say yes: gradients on cards, coloured stripes on card edges, em dashes and generic icons. RDA may offer two of them once, with a picture: glass over something worth seeing, and stripes from your own culture:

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

**Known limits.** This is an early version (0.5). Apps that keep their data in the browser's own database (IndexedDB), as many offline apps do, can only be captured signed out for now. Chrome won't start when it's run as an administrator, as in many containers.

## Contributing

Issues and pull requests are welcome. The skill is in [`skills/rda`](skills/rda): start with [`SKILL.md`](skills/rda/SKILL.md), which opens one short file for each step, and links to a guide for each step. The scripts have tests, which need Chrome and Python 3.11 or newer, but no packages and no internet. Run both, then check the plugin files:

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
