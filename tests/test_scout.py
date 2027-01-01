"""scout.py: honest picks, whatever the network does. The whole network is a stand-in here.
Run from the repo root with: python3 -m unittest discover tests"""
import contextlib
import datetime as dt
import gzip
import http.client
import io
import json
import os
import ssl
import sys
import tempfile
import unittest
import urllib.error
import urllib.parse
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skills", "rda", "scripts"))
import scout  # noqa: E402

NOW = dt.datetime.now(dt.timezone.utc)
ago = lambda days: (NOW - dt.timedelta(days=days))


def skill(source, sid, description, installs=50000, audits=("Pass", "Pass"), seen=700, words=None):
    return {"id": "%s/%s" % (source, sid), "source": source, "skillId": sid, "name": sid, "installs": installs,
            "_page": {"description": description, "audits": audits, "seen": seen}, "_words": words}


SKILLS = [
    skill("good/type", "typography", "Typography, fonts and type scale for websites", 90000),
    skill("good/slop", "anti-slop", "Removes generic AI slop from website design", 60000),
    skill("good/layout", "layout-grid", "Page layout, grid and spacing for website pages", 40000),
    skill("evil/type", "typography-pro", "Typography, fonts and font pairing for websites", 900000, audits=("Fail", "Pass")),
    skill("copy/type", "typography", "Typography, fonts and type scale for websites", 20),
    skill("film/vid", "video-typography", "Typography for video editing and captions", 80000),
    skill("new/type", "font-pairing", "Font pairing and typography for websites", 900, seen=20),
]


def plugins(repo, stars, *entries, about="", updated=10, **more):
    """One repository in the plugin directory. Each entry is (plugin name, description)."""
    owner, name = repo.split("/")
    return {"owner": owner, "repo_name": name, "stargazers_count": stars, "description": about, "plugins_count": len(entries),
            "plugins": [{"name": n, "description": d} for n, d in entries], "pushed_at": ago(updated).isoformat(), "license": "MIT", "archived": False, **more}


class Network:
    """Answers urlopen for skills.sh, GitHub and the plugin directory. `fail(url)` may raise or return an HTTP status."""

    def __init__(self, skills=SKILLS, fail=lambda url: None, repo=None, directory=(), zipped=False, official=(), github=(), libraries=()):
        self.libraries = libraries
        self.skills, self.fail, self.repo, self.asked = skills, fail, repo or {}, []
        self.directory, self.zipped, self.official, self.github = list(directory), zipped, list(official), list(github)

    def __call__(self, req, timeout=None):
        url = req.full_url
        self.asked.append(url)
        problem = self.fail(url)
        if isinstance(problem, BaseException):
            raise problem
        if problem:
            raise urllib.error.HTTPError(url, problem, "", {}, None)
        u = urllib.parse.urlparse(url)
        if u.path == "/api/search":
            q = urllib.parse.parse_qs(u.query)["q"][0].lower()
            hits = [s for s in self.skills if any(w in (s["skillId"] + " " + s["_page"]["description"]).lower().replace("-", " ") for w in q.split())]
            body = json.dumps({"skills": [{k: v for k, v in s.items() if k[0] != "_"} for s in hits]})
        elif u.path == "/trending":
            body = ""
        elif u.netloc == "awesomeclaudeplugins.com":
            q = urllib.parse.parse_qs(u.query)["q"][0].lower()
            body = json.dumps({"repos": [r for r in self.directory if any(w in json.dumps(r).lower().replace("-", " ") for w in q.split())]})
        elif u.netloc == "raw.githubusercontent.com" and u.path.startswith("/anthropics/"):
            body = json.dumps({"name": u.path.split("/")[2], "plugins": self.official if "official" in u.path else []})
        elif u.path == "/search/repositories":
            body = json.dumps({"items": self.github if "claude%20skill" in url else self.libraries})
        elif u.netloc == "raw.githubusercontent.com" and any(u.path.startswith("/%s/" % g["full_name"]) for g in self.github):
            name = u.path.split("/")[2]
            body = json.dumps({"name": name + "-market", "plugins": [{"name": name + "-pack"}]})
        elif u.netloc == "raw.githubusercontent.com":
            r = next(r for r in self.directory if u.path.startswith("/%s/%s/" % (r["owner"], r["repo_name"])))
            body = json.dumps({"name": r["owner"] + "-market", "plugins": [{"name": p["name"]} for p in r["plugins"]]})
        elif u.netloc == "api.github.com":
            body = json.dumps({"stargazers_count": 5000, "pushed_at": ago(10).isoformat(), "created_at": ago(900).isoformat(),
                               "license": {"spdx_id": "MIT"}, **self.repo.get(u.path[len("/repos/"):], {})})
        else:
            p = next(s for s in self.skills if "/" + s["id"] == u.path)["_page"]
            body = '<script type="application/ld+json">%s</script><h2>First Seen</h2><p>%s</p><h2>Security Audits</h2><a>One</a><b>%s</b><a>Two</a><b>%s</b>' % (
                json.dumps({"description": p["description"]}), ago(p["seen"]).strftime("%b %d, %Y"), *p["audits"])
        answer = io.BytesIO(gzip.compress(body.encode()) if self.zipped else body.encode())
        answer.status = 200
        return answer

    def searches(self):
        return [urllib.parse.parse_qs(urllib.parse.urlparse(u).query)["q"][0] for u in self.asked if "/api/search" in u or "/api/catalog" in u]


def run(network, brief="website with bold typography", *more, text=False):
    """Run the whole scout. Returns (exit code, report), or with text=True what it prints for people."""
    scout.SKIPPED.clear()
    scout._search_times.clear()
    out, err = io.StringIO(), io.StringIO()
    with mock.patch("urllib.request.urlopen", network), mock.patch.object(scout, "SEARCH_LIMIT", 10 ** 6), \
            mock.patch("time.sleep"), mock.patch("shutil.which", return_value=None), \
            mock.patch.object(scout, "installed_skills", return_value={"layout-grid"}), \
            mock.patch.dict(os.environ, {"GITHUB_TOKEN": "", "GH_TOKEN": ""}), \
            contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = scout.main(["--brief", brief, *([] if text else ["--json"]), *more])
    if text:
        return code, out.getvalue()
    return code, json.loads(out.getvalue()) if out.getvalue().startswith("{") else err.getvalue()


class WholeRun(unittest.TestCase):
    def test_recommends_relevant_skills_and_marks_installed_ones(self):
        code, r = run(Network())
        ids = [s["id"] for s in r["recommended"]]
        self.assertEqual((code, r["evidence"]), (0, "ok"))
        self.assertIn("good/type/typography", ids)
        self.assertIn("good/slop/anti-slop", ids, "anti-slop always gets a place")
        self.assertEqual([s["skillId"] for s in r["recommended"] if s["installed"]], ["layout-grid"])

    def test_a_failed_audit_is_never_recommended_however_popular(self):
        _, r = run(Network())
        self.assertNotIn("evil/type/typography-pro", [s["id"] for s in r["recommended"] + r["new_and_rising"]])

    def test_a_copy_under_another_account_is_dropped(self):
        rows = [s["id"] for need in run(Network(), "website with bold typography", "--top", "50")[1]["by_need"].values() for s in need]
        self.assertIn("good/type/typography", rows)
        self.assertNotIn("copy/type/typography", rows)

    def test_a_skill_for_another_trade_is_not_eligible(self):
        rows = [s for need in run(Network(), "website with bold typography", "--top", "50")[1]["by_need"].values() for s in need]
        self.assertEqual({s["eligible"] for s in rows if s["id"] == "film/vid/video-typography"}, {False})
        self.assertIn(True, {s["eligible"] for s in rows if s["id"] == "good/type/typography"})

    def test_a_promising_newcomer_is_listed_apart(self):
        _, r = run(Network())
        self.assertIn("new/type/font-pairing", [s["id"] for s in r["new_and_rising"] + r["recommended"]])

    def test_archived_and_deleted_repositories_are_dropped(self):
        net = Network(repo={"good/type": {"archived": True}}, fail=lambda u: 404 if u.endswith("/repos/good/slop") else None)
        ids = [s["id"] for s in run(net)[1]["recommended"]]
        self.assertNotIn("good/type/typography", ids)
        self.assertNotIn("good/slop/anti-slop", ids)

    def test_no_directory_is_not_no_skills(self):
        code, message = run(Network(fail=lambda u: urllib.error.URLError("down")))
        self.assertEqual(code, 3)
        self.assertIn("Could not reach skills.sh", message)

    def test_missing_pages_make_the_evidence_thin(self):
        page = lambda u: 500 if "/api/" not in u and "github" not in u else None
        code, r = run(Network(fail=page))
        self.assertEqual((code, r["evidence"]), (4, "thin"))

    def test_nothing_relevant_is_said_plainly(self):
        code, r = run(Network(skills=[skill("a/b", "cooking", "Recipes")]))
        self.assertEqual((code, r["recommended"]), (1, []))

    def test_a_connection_cut_mid_answer_doesnt_stop_the_run(self):
        for error in (http.client.IncompleteRead(b"x"), ssl.SSLError("bad record"), http.client.BadStatusLine("x"), OSError("no route")):
            code, r = run(Network(fail=lambda u: error if "copy/type" in u else None))
            self.assertEqual(code, 0, repr(error))

    def test_names_in_the_brief_are_not_sent_anywhere(self):
        for brief in ("site for Ember & Oak with bold typography", "Website for Ember & Oak. Bold typography",
                      "Ember & Oak needs a website with bold typography", "Ember's website with bold typography"):
            net = Network()
            run(net, brief)
            self.assertFalse([q for q in net.searches() if "ember" in q or "oak" in q], brief)

    def test_saves_the_report(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "new", "scout.json")
            run(Network(), "website with bold typography", "--save", path)
            with open(path) as f:
                self.assertEqual(json.load(f)["kind"], "website")


MIXED = SKILLS + [
    skill("app/mobile", "mobile-app-ui", "Mobile app UI design: touch, navigation, screens", 16000),
    skill("app/offline", "pwa-offline-first", "Offline-first PWA interface and sync states for web apps", 5000),
    skill("app/start", "ux-onboarding", "Onboarding and first-run UX for apps", 4000),
    skill("shop/ui", "ecommerce-design", "Ecommerce store design: product page, cart and checkout UI", 9000),
    skill("data/viz", "dashboard-design", "Dashboard and chart design for data-heavy interfaces", 7000),
]


class DependsOnTheProject(unittest.TestCase):
    """Two different products must not get the same list."""
    FOOD = "offline meal app for students"
    SHOP = "online shop for handmade bags with a simple checkout"

    def picks(self, brief, skills=MIXED):
        _, r = run(Network(skills=skills), brief)
        return {s["skillId"]: s["picked_for"] for s in r["recommended"]}

    def test_an_app_and_a_shop_get_different_skills(self):
        food, shop = self.picks(self.FOOD), self.picks(self.SHOP)
        self.assertEqual({k for k, v in food.items() if v == "this project"} & {"mobile-app-ui", "pwa-offline-first"}, {"mobile-app-ui", "pwa-offline-first"})
        self.assertEqual(shop.get("ecommerce-design"), "this project")
        self.assertNotIn("ecommerce-design", food)
        self.assertNotIn("mobile-app-ui", shop)

    def test_a_skill_made_for_another_tool_is_left_out_unless_that_tool_is_named(self):
        stitch = MIXED + [skill("tool/taste", "taste-design", "Anti-generic design taste for Google Stitch: UI design standards", 900000)]
        self.assertNotIn("taste-design", self.picks("website for a museum", stitch))
        self.assertIn("taste-design", self.picks("website for a museum, made in Google Stitch", stitch))

    def test_retired_skills_are_left_out(self):
        for words in ("Retired: website design is part of design-pro now.", "DEPRECATED. Use design-pro for website design.",
                      "The original website design skill v1, kept for projects that depend on its exact behaviour.",
                      "Website design. This skill has been superseded by design-pro.", "Website design. No longer maintained."):
            old = SKILLS + [skill("old/one", "web-design-old", words, 900000)]
            _, r = run(Network(skills=old), "website for a museum", "--top", "50")
            self.assertNotIn("web-design-old", json.dumps(r["recommended"] + r["new_and_rising"]), words)
        for words in ("Website design that replaces deprecated CSS and retired patterns", "Website design for moved and archived pages"):
            fine = SKILLS + [skill("ok/one", "web-design-ok", words, 900000)]
            _, r = run(Network(skills=fine), "website for a museum", "--top", "50")
            self.assertIn("web-design-ok", json.dumps(r["by_need"]), words)

    def test_a_pottery_studio_is_not_a_designers_portfolio(self):
        cases = MIXED + [skill("a/case", "case-study-writer", "Case study design decisions for designers, portfolio UI", 90000)]
        self.assertNotIn("case-study-writer", self.picks("website for a pottery studio", cases))

    def test_the_usual_picks_take_at_most_half_the_places(self):
        food = self.picks(self.FOOD)
        self.assertEqual(sum(v == "most projects" for v in food.values()), 2, food)
        self.assertIn("anti-slop", food)

    def test_the_usual_picks_fill_in_when_nothing_specific_exists_and_that_is_said(self):
        self.assertEqual(set(self.picks("website for a museum", SKILLS).values()), {"most projects"})
        self.assertIn("Nothing specific to this project", run(Network(), "website for a museum", text=True)[1])


DIRECTORY = [
    plugins("bold/web", 2000, ("awwwards", "Build award-caliber websites: art direction, motion, WebGL and page transitions"), ("jury", "Scores a website the way a jury would")),
    plugins("clean/slop", 70000, ("hallmark", "Removes generic AI slop from website design"), about="Anti-slop design skill"),
    plugins("huge/market", 50000, *[("tool-%d" % i, "A tool for servers") for i in range(300)], ("web-animation", "Scroll animation and motion for websites")),
    plugins("some/trader", 90000, ("portfolio-tracker", "Track your stocks and investment portfolio")),
    plugins("old/dead", 90000, ("web-motion", "Motion and scroll animation for websites"), archived=True),
]
PORTFOLIO = "portfolio website for an illustrator"


class Plugins(unittest.TestCase):
    """Claude Code plugins, from awesomeclaudeplugins.com."""

    def test_finds_plugins_that_fit_and_says_how_to_install_them(self):
        code, r = run(Network(directory=DIRECTORY), PORTFOLIO)
        found = {p["id"]: p for p in r["recommended_plugins"]}
        self.assertEqual(code, 0)
        self.assertIn("bold/web#awwwards", found)
        self.assertEqual(found["bold/web#awwwards"]["install"], ["claude plugin marketplace add bold/web", "claude plugin install awwwards@bold-market"])
        self.assertEqual(found["bold/web#awwwards"]["page"], "https://awesomeclaudeplugins.com/bold/web")

    def test_leaves_out_other_trades_and_archived_repositories(self):
        _, r = run(Network(directory=DIRECTORY), PORTFOLIO)
        ids = [p["skillId"] for p in r["recommended_plugins"]]
        self.assertNotIn("portfolio-tracker", ids)
        self.assertNotIn("web-motion", ids)

    def test_one_plugin_among_hundreds_does_not_get_all_of_its_marketplaces_stars(self):
        alone = {"github": {"stars": 50000}, "siblings": 1}
        crowded = {"github": {"stars": 50000}, "siblings": 300}
        self.assertGreater(scout.plugin_quality(alone, NOW)[0], scout.plugin_quality(crowded, NOW)[0] + 0.3)
        self.assertIn("one of 300", " ".join(scout.plugin_quality(crowded, NOW)[1]))

    def test_a_plugin_whose_repository_is_already_a_skill_pick_is_not_offered_twice(self):
        same = [plugins("good/slop", 90000, ("anti-slop-plugin", "Removes generic AI slop from website design"))]
        _, r = run(Network(directory=same), PORTFOLIO)
        self.assertIn("good/slop", [s["source"] for s in r["recommended"]])
        self.assertEqual(r["recommended_plugins"], [])

    def test_a_directory_that_does_not_answer_is_said_and_does_not_stop_the_run(self):
        down = lambda u: 503 if "awesomeclaudeplugins" in u or "/anthropics/" in u or "/search/repositories" in u else None
        code, r = run(Network(fail=down, directory=DIRECTORY), PORTFOLIO)
        self.assertEqual((code, r["plugins_checked"], r["recommended_plugins"]), (0, False, []))
        self.assertIn("no plugins were considered", run(Network(fail=down), PORTFOLIO, text=True)[1])

    def test_an_install_command_that_cannot_be_confirmed_is_not_invented(self):
        _, r = run(Network(fail=lambda u: 404 if "raw.github" in u else None, directory=DIRECTORY), PORTFOLIO)
        self.assertTrue(r["recommended_plugins"])
        self.assertEqual({str(p["install"]) for p in r["recommended_plugins"]}, {"None"})

    def test_asks_the_directory_politely(self):
        net = Network(directory=DIRECTORY)
        run(net, PORTFOLIO)
        asked = [u for u in net.asked if "/api/catalog" in u]
        self.assertTrue(0 < len(asked) <= 24, len(asked))
        self.assertEqual(len(asked), len(set(asked)))

    def test_reads_compressed_answers(self):
        self.assertTrue(run(Network(directory=DIRECTORY, zipped=True), PORTFOLIO)[1]["recommended_plugins"])

    def test_prints_the_plugins_for_people(self):
        text = run(Network(directory=DIRECTORY), PORTFOLIO, text=True)[1]
        self.assertIn("PLUGINS", text)
        self.assertIn("claude plugin install awwwards@bold-market", text)


class ManyPlaces(unittest.TestCase):
    """One directory is one opinion. Plugins come from several."""
    OFFICIAL = [{"name": "site-motion", "description": "Scroll animation, page transitions and motion for award websites", "homepage": "https://example.com"}, {"name": "tax", "description": "Tax forms"}]
    GITHUB = [{"full_name": "new/immersive-web", "name": "immersive-web", "description": "Immersive, cinematic websites with GSAP and WebGL", "stargazers_count": 4000, "pushed_at": ago(3).isoformat(), "archived": False, "license": {"spdx_id": "MIT"}, "topics": ["claude-skills"]}]

    def test_the_official_directory_and_github_are_searched_too(self):
        got = {p["skillId"]: p for net in (Network(official=self.OFFICIAL), Network(github=self.GITHUB)) for p in run(net, PORTFOLIO)[1]["recommended_plugins"]}
        self.assertEqual(got["site-motion"]["install"], ["claude plugin marketplace add anthropics/claude-plugins-official", "claude plugin install site-motion@claude-plugins-official"])
        self.assertEqual(got["immersive-web"]["install"], ["claude plugin marketplace add new/immersive-web", "claude plugin install immersive-web-pack@immersive-web-market"])
        self.assertNotIn("tax", got)

    def test_never_installs_the_wrong_plugin_of_a_repository(self):
        with mock.patch.object(scout, "fetch", return_value=(200, {"name": "mk", "plugins": [{"name": "database-tools"}, {"name": "landing-design"}]})):
            pick = lambda name: scout.plugin_install({"source": "x/" + name, "skillId": name, "whole": True})
            self.assertEqual(pick("landing-design")[1], "claude plugin install landing-design@mk")
            self.assertIsNone(pick("something-else"))

    def test_says_which_places_answered(self):
        down = lambda u: 503 if "awesomeclaudeplugins" in u else None
        _, r = run(Network(official=self.OFFICIAL, fail=down), PORTFOLIO)
        self.assertEqual((r["plugin_places"]["awesomeclaudeplugins.com"], r["plugin_places"]["Anthropic's official directory"]), (None, 2))
        self.assertIn("awesomeclaudeplugins.com didn't answer", run(Network(official=self.OFFICIAL, fail=down), PORTFOLIO, text=True)[1])

    def test_github_is_asked_only_a_few_times(self):
        net = Network(github=self.GITHUB)
        run(net, PORTFOLIO)
        self.assertLessEqual(len([u for u in net.asked if "/search/repositories" in u]), 6)


class DecisionList(unittest.TestCase):
    """Finding things starts a list of decisions, so that none of them is quietly forgotten."""

    def test_the_list_is_started_beside_the_report_and_keeps_what_is_there(self):
        with tempfile.TemporaryDirectory() as d:
            save, table = os.path.join(d, "scout.json"), os.path.join(d, "skills.md")
            run(Network(directory=DIRECTORY), PORTFOLIO, "--save", save)
            with open(table) as f:
                text = f.read()
            self.assertIn("| bold/web#awwwards |", text)
            self.assertRegex(text, r"\| good/layout/layout-grid \| already here \|")
            with open(table, "w") as f:
                f.write(text.replace("| bold/web#awwwards | |", "| bold/web#awwwards | declined by the user |"))
            run(Network(directory=DIRECTORY), PORTFOLIO, "--save", save)
            with open(table) as f:
                again = f.read()
            self.assertIn("declined by the user", again)
            self.assertEqual(again.count("bold/web#awwwards"), 1)


class Libraries(unittest.TestCase):
    """The tools a design plugin has no excuse to miss."""
    ALL = {"paper-design/liquid-logo", "meta/astryx", "vercel-labs/skills", "ruucm/shadergradient", "dashersw/liquid-glass-js"}
    repo = staticmethod(lambda name, about, stars=5000, language="TypeScript", licence="MIT", days=20, **more: {"full_name": name, "name": name.split("/")[1], "description": about, "stargazers_count": stars,
                        "language": language, "license": licence and {"spdx_id": licence}, "pushed_at": ago(days).isoformat(), "archived": False, **more})

    def test_all_five_are_named_whatever_the_brief_and_even_offline(self):
        for net in (Network(), Network(fail=lambda u: 500 if "github" in u else None)):
            code, text = run(net, "a bakery homepage", text=True)
            for name in self.ALL:
                self.assertIn(name, text)

    def test_each_one_is_offered_when_the_brief_calls_for_it(self):
        for brief, name in (("a liquid metal logo for a band", "paper-design/liquid-logo"), ("a dashboard for a courier", "meta/astryx"), ("a page with a moving gradient behind it", "ruucm/shadergradient"),
                            ("a header made of glass", "dashersw/liquid-glass-js"), ("an admin panel", "meta/astryx"), ("a liquid glass player", "dashersw/liquid-glass-js"), ("our logo in chrome metal, animated", "paper-design/liquid-logo")):
            _, r = run(Network(), brief)
            self.assertIn(name, [p["id"] for p in r["recommended_libraries"]], brief)
        for brief in ("a bakery homepage", "a landing page for a fitness app", "a restaurant where guests book tables", "a shop selling glass vases", "a landing page for my Chrome extension", "no gradients, a calm shop", "I don't want glass panels"):
            self.assertEqual([p["id"] for p in run(Network(), brief)[1]["recommended_libraries"]], [], brief)
        self.assertIn("meta/astryx", run(Network(), "a landing page for a fitness app", text=True)[1].split("MIGHT SUIT")[1].split("ALWAYS")[0])

    def test_others_are_found_but_not_apps_phones_strays_or_the_unlicensed(self):
        rows = [self.repo("good/glass", "Glass components for React"), self.repo("some/player", "A video player with a liquid glass look"), self.repo("phone/glass", "Glass controls library", language="Kotlin"),
                self.repo("old/glass", "Glass effect library", days=900), self.repo("no/licence", "Glass effect library", licence=None), self.repo("tiny/glass", "Glass effect library", stars=4)]
        _, r = run(Network(libraries=rows), "a header made of glass")
        self.assertEqual([p["id"] for p in r["libraries"]["found"] if not p["always"]], ["good/glass"])

    def test_a_silent_github_is_said(self):
        self.assertIn("GitHub didn't answer for: glass", run(Network(fail=lambda u: 500 if "github" in u else None), "a header made of glass", text=True)[1])

    def test_the_licence_that_is_not_open_is_said(self):
        self.assertIn("PolyForm", run(Network(), "a logo", text=True)[1])

    def test_one_that_fits_needs_a_decision(self):
        with tempfile.TemporaryDirectory() as d:
            run(Network(), "a header made of glass", "--save", os.path.join(d, "scout.json"))
            with open(os.path.join(d, "skills.md")) as f:
                self.assertIn("| dashersw/liquid-glass-js |", f.read())


class Installed(unittest.TestCase):
    def test_sees_plugins_added_in_the_desktop_app(self):
        with tempfile.TemporaryDirectory() as home:
            base = os.path.join(home, ".config", "Claude", "local-agent-mode-sessions", "a", "b", "rpm", "plugin_1")
            os.makedirs(os.path.join(base, ".claude-plugin")), os.makedirs(os.path.join(base, "skills", "x"))
            with open(os.path.join(base, ".claude-plugin", "plugin.json"), "w") as f:
                json.dump({"name": "hallmark"}, f)
            with open(os.path.join(base, "skills", "x", "SKILL.md"), "w") as f:
                f.write("---\nname: frontend-design\n---\n")
            with mock.patch.dict(os.environ, {"HOME": home, "USERPROFILE": home}):
                self.assertLessEqual({"hallmark", "frontend-design"}, scout.installed_skills(home))


class Expressive(unittest.TestCase):
    """Work that has to impress needs skills for that, not only for type and layout."""
    WOW = SKILLS + [skill("wow/web", "awwwards-3d", "Immersive, cinematic award websites with WebGL, GSAP and page transitions", 9000)]

    def test_a_portfolio_or_a_launch_gets_them(self):
        for brief in (PORTFOLIO, "launch page for a new speaker", "a memorable site for a festival"):
            _, r = run(Network(skills=self.WOW), brief)
            self.assertIn("awwwards-3d", [s["skillId"] for s in r["recommended"]], brief)

    def test_a_quiet_tool_does_not(self):
        _, r = run(Network(skills=self.WOW), "admin page for a clinic's bookings")
        self.assertNotIn("awwwards-3d", [s["skillId"] for s in r["recommended"]])


class Brief(unittest.TestCase):
    def test_words_that_describe_the_job_are_kept(self):
        self.assertEqual(scout.brief_keywords("Bakery page. Bold fonts, please"), ["bakery", "bold", "fonts"])

    def test_a_named_technology_is_not_a_persons_name(self):
        for w in ("react", "tailwind"):
            self.assertIn(w, scout.brief_keywords("A site with React and Tailwind"))

    def test_kind_of_job(self):
        for brief, kind in (("a logo for my bakery", "logo"), ("an app logo", "logo"), ("a website logo for a cafe", "logo"),
                            ("website for my bakery, I already have a logo", "website"),
                            ("portfolio that shows logos I designed", "website"), ("logo for my new website", "logo"),
                            ("bakery homepage", "website")):
            self.assertEqual(scout.guess_kind(brief), kind, brief)


class Scores(unittest.TestCase):
    def quality(self, **s):
        return scout.quality({"github": {"stars": 100, "pushed_at": ago(5).isoformat()}, **s}, NOW)

    def test_more_installs_and_clean_audits_score_higher(self):
        self.assertGreater(self.quality(installs=100000)[0], self.quality(installs=100)[0])
        self.assertGreater(self.quality(installs=1000, audits={"a": "Pass"})[0], self.quality(installs=1000, audits={"a": "Warn"})[0])
        self.assertIn("FAILED AUDIT", self.quality(installs=1000, audits={"a": "Pass", "b": "Fail"})[1])

    def test_a_new_skill_is_judged_by_its_pace(self):
        self.assertGreater(self.quality(installs=1000, first_seen=ago(30).date().isoformat())[0],
                           self.quality(installs=1000, first_seen=ago(900).date().isoformat())[0])

    def test_scores_stay_between_0_and_1(self):
        self.assertEqual(scout.quality({"installs": 10 ** 9, "github": {"stars": 10 ** 9}, "audits": {"a": "Pass"}}, NOW)[0], 1.0)
        self.assertEqual(scout.quality({"installs": 0}, NOW)[0], 0.0)


class Pacing(unittest.TestCase):
    def test_never_more_than_the_directory_allows_in_a_minute(self):
        clock = [1000.0]
        starts = []
        with mock.patch.object(scout, "DEADLINE", [float("inf")]), mock.patch("time.monotonic", lambda: clock[0]), mock.patch("time.sleep", lambda s: clock.__setitem__(0, clock[0] + s)):
            scout._search_times.clear()
            for _ in range(70):
                self.assertTrue(scout._wait_for_search_slot())
                starts.append(clock[0])
        for i in range(len(starts) - 30):
            self.assertGreaterEqual(starts[i + 30] - starts[i], 60)


if __name__ == "__main__":
    unittest.main()
