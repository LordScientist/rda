#!/usr/bin/env python3
"""Scout the skills ecosystem for the best skills for one design request, right now.

Usage:
    python3 scout.py --brief "portfolio site for a ceramic artist, bold fonts"
    python3 scout.py --brief "logo for a coffee roastery" --kind logo
    python3 scout.py --brief "..." --need "tailwind" --save .rda/scout.json

What it does, in order:

 1. Builds many short searches: a fixed set for the kind of job (website or
    logo) plus searches made from the brief's own words and any --need given.
    The directory returns nothing for long phrases, so volume comes from many
    short queries.
 2. Collects every result from skills.sh (often several hundred skills).
 3. Reads the description and security-audit verdicts of the most promising
    candidates from their skills.sh pages, and GitHub stars and activity for
    their repositories.
 4. Scores each candidate for each need:
        relevance (0-1): how well its name and description match the need and
                         the brief; off-topic skills (video, audio, slides...)
                         are cut down unless the brief asks for them
        quality   (0-1): installs, GitHub stars, recent updates, audits
        final          = 0.55 * relevance + 0.45 * quality
    Only candidates with relevance >= 0.45 and no failed audit are eligible,
    and only eligible ones with a final score >= 0.6 are recommended.
 5. Prints a ranked table per need and a RECOMMENDED list: the best eligible
    skill per need, at most --max-picks in total, with install commands, and
    marks skills that are already installed.

Scores are evidence, not verdicts: open the top picks' SKILL.md before use.

The run stops making network calls after --budget seconds (default 180) and
reports what it skipped, so a slow network can't stall it. GitHub allows 60
anonymous lookups an hour; set GITHUB_TOKEN or GH_TOKEN, or
sign in to the GitHub CLI (`gh auth login`), which is used when the limit
runs out. Standard library only. Exit codes: 0 picks found, 1 nothing
eligible, 2 bad usage, 3 skills.sh unreachable.
"""

import argparse
import datetime as dt
import glob
import html
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

SEARCH_URL = "https://skills.sh/api/search?q=%s&limit=%d"
PAGE_URL = "https://skills.sh/%s/%s"
GITHUB_URL = "https://api.github.com/repos/%s"
UA = "Mozilla/5.0 (compatible; rda-scout)"

# Each need: the searches to run, and the words that show a skill serves it.
NEEDS = {
    "website": {
        "typography": (["typography", "font pairing", "typeface", "web fonts"],
                       {"typography", "typographic", "font", "fonts", "typeface", "type scale", "typesetting", "lettering"}),
        "visual design": (["web design", "frontend design", "landing page", "ui design", "awwwards"],
                          {"web design", "frontend", "landing", "ui design", "visual design", "website", "aesthetic", "interface"}),
        "layout": (["layout", "responsive design", "spacing"],
                   {"layout", "grid", "spacing", "responsive", "whitespace", "composition"}),
        "color": (["color palette", "color theory"],
                  {"color", "colour", "colors", "palette", "palettes", "color system"}),
        "critique": (["design critique", "design review", "ui audit", "design polish"],
                     {"critique", "review", "audit", "polish", "slop", "heuristic", "feedback"}),
        "accessibility": (["accessibility", "wcag"],
                          {"accessibility", "accessible", "a11y", "wcag", "contrast", "screen reader"}),
    },
    "logo": {
        "logo": (["logo", "logo design", "logo designer"],
                 {"logo", "logos", "logotype", "wordmark", "monogram", "brand mark", "lettermark"}),
        "vector": (["svg", "vector graphics", "svg design"],
                   {"svg", "vector", "paths", "bezier"}),
        "brand identity": (["brand identity", "branding", "visual identity"],
                           {"brand identity", "branding", "visual identity", "identity", "brand"}),
    },
}
# Words that show a skill is about this kind of job at all (used for brief matches).
KIND_TERMS = {
    "website": {"website", "websites", "web", "site", "landing", "page", "frontend", "ui", "portfolio"},
    "logo": {"logo", "logos", "brand", "branding", "mark", "identity", "wordmark", "monogram"},
}
OPTIONAL_NEEDS = {  # added only when the brief mentions them
    "motion": (["motion design", "web animation", "scroll animation"],
               {"motion", "animation", "animate", "transition", "scroll"},
               {"motion", "animation", "animated", "animate", "scroll", "interactive"}),
    "design system": (["design system", "design tokens"],
                      {"design system", "tokens", "component library", "theme"},
                      {"system", "tokens", "components", "component"}),
    "icon": (["icon design", "favicon", "app icon"],
             {"icon", "icons", "favicon", "app icon"},
             {"icon", "icons", "favicon", "app"}),
}
STACKS = {"react", "nextjs", "next.js", "vue", "nuxt", "svelte", "astro", "tailwind", "shadcn",
          "html", "css", "wordpress", "shopify", "webflow", "flutter", "swiftui", "figma"}
OFF_TOPIC = {"video", "audio", "sound", "music", "podcast", "voice", "slides", "presentation",
             "powerpoint", "pptx", "excel", "spreadsheet", "docx", "game", "games", "tiktok",
             "youtube", "outro", "intro", "seo", "email", "newsletter", "database", "sql",
             "trading", "finance", "resume", "3d", "lottie", "remotion", "code review",
             "official brand", "blender"}
LOGO_OFF_TOPIC = {"animation", "animated", "motion", "illustration", "illustrations", "cartoon",
                  "ios", "xcode", "sf symbols", "android"}
# Platforms a website brief doesn't want unless it names them.
WEBSITE_OFF_TOPIC = {"flutter", "swiftui", "android", "ios", "kotlin", "react native",
                     "jetpack compose", "unity", "wpf", "winui"}
STOPWORDS = set("""a an the and or for with without of to in on at by from me my our we us you your
i it its this that these those be is are was were make made build create design designs designed
want need like some something cool nice good great best beautiful modern simple clean new site
website web page pages app logo please can could would should will just really very also using use
about into over more most so than then them they their thing stuff help give get one two three
small big little large called named local company business brand our its own startup shop""".split())

ELIGIBLE_RELEVANCE = 0.45
RECOMMEND_MIN = 0.6  # below this, show the skill but do not recommend it


# ---------------------------------------------------------------- network

DEADLINE = [float("inf")]  # set from --budget; past it, network calls are skipped
SKIPPED = []                # one entry per call skipped for time


def remaining():
    return DEADLINE[0] - time.monotonic()


def fetch(url, accept_json=True, headers=None):
    """GET a URL. Each request waits at most 12 seconds, and none start once the
    run's time budget is spent, so a flaky network can't stall the run."""
    if remaining() <= 1:
        SKIPPED.append(url)
        return 0, None
    req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=min(12, remaining())) as resp:
            body = resp.read().decode("utf-8", "replace")
            return resp.status, (json.loads(body) if accept_json else body)
    except urllib.error.HTTPError as err:
        return err.code, None
    except (urllib.error.URLError, TimeoutError, ValueError, ConnectionError):
        return 0, None


def search(query, limit):
    """Results for one search, or None if the directory didn't answer (after one retry)."""
    for _ in range(2):
        status, data = fetch(SEARCH_URL % (urllib.parse.quote(query), limit))
        if status == 200 and data:
            return data.get("skills", [])
    return None


def read_page(skill):
    """Description and security-audit verdicts from the skill's skills.sh page."""
    for _ in range(2):  # one retry: a missing description would wrongly sink a good skill
        if remaining() <= 1:
            SKIPPED.append(skill["id"])
            return {}
        status, page = fetch(PAGE_URL % (skill["source"], skill["skillId"]), accept_json=False)
        if status == 200 and page:
            break
    else:
        return {}
    out = {}
    # The structured data holds the full description; the meta tag is cut short.
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S):
        try:
            data = json.loads(block)
        except ValueError:
            continue
        if isinstance(data, dict) and data.get("description"):
            out["description"] = data["description"]
            break
    if "description" not in out:
        m = re.search(r'<meta name="description" content="([^"]*)"', page)
        if m:
            out["description"] = html.unescape(m.group(1))
    i = page.find("Security Audits")
    if i != -1:
        text = re.sub(r"<[^>]+>", "|", page[i:i + 4000])
        cells = [c.strip() for c in text.split("|") if c.strip()]
        audits = {}
        for name, verdict in zip(cells[1::2], cells[2::2]):
            if name in ("Browse", "All skills"):
                break
            audits[html.unescape(name)] = verdict
        out["audits"] = audits
    return out


def gh_cli(path):
    if remaining() <= 1:
        return 0, None
    try:
        res = subprocess.run(["gh", "api", path], capture_output=True, text=True, timeout=min(15, remaining()))
    except (OSError, subprocess.TimeoutExpired):
        return 0, None
    if res.returncode == 0:
        try:
            return 200, json.loads(res.stdout)
        except ValueError:
            return 0, None
    return (404 if "Not Found" in res.stderr else 403), None


def github_repo(source, token):
    parts = source.split("/")
    if len(parts) != 2 or "." in parts[0]:
        return None  # not a GitHub source (e.g. a website)
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    status, data = fetch(GITHUB_URL % source, headers=headers)
    if status in (403, 429) and not token and shutil.which("gh"):
        status, data = gh_cli("repos/" + source)
    if status == 404:
        return {"gone": True}
    if status != 200 or not data:
        return {"error": status, "rate_limited": status in (403, 429)}
    return {"stars": data.get("stargazers_count", 0), "pushed_at": data.get("pushed_at"),
            "archived": data.get("archived", False),
            "licence": (data.get("license") or {}).get("spdx_id") or "none"}


# ---------------------------------------------------------------- text

def words(text):
    return re.findall(r"[a-z0-9][a-z0-9.+-]*", text.lower())


def has_term(text, term):
    return re.search(r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])", text) is not None


def brief_keywords(brief):
    """Meaningful words of the brief. Capitalised words after the first word are
    treated as names ("Ember & Oak") and skipped: they don't describe the job."""
    names = {w.lower() for w in re.findall(r"(?<=\s)[A-Z][a-zA-Z]+", " " + brief)[1:]}
    seen = []
    for w in words(brief):
        w = w.strip(".-")
        if len(w) > 2 and w not in STOPWORDS and w not in names and w not in seen:
            seen.append(w)
    return seen


def guess_kind(brief):
    b = " " + brief.lower() + " "
    return "logo" if re.search(r"\b(logo|logomark|wordmark|monogram|brand mark|emblem)\b", b) else "website"


# ---------------------------------------------------------------- scoring

def relevance(text, need_terms, keywords, off_topic, brief_words, name=None, require=None):
    """Score 0-1. `text` is name plus description; `name` is the name alone.
    A need word in the name is strong evidence (0.6); each one in the description
    adds 0.25. An off-topic word in the name (a video skill) cuts the score hard;
    one only in the description (a passing mention) cuts it gently. If `require`
    is given, the text must contain one of those words or the score is 0."""
    name = name if name is not None else text
    if require and not any(has_term(text, t) for t in require):
        return 0.0, [], [], []
    hits = [t for t in need_terms if has_term(text, t)]
    in_name = any(has_term(name, t) for t in hits)
    in_desc = [t for t in hits if not has_term(name, t)]
    need_rel = min(1.0, (0.6 if in_name else 0.0) + 0.25 * len(in_desc))
    kw = [k for k in keywords if has_term(text, k)]
    brief_rel = min(1.0, len(kw) / max(1, min(3, len(keywords)))) if keywords else 0.0
    score = 0.8 * need_rel + 0.2 * brief_rel
    off = [t for t in off_topic if has_term(text, t) and t not in brief_words]
    if off:
        score *= 0.25 if any(has_term(name, t) for t in off) else 0.7
    return round(score, 3), hits, kw, off


def quality(skill, now):
    inst = min(1.0, math.log10((skill.get("installs") or 0) + 1) / 6.0)   # 1M installs = 1.0
    gh = skill.get("github") or {}
    flags = []
    if gh.get("stars") is not None:
        star = min(1.0, math.log10(gh["stars"] + 1) / 5.0)                # 100k stars = 1.0
        q = 0.6 * inst + 0.4 * star
    else:
        q = inst
        flags.append("stars unknown")
    if gh.get("pushed_at"):
        days = (now - dt.datetime.fromisoformat(gh["pushed_at"].replace("Z", "+00:00"))).days
        skill["days_since_update"] = days
        if days > 365:
            q -= 0.15
            flags.append("not updated for a year")
    if gh.get("licence") == "none":
        flags.append("no licence")
    verdicts = [v.lower() for v in (skill.get("audits") or {}).values()]
    if any("fail" in v for v in verdicts):
        flags.append("FAILED AUDIT")
    elif any("warn" in v or "risk" in v for v in verdicts):
        q -= 0.1
        flags.append("audit warning")
    elif verdicts and all("pass" in v for v in verdicts):
        q += 0.05
    return round(max(0.0, min(1.0, q)), 3), flags


def installed_skills(project_dir):
    names = set()
    home = os.path.expanduser("~")
    patterns = [os.path.join(d, "*", "SKILL.md") for d in (
        os.path.join(home, ".claude", "skills"), os.path.join(home, ".agents", "skills"),
        os.path.join(home, ".codex", "skills"), os.path.join(project_dir, ".claude", "skills"),
        os.path.join(project_dir, ".agents", "skills"))]
    patterns.append(os.path.join(home, ".claude", "plugins", "**", "skills", "*", "SKILL.md"))
    for pattern in patterns:
        for path in glob.glob(pattern, recursive=True)[:2000]:
            try:
                with open(path, encoding="utf-8", errors="replace") as f:
                    m = re.search(r"^name:\s*['\"]?([^'\"\n]+)", f.read(2000), re.M)
                names.add((m.group(1) if m else os.path.basename(os.path.dirname(path))).strip())
            except OSError:
                pass
    return names


# ---------------------------------------------------------------- main

def main(argv):
    ap = argparse.ArgumentParser(description="Find, score and recommend skills for a design request.")
    ap.add_argument("--brief", required=True, help="the user's request, in their words")
    ap.add_argument("--kind", choices=["website", "logo", "auto"], default="auto")
    ap.add_argument("--need", action="append", default=[], help="extra need to search for (repeatable)")
    ap.add_argument("--per-query", type=int, default=50, help="results per search (default 50)")
    ap.add_argument("--enrich", type=int, default=12, help="candidates per need to read in detail (default 12)")
    ap.add_argument("--top", type=int, default=5, help="rows to show per need (default 5)")
    ap.add_argument("--max-picks", type=int, default=4, help="most skills to recommend (default 4)")
    ap.add_argument("--save", metavar="PATH", help="save full results as JSON, e.g. .rda/scout.json")
    ap.add_argument("--json", action="store_true", help="print JSON instead of tables")
    ap.add_argument("--budget", type=int, default=180, help="seconds the whole run may take (default 180)")
    args = ap.parse_args(argv)
    DEADLINE[0] = time.monotonic() + args.budget

    kind = guess_kind(args.brief) if args.kind == "auto" else args.kind
    keywords = brief_keywords(args.brief)
    brief_words = set(words(args.brief))
    off_topic = OFF_TOPIC | (LOGO_OFF_TOPIC if kind == "logo" else WEBSITE_OFF_TOPIC)

    # 1. Needs and their searches.
    needs = {name: (list(q), set(t)) for name, (q, t) in NEEDS[kind].items()}
    for name, (queries, terms, triggers) in OPTIONAL_NEEDS.items():
        if brief_words & triggers:
            needs[name] = (list(queries), set(terms))
    kind_word = "logo" if kind == "logo" else "website"
    stack = [w for w in keywords if w in STACKS]
    subject = [w for w in keywords if w not in STACKS][:6]
    needs["your brief"] = (["%s %s" % (w, kind_word) for w in subject] + stack, set(subject) | set(stack))
    for extra in args.need:
        needs[extra] = ([extra], set(brief_keywords(extra)) or {extra.lower()})

    queries = sorted({q for qs, _ in needs.values() for q in qs if q.strip()})
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = dict(zip(queries, pool.map(lambda q: search(q, args.per_query), queries)))
    if all(r is None for r in results.values()):
        print("Could not reach skills.sh. Fall back to `npx skills find <query>`, a web search, "
              "or the snapshot in references/companions.md.", file=sys.stderr)
        return 3

    failed = [q for q, r in results.items() if r is None]

    # 2. Pool every result, remembering which searches found it.
    pool_ = {}
    for q, batch in results.items():
        for item in batch or []:
            entry = pool_.setdefault(item["id"], dict(item, found_by=set()))
            entry["found_by"].add(q)

    # 3. Pick the most promising per need, by name match and installs, and read them in detail.
    def name_text(s):
        return (s["skillId"] + " " + s.get("name", "")).replace("-", " ").lower()

    shortlist = set()
    for name, (qs, terms) in needs.items():
        cands = [s for s in pool_.values() if s["found_by"] & set(qs)]
        cands.sort(key=lambda s: (-relevance(name_text(s), terms, keywords, off_topic, brief_words)[0]
                                  if name != "your brief" else -len(s["found_by"]),
                                  -(s.get("installs") or 0)))
        shortlist.update(s["id"] for s in cands[: args.enrich])
    detail = [pool_[i] for i in shortlist]
    with ThreadPoolExecutor(max_workers=8) as pool:
        for s, page in zip(detail, pool.map(read_page, detail)):
            s.update(page)

    # Copies: the same skill re-uploaded under other accounts. Keep the most-installed one.
    originals = {}
    for s in sorted(detail, key=lambda s: -(s.get("installs") or 0)):
        key = (s["skillId"], (s.get("description") or "")[:80])
        originals.setdefault(key, s)
    copies = len(detail) - len(originals)
    detail = list(originals.values())

    # 4. Relevance per need, then GitHub only for candidates that could be picked.
    now = dt.datetime.now(dt.timezone.utc)
    for s in detail:
        text = name_text(s) + " " + s.get("description", "").lower().replace("-", " ")
        s["relevance"] = {}
        for name, (qs, terms) in needs.items():
            rel, hits, kw, off = relevance(text, terms, keywords, off_topic, brief_words, name_text(s),
                                           KIND_TERMS[kind] if name == "your brief" else None)
            if s["found_by"] & set(qs) or rel >= ELIGIBLE_RELEVANCE:
                s["relevance"][name] = {"score": rel, "matched": hits + kw, "off_topic": off}
    hopeful = [s for s in detail if any(r["score"] >= ELIGIBLE_RELEVANCE for r in s["relevance"].values())]
    sources = sorted({s["source"] for s in hopeful}, key=lambda src: -max(
        (x.get("installs") or 0) for x in hopeful if x["source"] == src))[:40]
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    with ThreadPoolExecutor(max_workers=8) as pool:
        repos = dict(zip(sources, pool.map(lambda src: github_repo(src, token), sources)))
    if any(r and r.get("rate_limited") for r in repos.values()):
        print("Note: GitHub's hourly limit was reached; some star counts are missing. "
              "Set GITHUB_TOKEN or run `gh auth login` for full results.", file=sys.stderr)

    installed = installed_skills(os.getcwd())
    table = {}
    for s in detail:
        gh = repos.get(s["source"])
        if gh and (gh.get("gone") or gh.get("archived")):
            continue
        s["github"] = gh if gh and "error" not in gh else None
        s["quality"], s["flags"] = quality(s, now)
        s["installed"] = s["skillId"] in installed
        s["install"] = "npx skills add %s --skill %s" % (s["source"], s["skillId"])
        s["page"] = PAGE_URL % (s["source"], s["skillId"])
        for name, r in s["relevance"].items():
            final = round(0.55 * r["score"] + 0.45 * s["quality"], 3)
            eligible = r["score"] >= ELIGIBLE_RELEVANCE and "FAILED AUDIT" not in s["flags"]
            table.setdefault(name, []).append((final, eligible, s))
    for rows in table.values():
        rows.sort(key=lambda row: (not row[1], -row[0]))

    # 5. Recommend: best eligible per need, one skill covering several needs counts once.
    picks = {}
    for name in needs:
        for final, eligible, s in table.get(name, []):
            if eligible and final >= RECOMMEND_MIN:
                picks.setdefault(s["id"], {"skill": s, "needs": [], "final": final})
                picks[s["id"]]["needs"].append(name)
                picks[s["id"]]["final"] = max(picks[s["id"]]["final"], final)
                break
    recommended = sorted(picks.values(), key=lambda p: -p["final"])[: args.max_picks]

    def public(s):
        keep = ("id", "source", "skillId", "installs", "description", "audits", "github", "quality",
                "flags", "installed", "install", "page", "relevance", "days_since_update")
        out = {k: s.get(k) for k in keep}
        out["found_by"] = sorted(s["found_by"])
        return out

    report = {
        "scouted_at": now.isoformat(timespec="seconds"), "brief": args.brief, "kind": kind,
        "searches": len(queries), "skills_seen": len(pool_), "skills_read": len(detail),
        "skipped_for_time": len(SKIPPED),
        "failed_searches": failed,
        "recommended": [dict(public(p["skill"]), needs=p["needs"], final=p["final"]) for p in recommended],
        "by_need": {n: [dict(public(s), final=f, eligible=e) for f, e, s in rows[: args.top]]
                    for n, rows in table.items()},
    }
    if args.save:
        os.makedirs(os.path.dirname(os.path.abspath(args.save)) or ".", exist_ok=True)
        with open(args.save, "w") as f:
            json.dump(report, f, indent=2)

    if args.json:
        print(json.dumps(report, indent=2))
        return 0 if recommended else 1

    print("Scouted %d searches, saw %d skills, read %d in detail (%d copies dropped). Kind: %s."
          % (len(queries), len(pool_), len(detail) + copies, copies, kind))
    if failed:
        print("%d search(es) got no answer from skills.sh, so results may be incomplete: %s"
              % (len(failed), ", ".join(failed)))
    if SKIPPED:
        print("Time budget reached: %d lookups skipped, so some scores rest on less evidence. "
              "Run again with a larger --budget for fuller results." % len(SKIPPED))
    print()
    for name in needs:
        rows = [r for r in table.get(name, []) if r[2]["relevance"][name]["score"] > 0][: args.top]
        print("## %s" % name)
        if not rows:
            print("   nothing relevant found\n")
            continue
        print("   final  rel   qual  installs  stars    audits  skill")
        for final, eligible, s in rows:
            gh = s["github"] or {}
            audits = s.get("audits") or {}
            passed = sum("pass" in v.lower() for v in audits.values())
            print("   %s%.2f   %.2f  %.2f  %-8s  %-7s  %-6s  %s/%s%s%s" % (
                " " if eligible else "x", final, s["relevance"][name]["score"], s["quality"],
                s.get("installs") or 0, gh.get("stars", "?"),
                "%d/%d" % (passed, len(audits)) if audits else "-",
                s["source"], s["skillId"], "  [installed]" if s["installed"] else "",
                "  (" + ", ".join(s["flags"]) + ")" if s["flags"] else ""))
        print()
    print("x = not eligible (relevance below %.2f or failed audit)\n" % ELIGIBLE_RELEVANCE)
    print("RECOMMENDED (verify each SKILL.md before installing):")
    if not recommended:
        print("   none scored %.2f or more; continue with RDA's own guidance" % RECOMMEND_MIN)
    for i, p in enumerate(recommended, 1):
        s = p["skill"]
        print("%d. %s/%s  final %.2f  for: %s" % (i, s["source"], s["skillId"], p["final"], ", ".join(p["needs"])))
        if s.get("description"):
            print("   %s" % s["description"][:160])
        print("   %s" % ("already installed" if s["installed"] else s["install"]))
        print("   %s" % s["page"])
    return 0 if recommended else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
