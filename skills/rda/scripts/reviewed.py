#!/usr/bin/env python3
"""Did somebody who didn't make it look at it, and was every point answered?

Usage:
    python3 reviewed.py .rda/reviews

The one who built it can't judge it. Send at least two specialists as subagents, each new to the work and
each with one subject (references/specialists.md), then a final one. Each writes a file in .rda/reviews,
under any name. "Looked at" paths start from that folder:

    # Review: motion
    Reviewer: motion specialist, agent a81f
    Looked at: ../look/home-1.png, ../look/home-2.png
    Verdict: fix first
    - The title and the picture move at once, so neither is seen. Answer: fixed, the picture now waits for the title

The reviewer writes the points; you add the answers: fixed, and how, or why not. Points under a heading like
"Good: keep these" or "Not checked" need no answer. The final reviewer adds a line "Round: final", and has to
say "Verdict: ship". Put the agent's id on the Reviewer line, so that two names for one agent count once.
Exit codes: 0 passed, 1 not yet. Standard library only.
"""
import glob
import os
import re
import sys

from study import read

SELF = re.compile(r"^\W*$|\b(me|self|myself|same agent|lead agent|the builder|i did)\b", re.I)
NOT_POINTS = re.compile(r"good|keep|also seen|not checked|could ?n.t check", re.I)


def field(text, name):
    m = re.search(r"^%s:[ \t]*(.*)$" % name, text, re.M | re.I)
    return m.group(1).strip() if m else ""


def points_in(text):
    """The findings: list items, with their wrapped lines, except those under headings such as "Good: keep these"."""
    points, counting = [], True
    for line in text.splitlines():
        if line.startswith("#"):
            counting = not NOT_POINTS.search(line)
        elif re.match(r"[-*] ", line) and counting:
            points.append(line)
        elif points and counting and line.startswith((" ", "\t")) and line.strip():
            points[-1] += " " + line.strip()
    return points


def check(folder):
    files = sorted(glob.glob(os.path.join(folder, "*.md")))
    if not files:
        return ["Nobody has looked at this but the one who made it. Send at least two specialists as subagents now."]
    todo, people, ship = [], set(), False
    for path in files:
        name, raw = os.path.basename(path), read(path)
        text = re.sub(r"^\*\*(\w[\w ]*):\*\*", r"\1:", raw, flags=re.M)  # **Reviewer:** is fine too
        who, verdict, last = field(text, "Reviewer"), field(text, "Verdict").lower(), field(text, "Round").lower().startswith("final")
        points = points_in(text)
        pictures = [os.path.join(folder, p.strip()) for p in field(text, "Looked at").split(",") if p.strip()]
        if SELF.search(who):
            todo.append("%s: the Reviewer line needs a subagent who didn't build it, with its id." % name)
        elif not pictures or not all(os.path.isfile(p) for p in pictures):
            todo.append("%s: say which pictures were looked at, with paths that exist (from %s)." % (name, folder))
        elif not verdict.startswith("ship") and not points:
            todo.append("%s: it says \"%s\" without a single point. Ask for the most serious ones, with the place on the picture." % (name, verdict or "nothing"))
        else:
            agent = re.search(r"\bagent\W+(?:[a-z]+\W+){0,3}?([\w-]*\d[\w-]*)", who, re.I)
            people.add(agent.group(1).lower() if agent else who.lower())
            ship |= last and verdict.startswith("ship")
            if last and not verdict.startswith("ship"):
                todo.append('%s: a final review says "%s". Fix it, change its line to "Round: earlier", and send a new subagent.' % (name, verdict))
        if last and verdict.startswith("ship"):
            continue  # a final yes needs no answers
        waiting = [p for p in points if "answer:" not in p.lower() or len(re.split(r"answer:\**", p, flags=re.I)[-1].split()) < 3]
        if waiting:
            todo.append("%s: %d points have no answer of three words or more. Fix each, or say why not." % (name, len(waiting)))
    if len(people) < 3:
        todo.append("%d separate reviewers; it takes three: two specialists, and a final one who is new to it." % len(people))
    if not ship:
        todo.append('No review with "Round: final" says "Verdict: ship" yet. Fix what was found, then send a new subagent for the final word.')
    return todo


def main(argv):
    if "--help" in argv or "-h" in argv:
        print(__doc__.strip())
        return 0
    if len(argv) != 1:
        print(__doc__.strip())
        return 1
    todo = check(argv[0])
    if todo:
        print("NOT YET. Don't show it as finished until this is done:")
        for t in todo:
            print("  - " + t)
        return 1
    print("REVIEWED: separate reviewers looked, every point was answered, and the last one said ship.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
