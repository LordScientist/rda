#!/usr/bin/env python3
"""Where to look next: the gallery that suits this job best and hasn't been tried, ready to open.

Usage:
    python3 study.py "portfolio website" --feeling "one light carving a face"
    python3 study.py "portfolio website" --keep .rda/learned.md

The first form shows notes from earlier projects of the same kind, then the next three galleries, ranked: what suits
this kind of job, and where this user found something they loved before, with one search for the subject and one for the
feeling. Open ONE, show the user three to six pictures from it, and
write the round in .rda/rounds.md. Not the right thing? Run it again: galleries already shown are left out.

The second form is optional. It keeps what you learned in the library (~/.rda/library) for the next project, in
under 700 words.

Options:
    --feeling "..."    the feeling in words you could photograph (light, gesture, material, space)
    --all              every gallery, tried or not
    --dir PATH         default .rda
    --keep PATH        check the notes at PATH and keep them under this subject

Your words go to these sites as searches, so leave out names and anything private.
RDA_LIBRARY changes where the library lives. Standard library only.
Exit codes: 0 done, 1 the notes can't be kept as they are, or no gallery is left, 2 usage.
"""
import argparse
import os
import re
import sys
import time
import urllib.parse

from rounds import mark, shown

# What opened, and what each is good for, was checked in a visible browser in December 2026.
# {q} is the search, {d} the search with dashes. A site that can't be searched by address has one address.
SITES = [
    ("Pinterest", ["https://www.pinterest.com/search/pins/?q={q}"], "mood, objects, light, whole first screens. The widest net: scroll at least three screens"),
    ("Cosmos", ["https://www.cosmos.so/search/elements/{q}"], "photographs and objects chosen by designers, quieter than Pinterest. No account needed"),
    ("Behance", ["https://www.behance.net/search/projects/{q}"], "whole projects with their thinking. Open the best two, don't stop at covers"),
    ("Dribbble", ["https://dribbble.com/search/{d}"], "polish and motion. Many concepts, and many that look alike"),
    ("Awwwards", ["https://www.awwwards.com/websites/?text={q}"], "real, live, judged sites. Open the best three and move through them"),
    ("CSS Design Awards", ["https://www.cssdesignawards.com/website-gallery"], "real, live winners from another jury: filter by feature and industry"),
    ("The FWA", ["https://thefwa.com/"], "the boldest interactive and 3D work"),
    ("Framer Gallery", ["https://www.framer.com/community/gallery/"], "real, live sites by category"),
    ("Recent", ["https://recent.design/"], "very current web design (Godly's new home)"),
    ("Minimal Gallery", ["https://minimal.gallery/"], "calm, type-led sites, by tag"),
    ("Httpster", ["https://httpster.net/"], "well-made sites that aren't chasing awards"),
    ("One Page Love", ["https://onepagelove.com/inspiration"], "single-page sites, by type"),
    ("Refero", ["https://refero.design/search?q={q}"], "real product screens and pages"),
    ("Designspiration", ["https://www.designspiration.com/search/saves/?q={q}"], "print, posters, identity and type: ideas from outside the web"),
    ("Mobbin", ["https://mobbin.com/explore/web/screens"], "how shipped products solve a screen. Searching may need an account: ask the user once"),
    ("Figma Community", ["https://www.figma.com/community/search?query={q}&resource_type=files"], "mostly templates: shows what everybody already has"),
    ("Liquid Glass Design", ["https://liquidglassdesign.com/ui", "https://liquidglassdesign.com/llms-full.txt"], "glass only: 190+ interfaces. The second address is the whole list as text, each with its maker and original page. Every picture belongs to its maker"),
]
HEADINGS = ["What pulls people in", "How it's made", "Seen everywhere", "Worth borrowing"]
MAX_WORDS, OLD_DAYS = 700, 30
# Which to open first for each kind of job, best first. An app is learned from shipped screens, a page from live, judged sites.
KINDS = [
    ("app", r"apps?|dashboards?|admin|crm|tools?|settings|onboarding|software|portal", ["Mobbin", "Refero", "Awwwards", "Dribbble", "Behance"]),
    ("shop", r"shops?|stores?|e-?commerce|checkout|cart|products? page|boutique", ["Mobbin", "Refero", "Awwwards", "CSS Design Awards", "Recent", "Pinterest"]),
    ("product page", r"saas|startup|landing|waitlist|pricing", ["Refero", "Recent", "Framer Gallery", "Awwwards", "One Page Love", "Mobbin"]),
    ("portfolio", r"portfolio|personal|resume|cv", ["Awwwards", "Framer Gallery", "Httpster", "Minimal Gallery", "CSS Design Awards", "One Page Love", "Recent", "Behance", "The FWA"]),
    ("page", r"", ["Awwwards", "Framer Gallery", "Recent", "CSS Design Awards", "One Page Love", "Minimal Gallery", "Httpster", "The FWA", "Behance", "Pinterest", "Cosmos", "Refero"]),
]
LANDED, MISSED = 3, 1  # a gallery where they chose something climbs three places for that kind of job; one that missed falls one
GLASS, GLASS_SITE = re.compile(r"\b(glass\w*|frosted|translucent)\b", re.I), "Liquid Glass Design"
AT_ONCE, MANY_ROUNDS = 3, 3
COMMON = set("a an the of for and or with in on to my our your website websites site sites web app apps page pages design".split())


LAZY = re.compile(r"\b(not needed|no need|unnecessary|skip(ped)?|no time|not relevant|too slow|slow (connection|network|internet)|enough( \w+)? already|enough references|later|n/a)\b", re.I)


def read(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def note_problems(text):
    """What is wrong with a page of notes, as plain sentences."""
    problems = []
    for h in HEADINGS:
        m = re.search(r"^## %s\s*\n(.*?)(?=^## |\Z)" % re.escape(h), text.replace("\u2019", "'"), re.M | re.S)
        if not m or not re.search(r"^[-*\d]", m.group(1), re.M):
            problems.append('it needs a "## %s" part with points in it' % h)
    if len(text.split()) > MAX_WORDS:
        problems.append("it has %d words; keep it under %d, so it saves reading instead of adding to it" % (len(text.split()), MAX_WORDS))
    return problems


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60] or "notes"


def library():
    return os.environ.get("RDA_LIBRARY") or os.path.join(os.path.expanduser("~"), ".rda", "library")


def earlier_notes(subject):
    """(path, age in days) of notes that share a telling word with the subject, newest first."""
    wanted, found = set(slug(subject).split("-")) - COMMON, []
    for name in os.listdir(library()) if os.path.isdir(library()) else []:
        if name.endswith(".md") and wanted & (set(name[:-3].split("-")) - COMMON):
            path = os.path.join(library(), name)
            found.append((path, int((time.time() - os.path.getmtime(path)) // 86400)))
    return sorted(found, key=lambda f: f[1])


def kind_of(subject):
    return next(name for name, pattern, _ in KINDS if re.search(r"\b(%s)\b" % pattern if pattern else "", subject, re.I))


def history():
    return os.path.join(library(), "galleries.tsv")


def past(kind):
    """How often each gallery landed and missed for this user, on this kind of job: {gallery: [landed, missed]}."""
    counts = {}
    for line in read(history()).splitlines() if os.path.isfile(history()) else []:
        cells = line.split("\t")
        if len(cells) == 4 and cells[1] == kind:
            counts.setdefault(cells[2], [0, 0])[cells[3] != "landed"] += 1
    return counts


def remember(folder, galleries):
    """Keep which gallery landed (the last) and which missed, once for each project. Names of galleries only, on this computer."""
    path = os.path.join(folder, "kind.txt")
    if not galleries or not os.path.isfile(path):
        return
    known, project, kind = {name.lower(): name for name, _, _ in SITES}, slug(os.path.abspath(folder))[-40:], read(path).strip()
    before = read(history()).splitlines() if os.path.isfile(history()) else []
    rows = ["\t".join((project, kind, known[g.lower()], "landed" if i == len(galleries) - 1 else "missed")) for i, g in enumerate(galleries) if g.lower() in known]
    try:
        os.makedirs(library(), exist_ok=True)
        with open(history(), "w", encoding="utf-8") as f:
            f.write("".join(line + "\n" for line in [b for b in before if not b.startswith(project + "\t")] + rows))
    except OSError:
        pass


def order(subject, feeling):
    """Every gallery with the reason for its place, best first. The glass gallery is for glass jobs only: seen every time, it would turn everything into glass."""
    kind = kind_of(subject)
    first, seen, glass = next(g for name, _, g in KINDS if name == kind), past(kind), bool(GLASS.search(subject + " " + feeling))
    ranked = []
    for s in SITES:
        if s[0] == GLASS_SITE and not glass:
            continue
        landed, missed = seen.get(s[0], (0, 0))
        place = -99 if s[0] == GLASS_SITE else (first.index(s[0]) if s[0] in first else len(first)) - LANDED * landed + MISSED * missed
        why = "the job asks for glass" if s[0] == GLASS_SITE else "%s for this kind of job (%s)" % ("number %d" % (first.index(s[0]) + 1) if s[0] in first else "not a usual choice", kind)
        ranked.append((place, s, why + (", and they chose from it %d of %d times before" % (landed, landed + missed) if landed + missed else "")))
    return [(s, why) for _, s, why in sorted(ranked, key=lambda r: r[0])]


def main(argv):
    if "--help" in argv or "-h" in argv:
        print(__doc__.strip())
        return 0
    ap = argparse.ArgumentParser(description="Prepare a visit to the sources, using what was learned before.")
    ap.add_argument("subject")
    ap.add_argument("--feeling", default="")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--dir", default=".rda")
    ap.add_argument("--keep", metavar="PATH")
    args = ap.parse_args(argv)
    mark(args.dir, "study.py: looking for the feel")

    if args.keep:
        if not os.path.isfile(args.keep):
            print("%s doesn't exist." % args.keep)
            return 1
        text = read(args.keep)
        problems = note_problems(text)
        if problems:
            print("Not kept: " + "; ".join(problems) + ".")
            return 1
        os.makedirs(library(), exist_ok=True)
        path = os.path.join(library(), slug(args.subject) + ".md")
        known = os.path.exists(path)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        print("%s %s. The next project of this kind starts from it." % ("Updated" if known else "Kept", path))
        return 0

    for path, age in earlier_notes(args.subject):
        text = read(path).strip()
        state = "%d days old: taste may have moved since" % age if age > OLD_DAYS else "%d days old, still fresh: start from it, and look for something new" % age
        print("ALREADY LEARNED  %s (%s)\n\n%s\n" % (path, state, text))

    tried, every = shown(args.dir, "feel"), order(args.subject, args.feeling)
    if os.path.isdir(args.dir):
        with open(os.path.join(args.dir, "kind.txt"), "w", encoding="utf-8") as f:
            f.write(kind_of(args.subject) + "\n")
    left = every if args.all else [(s, why) for s, why in every if s[0].lower() not in tried][:AT_ONCE]
    if len(tried) >= MANY_ROUNDS:
        print("%d rounds and nothing landed. Before another, ask what is missing in them: the mood, the colour, the movement, or the kind of site.\n" % len(tried))
    if not left:
        print("Every gallery was shown. Ask the user for one site, app, film or place they love, or to look around in the browser themselves, and start from that.")
        return 1
    print("OPEN THE FIRST ONE, in a browser tool the user can see. The others are for when it refuses, or for the next round.\n"
          "Give a page 30 seconds. Decline optional cookies. If a site shows a check or a sign-in, don't get around it: take the next.\n")
    for (name, addresses, good_for), why in left:
        print("%s: %s\n  why: %s" % (name, good_for, why))
        for address in addresses:
            searches = [args.subject] + ([args.feeling] if args.feeling else []) if "{" in address else [""]
            for words in searches:
                print("  " + address.format(q=urllib.parse.quote(words), d=slug(words)))
    print("\nTHEN\n1. Look as a designer: what it does to you in three seconds, never how it was built. Look at about twelve, and rank them: does it fit this job; does it match what this user loves (their own words, then .rda/taste.md and\n"
          "   ~/.rda/taste.md); do people admire it (awards, likes, saves, as the page shows them). Keep one that their taste would NOT predict.\n"
          "2. Save the best three to six, as different from each other as you can, with the reason for each in %s.\n"
          "3. Show them numbered, best first, each with one line on why it's for them, and ask. They can answer in four ways:\n"
          "     a number (or parts of several)  |  \"somewhere else\": run this again\n"
          "     \"let me look\": leave the browser open for them, and take the page they stop on  |  a link or a screenshot of their own\n"
          "4. Write the round in %s, with their words. What they found themselves is a round too: Where is \"found by the user\".\n"
          "5. When one lands, go through that site to its end, and take it apart (dissect.mjs)." % (os.path.join(args.dir, "designer.md"), os.path.join(args.dir, "rounds.md")))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
