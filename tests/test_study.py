"""study.py: every address ready, notes started, and what was learned last time used first."""
import os
import subprocess
import sys
import tempfile
import time
import unittest

SCRIPT = os.path.join(os.path.dirname(__file__), "..", "skills", "rda", "scripts", "study.py")
NOTE = """# Portfolio websites
## What pulls people in
- One hand and one object (Pinterest)
## How it's made
- A single light from the side (Behance)
## Seen everywhere
- Smiling cut-out beside three counters (Figma Community)
## Worth borrowing
- Fewer than eight words on the first screen (Awwwards)
"""


class Study(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.library = os.path.join(self.tmp.name, "home", "library")

    def run_(self, *args):
        r = subprocess.run([sys.executable, SCRIPT, *args, "--dir", os.path.join(self.tmp.name, ".rda")], capture_output=True, text=True, env={**os.environ, "RDA_LIBRARY": self.library})
        self.assertNotIn("Traceback", r.stderr)
        return r.returncode, r.stdout + r.stderr

    def tried(self, *names):
        self.write(os.path.join(self.tmp.name, ".rda", "rounds.md"), "".join('| feel | %s | a.png | "no" |\n' % n for n in names))

    def first(self, *args):
        out = self.run_(*args)[1].split("take the next.\n\n")[1]
        return out.split(":")[0]

    def write(self, path, text):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
        return path

    def test_gives_two_ready_searches_for_every_site_that_can_be_searched(self):
        code, out = self.run_("portfolio website", "--feeling", "light carving a face", "--all")
        self.assertEqual(code, 0, out)
        for want in ("pinterest.com/search/pins/?q=portfolio%20website", "pinterest.com/search/pins/?q=light%20carving%20a%20face",
                     "cosmos.so/search/elements/light%20carving%20a%20face", "behance.net/search/projects/portfolio%20website", "dribbble.com/search/portfolio-website", "awwwards.com", "mobbin.com", "figma.com/community", "cssdesignawards.com", "thefwa.com", "httpster.net", "minimal.gallery", "recent.design", "refero.design", "framer.com/community/gallery", "designspiration.com"):
            self.assertIn(want, out)

    def test_one_gallery_at_a_time_and_never_the_same_one_twice(self):
        self.assertEqual(self.first("portfolio website"), "Awwwards")
        self.assertLess(self.run_("portfolio website")[1].count("https://"), 6, "a short list, not a tour")
        self.tried("Awwwards")
        self.assertEqual(self.first("portfolio website"), "Framer Gallery")

    def test_the_job_decides_which_comes_first(self):
        self.assertEqual(self.first("budget app"), "Mobbin")
        self.assertEqual(self.first("bakery website"), "Awwwards")

    def test_where_they_found_something_before_climbs(self):
        sys.path.insert(0, os.path.dirname(SCRIPT))
        import study
        before, folder = os.environ.get("RDA_LIBRARY"), os.path.join(self.tmp.name, ".rda")
        os.environ["RDA_LIBRARY"] = self.library
        self.addCleanup(lambda: os.environ.__setitem__("RDA_LIBRARY", before) if before else os.environ.pop("RDA_LIBRARY"))
        os.makedirs(folder)
        self.run_("portfolio website")
        for _ in range(2):  # opening the gate twice counts once
            study.remember(folder, ["Awwwards", "found by the user", "Httpster"])
        self.assertEqual(study.past("portfolio"), {"Awwwards": [0, 1], "Httpster": [1, 0]})
        self.assertEqual(self.first("portfolio for a photographer"), "Httpster")
        self.assertIn("1 of 1 times before", self.run_("portfolio website")[1])
        self.assertEqual(self.first("budget app"), "Mobbin", "another kind of job is another question")

    def test_they_can_look_for_themselves(self):
        out = self.run_("portfolio website")[1]
        self.assertIn("let me look", out)
        self.assertIn("a link or a screenshot", out)

    def test_the_glass_gallery_is_for_glass(self):
        self.assertEqual(self.first("music player", "--feeling", "frosted glass over a city"), "Liquid Glass Design")
        self.assertNotIn("liquidglassdesign", self.run_("music player", "--all")[1])

    def test_after_a_few_misses_it_says_to_ask(self):
        self.tried("Awwwards", "Recent")
        self.assertNotIn("nothing landed", self.run_("portfolio website")[1])
        self.tried("Awwwards", "Recent", "Mobbin")
        self.assertIn("nothing landed", self.run_("portfolio website")[1])

    def test_when_every_gallery_was_shown(self):
        sys.path.insert(0, os.path.dirname(SCRIPT))
        from study import SITES
        self.tried(*[name for name, _, _ in SITES])
        code, out = self.run_("portfolio website")
        self.assertEqual(code, 1)
        self.assertIn("start from that", out)

    def test_what_was_learned_is_kept_and_found_next_time(self):
        note = self.write(os.path.join(self.tmp.name, ".rda", "learned.md"), NOTE)
        code, out = self.run_("portfolio website", "--keep", note)
        self.assertEqual(code, 0, out)
        code, out = self.run_("portfolio for a photographer", "--feeling", "calm")
        self.assertIn("portfolio-website.md", out)
        self.assertIn("One hand and one object", out)
        self.assertIn("something new", out)

    def test_an_old_note_is_marked_as_old(self):
        path = self.write(os.path.join(self.library, "portfolio-website.md"), NOTE)
        old = time.time() - 60 * 86400
        os.utime(path, (old, old))
        self.assertIn("60 days old", self.run_("portfolio website", "--feeling", "calm")[1])

    def test_an_unrelated_note_is_not_shown(self):
        self.write(os.path.join(self.library, "food-delivery-app.md"), NOTE)
        self.assertNotIn("food-delivery", self.run_("portfolio website", "--feeling", "calm")[1])

    def test_a_long_or_empty_note_is_not_kept(self):
        for text in (NOTE + "- word\n" * 900, "# Portfolio\nIt was nice.\n"):
            note = self.write(os.path.join(self.tmp.name, "n.md"), text)
            self.assertEqual(self.run_("portfolio website", "--keep", note)[0], 1)
            self.assertFalse(os.path.exists(self.library))

    def test_needs_a_subject(self):
        self.assertEqual(self.run_()[0], 2)


if __name__ == "__main__":
    unittest.main()
