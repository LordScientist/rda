#!/usr/bin/env python3
"""Check that fonts really exist on Google Fonts or Fontshare before using them.

Usage:
    python3 check_fonts.py "Fraunces" "Satoshi" "General Sans"
    python3 check_fonts.py --json "Instrument Serif"

For each name it reports where the font was found, its exact name (use this
spelling in CSS), the weights available, whether italics exist, and a link to
its page. A font found nowhere is reported as MISSING, which usually means
the name is wrong or invented; near names are offered. UNKNOWN means a service
couldn't be reached. Capitals don't matter.

Exit codes: 0 all found, 1 some missing, 2 no names given, 3 some unknown.

Needs internet access. Uses only the Python standard library.
"""

import difflib
import gzip
import http.client
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

WEIGHTS = [100, 200, 300, 400, 500, 600, 700, 800, 900]
# Tests point these at a stand-in.
GOOGLE_CSS = os.environ.get("RDA_GOOGLE_CSS", "https://fonts.googleapis.com") + "/css2?family="
GOOGLE_LIST = os.environ.get("RDA_GOOGLE_LIST", "https://fonts.google.com") + "/metadata/fonts"
FONTSHARE_CSS = os.environ.get("RDA_FONTSHARE", "https://api.fontshare.com") + "/v2/css"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"


def fetch(url):
    """Return (status, body) for a GET request; status 0 on network failure.
    Network failures (timeouts, dropped connections) get one retry."""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
    err_text = ""
    for _ in range(2):
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                body = resp.read()
                if resp.headers.get("Content-Encoding") == "gzip":
                    body = gzip.decompress(body)
                return resp.status, body.decode("utf-8", "replace")
        except urllib.error.HTTPError as err:
            return err.code, ""
        except (urllib.error.URLError, TimeoutError, OSError, EOFError, http.client.HTTPException) as err:
            err_text = str(err) or type(err).__name__
    return 0, err_text


def parse_faces(css):
    """Return (weights, has_italic) from @font-face blocks in a stylesheet."""
    weights, italic = set(), False
    for block in re.findall(r"@font-face\s*{([^}]*)}", css):
        style = re.search(r"font-style:\s*(\w+)", block)
        if style and style.group(1) == "italic":
            italic = True
        weight = re.search(r"font-weight:\s*(\d+)(?:\s+(\d+))?", block)
        if weight:
            lo = int(weight.group(1))
            hi = int(weight.group(2) or lo)
            weights.update(w for w in WEIGHTS if lo <= w <= hi)
    return sorted(weights), italic


def google_families():
    """Every Google family as {lowercase name: (exact name, weights, italic weights)}, or None if
    the list can't be read. It's the list behind fonts.google.com, about 150 KB. A project that
    uses RDA (it has a .rda folder) keeps it for a week."""
    kept = os.path.join(".rda", "fonts", "google-families.json")
    try:
        if time.time() - os.path.getmtime(kept) < 7 * 86400:
            with open(kept, encoding="utf-8") as f:
                return {k: tuple(v) for k, v in json.load(f).items()}
    except (OSError, ValueError, AttributeError, TypeError):
        pass
    status, body = fetch(GOOGLE_LIST)
    if status != 200:
        return None
    try:
        families = {}
        for f in json.loads(body[body.index("{"):])["familyMetadataList"]:
            styles = [str(s) for s in f["fonts"]]
            families[f["family"].lower()] = (f["family"], sorted(int(s) for s in styles if s.isdigit()),
                                             sorted(int(s[:-1]) for s in styles if s.endswith("i")))
    except (ValueError, KeyError, TypeError, AttributeError):
        return None
    if families and os.path.isdir(".rda"):
        try:
            os.makedirs(os.path.dirname(kept), exist_ok=True)
            with open(kept, "w", encoding="utf-8") as f:
                json.dump(families, f)
        except OSError:
            pass
    return families or None


def google_result(name, weights, italics):
    base = GOOGLE_CSS + urllib.parse.quote_plus(name)
    everyday = min(weights or italics, key=lambda w: (abs(w - 400), w))
    # A plain request means weight 400 upright, and Google refuses it for families without one.
    css = base if 400 in weights else base + (":wght@%d" % everyday if weights else ":ital,wght@1,%d" % everyday)
    styles = ["0,%d" % w for w in weights]
    if italics:
        styles.append("1,%d" % min(italics, key=lambda w: (abs(w - 400), w)))
    return {
        "source": "Google Fonts",
        "exact_name": name,
        "weights": weights or italics,
        "italic": bool(italics),
        "italic_only": not weights,
        "url": "https://fonts.google.com/specimen/" + name.replace(" ", "+"),
        "css": css + "&display=swap",
        "css_all": "%s:ital,wght@%s&display=swap" % (base, ";".join(styles)),  # every weight, and one italic
        "licence": "Open licence (usually SIL OFL); free for commercial use",
    }


def google_spellings(name):
    """Google family names are case-sensitive ("DM Sans", not "dm sans").
    Try the name as typed, then common capitalisations, so a lowercase
    query still finds the family and reports its exact name."""
    words = name.split(" ")
    titled = " ".join(w[:1].upper() + w[1:] for w in words)
    # Short all-letter words are often initialisms: DM Sans, IBM Plex, PT Serif.
    acronyms = " ".join(w.upper() if len(w) <= 3 and w.isalpha() else w[:1].upper() + w[1:] for w in words)
    return list(dict.fromkeys((name, titled, acronyms)))


def check_google(name, families):
    if families:
        found = families.get(name.lower())
        return google_result(*found) if found else None
    # Without the list, ask for each spelling, weight by weight: Google rejects a request naming
    # any weight the family lacks. 400 means "no such style"; any other answer is a fault.
    for spelling in google_spellings(name):
        base = GOOGLE_CSS + urllib.parse.quote_plus(spelling)
        urls = ["%s:wght@%d" % (base, w) for w in WEIGHTS] + [base + ":ital@1"]
        with ThreadPoolExecutor(max_workers=len(urls)) as pool:
            answers = list(pool.map(fetch, urls))
        for status, text in answers:
            if status not in (200, 400):
                return {"error": "network: " + text if status == 0 else "Google Fonts answered HTTP %d" % status}
        ok = [status == 200 and "@font-face" in css for status, css in answers]
        if any(ok):
            return google_result(spelling, [w for w, hit in zip(WEIGHTS, ok) if hit], [400] if ok[-1] else [])
    return None


def check_fontshare(name):
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    styles = ",".join(str(w) for w in WEIGHTS) + ",1,2"
    url = FONTSHARE_CSS + "?f[]=%s@%s&display=swap" % (slug, styles)
    status, css = fetch(url)
    if status == 0:
        return {"error": "network: " + css}
    if status != 200:
        return {"error": "Fontshare answered HTTP %d" % status}
    if "@font-face" not in css:  # Fontshare answers 200 with no faces for unknown fonts
        return None
    weights, italic = parse_faces(css)
    family = re.search(r"font-family:\s*'([^']+)'", css)
    return {
        "source": "Fontshare",
        "exact_name": family.group(1) if family else name,
        "weights": weights,
        "italic": italic,
        "url": "https://www.fontshare.com/fonts/" + slug,
        "css": FONTSHARE_CSS + "?f[]=%s@400&display=swap" % slug,
        # Fontshare names an italic as its weight plus one (401 is italic 400).
        "css_all": FONTSHARE_CSS + "?f[]=%s@%s&display=swap" % (slug, ",".join(
            str(w + i) for w in (weights or [400]) for i in ((0, 1) if italic else (0,)))),
        "licence": "ITF Free Font License; free for personal and commercial use",
    }


def check(name, families=None):
    name = " ".join(name.split())
    errors = []
    for checker in (lambda n: check_google(n, families), check_fontshare):
        result = checker(name)
        if result and "error" in result:
            errors.append(result["error"])
        elif result:
            return dict(name=name, found=True, **result)
    # Only call a font missing when every service answered; if one couldn't
    # be reached, the font may simply live there.
    if errors:
        return {"name": name, "found": None, "error": errors[0]}
    near = difflib.get_close_matches(name.lower(), list(families or {}), n=3, cutoff=0.8)
    return {"name": name, "found": False, "close": [families[n][0] for n in near]}


def main(argv):
    as_json = "--json" in argv
    names = [a for a in argv if a != "--json"]
    if not names:
        print(__doc__.strip())
        return 2
    with ThreadPoolExecutor(max_workers=min(8, len(names))) as pool:
        families = google_families()
        results = list(pool.map(lambda n: check(n, families), names))
    if as_json:
        print(json.dumps(results, indent=2))
    else:
        for r in results:
            if r["found"]:
                print("OK       %-22s %-13s weights %s%s  %s" % (
                    r["exact_name"], r["source"],
                    ",".join(map(str, r["weights"])),
                    " italic only" if r.get("italic_only") else " + italic" if r["italic"] else "",
                    r["url"]))
            elif r["found"] is None:
                print("UNKNOWN  %-22s could not reach the font services (%s)" % (r["name"], r["error"]))
            else:
                print("MISSING  %-22s not on Google Fonts or Fontshare; %s" % (r["name"],
                      "did you mean %s?" % " or ".join(r["close"]) if r["close"] else "check the spelling or pick another font"))
    if any(r["found"] is None for r in results):
        return 3
    return 0 if all(r["found"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
