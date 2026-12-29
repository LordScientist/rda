#!/usr/bin/env python3
"""Has anybody really looked? A gate to pass before quick takes, and again before direction boards.

Usage:
    python3 looked.py .rda/research.md

Reads the "Where I looked" table and checks it against the pictures on disk:

    | Source | Searched for | Result | Picture | What I saw |
    |---|---|---|---|---|
    | Pinterest | portfolio hero object | opened | refs/pinterest-1.png | a hand holds a folder: one gesture, one light |
    | Mobbin | web portfolio | refused: needs an account, asked the user | | |

- Every site in SITES needs a row: opened, or refused with a real reason. "Not needed", "slow
  connection" and "enough already" are not reasons: wait longer, or use a browser tool.
- At least five must be opened, each with its own picture (a path relative to research.md) and a
  few words on what was seen in it.
- learned.md, beside research.md, must hold what was learned, short enough to work from.

study.py prepares the visit and starts the table.

It can't tell whether you looked well, only whether you looked. Exit codes: 0 passed, 1 not yet.
Standard library only.
"""
import hashlib
import os
import re
import sys

from study import note_problems

# These have to be visited every time. study.py suggests more.
SITES = ["Pinterest", "Cosmos", "Behance", "Dribbble", "Awwwards", "Mobbin", "Figma Community"]
OPENED_MIN, SEEN_WORDS, PICTURE_BYTES = 5, 5, 5000
NOT_A_REASON = re.compile(r"not needed|no need|unnecessary|slow|enough|skip|no time|not relevant|later|n/?a\b", re.I)


def rows(text):
    """The table's rows as {source: [searched, result, picture, saw]}."""
    found = {}
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.strip().startswith("|") and len(cells) >= 3 and not set(cells[0]) <= set("-: ") and cells[0].lower() != "source":
            found[cells[0]] = (cells[1:] + ["", "", ""])[:4]
    return found


def check(path):
    """What still has to be done, as a list of plain sentences, and how many sites were really opened."""
    if not os.path.isfile(path):
        return ["%s doesn't exist. Look first, and write down where." % path], 0
    with open(path, encoding="utf-8") as f:
        table = rows(f.read())
    if not table:
        return ['%s has no "Where I looked" table.' % path], 0
    todo, opened, seen_before = [], 0, set()
    for site in SITES:
        if not any(site.split()[0].lower() in name.lower() for name in table):
            todo.append("%s isn't in the table. Open it, search for the subject and the feeling, and keep a picture." % site)
    for name, (_, result, picture, saw) in table.items():
        if not result and not any(name.lower().startswith(s.split()[0].lower()) for s in SITES):
            continue  # an extra site that study.py suggested and nobody opened
        if not result.lower().startswith("opened"):
            why = re.sub(r"^(refused|blocked|closed)\W*", "", result, flags=re.I)
            if len(why.split()) < 3 or NOT_A_REASON.search(why):
                todo.append('%s: "%s" isn\'t a reason. Wait longer or use a browser tool, then say what really happened.' % (name, why or result))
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
        else:
            opened += 1
        seen_before.add(print_)
    notes = os.path.join(os.path.dirname(os.path.abspath(path)), "learned.md")
    if not os.path.isfile(notes):
        todo.append("learned.md is missing: write down what you learned, or the next stage starts from nothing.")
    else:
        with open(notes, encoding="utf-8") as f:
            todo += ["learned.md: %s." % p for p in note_problems(f.read())]
    if opened < OPENED_MIN:
        todo.append("%d of at least %d sites were really opened and looked at." % (opened, OPENED_MIN))
    return todo, opened


def main(argv):
    if len(argv) != 1:
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 1
    todo, opened = check(argv[0])
    if todo:
        print("NOT YET. Don't make takes or boards until this is done:")
        for t in todo:
            print("  - " + t)
        return 1
    print("LOOKED: %d sites opened, with pictures. Now show the user the best of them before you make anything." % opened)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
