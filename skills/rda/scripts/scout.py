#!/usr/bin/env python3
"""Scout the open skills ecosystem for the best skills for a design job, right now.

Usage:
    python3 scout.py "typography" "landing page design" "design critique"
    python3 scout.py --top 10 --save .rda/scout.json "logo design" "svg"
    python3 scout.py --json "color palette"

For each query it searches the skills.sh directory, merges the results, looks
up each skill's GitHub repository, and ranks the results for each query
separately: relevance first, popularity second. Skills whose name contains a
specific word of the query (marked *) come first, then the rest; within each
group, by score:

    score = log10(installs + 1) + 0.5 * log10(stars + 1) - penalties

Installs count each individual skill. Stars count the whole repository, which
inflates big collections, so they weigh half as much. Penalty: -1 if the
repository hasn't been updated for a year. Archived or deleted repositories
are dropped. A missing licence is flagged, not penalised.

Popularity is not relevance. Search results include popular skills that only
brush against the query, so read the SKILL.md of the top candidates before
recommending any of them.

GitHub allows 60 anonymous lookups an hour. Set GITHUB_TOKEN (or GH_TOKEN), or
sign in to the GitHub CLI (`gh auth login`), which the script uses when the
anonymous limit runs out. Uses only the Python standard library. Exit codes: 0 results found, 1 nothing
found, 2 bad usage, 3 the skills directory couldn't be reached.
"""

import argparse
import datetime as dt
import json
import math
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

SEARCH = "https://skills.sh/api/search?q=%s&limit=%d"
GITHUB = "https://api.github.com/repos/%s"
MAX_GITHUB_LOOKUPS = 40  # keeps an unauthenticated run inside GitHub's hourly limit


def get_json(url, headers=None):
    """Return (status, parsed JSON or None); status 0 on network failure."""
    req = urllib.request.Request(url, headers={"User-Agent": "rda-scout", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        return err.code, None
    except (urllib.error.URLError, TimeoutError, ValueError):
        return 0, None


def search(query, limit):
    status, data = get_json(SEARCH % (urllib.parse.quote(query), limit))
    if status != 200 or not data:
        return None
    return data.get("skills", [])


def gh_api(path):
    """Call the GitHub CLI if it is installed and signed in."""
    try:
        out = subprocess.run(["gh", "api", path], capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return 0, None
    if out.returncode == 0:
        try:
            return 200, json.loads(out.stdout)
        except ValueError:
            return 0, None
    return (404 if "Not Found" in out.stderr else 403), None


def github_repo(source, token):
    """Look up owner/repo on GitHub. Returns a dict, or None if not a GitHub source."""
    parts = source.split("/")
    if len(parts) != 2 or "." in parts[0]:
        return None  # e.g. a website source such as "design.how"
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    status, data = get_json(GITHUB % source, headers)
    if status in (403, 429) and not token and shutil.which("gh"):
        # Out of anonymous lookups: ask the GitHub CLI, which uses the user's own sign-in.
        status, data = gh_api("repos/" + source)
    if status == 404:
        return {"gone": True}
    if status != 200 or not data:
        return {"error": "GitHub HTTP %d" % status, "rate_limited": status in (403, 429)}
    return {
        "repo": data.get("full_name"),
        "stars": data.get("stargazers_count", 0),
        "pushed_at": data.get("pushed_at"),
        "archived": data.get("archived", False),
        "licence": (data.get("license") or {}).get("spdx_id") or "none",
        "description": data.get("description") or "",
    }


GENERIC_WORDS = {"design", "designs", "designer", "skill", "skills", "agent", "agents",
                 "create", "make", "build", "builder", "best", "good", "pro", "with", "your"}


def name_matches(skill, query):
    """True if a specific word of the query appears in the skill's name.
    Generic words like "design" are ignored: nearly every candidate has them."""
    name = (skill.get("skillId") or "").lower()
    words = [w for w in query.lower().split() if len(w) > 2 and w not in GENERIC_WORDS]
    return any(w in name for w in words)


def score(skill, now, query=None):
    installs = skill.get("installs") or 0
    gh = skill.get("github") or {}
    stars = gh.get("stars") or 0
    s = math.log10(installs + 1) + 0.5 * math.log10(stars + 1)
    pushed = gh.get("pushed_at")
    if pushed:
        age = now - dt.datetime.fromisoformat(pushed.replace("Z", "+00:00"))
        skill["days_since_update"] = age.days
        if age.days > 365:
            s -= 1
    return round(s, 2)


def main(argv):
    ap = argparse.ArgumentParser(description="Rank skills for a design job by installs and stars.")
    ap.add_argument("queries", nargs="+", help="what to search for, e.g. 'typography'")
    ap.add_argument("--per-query", type=int, default=25, help="results to fetch per query (default 25)")
    ap.add_argument("--top", type=int, default=8, help="ranked results to show per query (default 8)")
    ap.add_argument("--json", action="store_true", help="print JSON instead of a table")
    ap.add_argument("--save", metavar="PATH", help="also save the results as JSON, e.g. .rda/scout.json")
    args = ap.parse_args(argv)

    with ThreadPoolExecutor(max_workers=min(8, len(args.queries))) as pool:
        batches = list(pool.map(lambda q: search(q, args.per_query), args.queries))
    if all(b is None for b in batches):
        print("Could not reach skills.sh. Fall back to `npx skills find <query>` or a web search.", file=sys.stderr)
        return 3

    skills = {}
    for query, batch in zip(args.queries, batches):
        for item in batch or []:
            entry = skills.setdefault(item["id"], dict(item, matched=[]))
            entry["matched"].append(query)

    # Look up GitHub for the most-installed repositories first.
    sources = sorted({s["source"] for s in skills.values()},
                     key=lambda src: -max(s.get("installs") or 0 for s in skills.values() if s["source"] == src))
    sources = sources[:MAX_GITHUB_LOOKUPS]
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    with ThreadPoolExecutor(max_workers=8) as pool:
        repos = dict(zip(sources, pool.map(lambda src: github_repo(src, token), sources)))

    if any(r and r.get("rate_limited") for r in repos.values()):
        print("Note: GitHub's hourly lookup limit was reached, so some star counts are missing (shown as ?).\n"
              "Set GITHUB_TOKEN, sign in with `gh auth login`, or try again later.", file=sys.stderr)

    now = dt.datetime.now(dt.timezone.utc)
    ranked = []
    for s in skills.values():
        gh = repos.get(s["source"])
        if gh and (gh.get("gone") or gh.get("archived")):
            continue  # it left the ecosystem; don't recommend it
        s["github"] = gh if gh and "error" not in gh else None
        s["install"] = "npx skills add %s --skill %s" % (s["source"], s["skillId"])
        s["page"] = "https://skills.sh/%s/%s" % (s["source"], s["skillId"])
        ranked.append(s)
    # Rank within each query, so one very popular area can't crowd out the others.
    by_query = {}
    for q in args.queries:
        rows = [dict(s, score=score(s, now, q), name_match=name_matches(s, q)) for s in ranked if q in s["matched"]]
        # Relevance first, popularity second: skills named for the job lead,
        # each group ordered by score.
        rows.sort(key=lambda s: (not s["name_match"], -s["score"]))
        by_query[q] = rows[: args.top]

    if args.save:
        os.makedirs(os.path.dirname(os.path.abspath(args.save)), exist_ok=True)
        with open(args.save, "w") as f:
            json.dump({"scouted_at": now.isoformat(timespec="seconds"), "results": by_query}, f, indent=2)

    if args.json:
        print(json.dumps(by_query, indent=2))
    else:
        for query, rows in by_query.items():
            print("\n## %s" % query)
            if not rows:
                print("   (nothing found)")
                continue
            print("%-5s %-9s %-8s %-10s %-9s %s" % ("score", "installs", "stars", "updated", "licence", "skill (* = named for the job)"))
            for s in rows:
                gh = s["github"] or {}
                days = s.get("days_since_update")
                print("%-5.2f %-9s %-8s %-10s %-9s %s/%s%s" % (
                    s["score"], s["installs"], gh.get("stars", "?"),
                    "%dd ago" % days if days is not None else "?",
                    gh.get("licence", "?")[:9], s["source"], s["skillId"],
                    " *" if s["name_match"] else ""))
        print("\nPopularity is not relevance: read each candidate's SKILL.md before recommending it.")
    return 0 if any(by_query.values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
