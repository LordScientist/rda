#!/usr/bin/env python3
"""Has anybody really looked, and did it reach the work?

Usage:
    python3 looked.py .rda/research.md           before you make anything
    python3 looked.py .rda/research.md --used    before you finish (--inspired: only the second half)

Reads the "Where I looked" table and checks it against the pictures on disk:

    | Source | Searched for | Result | Picture | What I saw |
    |---|---|---|---|---|
    | Pinterest | portfolio hero object | opened | refs/pinterest-1.png | a hand holds a folder: one gesture, one light |
    | Mobbin | web portfolio | refused: needs an account, asked the user | | |

- Every site in SITES needs a row: opened, or refused with a real reason. "Not needed", "slow
  connection" and "enough already" are not reasons: wait longer, or use a browser tool.
- Refusals happen, but at least three in four must be opened (twelve of the sixteen for a website), each with its own picture (a path relative to research.md) and a
  few words on what was seen in it.
- learned.md, beside research.md, must hold what was learned, short enough to work from.

- The best site of every live gallery you opened must be gone through to the end ("Inside: <site>" rows).

With --used it also reads inspired.md, beside research.md: which picture gave you which part,
and whether you went back to it. pair.mjs makes the side by side pictures.

    | Part of our page | Picture | What it gave us | Side by side | Fixed after looking |
    |---|---|---|---|---|
    | the opening | refs/behance-2.png | one small window of daylight in a dark room | pairs/open-1.png, pairs/open-2.png | ours was lit all over; now only the window is |

At least five parts, from at least four different pictures, each compared at least twice: once to find the
gap, once to see that it closed. Inspiration that can't be pointed at was memory.

study.py prepares the visit and starts the table.

It can't tell whether you looked well, only whether you looked. Exit codes: 0 passed, 1 not yet.
Standard library only.
"""
import hashlib
import os
import re
import sys

from study import LIVE, SITES, is_lazy, note_problems, read

# Every source is visited every time: opened, or refused for a reason that isn't yours.
OPENED_SHARE, SEEN_WORDS, PICTURE_BYTES = 0.75, 5, 5000
PARTS_MIN, SOURCES_MIN = 5, 4


def rows(text):
    """The rows of the "| Source |" table as {source: [searched, result, picture, saw]}. Other tables are left alone."""
    found, inside_it = {}, False
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not line.strip().startswith("|"):
            inside_it = False
        elif cells[0].lower() == "source":
            inside_it = True
        elif inside_it and len(cells) >= 3 and not set(cells[0]) <= set("-: "):
            found[cells[0]] = (cells[1:] + ["", "", ""])[:4]
    return found


def check(path):
    """What still has to be done, as a list of plain sentences, and how many sites were really opened."""
    if not os.path.isfile(path):
        return ["%s doesn't exist. Look first, and write down where." % path], 0
    table = rows(read(path))
    sites = [name for name, _, _ in SITES]
    enough = round(len(sites) * OPENED_SHARE)
    if not table:
        return ['%s has no "Where I looked" table.' % path], 0
    todo, opened, inside, live, seen_before = [], 0, 0, 0, set()
    for site in sites:
        if not any(name.lower() == site.lower() for name in table):
            todo.append("%s isn't in the table. Open it, search for the subject and the feeling, and keep a picture." % site)
    for name, (_, result, picture, saw) in table.items():
        if name.lower().startswith("inside") and not result:
            continue  # counted below
        if not result.lower().startswith("opened"):
            why = re.sub(r"^(refused|blocked|closed)\W*", "", result, flags=re.I)
            if not re.match(r"refused|blocked|closed", result, re.I) and result:
                todo.append('%s: Result has to start with "opened" or "refused: <why>", not "%s".' % (name, result))
            elif is_lazy(why):
                todo.append('%s: "%s" isn\'t a reason. Wait longer or use a browser tool, then say in three words or more what really happened.' % (name, why or result))

            continue
        file = os.path.join(os.path.dirname(os.path.abspath(path)), picture)
        if not picture or not os.path.isfile(file) or os.path.getsize(file) < PICTURE_BYTES:
            todo.append("%s is marked opened, but there is no picture of it%s." % (name, " at " + picture if picture else ""))
            continue
        with open(file, "rb") as f:
            print_ = hashlib.sha256(f.read()).hexdigest()
        if print_ in seen_before:
            todo.append("%s uses the same picture as another site." % name)
        elif len(saw.split()) < SEEN_WORDS:
            todo.append("%s: say what you saw in the picture, in a few words that would fit no other picture." % name)
        elif name.lower().startswith("inside"):
            inside += 1
        else:
            opened += 1
            live += name in LIVE
        seen_before.add(print_)
    notes = os.path.join(os.path.dirname(os.path.abspath(path)), "learned.md")
    if not os.path.isfile(notes):
        todo.append("learned.md is missing: write down what you learned, or the next stage starts from nothing.")
    else:
        todo += ["learned.md: %s." % p for p in note_problems(read(notes))]
    if inside < live:
        todo.append("%d of %d live sites were gone through to the end: the best one from each live gallery you opened. If one refuses, go through another from the same gallery (rows named \"Inside: <site>\")." % (inside, live))
    if opened < enough:
        todo.append("%d of at least %d sites were really opened and looked at." % (opened, enough))
    return todo, opened


def print_of(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def new_pairs(cells, file, seen):
    """Whether this part has two real side by side pictures that no other part has used."""
    prints = set()
    for name in (cells + [""] * 2)[3].split(","):
        path = os.path.join(os.path.dirname(file), name.strip())
        if name.strip() and os.path.isfile(path) and os.path.getsize(path) >= PICTURE_BYTES:
            prints.add(print_of(path))
    fresh = prints - seen
    seen |= prints
    return len(fresh) >= 2


def use_problems(path):
    """Whether inspired.md says which picture gave which part of the work."""
    file = os.path.join(os.path.dirname(os.path.abspath(path)), "inspired.md")
    if not os.path.isfile(file):
        return ["inspired.md is missing: say which picture gave you which part of the work."]
    # A picture of the source itself isn't a comparison with it.
    kept = [os.path.join(os.path.dirname(file), row[2]) for row in rows(read(path) if os.path.isfile(path) else "").values()]
    todo, sources, parts, pairs = [], set(), 0, {print_of(p) for p in kept if os.path.isfile(p)}
    for line in read(file).splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if not line.strip().startswith("|") or len(cells) < 3 or set(cells[0]) <= set("-: ") or cells[1].lower() == "picture":
                continue
            picture = os.path.join(os.path.dirname(file), cells[1])
            if not os.path.isfile(picture):
                todo.append("%s: there is no picture at %s." % (cells[0], cells[1]))
            elif len(cells[2].split()) < SEEN_WORDS:
                todo.append("%s: say what %s gave you, exactly enough to find it in both." % (cells[0], cells[1]))
            elif not new_pairs(cells, file, pairs):
                todo.append("%s: compare it with %s, fix the gap, and compare again: two side by side pictures of its own, made with pair.mjs." % (cells[0], cells[1]))
            elif len((cells + [""] * 2)[4].split()) < SEEN_WORDS:
                todo.append("%s: say what you fixed after looking at the two together." % cells[0])
            else:
                parts += 1
                sources.add(os.path.realpath(picture))
    if parts < PARTS_MIN or len(sources) < SOURCES_MIN:
        todo.append("%d parts from %d pictures; it takes at least %d parts from %d." % (parts, len(sources), PARTS_MIN, SOURCES_MIN))
    return todo


def main(argv):
    if "--help" in argv or "-h" in argv:
        print(__doc__.strip())
        return 0
    used, only = "--used" in argv or "--inspired" in argv, "--inspired" in argv
    argv = [a for a in argv if a not in ("--used", "--inspired")]
    if len(argv) != 1:
        print(__doc__.strip())
        return 1
    todo, opened = ([], 0) if only else check(argv[0])
    if used:
        todo += use_problems(argv[0])
    if todo:
        print("NOT YET. %s until this is done:" % ("Don't call it finished" if used else "Don't make anything"))
        for t in todo:
            print("  - " + t)
        return 1
    if used:
        print("USED: every part of the work points at what inspired it.")
        return 0
    print("LOOKED: %d sites opened, with pictures. Now show the user the best of them before you make anything." % opened)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
