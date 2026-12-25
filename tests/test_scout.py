"""scout.py: honest picks, whatever the network does. The whole network is a stand-in here.
Run from the repo root with: python3 -m unittest discover tests"""
import contextlib
import datetime as dt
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


class Network:
    """Answers urlopen for skills.sh and GitHub. `fail(url)` may raise or return an HTTP status."""

    def __init__(self, skills=SKILLS, fail=lambda url: None, repo=None):
        self.skills, self.fail, self.repo, self.asked = skills, fail, repo or {}, []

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
        elif u.netloc == "api.github.com":
            body = json.dumps({"stargazers_count": 5000, "pushed_at": ago(10).isoformat(), "created_at": ago(900).isoformat(),
                               "license": {"spdx_id": "MIT"}, **self.repo.get(u.path[len("/repos/"):], {})})
        else:
            p = next(s for s in self.skills if "/" + s["id"] == u.path)["_page"]
            body = '<script type="application/ld+json">%s</script><h2>First Seen</h2><p>%s</p><h2>Security Audits</h2><a>One</a><b>%s</b><a>Two</a><b>%s</b>' % (
                json.dumps({"description": p["description"]}), ago(p["seen"]).strftime("%b %d, %Y"), *p["audits"])
        answer = io.BytesIO(body.encode())
        answer.status = 200
        return answer

    def searches(self):
        return [urllib.parse.parse_qs(urllib.parse.urlparse(u).query)["q"][0] for u in self.asked if "/api/search" in u]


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
                            ("3D landing page for a game studio", "3d"), ("bakery homepage", "website")):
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
        with mock.patch("time.monotonic", lambda: clock[0]), mock.patch("time.sleep", lambda s: clock.__setitem__(0, clock[0] + s)):
            scout._search_times.clear()
            for _ in range(70):
                self.assertTrue(scout._wait_for_search_slot())
                starts.append(clock[0])
        for i in range(len(starts) - 30):
            self.assertGreaterEqual(starts[i + 30] - starts[i], 60)


if __name__ == "__main__":
    unittest.main()
