#!/usr/bin/env python3
"""The two gates. Nothing is made before the first, and nothing is called finished before the second.

Usage:
    python3 gate.py start      every source visited, every tool decided on and installed
    python3 gate.py finish     what inspired each part, what each tool did, and who else has checked it

Reads .rda/ in the current folder (or --dir PATH). Runs looked.py, equipped.py and reviewed.py, which say
exactly what is missing. Exit codes: 0 open, 1 closed.
"""
import os
import sys

import equipped
import looked
import reviewed


def main(argv):
    folder = argv[argv.index("--dir") + 1] if "--dir" in argv else ".rda"
    if not argv or argv[0] not in ("start", "finish"):
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 1
    finish, at = argv[0] == "finish", lambda name: os.path.join(folder, name)
    closed = looked.main([at("research.md")] + ["--used"] * finish)
    closed |= equipped.main([at("skills.md")] + ["--final"] * finish)
    if finish:
        closed |= reviewed.main([at("reviews")])
    print("\nGATE %s." % ("CLOSED" if closed else "OPEN"))
    return closed


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
