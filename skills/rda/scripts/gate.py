#!/usr/bin/env python3
"""The two gates. Nothing is made before the first, and nothing is called finished before the second.

Usage:
    python3 gate.py start      the core tools installed, every source visited, every tool decided on
    python3 gate.py finish     what inspired each part, what each tool did, and who else has checked it

Reads .rda/ in the current folder (or --dir PATH). Runs core.py, looked.py, equipped.py and reviewed.py, which say
exactly what is missing. Exit codes: 0 open, 1 closed.

When something truly can't be done, tell the user what happened and let them decide. Only if they let it go,
write it in .rda/waived.md with their own words. The gate then opens and says so out loud:

    - core playwright: this computer can't run npx. User: "leave Playwright out"
    - sources: five of them refuse this country, so they were not visited. User: "fine, go on without them"
    - inspired: the pictures were lost. User: "just show me the result"
    - tools: skills.sh is down today. User: "skip it"
    - reviewers: this setup can't start subagents. User: "I'll check it myself"
"""
import os
import re
import sys

import core
import equipped
import looked
import reviewed
from study import read


def main(argv):
    if "--help" in argv or "-h" in argv:
        print(__doc__.strip())
        return 0
    folder = (argv + [""])[argv.index("--dir") + 1] if "--dir" in argv else ".rda"
    if not argv or argv[0] not in ("start", "finish") or not folder:
        print(__doc__.strip())
        return 1
    finish, at = argv[0] == "finish", lambda name: os.path.join(folder, name)
    waived = {}
    for line in read(at("waived.md")).splitlines() if os.path.isfile(at("waived.md")) else []:
        m = re.match(r"^\s*[-*] (core [\w-]+|sources|inspired|tools|reviewers): (.+? User: [\"'\u201c\u2018].{2,})$", line.replace("**", ""), re.I)
        if m:
            waived[m.group(1).lower()] = m.group(2)
        elif line.strip().startswith(("-", "*")):
            print("This line in waived.md can't be read: %s\n" % line.strip())
    checks = {"core": lambda: core.main([at("skills.md")] + ["--final"] * finish + ["--without=" + n[5:] for n in waived if n.startswith("core ")]), "sources": lambda: looked.main([at("research.md")]), **({"inspired": lambda: looked.main([at("research.md"), "--inspired"])} if finish else {}),
              "tools": lambda: equipped.main([at("skills.md")] + ["--final"] * finish)}
    if finish:
        checks["reviewers"] = lambda: reviewed.main([at("reviews")])
    closed = [name for name, run in checks.items() if run()]
    let_go = [name for name in waived if name in closed or name.startswith("core ")]
    if set(closed) - set(let_go):
        print("\nGATE CLOSED: %s." % ", ".join(n for n in closed if n not in waived))
        print("Do what is listed. If something truly can't be done, ask the user. Only if they let it go, write in %s:\n"
              '  - %s: <what happened>. User: "<their own words>"' % (at("waived.md"), next(("core <tool>" if n == "core" else n) for n in closed if n not in waived)))
        return 1
    print("\nGATE OPEN" + (", but the user let go of: %s\n%s" % (", ".join(let_go), "\n".join("  %s: %s" % (n, waived[n]) for n in let_go)) if let_go else "."))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
