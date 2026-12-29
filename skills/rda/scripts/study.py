#!/usr/bin/env python3
"""Go to the source first: every search ready to open, and what was learned last time.

Usage:
    python3 study.py "portfolio website" --feeling "one light carving a face"
    python3 study.py "portfolio website" --keep .rda/learned.md

The first form
 1. looks in the library (~/.rda/library) for notes from earlier studies of the same kind of thing,
    so nobody pays for the same lesson twice;
 2. prints, for each site people really use for design inspiration, one search for the subject and one
    for the feeling, to open in a browser tool;
 3. starts the "Where I looked" table in .rda/research.md, which looked.py checks later. It never
    changes rows that are already there.

The second form keeps your notes in the library for the next project. Notes are short on purpose: they
cover dozens of pictures, so only the few you are really using have to stay open while you build.

Options:
    --feeling "..."    the feeling in words you could photograph (light, gesture, material, space)
    --research PATH    default .rda/research.md
    --keep PATH        check the notes at PATH and keep them under this subject

Your words go to these sites as searches, so leave out names and anything private.
RDA_LIBRARY changes where the library lives. Standard library only.
Exit codes: 0 done, 1 the notes can't be kept as they are, 2 usage.
"""
import argparse
import os
import re
import sys
import time
import urllib.parse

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
]
HEADINGS = ["What pulls people in", "How it's made", "Seen everywhere", "Worth borrowing"]
MAX_WORDS, OLD_DAYS = 700, 30
# Galleries of real, live sites. The best site from each is gone through to the end, because a cover hides the idea.
LIVE = ["Awwwards", "CSS Design Awards", "The FWA", "Framer Gallery", "Recent", "Minimal Gallery", "Httpster", "One Page Love"]
INSIDE = len(LIVE)
COMMON = set("a an the of for and or with in on to my our your website websites site sites web app apps page pages design".split())


REAL_REASON = re.compile(r"\b(40[134]|429|45\d|5\d\d|captcha|sign[- ]?in|log[- ]?in|account|blocked|blocks|refus\w*|rate.?limit\w*|forbidden|paywall|bot check|human check|shut down|offline)\b", re.I)
LAZY = re.compile(r"\b(not needed|no need|unnecessary|skip(ped)?|no time|not relevant|too slow|slow (connection|network|internet)|enough( \w+)? already|enough references|later|n/a)\b", re.I)


def is_lazy(reason, least=3):
    """Whether a reason is no reason. A real refusal counts, however few words it takes."""
    if LAZY.match(reason.strip()):
        return True
    if REAL_REASON.search(reason):
        return False
    return len(reason.split()) < least or bool(LAZY.search(reason))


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


def start_table(path):
    """Create the table, or add only the sites it doesn't mention yet."""
    text = ""
    if os.path.isfile(path):
        text = read(path)
    rows = ["| %s | | | | |" % name for name, _, _ in SITES if not re.search(r"^\|\s*%s\s*\|" % re.escape(name), text, re.M)]
    rows += ["| Inside: the best of %s | the whole site | | | |" % LIVE[n] for n in range(len(re.findall(r"^\|\s*Inside:", text, re.M)), INSIDE)]
    if not rows:
        return
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    head = "| Source | Searched for | Result | Picture | What I saw |\n|---|---|---|---|---|\n"
    if "| Source |" in text:
        lines = text.splitlines()
        last = next(i for i, line in enumerate(lines) if line.strip().startswith("| Source |"))
        while last + 1 < len(lines) and lines[last + 1].strip().startswith("|"):
            last += 1
        text = "\n".join(lines[: last + 1] + rows + lines[last + 1:]) + "\n"
    else:
        text = (text.rstrip() + "\n\n" if text else "# Research\n") + "## Where I looked\n" + head + "\n".join(rows) + "\n"
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def main(argv):
    if "--help" in argv or "-h" in argv:
        print(__doc__.strip())
        return 0
    ap = argparse.ArgumentParser(description="Prepare a visit to the sources, using what was learned before.")
    ap.add_argument("subject")
    ap.add_argument("--feeling", default="")
    ap.add_argument("--research", default=os.path.join(".rda", "research.md"))
    ap.add_argument("--keep", metavar="PATH")
    args = ap.parse_args(argv)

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
        state = "%d days old: visit every site again, then update it" % age if age > OLD_DAYS else "%d days old, still fresh: use it, and visit the sites for something new, not to learn it again" % age
        print("ALREADY LEARNED  %s (%s)\n\n%s\n" % (path, state, text))

    print("VISIT, in a browser tool the user can see. Loading is the slow part, so open several tabs at once and\n"
          "come back to them. Decline optional cookies. If a site shows a check or a sign-in, don't get around it.\n")
    for name, addresses, good_for in SITES:
        print("%s: %s" % (name, good_for))
        for address in addresses:
            searches = [args.subject] + ([args.feeling] if args.feeling else []) if "{" in address else [""]
            for words in searches:
                print("  " + address.format(q=urllib.parse.quote(words), d=slug(words)))
    start_table(args.research)
    folder = os.path.dirname(args.research) or "."
    print("\nTHEN\n1. Keep a picture of each page and fill in its row in %s.\n2. Write %s, under %d words, with these parts: %s.\n"
          "   Name the source of each point.\n3. Go through the best site of each live gallery (%d of them), to its end, and name it in its row.\n4. Run looked.py on %s, and show the user a wall of the best.\n"
          "5. While you build, keep the pictures you are using open beside the work, compare each part with\n   its picture (pair.mjs), fix, compare again, and keep the record in %s."
          % (args.research, os.path.join(folder, "learned.md"), MAX_WORDS, "; ".join(HEADINGS), INSIDE, args.research, os.path.join(folder, "inspired.md")))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
