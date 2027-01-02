#!/usr/bin/env python3
"""The gates. Each opens once the user has chosen from pictures, so nobody builds for an hour on a guess.

Usage:
    python3 gate.py start      the core tools installed; the feel, the design system and the font chosen; every tool decided on
    python3 gate.py build      the user saw the first screen made four ways, and chose
    python3 gate.py finish     all of that, what inspired each part, what each tool did, who else has checked it, and that
                               the result is a blend: not their old look again, nor the target's twin (same.mjs)
    python3 gate.py launch     only before real visitors come: the facts behind the policies, a check of the site without a
                               FAIL (launch.mjs), the policies read by the user, and their yes. It needs no other gate

launch is optional: ask the user first. When they want no policies, "- policies: none. User: "just the check"" is enough, and
nothing more is asked about them. Otherwise it reads .rda/launch.md: who, visitors, collects, sells, children, policies and live (references/launch.md shows them).
    python3 gate.py where      any time, and first of all when .rda already exists: what was chosen, what comes next,
                               (the one file to open), and which steps took longest. It never blocks anything

What was shown, and what they said, goes in .rda/rounds.md (rounds.py --help). What they chose goes in .rda/target.md:

    - have: https://their-current-site.com, a dark page, remembered for the face inside a hat   (or: nothing yet)
    - target: igloo.inc, for its light and the way it opens. User: "number three, the igloo"
    - system: resend, for its type scale and spacing. User: "the serif one"
    - font: comes with the system. User: "keep it"      (or: Fraunces and Switzer. User: "the second one")
    - version: 2, with the type of 4. User: "two, but the letters from four"
    - wall: they brought it   (only when the user came with their own example, so no gallery was needed)

Several at once are fine: "the light of A, the menu of B". For a page too small for a system, say so to the user, and write
"- system: our own, one page with two buttons" with their words.

Reads .rda/ in the current folder (or --dir PATH). Runs core.py, rounds.py, looked.py, equipped.py and reviewed.py, which
say exactly what is missing. Exit codes: 0 open, 1 closed.

When something truly can't be done, tell the user what happened and let them decide. Only if they let it go,
write it in .rda/waived.md with their own words. The gate then opens and says so out loud:

    - core playwright: this computer can't run npx. User: "leave Playwright out"
    - rounds: no gallery opens on this connection. User: "fine, go on without them"
    - target: they left the choice to me after seeing the pictures. User: "you choose"
    - version: they wanted one, not four. User: "just build it"
    - inspired: the pictures were lost. User: "just show me the result"
    - tools: skills.sh is down today. User: "skip it"
    - blend: they want it close to their old site. User: "keep my colours and my photo"
    - reviewers: this setup can't start subagents. User: "I'll check it myself"
    - measured: the sharing picture comes next week. User: "launch without it"

A secret key that anyone can read, and the yes to going live, can't be let go of.
"""
import json
import os
import re
import sys
import time

import core
import equipped
import looked
import reviewed
import rounds
from study import read, remember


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
            # --own leaves shared words out of the count, so it only holds for the site the user really has
            seen = {plain(s["url"]): s["close"] for s in json.load(f)["sources"] if not s.get("own") or plain(s["url"]) == plain(address(theirs) or "")}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        seen = {}
    missing, close = [u for u in needed if plain(u) not in seen], [u for u, near in seen.items() if near]
    if missing:
        print("NOT YET. Put the result beside its sources: node scripts/same.mjs <your page> %s" % " ".join(("--own " if u == address(theirs) else "--with ") + u for u in needed))
    elif close:
        print("NOT YET. It is too close to %s. Change what same.mjs listed, then run it again." % ", ".join(close))
    else:
        print("BLEND: %s." % ("compared with " + ", ".join(seen) if seen else "no address to measure, so compare the pictures by eye with pair.mjs"))
        return 0
    return 1


NO_CHOICE = ("continue", "go on", "go ahead", "proceed", "anything")
LEFT_TO_YOU = ("surprise me", "you choose", "you pick", "up to you", "whatever you think")


def chosen(folder, name, file="target.md"):
    """What the user chose for this, and their words, or (None, None)."""
    m = re.match(r"(.+?) User: [\"'\u201c\u2018](.{2,}?)[\"'\u201d\u2019]?\s*$", rounds.line_of(folder, name, file), re.I)
    return (m.group(1), m.group(2)) if m else (None, None)


def choice(folder, name, question):
    """Did the user choose this, after seeing pictures? What they said before seeing any doesn't count."""
    path = os.path.join(folder, "target.md")
    what, said = chosen(folder, name)
    bare = re.sub(r"\W+", " ", said or "").strip().lower()
    if name == "target" and not have(path):
        print("NOT YET. Open what they already have, past its entrance, and write in %s: - have: <address>, <the one thing people remember>. If there is nothing, - have: nothing yet." % path)
    elif not what:
        print('NOT YET. Ask %s, wait, and write it in %s:\n  - %s: <which, and what for>. User: "<their own words>"' % (question, path, name))
    elif bare in NO_CHOICE or (name == "target" and bare in LEFT_TO_YOU):
        print('NOT YET. "%s" doesn\'t choose the %s. Show the pictures and ask which.%s' % (said, name, ' If they have seen them and still leave it to you, that goes in waived.md as "- target:".' if name == "target" else ""))
    else:
        print("%s: %s" % (name.upper(), what))
        return 0
    return 1


FACTS = {"who": "who is behind the site, and how to reach them", "visitors": "where the visitors live", "collects": "what it collects, why, how long it is kept, and who else gets it (or: nothing)",
         "sells": "what it sells, and how refunds work (or: nothing)", "children": "whether it is for children"}
STALE = 24 * 3600


def no_policies(folder):
    """The user said, in their own words, that they want none."""
    what, _ = chosen(folder, "policies", "launch.md")
    return bool(what and re.match(r"(none|no|skip\w*|not now)\b", what, re.I))


def facts(folder):
    if no_policies(folder):
        print("FACTS: not needed, the user wants no policies.")
        return 0
    missing = [k for k in FACTS if not re.search(r"\w{2}", rounds.line_of(folder, k, "launch.md")) or "[" in rounds.line_of(folder, k, "launch.md")]
    print("NOT YET. Read the code, ask for the rest in one message, and write in %s:\n%s" % (os.path.join(folder, "launch.md"), "\n".join("  - %s: %s" % (k, FACTS[k]) for k in missing)) if missing else "FACTS: written down.")
    return 1 if missing else 0


def measured(folder, secrets):
    """What launch.mjs found: the public keys, or everything else, which also has to be recent."""
    path = os.path.join(folder, "launch.json")
    try:
        with open(path, encoding="utf-8") as f:
            saved = json.load(f)
        found = [x for x in saved["found"] if x["level"] == "FAIL" and (x["check"] == "secrets") == secrets and not (x["check"] == "policies" and no_policies(folder))]
    except (OSError, ValueError, KeyError, TypeError):
        if not secrets:
            print("NOT YET. Look at the site as a stranger would: node launch.mjs <address> --out %s" % folder)
        return 0 if secrets else 1
    for x in found:
        print("FAIL  %s: %s" % (x["check"], x["text"]))
    old = not secrets and time.time() - os.path.getmtime(path) > STALE
    if old:
        print("NOT YET. The last check is more than a day old: run launch.mjs again.")
    elif not found and not secrets:
        print("MEASURED: %s, %d pages." % (saved.get("address"), len(saved.get("pages", []))))
    return 1 if found or old else 0


def agreed(folder, name, question):
    what, said = chosen(folder, name, "launch.md")
    if not what or "[" in what or re.sub(r"\W+", " ", said).strip().lower() in ("continue", "proceed", "anything") + LEFT_TO_YOU:
        print('NOT YET. Ask %s, wait, and write in %s:\n  - %s: <which>. User: "<their own words>"' % (question, os.path.join(folder, "launch.md"), name))
        return 1
    print("%s: %s" % (name.upper(), what))
    return 0


STEPS = [  # (what is missing, what to do, how to tell that it's done)
    ("steps/1-understand.md", "ask the two to four questions, and write .rda/brief.md", lambda d: os.path.isfile(os.path.join(d, "brief.md"))),
    ("steps/2-equip.md", "core.py: connect the Playwright browser first, and start scout.py in the background", lambda d: os.path.isfile(os.path.join(d, "skills.md"))),
    ("steps/3-choose.md, the feel", "study.py: one gallery, three to six pictures, ask", lambda d: chosen(d, "target")[0]),
    ("steps/3-choose.md, the design system", "systems.py: three at a time, drawn", lambda d: chosen(d, "system")[0]),
    ("steps/3-choose.md, the font", "ask whether the system's font stays", lambda d: chosen(d, "font")[0]),
    ("steps/4-take-apart.md", "dissect.mjs on the chosen site, then DESIGN.md", lambda d: os.path.isfile(os.path.join(d, "match", "build-sheet.md")) or os.path.isfile(os.path.join(os.path.dirname(os.path.abspath(d)), "DESIGN.md"))),
    ("steps/5-four-versions.md", "build the first screen four ways, show them together, ask, then gate.py build", lambda d: chosen(d, "version")[0]),
    ("steps/6-match.md", "pair.mjs, and the table in inspired.md", lambda d: os.path.isfile(os.path.join(d, "inspired.md"))),
    ("steps/7-theirs.md", "same.mjs, and show it live", lambda d: os.path.isfile(os.path.join(d, "same.json"))),
    ("steps/9-finish.md", "audit_page.mjs, the reviewers, then gate.py finish", lambda d: os.path.isdir(os.path.join(d, "reviews"))),
]


def minutes(seconds):
    return "%d h %02d min" % (seconds // 3600, seconds % 3600 // 60) if seconds >= 3600 else "%d min" % round(seconds / 60)


def where(folder):
    """Where this project stands, for a new chat, a dropped connection, or the next morning."""
    if not os.path.isdir(folder):
        print("No .rda folder here: a new project. Open steps/1-understand.md.")
        return 0
    print("CHOSEN")
    picks = [(m.group(1), m.group(2)) for m in re.finditer(r"^\s*[-*] ([\w -]+): *(\S.*)$", rounds.read(os.path.join(folder, "target.md")), re.M)]
    print("\n".join("  %s: %s" % p for p in picks) or "  nothing yet")
    every = rounds.rounds(folder)
    if every:
        print("LAST SHOWN\n  %s from %s. They said: %s" % (every[-1][0], every[-1][1], every[-1][3] or "nothing yet: show it again and ask"))
    todo = next(((name, how) for name, how, done in STEPS if not done(folder)), None)
    print("NEXT\n  %s" % ("open %s: %s" % todo if todo else "Everything was started. Run gate.py finish to see what is left. Going live comes after that, and is optional."))
    marks = [line.split("\t", 1) for line in rounds.read(os.path.join(folder, "times.tsv")).splitlines() if re.match(r"\d+\t", line)]
    gaps = sorted(((int(b[0]) - int(a[0]), a[1], b[1]) for a, b in zip(marks, marks[1:])), reverse=True)[:3]
    if gaps and gaps[0][0] >= 60:
        print("TOOK LONGEST (waiting for answers counts too)")
        for seconds, a, b in gaps:
            if seconds >= 60:
                print("  %s between %s and %s" % (minutes(seconds), a, b))
        print("  %s in all, so far" % minutes(int(marks[-1][0]) - int(marks[0][0])))
    return 0


def main(argv):
    if "--help" in argv or "-h" in argv:
        print(__doc__.strip())
        return 0
    folder = (argv + [""])[argv.index("--dir") + 1] if "--dir" in argv else ".rda"
    if not argv or argv[0] not in ("start", "build", "finish", "launch", "where") or not folder:
        print(__doc__.strip())
        return 1
    finish, build, at = argv[0] == "finish", argv[0] == "build", lambda name: os.path.join(folder, name)
    rounds.mark(folder, "gate.py %s" % argv[0])
    if argv[0] == "where":
        return where(folder)
    waived = {}
    for line in read(at("waived.md")).splitlines() if os.path.isfile(at("waived.md")) else []:
        m = re.match(r"^\s*[-*] (core [\w-]+|rounds|target|system|font|version|inspired|tools|reviewers|blend|facts|measured|policies): (.+? User: [\"'\u201c\u2018].{2,})$", line.replace("**", ""), re.I)
        if m:
            waived[m.group(1).lower()] = m.group(2)
        elif line.strip().startswith(("-", "*")):
            print("This line in waived.md can't be read: %s\n" % line.strip())
    version = lambda: rounds.main([folder, "version"]) or choice(folder, "version", "which of the four they want built")
    launch = {"secrets": lambda: measured(folder, True), "facts": lambda: facts(folder), "measured": lambda: measured(folder, False),
              "policies": lambda: agreed(folder, "policies", "the user to read every policy, and whether it is right"), "live": lambda: agreed(folder, "live", "whether to put it online for everyone now")}
    checks = launch if argv[0] == "launch" else {"version": version} if build else {
        "core": lambda: core.main([at("skills.md")] + ["--final"] * finish + ["--without=" + n[5:] for n in waived if n.startswith("core ")]),
        "rounds": lambda: rounds.main([folder]),
        "target": lambda: choice(folder, "target", "which one they wish were theirs"),
        "system": lambda: choice(folder, "system", "which design system they want"),
        "font": lambda: choice(folder, "font", "whether the system's font stays"),
        "tools": lambda: equipped.main([at("skills.md")] + ["--final"] * finish)}
    if finish:
        checks.update(version=version, inspired=lambda: looked.main([folder]), reviewers=lambda: reviewed.main([at("reviews")]), blend=lambda: blend(at("target.md"), at("same.json")))
    closed = [name for name, run in checks.items() if run()]
    let_go = [name for name in waived if name in closed or name.startswith("core ")]
    if set(closed) - set(let_go):
        print("\nGATE CLOSED: %s." % ", ".join(n for n in closed if n not in waived))
        if argv[0] == "launch" and set(closed) - set(let_go) <= {"secrets", "live"}:
            return 1
        print("Do what is listed. If something truly can't be done, ask the user. Only if they let it go, write in %s:\n"
              '  - %s: <what happened>. User: "<their own words>"' % (at("waived.md"), next(("core <tool>" if n == "core" else n) for n in closed if n not in waived and n not in ("secrets", "live"))))
        return 1
    if argv[0] == "start" and "target" not in closed:
        remember(folder, [where_ for kind, where_, _, _ in rounds.rounds(folder) if kind == "feel"])
    print("\nGATE OPEN" + (", but the user let go of: %s\n%s" % (", ".join(let_go), "\n".join("  %s: %s" % (n, waived[n]) for n in let_go)) if let_go else "."))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
