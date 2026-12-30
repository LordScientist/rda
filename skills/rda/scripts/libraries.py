#!/usr/bin/env python3
"""Code libraries for an effect or an interface. Skill directories don't list them, so the scout looks here too.

Usage:
    python3 libraries.py "a landing page with a glass header"

Names every library in libraries.json, and searches GitHub for others that make what the brief asks for.
scout.py runs this by itself. Standard library only.
"""
import datetime as dt
import json
import os
import re
import sys
import urllib.parse

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "libraries.json"), encoding="utf-8") as _f:
    LIST = json.load(_f)
# An app that merely looks like glass isn't a library for making it.
LIBRARY = r"\b(librar(y|ies)|components?|controls?|effects?|kits?|hooks?|packages?|studio|generators?|systems?|buttons?|for (react|vue|svelte|the web))\b"
MIN_STARS, MAX_AGE, MOST_SEARCHES = 300, 550, 3


REFUSED = r"\b(no|not|without|avoid|never|don.?t|nothing|hates?|dislikes?)( (a|an|any|the|some|real|want|need|use|add|like|in|of))*( [a-z-]+){1,2}"


def effects_in(brief, how="when"):
    """The effects a brief asks for ('when') or might suit ('maybe'). What it refuses doesn't count."""
    text = re.sub(REFUSED, " ", " ".join(brief.lower().split()))
    return [name for name, e in LIST["effects"].items() if re.search(e[how], text)]


def find(brief, ask):
    """What fits this brief. `ask(path)` returns GitHub's answer as a dict, or None."""
    wanted, maybe, seen, silent = effects_in(brief), effects_in(brief, "maybe"), {}, []
    for name in wanted[:MOST_SEARCHES]:
        data = ask("search/repositories?q=%s&sort=stars&per_page=20" % urllib.parse.quote(LIST["effects"][name]["search"]))
        if data is None:
            silent.append(name)
        for r in (data or {}).get("items") or []:
            seen.setdefault(r["full_name"].lower(), (name, r))
    picks, known = [], set()
    for tool in LIST["always"]:
        r = seen.get(tool["repo"].lower(), (None, {}))[1]
        known.add(tool["repo"].lower())
        picks.append({"id": tool["repo"], "for": tool["for"], "install": tool["install"], "note": tool["note"], "page": "https://github.com/" + tool["repo"],
                      "stars": r.get("stargazers_count"), "effect": tool["effect"], "fits": tool["effect"] in wanted, "maybe": tool["effect"] in maybe, "always": True})
    today, others = dt.datetime.now(dt.timezone.utc), {}
    for repo, (name, r) in seen.items():
        text = "%s %s" % (r.get("name") or "", r.get("description") or "")
        try:
            age = (today - dt.datetime.fromisoformat((r.get("pushed_at") or "").replace("Z", "+00:00"))).days
        except ValueError:
            continue
        if repo in known or r.get("archived") or not r.get("license") or r.get("language") not in LIST["languages"] or (r.get("stargazers_count") or 0) < MIN_STARS or age > MAX_AGE:
            continue
        text = text.lower().replace("-", " ")
        if re.search(r"\b(%s)\b" % LIST["effects"][name]["words"], text) and re.search(LIBRARY, text):
            others.setdefault(name, []).append({"id": r["full_name"], "for": (r.get("description") or "")[:160], "page": "https://github.com/" + r["full_name"], "stars": r["stargazers_count"],
                                                "licence": r["license"].get("spdx_id"), "effect": name, "fits": False, "always": False})
    for rows in others.values():
        picks += sorted(rows, key=lambda p: -p["stars"])[:2]
    return {"effects": wanted, "found": picks, "no_answer": silent}


def readme(repo):
    """The command that saves a library's guide, so it can be read and named under Read."""
    return 'curl -fsSL --create-dirs -o "%s" https://raw.githubusercontent.com/%s/HEAD/README.md' % (os.path.join(".rda", "libraries", repo.split("/")[1], "README.md"), repo)


def lines(result):
    """The same, for people."""
    out, fits = [], [p for p in result["found"] if p["fits"]]
    if fits:
        out.append("LIBRARIES THAT FIT (code for the page, not skills; each needs a decision in skills.md):")
    for p in fits:
        out += ["-  %s%s: %s" % (p["id"], " (%s stars)" % p["stars"] if p["stars"] else "", p["for"]), "   %s" % p["install"], "   Note: %s." % p["note"], "   Read it first: " + readme(p["id"])]
    others = [p for p in result["found"] if not p["always"]]
    if others:
        out.append("ALSO FOUND ON GITHUB (read before choosing):")
        out += ["-  %s (%s stars, %s) for %s: %s" % (p["id"], p["stars"], p["licence"], p["effect"], p["for"]) for p in others]
    maybe = [p for p in result["found"] if p["always"] and p["maybe"] and not p["fits"]]
    if maybe:
        out.append("MIGHT SUIT THIS (look, no decision needed):")
        out += ["-  %s: %s. %s\n   Note: %s." % (p["id"], p["for"], p["install"], p["note"]) for p in maybe]
    rest = [p for p in result["found"] if p["always"] and not p["fits"] and not p["maybe"]]
    if rest:
        out.append("ALWAYS WORTH KNOWING (use one when the design asks for it):")
        out += ["-  %s: %s" % (p["id"], p["for"]) for p in rest]
    if result["no_answer"]:
        out.append("GitHub didn't answer for: %s. The list above still holds; search again later for others." % ", ".join(result["no_answer"]))
    return out


def main(argv):
    if not argv or "--help" in argv or "-h" in argv:
        print(__doc__.strip())
        return 0 if argv else 1
    import scout
    scout.DEADLINE[0] = scout.time.monotonic() + 60
    print("\n".join(lines(find(" ".join(argv), scout.ask_github))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
