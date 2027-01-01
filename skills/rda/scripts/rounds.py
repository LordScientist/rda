#!/usr/bin/env python3
"""Choosing in rounds: look a little, show it, listen, and look somewhere else if it isn't right.

Usage:
    python3 rounds.py .rda            before you build: the feel, the system and the font were chosen from pictures
    python3 rounds.py .rda version    before you finish the build: the user chose between the four versions

One round is one place, one visit, a few pictures, one answer. Write each in .rda/rounds.md as it happens:

    | For | Where | Pictures | User said |
    |---|---|---|---|
    | feel | Mobbin | refs/mobbin-1.png, refs/mobbin-2.png, refs/mobbin-3.png | "too plain, show me more" |
    | feel | Awwwards | refs/aww-1.png, refs/aww-2.png, refs/aww-3.png | "number 2" |
    | system | Linear, Stripe, Notion | systems/linear.png, systems/stripe.png, systems/notion.png | "Linear" |
    | part | card: spacex, meta, apple | systems/compare-card.png | "apple's card" |
    | font | specimen | fonts/specimen.png | "the third one" |
    | version | our page | versions/1.png, versions/2.png, versions/3.png, versions/4.png | "two, with the type from four" |

- "For" is feel, system, part, font or version. A part (one card, one button) is optional, and one sheet is enough. Paths start from .rda.
- Every round needs new pictures and the user's own words. There is no fixed number of rounds: one is
  enough when the first one lands.
- Pictures for the feel need the designer's reason, in .rda/designer.md, one line each: what it does to you, never how it's built.
      - refs/aww-1.png: the page holds its breath, then one line of light finds the name | borrow: the silence | https://...
- When the user looked around themselves, or sent a link, write "found by the user" under Where. One picture is enough.
- A gallery that refuses isn't a round. Go to the next one.

What was finally chosen goes in .rda/target.md (gate.py --help shows how).
Exit codes: 0 passed, 1 not yet. Standard library only.
"""
import hashlib
import os
import re
import sys
import time

PICTURE_BYTES = 5000
LEAST = {"feel": 3, "system": 2, "part": 1, "font": 1, "version": 4}  # pictures in a round, so there is something to choose between
OWN_FIND = re.compile(r"(found|sent|brought|shared) by (the user|them)", re.I)
# Words that tell how a page was made. In a reason for choosing it, they mean a developer was looking.
BUILT = re.compile(r"\b(gsap|framer motion|next\.?js|tailwind|webgl|three\.?js|css|javascript|typescript|librar(y|ies)|framework|codebase|code|coded|npm|lighthouse|responsive|components?|(easy|hard|simple|quick) to (build|make|code|implement)|implement\w*|tech stack)\b", re.I)
WHAT = {"feel": "Open one gallery (study.py), and show three to six pictures from it",
        "system": "Show two or three design systems (systems.py)",
        "font": "Show fonts on one sheet (specimen.mjs), or write in target.md that the font comes with the system",
        "version": "Build the first screen four ways, and show them together"}


def read(path):
    if not os.path.isfile(path):
        return ""
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read().replace("**", "")


def mark(folder, what):
    """Note when this happened, so that gate.py where can say what took long. Never in the way: a failure is ignored."""
    try:
        if os.path.isdir(folder):
            with open(os.path.join(folder, "times.tsv"), "a", encoding="utf-8") as f:
                f.write("%d\t%s\n" % (time.time(), " ".join(what.split())))
    except OSError:
        pass


def rounds(folder):
    """Every round written down, oldest first: (kind, where, [pictures], what the user said)."""
    found = []
    for line in read(os.path.join(folder, "rounds.md")).splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.strip().startswith("|") and cells[0].lower() in LEAST:
            kind, where, pictures, said = (cells + ["", "", ""])[:4]
            found.append((kind.lower(), where, [p.strip() for p in pictures.split(",") if p.strip()], said.strip("\"'\u201c\u201d\u2018\u2019 ")))
    return found


def shown(folder, kind):
    """The names of the places or systems already shown, in lower case."""
    return {name.strip().lower() for k, where, _, _ in rounds(folder) if k == kind for name in where.split(",")}


def line_of(folder, name, file="target.md"):
    """What target.md (or another file there) says after "- name:", or ''."""
    m = re.search(r"^\s*[-*] %s: *(\S.*)$" % re.escape(name), read(os.path.join(folder, file)), re.M | re.I)
    return m.group(1).strip() if m else ""


def not_needed(folder, kind):
    """They brought the example themselves, or the font came with the system they chose."""
    if kind == "feel":
        return bool(re.match(r"(they|the user) brought", line_of(folder, "wall"), re.I))
    if kind == "system":
        return bool(re.match(r"(they|the user) (brought|already)", line_of(folder, "system"), re.I))
    return kind == "font" and bool(re.match(r"(it )?comes with the system", line_of(folder, "font"), re.I))


def reasons(folder):
    """What the designer wrote about each picture: {"refs/a.png": "..."}, without what to borrow and the address."""
    found = re.findall(r"^\s*[-*] `?([^\s:`]+\.(?:png|jpe?g|webp|avif))`?: *(.*)$", read(os.path.join(folder, "designer.md")), re.M | re.I)
    return {name: why.split("|")[0].strip() for name, why in found}


def check(folder, kinds):
    """What still has to be done, as plain sentences."""
    todo, seen = [], set()
    every = rounds(folder)
    for kind, where, pictures, said in every:
        new = 0
        for name in pictures:
            path = os.path.join(folder, name)
            if os.path.isfile(path) and os.path.getsize(path) >= PICTURE_BYTES:
                with open(path, "rb") as f:
                    print_ = hashlib.sha256(f.read()).hexdigest()
                new += print_ not in seen
                seen.add(print_)
        if kind not in kinds:
            continue
        least = 1 if kind == "feel" and OWN_FIND.match(where) else LEAST[kind]
        if new < least:
            todo.append("%s, %s: %d new pictures on disk; a round for the %s needs %d." % (kind, where or "no place named", new, kind, least))
        if kind == "feel" and not OWN_FIND.match(where):
            why = reasons(folder)
            bare = [n for n in pictures if len(why.get(n, "").split()) < 5]
            built = [(n, BUILT.search(why[n]).group(0)) for n in pictures if n in why and BUILT.search(why[n])]
            if bare:
                todo.append("%s, %s: designer.md doesn't say what these do to you, in five words or more: %s." % (kind, where, ", ".join(bare)))
            for n, word in built:
                todo.append('%s, %s: "%s" in the reason for %s is how it was built. Look again as a designer: what does it do to you?' % (kind, where, word, n))
        if not re.search(r"\w", said):
            todo.append("%s, %s: show it to the user, wait, and write down what they said." % (kind, where or "no place named"))
    for kind in kinds:
        if not any(k == kind for k, _, _, _ in every) and not not_needed(folder, kind):
            todo.append("No round for the %s yet. %s." % (kind, WHAT[kind]))
    return todo


def main(argv):
    if "--help" in argv or "-h" in argv:
        print(__doc__.strip())
        return 0
    if not argv or len(argv) > 2 or argv[1:] not in ([], ["version"]):
        print(__doc__.strip())
        return 1
    todo = check(argv[0], argv[1:] or ["feel", "system", "font"])
    if todo:
        print("NOT YET (rounds.md):")
        for t in todo:
            print("  - " + t)
        return 1
    print("ROUNDS: %s." % "; ".join("%s from %s" % (k, where) for k, where, _, _ in rounds(argv[0])) if rounds(argv[0]) else "ROUNDS: they brought their own.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
