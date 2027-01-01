#!/usr/bin/env python3
"""Design systems to choose between, three at a time, and the same screen drawn in each.

Usage:
    python3 systems.py "portfolio, dark, cinematic"            three that fit and haven't been shown yet
    python3 systems.py "admin dashboard for a clinic" --parts  only real component libraries
    python3 systems.py --draw linear.app resend suno --headline "Ama builds things" --text "..." --button "See the work"

Two kinds, in systems.json:
    components   open source code: buttons, forms, tables. For an app, choose one of these, and only one.
    studies      a written system: colours, type scale, spacing, rules. Enough for a portfolio or a landing page.

--draw fetches each study into .rda/systems/<name>.md, and draws your words in it as <name>.html, so the user compares
systems and not their websites. Then take the pictures:

    node look.mjs .rda/systems/*.html --widths 1440 --parts 1 --out .rda/systems

A component library can't be drawn before it is installed: take a picture of a page of its documentation instead.
Write the round in .rda/rounds.md. Not the right one? Run it again: what was shown is left out. To start over, --again.

Options: --dir PATH (default .rda). RDA_STUDIES reads studies from a folder instead of the network.
Exit codes: 0 done, 1 nothing left to show or a study couldn't be fetched, 2 usage. Standard library only.
"""
import argparse
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request

from rounds import read, shown

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "systems.json"), encoding="utf-8") as _f:
    ALL = json.load(_f)
APP = re.compile(r"\b(apps?|dashboards?|admin|saas|crm|tools?|settings|checkout|tables?|forms?|portal|software|booking system)\b", re.I)
AT_ONCE = 3


def words(text):
    return {w.rstrip("s") for w in re.findall(r"[a-z]+", text.lower()) if len(w) > 2}


def fitting(kind, brief, skip):
    """Those not shown yet, best fit first. The order in systems.json settles a tie."""
    wanted = words(brief)
    left = [s for s in ALL[kind] if not {s.get("name", "").lower(), s.get("id", "").lower()} & skip]
    return sorted(left, key=lambda s: -(2 * len(wanted & words(s["fits"])) + len(wanted & words(s["for"]))))


def choose(brief, parts, skip):
    components, studies = fitting("components", brief, skip), fitting("studies", brief, skip)
    if parts:
        return components[:AT_ONCE]
    if APP.search(brief):
        return (components[:2] + studies + components[2:])[:AT_ONCE]
    return studies[:AT_ONCE]


def tokens(text):
    """The colours and type of a study, from the block at its top: {"colors": {...}, "typography": {name: {...}}}."""
    found, top, name = {"colors": {}, "typography": {}, "rounded": {}}, "", ""
    for line in text.split("\n---", 1)[0].splitlines():
        m = re.match(r"^( *)([\w.-]+):\s*(.*?)\s*$", line)
        if not m:
            continue
        depth, key, value = len(m.group(1)), m.group(2), re.sub(r"\s+#.*$", "", m.group(3)).strip("\"'")
        if depth == 0:
            top, name = key, ""
        elif top == "typography" and depth == 2:
            name = key
            found[top][name] = {}
        elif top == "typography" and name:
            found[top][name][key] = value
        elif top in found and depth == 2 and value:
            found[top][key] = value
    return found


def light(colour):
    """Brightness of a #rrggbb colour, 0 to 1 (WCAG relative luminance), or None."""
    m = re.match(r"^#([0-9a-f]{6})", colour or "", re.I) or re.match(r"^#([0-9a-f])([0-9a-f])([0-9a-f])$", colour or "", re.I)
    if not m:
        return None
    raw = m.group(1) if len(m.groups()) == 1 else "".join(c * 2 for c in m.groups())
    parts = [int(raw[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return sum(w * (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4) for w, c in zip((0.2126, 0.7152, 0.0722), parts))


def contrast(a, b):
    a, b = light(a), light(b)
    return 1 if a is None or b is None else (max(a, b) + 0.05) / (min(a, b) + 0.05)


def first(colours, names, test=lambda c: True):
    """The colour with one of these names, or whose name starts with one, that passes the test."""
    for n in names:
        for key in [k for k in colours if k == n] + [k for k in colours if k != n and k.startswith(n)]:
            if light(colours[key]) is not None and test(colours[key]):
                return colours[key]
    return None


def roles(colours):
    """Which colour does which job. Text that couldn't be read on its ground is replaced, so the drawing stays honest to look at."""
    ground = first(colours, ["canvas", "background", "surface-canvas", "page", "surface", "paper", "base"]) or "#ffffff"
    reads = lambda on, least: lambda c: contrast(c, on) >= least
    plain = lambda on: "#ffffff" if contrast("#ffffff", on) > contrast("#000000", on) else "#000000"
    ink = first(colours, ["ink", "text", "foreground", "on-canvas", "on-background", "on-surface", "body"], reads(ground, 7)) or plain(ground)
    muted = first(colours, ["ink-subtle", "ink-muted", "muted", "body", "text-secondary", "charcoal", "steel", "ink"], reads(ground, 4.5)) or ink
    accent = first(colours, ["primary", "accent", "brand", "cta", "action"]) or ink
    on = first(colours, ["on-primary", "on-accent"], reads(accent, 4.5)) or plain(accent)
    card = first(colours, ["surface-1", "surface-card", "surface-soft", "surface", "card", "canvas-soft"], lambda c: c.lower() != ground.lower() and contrast(ink, c) >= 7) or ground
    line = first(colours, ["hairline", "border", "divider", "line", "outline"]) or muted
    return {"ground": ground, "ink": ink, "muted": muted, "accent": accent, "on": on, "card": card, "line": line, "edge": ink if contrast(accent, ground) < 1.5 else accent}


def serif(name):
    """Whether our own line about this study says its headlines are serif: its file often names only the typeface."""
    return any(s["id"] == name and re.search(r"(?<!sans )(?<!sans-)\bserif\b", s["for"], re.I) for s in ALL["studies"])


def draw(name, text, headline, body, button):
    """One screen in this system, with the user's words."""
    t, e = tokens(text), html.escape
    c, type_ = roles(t["colors"]), t["typography"]
    size = lambda s: float((re.match(r"[\d.]+", s.get("fontSize", "")) or [0])[0]) * (16 if "rem" in s.get("fontSize", "") else 1)
    big = max(type_.values(), key=size, default={})
    small = next((type_[k] for k in type_ if k.startswith("body")), big)
    css = lambda s, top: "".join("%s:%s;" % (p, s[k]) for k, p in (("fontWeight", "font-weight"), ("lineHeight", "line-height"), ("letterSpacing", "letter-spacing")) if re.match(r"^-?[\d.]+(px|em|rem|%)?$", s.get(k, ""))) + "font-size:%gpx;font-family:%s;" % (min(size(s) or top, top), family(s))
    names = lambda s: [n.strip(" \"'") for n in s.get("fontFamily", "").split(",") if n.strip(" \"'")]
    family = lambda s: ", ".join("'%s'" % re.sub(r"[^\w .-]", "", n) for n in names(s) if n not in ("serif", "sans-serif", "monospace", "system-ui")) + (", " if names(s) else "") + ("serif" if re.search(r"(?<!sans-)\bserif\b", s.get("fontFamily", "")) or (s is big and serif(name)) else "monospace" if "mono" in s.get("fontFamily", "").lower() else "sans-serif")
    faces = list(dict.fromkeys(n for s in (big, small) for n in names(s) if n not in ("serif", "sans-serif", "monospace", "system-ui", "-apple-system")))[:4]
    radius = lambda *keys: next((t["rounded"][k] for k in keys if re.match(r"^[\d.]+(px|rem)$", t["rounded"].get(k, ""))), "8px")
    links = "".join('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=%s:wght@300..900&display=swap"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=%s&display=swap">' % ((urllib.parse.quote_plus(f),) * 2) for f in faces)
    swatches = "".join('<i style="background:%s"></i>' % c[k] for k in ("ground", "card", "ink", "muted", "accent"))
    return """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>%(name)s</title>%(links)s
<style>*{box-sizing:border-box;margin:0}body{background:%(ground)s;color:%(ink)s;min-height:900px;padding:56px 72px;display:flex;flex-direction:column;justify-content:space-between;%(small)s}
h1{%(big)smax-width:15ch;text-wrap:balance}p{color:%(muted)s;max-width:52ch;margin:28px 0 36px}a{display:inline-block;background:%(accent)s;color:%(on)s;border:1px solid %(edge)s;padding:14px 22px;border-radius:%(rb)s;text-decoration:none}
section{display:grid;grid-template-columns:3fr 2fr;gap:72px;align-items:center}div.card{background:%(card)s;border:1px solid %(line)s;border-radius:%(rc)s;padding:28px}div.card p{margin:10px 0 20px}
label{display:block;margin-bottom:8px}input{width:100%%;font:inherit;color:inherit;background:transparent;border:1px solid %(line)s;border-radius:%(rb)s;padding:12px 14px}
footer{display:flex;justify-content:space-between;align-items:center;color:%(muted)s;font-size:15px}i{display:inline-block;width:44px;height:28px;border:1px solid %(line)s}</style>
<header>%(name)s</header><section><div><h1>%(headline)s</h1><p>%(body)s</p><a href="#">%(button)s</a></div>
<div class="card"><strong>A card</strong><p>%(body)s</p><label for="f">A field</label><input id="f" value="Typed text"></div></section>
<footer><span>Written for: %(faces)s. One that isn't free is shown by a stand-in.</span><span>%(swatches)s</span></footer></html>
""" % {**c, "name": e(name), "links": links, "big": css(big, 104), "small": css(small, 20), "rb": radius("md", "button", "pill", "full", "sm"), "rc": radius("lg", "card", "xl", "md"),
       "headline": e(headline), "body": e(body), "button": e(button), "faces": e(", ".join(faces) or "no typeface named"), "swatches": swatches}


def fetch(study):
    folder = os.environ.get("RDA_STUDIES")
    if folder:
        return read(os.path.join(folder, study + ".md"))
    try:
        with urllib.request.urlopen(ALL["studies_url"].format(id=urllib.parse.quote(study)), timeout=30) as r:
            return r.read(400000).decode("utf-8", "replace")
    except OSError:
        return ""


def main(argv):
    if "--help" in argv or "-h" in argv:
        print(__doc__.strip())
        return 0
    ap = argparse.ArgumentParser(description="Design systems to choose between.")
    ap.add_argument("brief", nargs="*")
    ap.add_argument("--parts", action="store_true")
    ap.add_argument("--again", action="store_true")
    ap.add_argument("--draw", nargs="+", metavar="STUDY")
    ap.add_argument("--headline", default="One clear sentence goes here")
    ap.add_argument("--text", default="A line or two in the same voice, long enough to see how this system reads.")
    ap.add_argument("--button", default="Start here")
    ap.add_argument("--dir", default=".rda")
    args = ap.parse_args(argv)
    if args.draw:
        out, failed = os.path.join(args.dir, "systems"), []
        os.makedirs(out, exist_ok=True)
        for study in args.draw:
            text = fetch(study) if re.match(r"^[\w.-]+$", study) else ""
            if not tokens(text)["colors"]:
                failed.append(study)
                continue
            for ending, content in ((".md", text), (".html", draw(study, text, args.headline, args.text, args.button))):
                with open(os.path.join(out, study + ending), "w", encoding="utf-8") as f:
                    f.write(content)
            print("DRAWN  %s" % os.path.join(out, study + ".html"))
        if failed:
            print("Couldn't get: %s. The names are in systems.json, and more at %s." % (", ".join(failed), ALL["studies_catalogue"]))
        return 1 if failed else 0
    brief = " ".join(args.brief)
    if not brief.strip():
        print(__doc__.strip())
        return 2
    picks = choose(brief, args.parts, set() if args.again else shown(args.dir, "system"))
    if not picks:
        print("All of these were shown. Ask what was missing in them, then look through %s, or use the chosen reference's own scale." % ALL["studies_catalogue"])
        return 1
    for s in picks:
        if "id" in s:
            print("STUDY       %s: %s" % (s["id"], s["for"]))
        else:
            print("COMPONENTS  %s: %s\n            %s licence. React %s. Know first: %s.\n            %s   |   %s" % (s["name"], s["for"], s["licence"], s["react"], s["note"], s["docs"], s["install"]))
    studies = [s["id"] for s in picks if "id" in s]
    if studies:
        print('\nDRAW THEM\n  python3 systems.py --draw %s --headline "<theirs>" --text "<theirs>" --button "<theirs>"' % " ".join(studies))
    print("\nShow all of them together, ask which one, and write the round in %s. Install nothing before a yes." % os.path.join(args.dir, "rounds.md"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
