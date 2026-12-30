#!/usr/bin/env python3
"""Were the skills and plugins the scout found really put to use? Finding them isn't the point.

Usage:
    python3 equipped.py .rda/skills.md            before takes and boards: every pick has a decision
    python3 equipped.py .rda/skills.md --final    before you finish: everything installed was used

scout.py --save starts the table, beside scout.json:

    | Name | Decision | Read | Used for |
    |---|---|---|---|
    | bold/web#awwwards | installed | ~/.claude/plugins/cache/.../SKILL.md | planned the scroll, scored the first screen |

Decision is one of:
    installed               the user said yes, and it is on this computer
    already here            it was installed before
    declined by the user    they said no
    dropped: <reason>       you opened its page and it doesn't fit; say why in a few words

For the first two, Read is the path of the instructions you opened, and must exist.
Exit codes: 0 passed, 1 not yet. Standard library only.
"""
import argparse
import json
import os
import re
import sys

import libraries
from study import LAZY


def rows(path):
    table = {}
    if os.path.isfile(path):
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if line.strip().startswith("|") and len(cells) >= 2 and "/" in cells[0]:
                    table[cells[0]] = (cells[1:] + ["", ""])[:3]
    return table


def start_table(path, picks):
    """Add a row for each (id, already installed) that has none. Rows already there are never changed."""
    known, new = rows(path), []
    for name, here in picks:
        if name not in known:
            new.append("| %s | %s| | |\n" % (name, "already here " if here else ""))
    if new:
        fresh, gap = not os.path.isfile(path), ""
        if not fresh:
            with open(path, encoding="utf-8", errors="replace") as f:
                text = f.read()
            gap = "\n" if text and not text.endswith("\n") else ""
        with open(path, "a", encoding="utf-8") as f:
            f.write(gap + ("# Skills and plugins\n\n| Name | Decision | Read | Used for |\n|---|---|---|---|\n" if fresh else "") + "".join(new))


def main(argv):
    if "--help" in argv or "-h" in argv:
        print(__doc__.strip())
        return 0
    ap = argparse.ArgumentParser(description="Check that found skills and plugins were decided on and used.")
    ap.add_argument("table")
    ap.add_argument("--final", action="store_true")
    args = ap.parse_args(argv)
    scout = os.path.join(os.path.dirname(os.path.abspath(args.table)), "scout.json")
    try:
        with open(scout, encoding="utf-8") as f:
            report = json.load(f)
        if not isinstance(report, dict) or "recommended" not in report:
            raise ValueError
    except (OSError, ValueError):
        print("NOT YET. There is no scout.json beside %s: run the scout with --save first." % args.table)
        return 1
    table, todo, ready = rows(args.table), [], 0
    for pick in report.get("recommended", []) + report.get("recommended_plugins", []) + report.get("recommended_libraries", []):
        decision, read, used = table.get(pick["id"], ("", "", ""))
        low = decision.lower()
        if low.startswith(("installed", "already here")):
            if os.path.basename(read) not in ("SKILL.md", "README.md", "AGENTS.md", "plugin.json") or not os.path.isfile(os.path.expanduser(read)):
                todo.append("%s: open its instructions, and put the path of the SKILL.md (or README.md) you read in the table.%s" % (pick["id"], "\n      " + libraries.readme(pick["id"]) if pick.get("always") else ""))
            elif args.final and len(used.split()) < 4:
                todo.append("%s is installed but nothing says what it was used for. Use it where it fits, or remove it and say why." % pick["id"])
            else:
                ready += 1
        elif low.startswith("dropped"):
            why = re.sub(r"^dropped\W*", "", decision, flags=re.I)
            if len(why.split()) < 2 or LAZY.search(why):
                todo.append('%s: "%s" isn\'t a reason. Open its page and say what doesn\'t fit, in two words or more.' % (pick["id"], decision))
        elif not low.startswith("declined"):
            todo.append("%s: no decision yet (installed, already here, declined by the user, or dropped: <why>). Open its page, then ask the user for all installs in one message." % pick["id"])
    if todo:
        print("NOT YET. The scout found these for a reason:")
        for t in todo:
            print("  - " + t)
        return 1
    print("EQUIPPED: every pick has a decision, %d ready to use%s." % (ready, " and used" if args.final else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
