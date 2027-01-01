#!/usr/bin/env python3
"""Did what the user chose reach the work?

Usage:
    python3 looked.py .rda        before you finish

Reads inspired.md: which picture gave you which part, and whether you went back to it. pair.mjs makes the side by
side pictures.

    | Part of our page | Picture | What it gave us | Side by side | Fixed after looking |
    |---|---|---|---|---|
    | the opening | refs/behance-2.png | one small window of daylight in a dark room | pairs/open-1.png, pairs/open-2.png | ours was lit all over; now only the window is |

At least three parts, each compared at least twice: once to find the gap, once to see that it closed. They may all come
from the one target. Inspiration that can't be pointed at was memory.

It can't tell whether you looked well, only whether you looked. Exit codes: 0 passed, 1 not yet.
Standard library only.
"""
import hashlib
import os
import sys

import rounds
from study import read

SEEN_WORDS, PICTURE_BYTES, PARTS_MIN = 5, 5000, 3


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


def use_problems(folder):
    """Whether inspired.md says which picture gave which part of the work."""
    file = os.path.join(os.path.abspath(folder), "inspired.md")
    if not os.path.isfile(file):
        return ["inspired.md is missing: say which picture gave you which part of the work."]
    # A picture of the source itself isn't a comparison with it.
    kept = [os.path.join(folder, name) for _, _, pictures, _ in rounds.rounds(folder) for name in pictures]
    todo, parts, pairs = [], 0, {print_of(p) for p in kept if os.path.isfile(p)}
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
    if parts < PARTS_MIN:
        todo.append("%d parts point at a picture; it takes at least %d." % (parts, PARTS_MIN))
    return todo


def main(argv):
    if "--help" in argv or "-h" in argv:
        print(__doc__.strip())
        return 0
    if len(argv) != 1:
        print(__doc__.strip())
        return 1
    todo = use_problems(argv[0])
    if todo:
        print("NOT YET. Don't call it finished until this is done:")
        for t in todo:
            print("  - " + t)
        return 1
    print("USED: every part of the work points at what inspired it.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
