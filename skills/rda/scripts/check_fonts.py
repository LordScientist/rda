#!/usr/bin/env python3
"""Check that fonts really exist on Google Fonts or Fontshare before using them.

Usage:
    python3 check_fonts.py "Fraunces" "Satoshi" "General Sans"
    python3 check_fonts.py --json "Instrument Serif"

For each name it reports where the font was found, its exact name (use this
spelling in CSS), the weights available, whether italics exist, and a link to
its page. A font found nowhere is reported as MISSING, which usually means
the name is wrong or invented. UNKNOWN means a service couldn't be reached.

Exit codes: 0 all found, 1 some missing, 2 no names given, 3 some unknown.

Needs internet access. Uses only the Python standard library.
"""

import http.client
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

WEIGHTS = [100, 200, 300, 400, 500, 600, 700, 800, 900]
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"


def fetch(url):
    """Return (status, body) for a GET request; status 0 on network failure.
    Network failures (timeouts, dropped connections) get one retry."""
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    err_text = ""
    for _ in range(2):
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                return resp.status, resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as err:
            return err.code, ""
        except (urllib.error.URLError, TimeoutError, OSError, http.client.HTTPException) as err:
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


def google_spellings(name):
    """Google family names are case-sensitive ("DM Sans", not "dm sans").
    Try the name as typed, then common capitalisations, so a lowercase
    query still finds the family and reports its exact name."""
    words = name.split(" ")
    titled = " ".join(w[:1].upper() + w[1:] for w in words)
    # Short all-letter words are often initialisms: DM Sans, IBM Plex, PT Serif.
    acronyms = " ".join(w.upper() if len(w) <= 3 and w.isalpha() else w[:1].upper() + w[1:] for w in words)
    seen = []
    for s in (name, titled, acronyms):
        if s not in seen:
            seen.append(s)
    return seen


def check_google(name):
    for spelling in google_spellings(name):
        base = "https://fonts.googleapis.com/css2?family=" + urllib.parse.quote_plus(spelling)
        status, css = fetch(base)
        if status == 0:
            return {"error": "network: " + css}
        if status == 200 and "@font-face" in css:
            name = spelling
            break
        if status != 400:  # 400 means "no such family"; anything else is a fault
            return {"error": "Google Fonts answered HTTP %d" % status}
    else:
        return None
    # Google rejects a request naming any weight the family lacks, so probe
    # each weight (and italic) separately, in parallel.
    urls = ["%s:wght@%d" % (base, w) for w in WEIGHTS] + [base + ":ital@1"]
    with ThreadPoolExecutor(max_workers=len(urls)) as pool:
        ok = [s == 200 and "@font-face" in c for s, c in pool.map(fetch, urls)]
    weights = [w for w, hit in zip(WEIGHTS, ok) if hit]
    italic = ok[-1]
    return {
        "source": "Google Fonts",
        "exact_name": name,
        "weights": weights or [400],
        "italic": italic,
        "url": "https://fonts.google.com/specimen/" + name.replace(" ", "+"),
        "css": base + "&display=swap",
        # Every weight, plus the italic the probe confirmed (Google's default italic is 400).
        "css_all": "%s:ital,wght@%s&display=swap" % (base, ";".join(
            ["0,%d" % w for w in (weights or [400])] + (["1,400"] if italic else []))),
        "licence": "Open licence (usually SIL OFL); free for commercial use",
    }


def check_fontshare(name):
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    styles = ",".join(str(w) for w in WEIGHTS) + ",1,2"
    url = "https://api.fontshare.com/v2/css?f[]=%s@%s&display=swap" % (slug, styles)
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
        "css": "https://api.fontshare.com/v2/css?f[]=%s@400&display=swap" % slug,
        # Fontshare names an italic as its weight plus one (401 is italic 400).
        "css_all": "https://api.fontshare.com/v2/css?f[]=%s@%s&display=swap" % (slug, ",".join(
            str(w + i) for w in (weights or [400]) for i in ((0, 1) if italic else (0,)))),
        "licence": "ITF Free Font License; free for personal and commercial use",
    }


def check(name):
    name = " ".join(name.split())
    errors = []
    for checker in (check_google, check_fontshare):
        result = checker(name)
        if result and "error" in result:
            errors.append(result["error"])
        elif result:
            return dict(name=name, found=True, **result)
    # Only call a font missing when every service answered; if one couldn't
    # be reached, the font may simply live there.
    if errors:
        return {"name": name, "found": None, "error": errors[0]}
    return {"name": name, "found": False}


def main(argv):
    as_json = "--json" in argv
    names = [a for a in argv if a != "--json"]
    if not names:
        print(__doc__.strip())
        return 2
    with ThreadPoolExecutor(max_workers=min(8, len(names))) as pool:
        results = list(pool.map(check, names))
    if as_json:
        print(json.dumps(results, indent=2))
    else:
        for r in results:
            if r["found"]:
                print("OK       %-22s %-13s weights %s%s  %s" % (
                    r["exact_name"], r["source"],
                    ",".join(map(str, r["weights"])),
                    " + italic" if r["italic"] else "",
                    r["url"]))
            elif r["found"] is None:
                print("UNKNOWN  %-22s could not reach the font services (%s)" % (r["name"], r["error"]))
            else:
                print("MISSING  %-22s not on Google Fonts or Fontshare; check the spelling or pick another font" % r["name"])
    if any(r["found"] is None for r in results):
        return 3
    return 0 if all(r["found"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
