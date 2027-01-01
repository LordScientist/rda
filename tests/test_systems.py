"""systems.py: three systems at a time, never the same three twice, and the user's words drawn in each."""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "skills", "rda", "scripts"))
sys.path.insert(0, SCRIPTS)
import systems  # noqa: E402

STUDY = """---
version: alpha
name: Night
colors:
  primary: "#000000"   # the same as the ground
  canvas: "#000000"
  ink: "#111111"
  hairline: "#333333"
typography:
  display:
    fontFamily: "Domaine Display, serif"
    fontSize: 96px
    fontWeight: 400
  body-md:
    fontFamily: Inter
    fontSize: 16px
rounded:
  md: 8px
components:
  button-primary-hover:
    backgroundColor: "{colors.ink}"
  button-primary:
    backgroundColor: "{colors.hairline}"
    textColor: "{colors.ink}"
    typography: "{typography.body-md}"
    rounded: "{rounded.md}"
    padding: 9px 17px
  pricing-card:
    backgroundColor: "url(javascript:alert(1))"
    padding: 24px
---
## Overview
colors: not these
"""


class Systems(unittest.TestCase):
    def run_(self, *args, rounds="", studies=""):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "rounds.md"), "w") as f:
                f.write(rounds)
            with open(os.path.join(d, "night.md"), "w") as f:
                f.write(studies or STUDY)
            r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "systems.py"), *args, "--dir", d], capture_output=True, text=True, env={**os.environ, "RDA_STUDIES": d})
            self.assertNotIn("Traceback", r.stderr)
            page = os.path.join(d, "systems", "night.html")
            return r.returncode, r.stdout, systems.read(page)

    def names(self, out):
        return [line.split(None, 1)[1].split(":")[0] for line in out.splitlines() if line.startswith(("STUDY", "COMPONENTS"))]

    def rest(self, out):
        """The names in the list to choose the others from, by feeling."""
        return [line.strip().split(":")[0] for line in out.partition("BY FEELING")[2].partition("DRAW THEM")[0].splitlines()[1:] if re.match(r"  [\w.]+: ", line)]

    def test_a_portfolio_gets_studies_and_an_app_gets_real_components(self):
        out = self.run_("portfolio, dark, cinematic")[1]
        self.assertEqual(out.count("STUDY  "), 2, "two that fit, and a place for a surprise")
        self.assertIn("surprise", out)
        out = self.run_("admin dashboard with tables")[1]
        self.assertTrue(out.startswith("COMPONENTS"))
        self.assertIn("licence", out)
        self.assertEqual(self.run_("portfolio", "--libraries")[1].count("COMPONENTS  "), 3)

    def test_the_feeling_counts_more_than_the_kind_of_site(self):
        brief = "portfolio for a developer"
        self.assertEqual(self.names(self.run_(brief)[1])[0], "resend")
        self.assertEqual(self.names(self.run_(brief, "--feeling", "warm, hand-drawn, playful")[1])[0], "posthog")

    def test_says_which_words_it_went_by(self):
        line = next(l for l in self.run_("a perfume", "--feeling", "severe luxury")[1].splitlines() if l.startswith("STUDY"))
        self.assertTrue(line.startswith("STUDY       ysl"), line)
        self.assertIn("luxury", line)
        self.assertIn("severe", line)

    def test_a_word_from_a_description_is_not_a_match(self):
        """"First Rain" got Meta for "photography-first", and a landing page got Midjourney for "midnight-indigo landing"."""
        for brief in ("a perfume called First Rain", "restaurant landing page"):
            self.assertEqual(self.names(self.run_(brief)[1]), [], brief)

    def test_when_no_word_fits_it_offers_everything_by_feeling_and_guesses_nothing(self):
        code, out, _ = self.run_("church website")
        self.assertEqual(code, 0)
        self.assertEqual(self.names(out), [])
        self.assertEqual(sorted(self.rest(out)), sorted(s["id"] for s in systems.ALL["studies"]))
        self.assertIn("--draw <one> <two> <surprise>", out)

    def test_what_was_shown_is_left_out_until_none_is_left(self):
        shown, before = "| For | Where | Pictures | User said |\n|---|---|---|---|\n", set()
        for _ in range(40):
            code, out, _page = self.run_("dark portfolio", rounds=shown)
            if code:
                break
            names = set((self.names(out) + self.rest(out))[:3])
            self.assertFalse(names & before)
            before |= names
            shown += '| system | %s | x.png, y.png | "no" |\n' % ", ".join(names)
        self.assertEqual(len(before), len(systems.ALL["studies"]))
        self.assertIn("Ask what was missing", out)

    def test_draws_their_words_and_keeps_them_readable(self):
        code, out, page = self.run_("--draw", "night", "--headline", "Ama <builds> things", "--button", "Look")
        self.assertEqual(code, 0, out)
        self.assertIn("Ama &lt;builds&gt; things", page)
        self.assertIn("'Domaine Display', serif", page)
        self.assertIn("color:#ffffff", page, "ink that can't be read on its ground is replaced")
        self.assertIn("border:1px solid #ffffff", page, "a button the colour of the page gets an edge")

    def test_compares_one_part_from_its_own_numbers(self):
        with tempfile.TemporaryDirectory() as d:
            for n in ("night", "day"):
                with open(os.path.join(d, n + ".md"), "w") as f:
                    f.write(STUDY)
            run = lambda *a: subprocess.run([sys.executable, os.path.join(SCRIPTS, "systems.py"), *a, "--dir", d], capture_output=True, text=True, env={**os.environ, "RDA_STUDIES": d})
            r = run("--compare", "night", "day", "--part", "button", "input", "pricing", "--button", "Look")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            page = systems.read(os.path.join(d, "systems", "compare-button-input-pricing.html"))
            self.assertEqual(page.count("<section"), 2)
            self.assertIn("corners 8px, padding 9px 17px", page)
            self.assertIn("doesn't describe one", page)
            self.assertNotIn("javascript", page)
            self.assertEqual(run("--compare", "a", "b", "c", "d", "e").returncode, 2)
            r = run("--take", "night", "--part", "button")
            self.assertIn("padding: 9px 17px", r.stdout)
            self.assertLess(len(r.stdout.split()), 80, "a part is a few lines")

    def test_a_study_that_is_not_there_is_named(self):
        for name in ("nowhere", "../night"):
            code, out, _ = self.run_("--draw", name)
            self.assertEqual(code, 1)
            self.assertIn(name, out)

    def test_the_list_is_complete(self):
        with open(os.path.join(SCRIPTS, "systems.json"), encoding="utf-8") as f:
            text = f.read()
        self.assertNotIn("\u2014", text)
        for c in json.loads(text)["components"]:
            self.assertTrue(all(c.get(k) for k in ("name", "for", "licence", "react", "docs", "install", "note", "fits")), c)


if __name__ == "__main__":
    unittest.main()
