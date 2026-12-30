#!/usr/bin/env python3
"""Scout the skills ecosystem for the best skills for one design request, right now.

Usage:
    python3 scout.py --brief "portfolio site for a ceramic artist, bold fonts"
    python3 scout.py --brief "logo for a coffee roastery" --kind logo
    python3 scout.py --brief "..." --need "tailwind" --save .rda/scout.json

What it does, in order:

 1. Builds many short searches: a set for the kind of job (website,
    motion or logo, defined in scout_needs.json) plus searches made from the brief's own
    words and any --need given. The directory returns nothing for long phrases,
    so volume comes from many short queries.
 2. Collects every result from skills.sh (often several hundred skills), plus
    the skills.sh trending list, so new or suddenly popular skills are
    considered even when no search names them.
 2b. Learns: words that the best skills for a need share but that are rare
    elsewhere (a new library, a new name for a technique) are searched in a
    second round, so skills described in vocabulary this script has never
    seen still get found. The words are printed; recurring ones belong in
    scout_needs.json.
 3. Reads the description and security-audit verdicts of the most promising
    candidates from their skills.sh pages, and GitHub stars and activity for
    their repositories.
 4. Scores each candidate for each need:
        relevance (0-1): how well its name and description match the need and
                         the brief; off-topic skills (video, audio, slides...)
                         are cut down unless the brief asks for them
        quality   (0-1): installs, GitHub stars, recent updates, audits; a skill
                         under six months old has its installs annualised and
                         fast weekly growth earns a bonus, so newcomers
                         compete fairly with long-established skills
        final          = 0.55 * relevance + 0.45 * quality
    Only candidates with relevance >= 0.45 and no failed audit are eligible,
    and only eligible ones with a final score >= 0.6 are recommended.
 4b. Meanwhile, searches the Claude Code plugin directory
    (awesomeclaudeplugins.com, about 290,000 plugins), Anthropic's official and
    community directories, and GitHub, for the same needs. Plugins
    have no install counts or audits, so they are scored on relevance, stars
    (a marketplace's stars are shared among its plugins) and recent updates,
    and listed apart, with install commands confirmed from the repository.
 5. Prints a ranked table per need, a RECOMMENDED list (the best eligible
    skill per need, at most --max-picks, with install commands; installed
    ones marked), up to three PLUGINS and up to three NEW AND RISING skills
    worth a look.

Scores are evidence, not verdicts: open the top picks' SKILL.md before use.

The run stops making network calls after --budget seconds (default 360) and
reports what it skipped, so a slow network can't stall it. skills.sh allows
30 searches a minute, so searches are paced to that and a big run takes a few
minutes. GitHub allows 60
anonymous lookups an hour; set GITHUB_TOKEN or GH_TOKEN, or
sign in to the GitHub CLI (`gh auth login`), which is used when the limit
runs out. Standard library only. Exit codes: 0 picks found, 1 nothing
eligible, 2 bad usage, 3 skills.sh unreachable, 4 evidence too thin to trust
(many searches failed or few pages could be read; run again).
"""

import argparse
import datetime as dt
import functools
import glob
import gzip
import html
import http.client
import json
import math
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from concurrent.futures import ThreadPoolExecutor

import equipped
import libraries

# skills.sh moved to www.skills.sh in December 2026; the bare domain redirects there.
SEARCH_URL = "https://www.skills.sh/api/search?q=%s&limit=%d"
PAGE_URL = "https://www.skills.sh/%s/%s"
GITHUB_URL = "https://api.github.com/repos/%s"
UA = "Mozilla/5.0 (compatible; rda-scout)"

# The plugin directory's public search: https://awesomeclaudeplugins.com/llms.txt describes it.
# It allows 100 requests a minute; one run makes at most PLUGIN_SEARCHES.
PLUGIN_SEARCH_URL = "https://awesomeclaudeplugins.com/api/catalog?q=%s&sort=stars-desc&pageSize=30"
PLUGIN_PAGE_URL = "https://awesomeclaudeplugins.com/%s"
MARKETPLACE_URL = "https://raw.githubusercontent.com/%s/HEAD/.claude-plugin/marketplace.json"
PLUGIN_SEARCHES, MAX_PLUGINS = 24, 4
# Anthropic keeps two directories as files on GitHub: one it manages, one from the community.
ANTHROPIC = [("Anthropic's official directory", "anthropics/claude-plugins-official", 0.8), ("Anthropic's community directory", "anthropics/claude-plugins-community", 0.5)]
GITHUB_SEARCH_URL = "https://api.github.com/search/repositories?q=%s&sort=stars&per_page=20"
GITHUB_SEARCHES = 6  # GitHub allows ten a minute without a sign-in

TRENDING_URL = "https://www.skills.sh/trending"

# Vocabulary lives in scout_needs.json so it can grow without code changes.
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "scout_needs.json"), encoding="utf-8") as _f:
    VOCAB = json.load(_f)
KINDS = VOCAB["kinds"]
STACKS = set(VOCAB["stacks"])


def kind_needs(kind):
    """The needs of a kind, including those of the kind it extends."""
    spec = KINDS[kind]
    needs = dict(kind_needs(spec["extends"])) if spec.get("extends") else {}
    needs.update(spec["needs"])
    return needs


def kind_off_topic(kind):
    allow = set(VOCAB["off_topic"].get("allow", {}).get(kind, []))
    return (set(VOCAB["off_topic"]["words"]) - allow) | set(KINDS[kind].get("off_topic", []))


RETIRED = re.compile(r"^\W*(retired|deprecated|obsolete|superseded|discontinued)\b"
                     r"|\b(this skill|it) (is|has been) (now )?(retired|deprecated|superseded|replaced|discontinued)\b"
                     r"|\bno longer (maintained|supported)\b|\bkept (only )?for (projects|users|people) (that|who|which) (depend|rely)", re.I)


def made_for_another_tool(text, brief):
    """The product (Google Stitch, Shopify) this skill is made for, if the brief doesn't mention it.
    A passing mention among several products doesn't count."""
    named = [t for t in VOCAB["off_topic"]["tools"] if has_term(text, t)]
    return named[0] if len(named) == 1 and not has_term(brief.lower(), named[0]) else None


STOPWORDS = set("""a an the and or for with without of to in on at by from me my our we us you your
i it its this that these those be is are was were make made build create design designs designed
want need like some something cool nice good great best beautiful modern simple clean new site
website web page pages app logo please can could would should will just really very also using use
about into over more most so than then them they their thing stuff help give get one two three
small big little large called named local company business brand our its own startup shop""".split())

# Words too common in skill descriptions to be worth searching on their own.
GENERIC = set("""skill skills agent agents claude codex cursor ai llm model use used uses using user users when what which while
code coding create creates creating build builds building design designs designing guide guidelines guidance best practices
practice rules rule tool tools tooling project projects work works workflow workflows help helps task tasks file files output
based include includes including provide provides support supports apply applies review reviews write writes writing
generate generates generating professional production quality high level style styles patterns pattern components component
modern clean beautiful polished stunning premium visual visuals ui ux web app apps application applications interface interfaces
page pages site sites frontend front end developer developers development react next js css html tailwind typescript javascript
any all every each other new set full complete comprehensive various specific common simple advanced expert""".split())

ELIGIBLE_RELEVANCE = 0.45
RECOMMEND_MIN = 0.6  # below this, show the skill but do not recommend it
PROJECT_MIN = 0.5    # a skill for what this project is may be less popular and still worth more


# ---------------------------------------------------------------- network

DEADLINE = [float("inf")]  # set from --budget; past it, network calls are skipped
SKIPPED = []                # one entry per call skipped for time


def remaining():
    return DEADLINE[0] - time.monotonic()


def fetch(url, accept_json=True, headers=None, timeout=12):
    """GET a URL. Each request waits at most 12 seconds, and none start once the
    run's time budget is spent, so a flaky network can't stall the run."""
    if remaining() <= 1:
        SKIPPED.append(url)
        return 0, None
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=min(timeout, remaining())) as resp:
            raw = resp.read()
            body = (gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw).decode("utf-8", "replace")
            return resp.status, (json.loads(body) if accept_json else body)
    except urllib.error.HTTPError as err:
        return err.code, None
    except (OSError, EOFError, ValueError, zlib.error, http.client.HTTPException):  # one bad answer must not end the run
        return 0, None


# skills.sh allows 30 searches a minute from one address and answers 429 (Retry-After: 60)
# beyond that; skill pages aren't limited. Searches are paced to stay just under the limit,
# so a big run takes a minute or two longer instead of losing a third of its searches.
SEARCH_LIMIT, SEARCH_WINDOW = 28, 60.0
_search_times, _search_lock = [], threading.Lock()


def _wait_for_search_slot():
    """Block until another search fits in the window. False if the time budget won't allow it."""
    while True:
        with _search_lock:
            now = time.monotonic()
            while _search_times and now - _search_times[0] >= SEARCH_WINDOW:
                _search_times.pop(0)
            if len(_search_times) < SEARCH_LIMIT:
                _search_times.append(now)
                return True
            wait = SEARCH_WINDOW - (now - _search_times[0]) + 0.2
        if remaining() < wait + 5:
            return False
        time.sleep(wait)


def search(query, limit):
    """Results for one search, or None if the directory didn't answer (after one retry)."""
    for _ in range(2):
        if not _wait_for_search_slot():
            SKIPPED.append(query)
            return None
        # Semantic search can take several seconds under load; allow it more time than page reads.
        status, data = fetch(SEARCH_URL % (urllib.parse.quote(query), limit), timeout=25)
        if status == 200 and data:
            return data.get("skills", [])
        if status == 429:
            # Someone else on this address used the allowance: start the window afresh.
            with _search_lock:
                now = time.monotonic()
                _search_times[:] = [now] * SEARCH_LIMIT
    return None


def search_plugins(query):
    """Repositories with plugins that match, or None if the plugin directory didn't answer."""
    status, data = fetch(PLUGIN_SEARCH_URL % urllib.parse.quote(query[:32]), timeout=25)
    return data.get("repos") or [] if status == 200 and isinstance(data, dict) else None


def plugin_entries(repo):
    """Each plugin of one directory record, in the shape the scout uses for skills."""
    source = "%s/%s" % (repo.get("owner"), repo.get("repo_name"))
    listed = [p for p in repo.get("plugins") or [] if p.get("name")]
    siblings = max(repo.get("plugins_count") or 0, len(listed))
    alone = siblings == 1  # then the repository's own name and description are about this plugin too
    for p in listed:
        yield {"id": "%s#%s" % (source, p["name"]), "source": source, "skillId": p["name"],
               "name": p["name"] + (" " + repo["repo_name"] if alone else ""), "siblings": siblings,
               "description": " ".join(filter(None, [p.get("description"), repo.get("description") if alone else ""])),
               "github": {"stars": repo.get("stargazers_count") or 0, "pushed_at": repo.get("pushed_at"),
                          "archived": bool(repo.get("archived")), "licence": repo.get("license") or "none"}}


def anthropic_entries(place, source, standing):
    """The plugins in one of Anthropic's directories, or None if it didn't answer."""
    status, data = fetch(MARKETPLACE_URL % source, timeout=40)
    if status != 200 or not isinstance(data, dict):
        return None
    return [{"id": "%s#%s" % (source, p["name"]), "source": source, "skillId": p["name"], "name": p["name"], "siblings": len(data["plugins"]),
             "description": p.get("description") or "", "standing": standing, "place": place, "link": p.get("homepage") or "https://github.com/" + source,
             "install": ["claude plugin marketplace add " + source, "claude plugin install %s@%s" % (p["name"], data.get("name"))],
             "github": {"stars": 0, "pushed_at": None, "archived": False, "licence": None}} for p in data.get("plugins") or [] if p.get("name")]


def ask_github(path):
    """GitHub's answer to one question as a dict, through `gh` if the anonymous allowance is spent, or None."""
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    status, data = fetch("https://api.github.com/" + path, headers={"Accept": "application/vnd.github+json", **({"Authorization": "Bearer " + token} if token else {})})
    if status != 200 and not token and shutil.which("gh"):
        status, data = gh_cli(path)
    return data if status == 200 and isinstance(data, dict) else None


def github_entries(query, token):
    """Repositories of Claude skills and plugins that match, or None if GitHub didn't answer."""
    q = urllib.parse.quote(query + " claude skill in:name,description,topics")
    status, data = fetch(GITHUB_SEARCH_URL % q, headers={"Accept": "application/vnd.github+json", **({"Authorization": "Bearer " + token} if token else {})})
    if status in (403, 429) and not token and shutil.which("gh"):
        status, data = gh_cli("search/repositories?q=%s&sort=stars&per_page=20" % q)
    if status != 200 or not isinstance(data, dict):
        return None
    return [{"id": r["full_name"], "source": r["full_name"], "skillId": r["name"], "name": r["name"], "siblings": 1, "place": "GitHub",
             "description": " ".join([r.get("description") or "", " ".join(r.get("topics") or [])]), "link": "https://github.com/" + r["full_name"], "whole": True,
             "github": {"stars": r.get("stargazers_count") or 0, "pushed_at": r.get("pushed_at"), "archived": bool(r.get("archived")),
                        "licence": (r.get("license") or {}).get("spdx_id") or "none"}} for r in data.get("items") or []]


def plugin_install(plugin):
    """The two install commands, from the repository's own marketplace file, or None if it can't be confirmed."""
    if plugin.get("install"):
        return plugin["install"]
    status, data = fetch(MARKETPLACE_URL % plugin["source"])
    if status != 200 or not isinstance(data, dict) or not data.get("name"):
        return None
    names = [p.get("name") for p in data.get("plugins") or [] if isinstance(p, dict) and p.get("name")]
    name = plugin["skillId"]
    if plugin.get("whole") and len(names) == 1:
        name = names[0]  # a repository found on GitHub, holding one plugin under another name
    if name not in names:
        return None
    return ["claude plugin marketplace add %s" % plugin["source"], "claude plugin install %s@%s" % (name, data["name"])]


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
    m = re.search(r'"userInteractionCount":\s*(\d+)', page)
    if m:
        out["installs"] = int(m.group(1))
    m = re.search(r'Weekly installs:\s*([\d,\s]+?)"', page)
    if m:
        out["weekly"] = [int(x.replace(",", "")) for x in re.findall(r"[\d,]+", m.group(1)) if x.replace(",", "")]
    j = page.find("First Seen")
    if j != -1:
        cells = [c.strip() for c in re.sub(r"<[^>]+>", "|", page[j:j + 600]).split("|") if c.strip()]
        for c in cells[1:4]:
            try:
                out["first_seen"] = dt.datetime.strptime(c, "%b %d, %Y").date().isoformat()
                break
            except ValueError:
                continue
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
            "archived": data.get("archived", False), "created_at": data.get("created_at"),
            "licence": (data.get("license") or {}).get("spdx_id") or "none"}


# ---------------------------------------------------------------- text

def words(text):
    return re.findall(r"[a-z0-9][a-z0-9.+-]*", text.lower())


@functools.lru_cache(maxsize=None)  # the vocabulary has outgrown re's own cache of 512
def _term(term):
    return re.compile(r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])")


def has_term(text, term):
    return term in text and _term(term).search(text) is not None


def brief_keywords(brief):
    """Meaningful words of the brief. Names ("Ember & Oak") are skipped: they don't describe
    the job, and they shouldn't be sent to a search. A capitalised word counts as a name unless
    it starts a sentence or is a technology (React); "Ember & ..." and "Ember's" always do."""
    names = set()
    for m in re.finditer(r"\b[A-Z][a-zA-Z]+", brief):
        before, after = brief[: m.start()].rstrip(), brief[m.end():]
        starts = not before or before[-1] in ".!?:;\n"
        if m.group().lower() not in STACKS and (not starts or re.match(r"\s*&\s*[A-Z]|['\u2019]s\b", after)):
            names.add(m.group().lower())
    seen = []
    for w in words(brief):
        w = w.strip(".-")
        if len(w) > 2 and w not in STOPWORDS and w not in names and w not in seen:
            seen.append(w)
    return seen


def guess_kind(brief):
    b = " " + brief.lower() + " "
    # "A website for my bakery, I already have a logo" is a website job: the site comes first,
    # and the logo isn't simply the site's ("an app logo").
    site = re.search(r"\b(website|web site|homepage|landing page|portfolio|web app|app|site)\b(?!\s+(logo|wordmark|icon))", b)
    for kind, spec in KINDS.items():
        found = spec.get("detect") and re.search(spec["detect"], b)
        if kind == "logo" and found and site and site.start() < found.start():
            continue
        if found:
            return kind
    return "website"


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


def age_days(skill, now):
    """Days since the skill appeared: skills.sh first-seen date, else the repository's creation."""
    if skill.get("first_seen"):
        return (now.date() - dt.date.fromisoformat(skill["first_seen"])).days
    created = (skill.get("github") or {}).get("created_at")
    if created:
        return (now - dt.datetime.fromisoformat(created.replace("Z", "+00:00"))).days
    return None


def quality(skill, now):
    flags = []
    installs = skill.get("installs") or 0
    age = age_days(skill, now)
    skill["age_days"] = age
    # A skill a few months old can't have a veteran's totals yet: annualise its installs
    # so a fast-growing newcomer competes fairly with long-established skills.
    if age is not None and age < 180:
        installs = installs * 365.0 / max(age, 30)
        flags.append("new: %d days old, installs annualised" % age)
    inst = min(1.0, math.log10(installs + 1) / 6.0)                      # 1M installs = 1.0
    gh = skill.get("github") or {}
    if gh.get("stars") is not None:
        star = min(1.0, math.log10(gh["stars"] + 1) / 5.0)                # 100k stars = 1.0
        q = 0.6 * inst + 0.4 * star
    else:
        q = inst
        flags.append("stars unknown")
    weekly = skill.get("weekly") or []
    if len(weekly) >= 4:
        half = weekly[: len(weekly) // 2]
        base = sum(half) / len(half)
        skill["growth"] = round(weekly[-1] / base, 2) if base else None
        if weekly[-1] >= 200 and base and weekly[-1] >= 1.5 * base:
            q += 0.05
            flags.append("rising: %d installs last week, %.1fx its earlier rate" % (weekly[-1], weekly[-1] / base))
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


def plugin_quality(plugin, now):
    """Score 0-1 from stars and updates. The directory has no installs or audits. Stars belong to
    the repository, so a plugin among hundreds in one marketplace gets only its share of them."""
    gh, siblings, flags = plugin["github"], max(1, plugin.get("siblings") or 1), ["no install count or audit"]
    q = min(1.0, math.log10(gh["stars"] / siblings + 1) / 5.0)
    if plugin.get("standing"):
        q, flags = plugin["standing"], ["listed in " + plugin["place"]]
    elif siblings > 5:
        flags.append("one of %d in its marketplace" % siblings)
    if gh.get("pushed_at"):
        days = (now - dt.datetime.fromisoformat(gh["pushed_at"].replace("Z", "+00:00"))).days
        plugin["days_since_update"] = days
        if days > 365:
            q -= 0.15
            flags.append("not updated for a year")
    if gh.get("licence") == "none":
        flags.append("no licence")
    return round(max(0.0, q), 3), flags


def fetch_trending():
    """Skill ids from the skills.sh trending list, or [] if it can't be read."""
    status, page = fetch(TRENDING_URL, accept_json=False, timeout=25)
    if status != 200 or not page:
        return []
    ids = []
    for x in re.findall(r'href="/([\w.-]+/[\w.-]+/[\w.:-]+)"', page):
        if x not in ids:
            ids.append(x)
    return ids


def learn_terms(top_texts, all_texts, known):
    """Words and two-word phrases that the best skills for a need share (at least two of
    them) but that are rare across everything read: new vocabulary worth a search."""
    def grams(text):
        ws = [w.strip(".-+") for w in words(text)]
        ws = [w for w in ws if len(w) > 2 and not w.isdigit()]
        out = set(w for w in ws if w not in STOPWORDS and w not in GENERIC)
        out |= {a + " " + b for a, b in zip(ws, ws[1:])
                if a != b and a not in STOPWORDS and b not in STOPWORDS and a not in GENERIC and b not in GENERIC}
        return out
    df_all = {}
    for text in all_texts:
        for g in grams(text):
            df_all[g] = df_all.get(g, 0) + 1
    df_top = {}
    for text in top_texts:
        for g in grams(text):
            df_top[g] = df_top.get(g, 0) + 1
    n = max(1, len(all_texts))
    known_words = {w for k in known for w in [k] + k.split()}
    # Rare overall: in at most a fifth of everything read, or barely outside the top skills.
    cands = [g for g, c in df_top.items() if c >= 2 and df_all.get(g, 0) <= max(c + 1, 0.2 * n)
             and not all(w in known_words for w in g.split())]
    cands.sort(key=lambda g: (-df_top[g], df_all.get(g, 0), -len(g)))
    return cands


def installed_skills(project_dir):
    """Names of the skills and plugins already here, including plugins added in the Claude desktop app."""
    names = set()
    home = os.path.expanduser("~")
    patterns = [os.path.join(d, "*", "SKILL.md") for d in (
        os.path.join(home, ".claude", "skills"), os.path.join(home, ".agents", "skills"),
        os.path.join(home, ".codex", "skills"), os.path.join(project_dir, ".claude", "skills"),
        os.path.join(project_dir, ".agents", "skills"))]
    patterns.append(os.path.join(home, ".claude", "plugins", "**", "skills", "*", "SKILL.md"))
    manifests = [os.path.join(home, ".claude", "plugins", "**", ".claude-plugin", "plugin.json")]
    for app in (os.path.join(home, ".config", "Claude"), os.path.join(home, "Library", "Application Support", "Claude"),
                os.path.join(os.environ.get("APPDATA") or home, "Claude")):
        plugin = os.path.join(app, "local-agent-mode-sessions", "*", "*", "rpm", "plugin_*")
        patterns.append(os.path.join(plugin, "skills", "*", "SKILL.md"))
        manifests.append(os.path.join(plugin, ".claude-plugin", "plugin.json"))
    for pattern in manifests:
        for path in glob.glob(pattern, recursive=True)[:2000]:
            try:
                with open(path, encoding="utf-8", errors="replace") as f:
                    names.add(json.load(f)["name"])
            except (OSError, ValueError, KeyError, TypeError):
                pass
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
    ap.add_argument("--kind", choices=["auto"] + list(KINDS), default="auto")
    ap.add_argument("--learn", type=int, default=8, help="most second-round searches on learned words (default 8)")
    ap.add_argument("--need", action="append", default=[], help="extra need to search for (repeatable)")
    ap.add_argument("--per-query", type=int, default=50, help="results per search (default 50)")
    ap.add_argument("--enrich", type=int, default=12, help="candidates per need to read in detail (default 12)")
    ap.add_argument("--top", type=int, default=5, help="rows to show per need (default 5)")
    ap.add_argument("--max-picks", type=int, default=4, help="most skills to recommend (default 4)")
    ap.add_argument("--save", metavar="PATH", help="save full results as JSON, e.g. .rda/scout.json")
    ap.add_argument("--json", action="store_true", help="print JSON instead of tables")
    ap.add_argument("--budget", type=int, default=360, help="seconds the whole run may take (default 360)")
    args = ap.parse_args(argv)
    started = time.monotonic()
    # Time is split by phase so a slow network can't starve the later ones: the first round
    # of searching and reading gets 60% of the budget, learning to 80%, GitHub the rest.
    phase = lambda share: DEADLINE.__setitem__(0, started + args.budget * share)
    phase(0.6)

    kind = guess_kind(args.brief) if args.kind == "auto" else args.kind
    keywords = brief_keywords(args.brief)
    brief_words = set(words(args.brief))
    off_topic = kind_off_topic(kind)

    # 1. Needs and their searches. Each need: queries, terms, required words, extra off-topic words.
    needs = {}
    allowed = {name: set(spec.get("allow", [])) for name, spec in VOCAB["optional"].items()}
    for name, spec in kind_needs(kind).items():
        needs[name] = (list(spec["searches"]), set(spec["terms"]), set(spec.get("require", [])), set(spec.get("off_topic", [])))
    for name, spec in VOCAB["optional"].items():
        if brief_words & set(spec["triggers"]) and name not in needs:
            needs[name] = (list(spec["searches"]), set(spec["terms"]), set(spec.get("require", [])), set(spec.get("off_topic", [])))
    kind_word = {"logo": "logo"}.get(kind, "website")
    stack = [w for w in keywords if w in STACKS]
    subject = [w for w in keywords if w not in STACKS][:6]
    # The word that shows it's about websites can't be the brief's own word again: a tracker for an
    # investment portfolio isn't for a portfolio site.
    needs["your brief"] = (["%s %s" % (w, kind_word) for w in subject] + stack, set(subject) | set(stack),
                           set(KINDS[kind]["kind_terms"]) - set(subject), set())
    for extra in args.need:
        needs[extra] = ([extra], set(brief_keywords(extra)) or {extra.lower()}, set(), set())
    priority = {n for n, spec in kind_needs(kind).items() if spec.get("priority")}

    def run_searches(queries):
        with ThreadPoolExecutor(max_workers=6) as pool:
            return dict(zip(queries, pool.map(lambda q: search(q, args.per_query), queries)))

    queries = sorted({q for n in needs.values() for q in n[0] if q.strip()})
    if len(queries) > SEARCH_LIMIT:
        print("Running %d searches; skills.sh allows %d a minute, so this takes about %d minutes."
              % (len(queries), 30, math.ceil(len(queries) / SEARCH_LIMIT)), file=sys.stderr)
    # The plugin directory is a different site with its own allowance, so it is searched at the same
    # time. This project's own needs go first, then what every project needs.
    first = sorted(needs, key=lambda n: (n in kind_needs(kind) and n not in priority, n in kind_needs(kind)))
    wanted = [q for i in range(2) for n in first for q in needs[n][0][i:i + 1] if q.strip()]
    plugin_queries = list(dict.fromkeys(wanted))[:PLUGIN_SEARCHES]
    plugin_pool = ThreadPoolExecutor(max_workers=4)
    plugin_jobs = {q: plugin_pool.submit(search_plugins, q) for q in plugin_queries}
    listed_jobs = {place: plugin_pool.submit(anthropic_entries, place, source, standing) for place, source, standing in ANTHROPIC}
    gh_token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    github_jobs = [plugin_pool.submit(github_entries, q, gh_token) for q in plugin_queries[:GITHUB_SEARCHES]]
    library_job = plugin_pool.submit(libraries.find, args.brief, ask_github)
    results = run_searches(queries)
    # Networks and the directory have bad minutes: retry what failed, waiting longer each time.
    # (search() already paces itself to the directory's rate limit.)
    for wait in (3, 10):
        retry = [q for q, r in results.items() if r is None]
        if not retry or remaining() < wait + 30:
            break
        time.sleep(wait)
        results.update(run_searches(retry))
    if all(r is None for r in results.values()):
        print("\n".join(libraries.lines(library_job.result())))
        plugin_pool.shutdown(cancel_futures=True)
        print("Could not reach skills.sh. Fall back to `npx skills find <query>`, a web search, "
              "or the snapshot in references/companions.md.", file=sys.stderr)
        return 3

    # 2. Pool every result, remembering which searches found it. Add the trending list, so
    #    skills that are new or suddenly popular are considered even if no search names them.
    pool_ = {}
    def pool_add(results):
        for q, batch in results.items():
            for item in batch or []:
                entry = pool_.setdefault(item["id"], dict(item, found_by=set()))
                entry["found_by"].add(q)
    pool_add(results)
    trending = fetch_trending()
    for tid in trending:
        parts = tid.split("/")
        entry = pool_.setdefault(tid, {"id": tid, "source": "/".join(parts[:2]), "skillId": parts[2],
                                       "name": parts[2], "installs": None, "found_by": set()})
        entry["trending"] = True

    def name_text(s):
        return (s["skillId"] + " " + s.get("name", "")).replace("-", " ").lower()

    def score(s, name, text=None):
        qs, terms, require, extra_off = needs[name]
        text = text if text is not None else name_text(s)
        return relevance(text, terms, keywords, (off_topic - allowed.get(name, set())) | extra_off, brief_words, name_text(s), require or None)

    def full_text(s):
        return name_text(s) + " " + (s.get("description") or "").lower().replace("-", " ")

    # 3. Shortlist per need (by name match, then installs) and read those pages in detail.
    read = {}
    def read_details(ids):
        todo = [pool_[i] for i in ids if i not in read]
        with ThreadPoolExecutor(max_workers=8) as pool:
            for s, page in zip(todo, pool.map(read_page, todo)):
                s.update(page)
                read[s["id"]] = s

    def shortlist(names, exclude=()):
        ids = set()
        for name in names:
            qs = set(needs[name][0])
            cands = [s for s in pool_.values() if s["found_by"] & qs and s["id"] not in exclude]
            cands.sort(key=lambda s: (-score(s, name)[0] if name != "your brief" else -len(s["found_by"]),
                                      -(s.get("installs") or 0)))
            ids.update(s["id"] for s in cands[: args.enrich])
        # Trending skills whose names fit a need.
        for s in pool_.values():
            if s.get("trending") and s["id"] not in exclude and any(
                    score(s, n)[0] >= 0.3 for n in names if n != "your brief"):
                ids.add(s["id"])
        return ids
    read_details(shortlist(list(needs)))

    # 4. Learn: words the best skills for each need share but that are rare elsewhere are
    #    likely new vocabulary (a new library, a new name for a technique). Search them too,
    #    so skills described in words this script has never seen still get found.
    learned = {}
    all_texts = [full_text(s) for s in read.values()]
    known_vocab = off_topic | brief_words | STACKS | {w for n in needs.values() for part in (n[0], n[1]) for p in part for w in [p] + p.split()}
    for spec in list(VOCAB["optional"].values()) + [n for k in KINDS for n in KINDS[k]["needs"].values()]:
        known_vocab |= {w for p in spec["searches"] + spec["terms"] for w in [p] + p.split()}
    for name in needs:
        if name == "your brief":
            continue
        ranked = sorted(read.values(), key=lambda s: -score(s, name, full_text(s))[0])
        top = [s for s in ranked[:6] if score(s, name, full_text(s))[0] >= ELIGIBLE_RELEVANCE]
        if len(top) < 2:
            continue
        # New vocabulary shows up in skill names (a library, a technique, a product): keep only
        # words found in the names of at least two of the best skills, and none the scout knows.
        terms = [g for g in learn_terms([full_text(s) for s in top], all_texts, known_vocab)
                 if sum(has_term(name_text(s), g) for s in top) >= 2][:2]
        if terms:
            learned[name] = terms
    round2 = []
    for name, terms in learned.items():
        for term in terms:
            if len(round2) < args.learn and term not in queries and term not in round2:
                round2.append(term)
                needs[name][0].append(term)
    phase(0.8)
    if round2:
        pool_add(run_searches(round2))
        newly = [n for n in learned if set(learned[n]) & set(round2)]
        read_details(shortlist(newly, exclude=set(read)))
    queries = sorted(set(queries) | set(round2))
    failed = [q for q, r in results.items() if r is None]

    # Copies: the same skill re-uploaded under other accounts. Keep the most-installed one.
    detail = list(read.values())
    originals = {}
    for s in sorted(detail, key=lambda s: -(s.get("installs") or 0)):
        key = (s["skillId"], (s.get("description") or "")[:80])
        originals.setdefault(key, s)
    copies = len(detail) - len(originals)
    detail = list(originals.values())

    # 5. Relevance per need, then GitHub only for candidates that could be picked.
    now = dt.datetime.now(dt.timezone.utc)
    for s in detail:
        text = full_text(s)
        s["relevance"] = {}
        for name, (qs, _, _, _) in needs.items():
            rel, hits, kw, off = score(s, name, text)
            tool = made_for_another_tool(text, args.brief)
            if tool:
                rel, off = round(rel * 0.5, 3), off + [tool]
            if s["found_by"] & set(qs) or rel >= ELIGIBLE_RELEVANCE:
                s["relevance"][name] = {"score": rel, "matched": hits + kw, "off_topic": off}
    phase(1.0)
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
        if RETIRED.search(s.get("description") or ""):
            continue  # its author says to use something else
        s["github"] = gh if gh and "error" not in gh else None
        s["quality"], s["flags"] = quality(s, now)
        s["installed"] = s["skillId"] in installed
        s["install"] = "npx -y skills add %s --skill %s -g" % (s["source"], s["skillId"])
        s["page"] = PAGE_URL % (s["source"], s["skillId"])
        for name, r in s["relevance"].items():
            final = round(0.55 * r["score"] + 0.45 * s["quality"], 3)
            eligible = r["score"] >= ELIGIBLE_RELEVANCE and "FAILED AUDIT" not in s["flags"]
            table.setdefault(name, []).append((final, eligible, s))
    for rows in table.values():
        rows.sort(key=lambda row: (not row[1], -row[0]))

    # 6. Recommend: best eligible per need, one skill covering several needs counts once.
    #    Priority needs (anti-slop) are filled first, so they always get a slot when a good skill exists.
    #    Typography, layout and the like are needed by every site, so their best skills are the same
    #    every time. What this project is (an app, a shop, offline) gets the first claim on places.
    general = set(kind_needs(kind))
    def choose(table, places):
        picks = {}
        for name in sorted(needs, key=lambda n: (n in general, n == "your brief", n not in priority)):
            for final, eligible, s in table.get(name, []):
                if name not in general and s["id"] in picks:
                    continue  # already chosen for another of the project's needs: look further down
                if eligible and final >= (RECOMMEND_MIN if name in general else PROJECT_MIN):
                    picks.setdefault(s["id"], {"skill": s, "needs": [], "final": final})
                    picks[s["id"]]["needs"].append(name)
                    picks[s["id"]]["final"] = max(picks[s["id"]]["final"], final)
                    break
        for p in picks.values():
            p["for"] = "this project" if set(p["needs"]) - general else "most projects"
        usual = sorted((p for p in picks.values() if p["for"] == "most projects"),
                       key=lambda p: (not set(p["needs"]) & priority, -p["final"]))
        specific = sorted((p for p in picks.values() if p["for"] == "this project"),
                          key=lambda p: (p["needs"] == ["your brief"], -p["final"]))
        specific = specific[: places - min(len(usual), places // 2)]
        return specific, specific + usual[: places - len(specific)]
    specific, recommended = choose(table, args.max_picks)
    chosen = {p["skill"]["id"] for p in recommended}

    # 7. Plugins, judged the same way, leaving out any whose repository is already a skill pick.
    found = {q: job.result() for q, job in plugin_jobs.items()}
    listed = {place: job.result() for place, job in listed_jobs.items()}
    on_github = [job.result() for job in github_jobs]
    found_libraries = library_job.result()
    plugin_pool.shutdown()
    seen_plugins, plugin_repos = {}, set()
    for q, batch in found.items():
        for repo in batch or []:
            plugin_repos.add((repo.get("owner"), repo.get("repo_name")))
            for p in plugin_entries(repo):
                seen_plugins.setdefault(p["id"], dict(p, found_by=set()))["found_by"].add(q)
    known = {p["source"].lower() for p in seen_plugins.values()}
    counts = {"awesomeclaudeplugins.com": len(seen_plugins) if any(r is not None for r in found.values()) else None,
              **{place: len(rows) if rows is not None else None for place, rows in listed.items()}}
    for p in [p for rows in listed.values() for p in rows or []]:
        seen_plugins.setdefault(p["id"], dict(p, found_by={p["place"]}))
    fresh = {p["id"]: p for rows in on_github for p in rows or [] if p["source"].lower() not in known}
    counts["GitHub"] = len({p["id"] for rows in on_github for p in rows or []}) if any(r is not None for r in on_github) else None
    for p in fresh.values():
        seen_plugins.setdefault(p["id"], dict(p, found_by={"GitHub"}))
    plugins_checked = any(n is not None for n in counts.values())
    taken = {p["skill"]["source"].lower() for p in recommended}
    best_copy = {}
    for p in seen_plugins.values():
        if p["github"]["archived"] or p["source"].lower() in taken or RETIRED.search(p["description"]):
            continue
        p["quality"], p["flags"] = plugin_quality(p, now)
        key = p["skillId"].lower()  # marketplaces relist each other's plugins: keep the best-starred
        if key not in best_copy or p["quality"] > best_copy[key]["quality"]:
            best_copy[key] = p
    plugin_table = {}
    for p in best_copy.values():
        text = full_text(p)
        tool = made_for_another_tool(text, args.brief)
        for name in needs:
            if not any(t in text for t in needs[name][1]):
                continue  # thousands of plugins: skip the full check when no word of the need appears
            rel = score(p, name, text)[0] * (0.5 if tool else 1)
            if rel >= ELIGIBLE_RELEVANCE:
                p.setdefault("relevance", {})[name] = {"score": round(rel, 3)}
                plugin_table.setdefault(name, []).append((round(0.55 * rel + 0.45 * p["quality"], 3), True, p))
    for rows in plugin_table.values():
        rows.sort(key=lambda row: -row[0])
    plugin_picks = choose(plugin_table, MAX_PLUGINS)[1]
    with ThreadPoolExecutor(max_workers=MAX_PLUGINS) as pool:
        for p, install in zip(plugin_picks, pool.map(lambda p: plugin_install(p["skill"]), plugin_picks)):
            p["skill"].update(install=install, page=p["skill"].get("link") or PLUGIN_PAGE_URL % p["skill"]["source"],
                              installed=p["skill"]["skillId"] in installed)

    # New and rising: relevant skills under six months old, or growing fast, that weren't
    # picked. Less proven, so listed separately for the agent to consider, not installed blindly.
    rising = []
    for s in detail:
        if s["id"] in chosen or "FAILED AUDIT" in s.get("flags", []) or "quality" not in s:
            continue
        young = s.get("age_days") is not None and s["age_days"] <= 180
        growing = any(f.startswith("rising") for f in s["flags"])
        best = max(((r["score"], n) for n, r in s["relevance"].items() if n != "your brief"), default=(0, None))
        if (young or growing) and best[0] >= ELIGIBLE_RELEVANCE + 0.1:
            rising.append({"skill": s, "need": best[1], "relevance": best[0]})
    rising.sort(key=lambda r: -(r["relevance"] + 0.5 * r["skill"]["quality"]))
    rising = rising[:3]

    def public(s):
        keep = ("id", "source", "skillId", "installs", "description", "audits", "github", "quality",
                "flags", "installed", "install", "page", "relevance", "days_since_update", "age_days",
                "first_seen", "weekly", "growth", "trending", "siblings")
        out = {k: s.get(k) for k in keep}
        out["found_by"] = sorted(s["found_by"])
        return out

    # How much of the evidence actually arrived. Thin evidence means the ranking is a guess.
    described = sum(1 for s in detail if s.get("description"))
    problems = []
    if len(failed) > 0.25 * max(1, len(results)):
        problems.append("%d of %d searches failed" % (len(failed), len(results)))
    if detail and described < 0.5 * len(detail):
        problems.append("only %d of %d skill pages could be read" % (described, len(detail)))
    evidence = "thin" if problems else "ok"
    report = {
        "scouted_at": now.isoformat(timespec="seconds"), "brief": args.brief, "kind": kind,
        "evidence": evidence, "evidence_problems": problems,
        "searches": len(queries), "skills_seen": len(pool_), "skills_read": len(detail),
        "skipped_for_time": len(SKIPPED),
        "failed_searches": failed,
        "trending_considered": len(trending),
        "learned_terms": learned, "second_round_searches": round2,
        "recommended": [dict(public(p["skill"]), needs=p["needs"], final=p["final"], picked_for=p["for"]) for p in recommended],
        "plugins_checked": plugins_checked, "plugin_places": counts, "plugin_searches": len(plugin_queries), "plugins_seen": len(seen_plugins),
        "recommended_plugins": [dict(public(p["skill"]), needs=p["needs"], final=p["final"], picked_for=p["for"]) for p in plugin_picks],
        "libraries": found_libraries, "recommended_libraries": [p for p in found_libraries["found"] if p["fits"]],
        "new_and_rising": [dict(public(r["skill"]), need=r["need"]) for r in rising],
        "by_need": {n: [dict(public(s), final=f, eligible=e) for f, e, s in rows[: args.top]]
                    for n, rows in table.items()},
    }
    if args.save:
        os.makedirs(os.path.dirname(os.path.abspath(args.save)) or ".", exist_ok=True)
        with open(args.save, "w") as f:
            json.dump(report, f, indent=2)
        equipped.start_table(os.path.join(os.path.dirname(os.path.abspath(args.save)), "skills.md"),
                             [(p["skill"]["id"], p["skill"]["installed"]) for p in recommended + plugin_picks] + [(p["id"], False) for p in report["recommended_libraries"]])

    if args.json:
        print(json.dumps(report, indent=2))
        return 4 if problems else (0 if recommended or plugin_picks else 1)

    if problems:
        print("WARNING: THIN EVIDENCE (%s). skills.sh or the network was unreliable during this run, "
              "so the ranking below is provisional. Run the scout again in a few minutes before "
              "recommending anything; if it stays thin, use the fallbacks in references/companions.md.\n"
              % "; ".join(problems))
    print("Scouted %d searches, saw %d skills, read %d in detail (%d copies dropped). Kind: %s."
          % (len(queries), len(pool_), len(detail) + copies, copies, kind))
    if trending:
        print("Also considered the %d skills on the skills.sh trending list." % len(trending))
    if plugins_checked:
        print("Also searched for plugins: " + "; ".join("%s, %d" % (place, n) for place, n in counts.items() if n is not None) + ".")
        for place in [place for place, n in counts.items() if n is None]:
            print("%s didn't answer." % place)
    else:
        print("None of the plugin directories answered, so no plugins were considered. Run again, or search them by hand.")
    if round2:
        print("Learned from the best skills and searched in a second round: %s" % ", ".join(round2))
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
            tags = ("  [installed]" if s["installed"] else "") + ("  [trending]" if s.get("trending") else "")
            print("   %s%.2f   %.2f  %.2f  %-8s  %-7s  %-6s  %s/%s%s%s" % (
                " " if eligible else "x", final, s["relevance"][name]["score"], s["quality"],
                s.get("installs") or 0, gh.get("stars", "?"),
                "%d/%d" % (passed, len(audits)) if audits else "-",
                s["source"], s["skillId"], tags,
                "  (" + ", ".join(s["flags"]) + ")" if s["flags"] else ""))
        print()
    print("x = not eligible (relevance below %.2f or failed audit)\n" % ELIGIBLE_RELEVANCE)
    print("PROVISIONAL, evidence is thin:" if problems else "RECOMMENDED (verify each SKILL.md before installing):")
    if not recommended:
        print("   none scored %.2f or more; continue with RDA's own guidance" % RECOMMEND_MIN)
    for i, p in enumerate(recommended, 1):
        s = p["skill"]
        print("%d. %s/%s  final %.2f  for: %s  [%s]" % (i, s["source"], s["skillId"], p["final"], ", ".join(p["needs"]),
              "picked for this project" if p["for"] == "this project" else "a usual pick, good for most projects"))
        if s.get("description"):
            print("   %s" % s["description"][:160])
        print("   %s" % ("already installed" if s["installed"] else s["install"]))
        print("   %s" % s["page"])
    if recommended and not specific:
        print("\nNothing specific to this project was found, only the usual picks. Name what is special about it and run "
              "again, for example: --need \"offline\" --need \"checkout\".")
    if plugin_picks:
        print("\nPLUGINS (Claude Code only; a plugin can run code of its own, so read its hooks and servers, then ask the user once and install it yourself):")
        for i, p in enumerate(plugin_picks, 1):
            s = p["skill"]
            print("%d. %s from %s  final %.2f  for: %s  [%s]  (%s stars; %s)" % (i, s["skillId"], s["source"], p["final"],
                  ", ".join(p["needs"]), "picked for this project" if p["for"] == "this project" else "a usual pick",
                  s["github"]["stars"] or "unknown", ", ".join(s["flags"])))
            print("   %s" % s["description"][:160])
            print("   already installed" if s["installed"] else "   " + "\n   ".join(s["install"]) if s["install"]
                  else "   install command not confirmed: see the repository, https://github.com/%s" % s["source"])
            print("   %s" % s["page"])
    elif plugins_checked:
        print("\nPLUGINS: none fit well enough to suggest.")
    print("\n" + "\n".join(libraries.lines(found_libraries)))
    if rising:
        print("\nNEW AND RISING (relevant but less proven; worth a look, not a blind install):")
        for r in rising:
            s = r["skill"]
            age = ("first seen %d days ago" % s["age_days"]) if s.get("age_days") is not None else "age unknown"
            print("-  %s/%s  for: %s  (%s, %s installs%s)" % (s["source"], s["skillId"], r["need"], age, s.get("installs") or 0,
                  ", %.1fx growth" % s["growth"] if s.get("growth") else ""))
            if s.get("description"):
                print("   %s" % s["description"][:160])
            print("   %s" % s["page"])
    return 4 if problems else (0 if recommended or plugin_picks else 1)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
