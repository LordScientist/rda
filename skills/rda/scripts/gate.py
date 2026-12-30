#!/usr/bin/env python3
"""The two gates. Nothing is made before the first, and nothing is called finished before the second.

Usage:
    python3 gate.py start      the core tools installed, every source visited, the target chosen, every tool decided on
    python3 gate.py finish     what inspired each part, what each tool did, who else has checked it, and that the
                               result is a blend: not their old site again, nor the target's twin (same.mjs)

The user picks the target from pictures, before anything is built. Record it in .rda/target.md:

    - have: https://their-current-site.com, a dark page, remembered for the face inside a hat   (or: nothing yet)
    - wall: refs/wall.png
      (wall: they brought it   when the user came with their own example)
    - target: igloo.inc, for its light and the way it opens. User: "number three, the igloo"

Reads .rda/ in the current folder (or --dir PATH). Runs core.py, looked.py, equipped.py and reviewed.py, which say
exactly what is missing. Exit codes: 0 open, 1 closed.

When something truly can't be done, tell the user what happened and let them decide. Only if they let it go,
write it in .rda/waived.md with their own words. The gate then opens and says so out loud:

    - core playwright: this computer can't run npx. User: "leave Playwright out"
    - sources: five of them refuse this country, so they were not visited. User: "fine, go on without them"
    - target: they left the choice to me after seeing the wall. User: "you choose"
    - inspired: the pictures were lost. User: "just show me the result"
    - tools: skills.sh is down today. User: "skip it"
    - blend: they want it close to their old site. User: "keep my colours and my photo"
    - reviewers: this setup can't start subagents. User: "I'll check it myself"
"""
import json
import os
import re
import sys

import core
import equipped
import looked
import reviewed
from study import read


def have(path):
    """What the user already has, as they'd point to it, or ''."""
    m = re.search(r"^\s*[-*] have: *(\S.*)$", read(path).replace("**", "") if os.path.isfile(path) else "", re.M | re.I)
    return m.group(1).strip() if m else ""


NOT_SITES = r"(?:png|jpe?g|webp|gif|svg|pdf|mp4|mov|fig|sketch|psd|xd|js|ts|jsx|tsx|css|md|json|txt|zip|py)"


def address(text):
    """The web address, or page on this computer, named in a line; None for a picture or plain words."""
    for m in re.finditer(r"https?://[^\s,;)\"'>]+|\blocalhost:\d+[^\s,;)\"'>]*|[^\s,;(\"']+\.html?\b|\b(?:[a-z0-9-]+\.)+[a-z]{2,}\b(?:/[^\s,;)\"'>]*)?", text, re.I):
        found = m.group(0).rstrip("./:")
        if not re.search(r"\." + NOT_SITES + "$", found, re.I):
            return found
    return None


def plain(url):
    """One address, however it is written: no scheme, no www, no closing slash, no capitals."""
    return re.sub(r"^(https?://)?(www\.)?", "", url.strip(), flags=re.I).rstrip("./").lower()


def blend(path, report):
    """Was the result put beside the user's own site and the target, and does neither show through?"""
    theirs = have(path)
    if not theirs:
        print("NOT YET. %s doesn't say what the user already had (- have: <address>, or: nothing yet)." % path)
        return 1
    pick = re.search(r"^\s*[-*] target: (.+?) User:", read(path).replace("**", ""), re.M | re.I)
    needed = [a for a in (address(theirs), address(pick.group(1) if pick else "")) if a]
    try:
        with open(report, encoding="utf-8") as f:
            seen = {plain(s["url"]): s["close"] for s in json.load(f)["sources"]}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        seen = {}
    missing, close = [u for u in needed if plain(u) not in seen], [u for u, near in seen.items() if near]
    if missing:
        print("NOT YET. Put the result beside its sources: node scripts/same.mjs <your page> %s" % " ".join("--with " + u for u in needed))
    elif close:
        print("NOT YET. It is too close to %s. Change what same.mjs listed, then run it again." % ", ".join(close))
    else:
        print("BLEND: %s." % ("compared with " + ", ".join(seen) if seen else "no address to measure, so compare the pictures by eye with pair.mjs"))
        return 0
    return 1


def target(path):
    """Did the user see pictures and pick one? What they said before seeing any doesn't count."""
    text = read(path).replace("**", "") if os.path.isfile(path) else ""
    wall = re.search(r"^\s*[-*] wall: *(\S.*?)\s*$", text, re.M | re.I)
    pick = re.search(r"^\s*[-*] target: (.+?) User: [\"'\u201c\u2018](.{2,}?)[\"'\u201d\u2019]?\s*$", text, re.M | re.I)
    places = [wall.group(1), os.path.join(os.path.dirname(path), wall.group(1))] if wall else []
    brought = bool(wall) and re.match(r"(they|the user) brought", wall.group(1), re.I)
    if not have(path):
        print("NOT YET. Open what they already have, past its entrance, and write in %s: - have: <address>, <the one thing people remember>. If there is nothing, - have: nothing yet." % path)
    elif not brought and not any(os.path.isfile(p) and os.path.getsize(p) > 3000 for p in places):
        print("NOT YET. Show the user one picture with the best of what you found, and save it (- wall: <picture> in %s)." % path)
    elif not pick:
        print('NOT YET. Ask which one they wish were theirs, wait, and write it in %s:\n  - target: <which, and what for>. User: "<their own words>"' % path)
    elif re.sub(r"\W+", " ", pick.group(2)).strip().lower() in ("surprise me", "continue", "go on", "go ahead", "proceed", "you choose", "you pick", "up to you", "whatever you think", "anything"):
        print('NOT YET. "%s" doesn\'t pick one. Show the wall and ask which. If they have seen it and still leave it to you, that goes in waived.md as "- target:".' % pick.group(2))
    else:
        print("TARGET: %s" % pick.group(1))
        return 0
    return 1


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
        m = re.match(r"^\s*[-*] (core [\w-]+|sources|target|inspired|tools|reviewers|blend): (.+? User: [\"'\u201c\u2018].{2,})$", line.replace("**", ""), re.I)
        if m:
            waived[m.group(1).lower()] = m.group(2)
        elif line.strip().startswith(("-", "*")):
            print("This line in waived.md can't be read: %s\n" % line.strip())
    checks = {"core": lambda: core.main([at("skills.md")] + ["--final"] * finish + ["--without=" + n[5:] for n in waived if n.startswith("core ")]), "sources": lambda: looked.main([at("research.md")]), "target": lambda: target(at("target.md")), **({"inspired": lambda: looked.main([at("research.md"), "--inspired"])} if finish else {}),
              "tools": lambda: equipped.main([at("skills.md")] + ["--final"] * finish)}
    if finish:
        checks["reviewers"] = lambda: reviewed.main([at("reviews")])
        checks["blend"] = lambda: blend(at("target.md"), at("same.json"))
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
