#!/usr/bin/env python3
"""Design systems to choose between, drawn and never read: you see pictures, the agent reads only what was chosen.

Usage:
    python3 systems.py "perfume shop" --feeling "severe, quiet, dark"   two that fit, and the rest to find a surprise in
    python3 systems.py "admin dashboard for a clinic" --libraries       only open source component libraries
    python3 systems.py --draw resend suno spacex --headline "Ama builds things" --text "..." --button "See the work"
    python3 systems.py --compare spacex meta apple --part card button   how each one makes that part, side by side
    python3 systems.py --take apple --part card                         after the choice: the few lines worth reading

A system is chosen for the feeling it carries, not for the business it comes from: a car maker can be right for a perfume.
So --feeling (the user's own words, and what they loved in the feel) counts double. The words that matched are printed.
Words only go so far: when they match nothing, nothing is guessed, and you choose by feeling from the short list.

Two kinds, in systems.json:
    components   open source code: buttons, forms, tables. For an app, choose one of these, and only one.
    studies      a written system: colours, type scale, spacing, parts. Enough for a portfolio or a landing page.

--draw makes one screen in each system with the user's words. --compare puts the same part from up to four systems on one
sheet: card, button, input, nav, badge, tab, pricing, footer (without --part: button, card, input and nav). Each is
drawn from that system's own numbers. Then take the picture:

    node look.mjs .rda/systems/*.html --widths 1440 --parts 0 --out .rda/systems

Don't open the studies yourself: they are thousands of words each, and most of them aren't chosen. A component library
can't be drawn before it is installed: take a picture of its documentation instead. Write the round in .rda/rounds.md.
Not the right one? Run it again: what was shown is left out. To start over, --again.

Options: --dir PATH (default .rda). RDA_STUDIES reads studies from a folder instead of the network.
Exit codes: 0 done, 1 nothing left to show, or something couldn't be fetched or drawn, 2 usage. Standard library only.
"""
import argparse
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request

from rounds import mark, read, shown

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "systems.json"), encoding="utf-8") as _f:
    ALL = json.load(_f)
APP = re.compile(r"\b(apps?|dashboards?|admin|saas|crm|tools?|settings|checkout|tables?|forms?|portal|software|booking system)\b", re.I)
AT_ONCE, SIDE_BY_SIDE = 3, 4
PARTS = {"button": ("button-primary", "button"), "card": ("card", "feature"), "input": ("text-input", "input", "search"), "nav": ("nav", "header"), "badge": ("badge", "chip", "tag", "pill"),
         "tab": ("tab",), "pricing": ("pricing",), "footer": ("footer",)}
STATE = re.compile(r"(press|hover|disabled|active|focus|select|error|open|expanded|checked|invert|inverse)", re.I)


def words(text):
    return {w.rstrip("s") for w in re.findall(r"[a-z]+", text.lower()) if len(w) > 2}


def matched(system, brief, feeling):
    """The words of the request this system answers to. Only "fits" counts: in the description, "first" and "landing" mean something else."""
    fits = words(system["fits"])
    return fits & words(feeling), fits & words(brief) - words(feeling)


def fitting(kind, brief, feeling, skip):
    """Those not shown yet, best fit first. The feeling counts double, and the order in systems.json settles a tie."""
    left = [s for s in ALL[kind] if not {s.get("name", "").lower(), s.get("id", "").lower()} & skip]
    return sorted(left, key=lambda s: -sum(n * len(m) for n, m in zip((2, 1), matched(s, brief, feeling))))


def choose(brief, feeling, parts, skip):
    """(what to show, what is left to choose from by feeling)."""
    components, studies = fitting("components", brief, feeling, skip), fitting("studies", brief, feeling, skip)
    if parts:
        return components[:AT_ONCE], []
    if APP.search(brief):
        return (components[:2] + studies + components[2:])[:AT_ONCE], []
    sure = [s for s in studies if any(matched(s, brief, feeling))][:AT_ONCE - 1]
    return sure, [s for s in studies if s not in sure]


def tokens(text):
    """The block at the top of a study: {"colors": {...}, "typography": {name: {...}}, "components": {name: {...}}, ...}."""
    found, top, name = {"colors": {}, "typography": {}, "rounded": {}, "spacing": {}, "components": {}}, "", ""
    for line in text.split("\n---", 1)[0].splitlines():
        m = re.match(r"^( *)([\w.-]+):\s*(.*?)\s*$", line)
        if not m:
            continue
        depth, key, value = len(m.group(1)), m.group(2), re.sub(r"\s+#.*$", "", m.group(3)).strip("\"'")
        if depth == 0:
            top, name = key, ""
        elif top in ("typography", "components") and depth == 2:
            name = key
            found[top][name] = {}
        elif top in ("typography", "components") and name:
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


def size(s):
    return float((re.match(r"[\d.]+", s.get("fontSize", "")) or [0])[0]) * (16 if "rem" in s.get("fontSize", "") else 1)


def names(s):
    """The typefaces a style names, without the generic ones."""
    every = [n.strip(" \"'") for n in s.get("fontFamily", "").split(",")]
    return [n for n in every if n and n not in ("serif", "sans-serif", "monospace", "system-ui", "-apple-system")]


def style(s, top=999, is_serif=False):
    """One type style as CSS, no larger than top."""
    asked = s.get("fontFamily", "")
    last = "serif" if is_serif or re.search(r"(?<!sans-)\bserif\b", asked) else "monospace" if "mono" in asked.lower() else "sans-serif"
    family = ", ".join(["'%s'" % re.sub(r"[^\w .-]", "", n) for n in names(s)] + [last])
    rest = "".join("%s:%s;" % (p, s[k]) for k, p in (("fontWeight", "font-weight"), ("lineHeight", "line-height"), ("letterSpacing", "letter-spacing")) if re.match(r"^-?[\d.]+(px|em|rem|%)?$", s.get(k, "")))
    return rest + "font-size:%gpx;font-family:%s;" % (min(size(s) or 16, top), family)


def font_links(faces):
    return "".join('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=%s:wght@300..900&display=swap"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=%s&display=swap">' % ((urllib.parse.quote_plus(f),) * 2) for f in faces)


def value(t, raw):
    """A value with its {colors.x} or {rounded.x} filled in, or '' when it isn't plain CSS."""
    out = re.sub(r"\{(\w+)\.([\w.-]+)\}", lambda m: str(t.get(m.group(1), {}).get(m.group(2), "?")) if m.group(1) != "typography" else "?", raw or "")
    return out if re.match(r"^[#\w\s.,()%/-]+$", out) else ""


def part(t, kind):
    """The name and numbers of the part that best shows how this system makes it, or (None, None)."""
    every = t["components"]
    for want in PARTS[kind]:
        fits = [k for k in every if want in k and not STATE.search(k) and (kind != "button" or "icon" not in k) and (kind == "pricing" or "pricing" not in k or want != "card")]
        if fits:
            # the plainest complete one: with its own padding and ground, and the shortest name
            return (lambda k: (k, every[k]))(min(fits, key=lambda k: (not re.search(r"[1-9]|\{", every[k].get("padding", "")), "backgroundColor" not in every[k], kind == "card" and not re.search("product|feature", k), len(k))))
    return None, None


def spec(t, kind):
    """That part as CSS values, with the text kept readable."""
    name, raw = part(t, kind)
    if not name:
        return None, None
    c = roles(t["colors"])
    back = value(t, raw.get("backgroundColor")) or "transparent"
    under = back if light(back) is not None else c["ground"]
    ink = value(t, raw.get("textColor"))
    ink = ink if light(ink) is not None and contrast(ink, under) >= 3 else c["ink"] if contrast(c["ink"], under) >= 4.5 else "#ffffff" if contrast("#ffffff", under) > contrast("#000000", under) else "#000000"
    line = value(t, raw.get("border")) or ("1px solid " + value(t, raw.get("borderColor")) if value(t, raw.get("borderColor")) else "")
    typo = re.match(r"\{typography\.([\w.-]+)\}", raw.get("typography", ""))
    return name, {"background": back, "color": ink, "padding": value(t, raw.get("padding")) or "0", "border-radius": value(t, raw.get("rounded")) or "0", "border": line or "0", "box-shadow": value(t, raw.get("shadow")) or "none",
                  "type": t["typography"].get(typo.group(1), {}) if typo else {}}


def compare(studies, kinds, headline, body, button):
    """One sheet: a column for each system, a row for each part."""
    e, faces, columns = html.escape, [], []
    for study, t in studies:
        c, cells = roles(t["colors"]), []
        title = next((v for k, v in t["typography"].items() if re.search(r"card|title|heading-(sm|md)|headline", k) and 16 <= size(v) <= 32), {"fontSize": "22px", "fontWeight": "600", "fontFamily": next(iter(t["typography"].values()), {}).get("fontFamily", "")})
        plain = [v for k, v in t["typography"].items() if k.startswith("body") and not re.search("strong|bold", k)]
        text = next(iter(plain), {})
        _, b = spec(t, "button")
        css = lambda x, top=40: "".join("%s:%s;" % (k, v) for k, v in x.items() if k != "type") + style(x["type"] or text, top)
        small_button = '<span class="b" style="%s">%s</span>' % (e(css(b)), e(button)) if b else ""
        for kind in kinds:
            name, x = spec(t, kind)
            if not name:
                cells.append('<div class="cell"><small>%s: its study doesn\'t describe one</small></div>' % kind)
                continue
            words = '<b style="%s">%s</b><p style="%s">%s</p>' % (e(style(title, 32, serif(study))), e(headline), e(style(text, 17)), e(body))
            if kind in ("card", "pricing"):
                flush = not re.search(r"[1-9]", x["padding"])
                inner = '<div class="photo" style="%s"></div><div style="padding:%s">%s%s</div>' % ("" if flush else "border-radius:calc(%s / 2)" % x["border-radius"].split()[0], "24px" if flush else "20px 0 0", words, small_button)
                shape = '<div class="wide" style="overflow:hidden;%s">%s</div>' % (e(css(x)), inner)
            elif kind in ("nav", "footer"):
                shape = '<div class="wide bar" style="%s"><span>Name</span><span>Work</span><span>About</span>%s</div>' % (e(css({**x, "padding": x["padding"] if re.search(r"[1-9]", x["padding"]) else "14px 20px"}, 16)), small_button if kind == "nav" else "")
            elif kind == "input":
                shape = '<div class="wide" style="%s">Typed text</div>' % e(css({**x, "border": x["border"] if x["border"] != "0" else "1px solid " + c["line"]}, 18))
            else:
                shape = '<span class="b" style="%s">%s</span>' % (e(css({**x, "border": "1px solid " + c["edge"] if kind == "button" and x["border"] == "0" and contrast(x["background"], c["ground"]) < 1.5 else x["border"]})), e(button if kind in ("button", "tab") else "New"))
            label = "%s: corners %s, padding %s%s" % (name, x["border-radius"], x["padding"], ", line " + x["border"] if x["border"] != "0" else ", no edge of its own" if kind == "card" and x["background"].lower() in (c["ground"].lower(), "transparent") and x["box-shadow"] == "none" else "")
            cells.append('<div class="cell">%s<small>%s</small></div>' % (shape, e(label)))
            faces += names(x["type"]) + names(title)
        columns.append('<section style="background:%s;color:%s;--photo:%s"><h2>%s</h2>%s</section>' % (c["ground"], c["ink"], c["line"] if contrast(c["line"], c["ground"]) > 1.15 else c["muted"], e(study), "".join(cells)))
    return """<!doctype html><html lang="en"><meta charset="utf-8"><title>Compare</title>%s<style>*{box-sizing:border-box;margin:0}body{display:grid;grid-template-columns:repeat(%d,1fr);min-height:600px;font-family:sans-serif}
section{display:grid;grid-template-rows:auto repeat(%d,auto);align-content:start;gap:44px;padding:36px 32px 44px}h2{font:600 19px sans-serif}.cell{display:grid;gap:14px;align-content:start;justify-items:start}.wide{width:100%%}.b{display:inline-block;white-space:nowrap}
.photo{height:150px;background:var(--photo)}p{margin:10px 0 18px}.bar{display:flex;gap:18px;align-items:center}.bar>:first-child{margin-right:auto;font-weight:600}small{font:13px/1.45 sans-serif;opacity:.85}b{display:block}</style>%s</html>
""" % (font_links(list(dict.fromkeys(faces))[:8]), len(columns), len(kinds), "".join(columns))


def take(study, text, kinds):
    """What is worth reading once it is chosen: one part, or the whole system in short."""
    t = tokens(text)
    if kinds:
        for kind in kinds:
            name, x = spec(t, kind)
            print("%s, from %s (%s)" % (kind.upper(), study, name) if name else "%s: %s doesn't describe one." % (kind.upper(), study))
            for k, v in (x or {}).items():
                print("  %s: %s" % (k, "; ".join("%s %s" % p for p in v.items()) or "as the text around it") if k == "type" else "  %s: %s" % (k, v))
        print("\nTake its shape, spacing and arrangement. Colours and typeface stay those of the chosen system.")
        return
    print("%s, in short. Whole text, only if a question is left: .rda/systems/%s.md" % (study.upper(), study))
    for group in ("colors", "rounded", "spacing"):
        print("%s: %s" % (group, ", ".join("%s %s" % p for p in list(t[group].items())[:26])))
    for name, v in list(t["typography"].items())[:14]:
        print("type %s: %s" % (name, " / ".join(v.get(k, "") for k in ("fontFamily", "fontSize", "fontWeight", "lineHeight", "letterSpacing") if v.get(k))))
    rules = re.search(r"^## Do'?s and Don'?ts\s*\n(.*?)(?=^## |\Z)", text, re.M | re.S | re.I)
    if rules:
        print(" ".join(rules.group(1).split(" ")[:330]).strip())


def draw(name, text, headline, body, button):
    """One screen in this system, with the user's words."""
    t, e = tokens(text), html.escape
    c, type_ = roles(t["colors"]), t["typography"]
    big = max(type_.values(), key=size, default={})
    small = next((type_[k] for k in type_ if k.startswith("body")), big)
    css = lambda s, top: style(s, top, s is big and serif(name))
    faces = list(dict.fromkeys(n for s in (big, small) for n in names(s)))[:4]
    radius = lambda *keys: next((t["rounded"][k] for k in keys if re.match(r"^[\d.]+(px|rem)$", t["rounded"].get(k, ""))), "8px")
    links = font_links(faces)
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
    ap.add_argument("--feeling", default="")
    ap.add_argument("--libraries", action="store_true")
    ap.add_argument("--compare", nargs="+", metavar="STUDY")
    ap.add_argument("--take", metavar="STUDY")
    ap.add_argument("--part", nargs="+", choices=sorted(PARTS), metavar="PART")
    ap.add_argument("--again", action="store_true")
    ap.add_argument("--draw", nargs="+", metavar="STUDY")
    ap.add_argument("--headline", default="One clear sentence goes here")
    ap.add_argument("--text", default="A line or two in the same voice, long enough to see how this system reads.")
    ap.add_argument("--button", default="Start here")
    ap.add_argument("--dir", default=".rda")
    args = ap.parse_args(argv)
    mark(args.dir, "systems.py " + " ".join(argv)[:80])
    wanted = args.draw or args.compare or ([args.take] if args.take else [])
    if args.compare and len(args.compare) > SIDE_BY_SIDE:
        print("At most %d at once: more than that, and nobody can choose." % SIDE_BY_SIDE)
        return 2
    if wanted:
        out, failed, got = os.path.join(args.dir, "systems"), [], []
        os.makedirs(out, exist_ok=True)
        for study in wanted:
            path = os.path.join(out, study + ".md")
            text = (read(path) or fetch(study)) if re.match(r"^[\w.-]+$", study) else ""
            if not tokens(text)["colors"]:
                failed.append(study)
                continue
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            got.append((study, text))
        pages = {}
        if args.draw:
            pages = {study: draw(study, text, args.headline, args.text, args.button) for study, text in got}
        elif args.compare and got:
            kinds = args.part or ["button", "card", "input", "nav"]
            pages = {"compare-" + "-".join(args.part or ["parts"]): compare([(study, tokens(text)) for study, text in got], kinds, args.headline, args.text, args.button)}
        elif got:
            take(got[0][0], got[0][1], args.part)
        for name, page in pages.items():
            with open(os.path.join(out, name + ".html"), "w", encoding="utf-8") as f:
                f.write(page)
            print("DRAWN  %s" % os.path.join(out, name + ".html"))
        if failed:
            print("Couldn't get: %s. The names are in systems.json, and more at %s." % (", ".join(failed), ALL["studies_catalogue"]))
        return 1 if failed else 0
    brief = " ".join(args.brief)
    if not brief.strip():
        print(__doc__.strip())
        return 2
    picks, rest = choose(brief, args.feeling, args.libraries, set() if args.again else shown(args.dir, "system"))
    if not picks and not rest:
        print("All of these were shown. Ask what was missing in them, then look through %s, or use the chosen reference's own scale." % ALL["studies_catalogue"])
        return 1
    for s in picks:
        if "id" in s:
            why = sorted(set().union(*matched(s, brief, args.feeling)))
            print("STUDY       %s: %s%s" % (s["id"], s["for"], " (matches: %s)" % ", ".join(why) if why else ""))
        else:
            print("COMPONENTS  %s: %s\n            %s licence. React %s. Know first: %s.\n            %s   |   %s" % (s["name"], s["for"], s["licence"], s["react"], s["note"], s["docs"], s["install"]))
    studies = [s["id"] for s in picks if "id" in s]
    if rest:
        open_places = min(AT_ONCE - len(studies), len(rest))
        print("%sCHOOSE %d MORE BY FEELING. What should this person feel? Any world will do. Make the last one a surprise: one they wouldn't\n"
              "expect, when you can say in a line what feeling it brings." % ("\n" if picks else "No word of the request fits a system, so nothing is guessed.\n", open_places))
        for s in rest:
            print("  %s: %s" % (s["id"], s["fits"]))
        studies += (["<one>", "<two>"][:open_places - 1]) + ["<surprise>"]
    if studies:
        print('\nDRAW THEM, don\'t read them\n  python3 systems.py --draw %s --headline "<theirs>" --text "<theirs>" --button "<theirs>"' % " ".join(studies))
    print("\nShow all of them together, ask which one, and write the round in %s. Install nothing before a yes." % os.path.join(args.dir, "rounds.md"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
