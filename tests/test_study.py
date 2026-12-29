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
        self.research = os.path.join(self.tmp.name, ".rda", "research.md")

    def run_(self, *args):
        r = subprocess.run([sys.executable, SCRIPT, *args, "--research", self.research], capture_output=True, text=True, env={**os.environ, "RDA_LIBRARY": self.library})
        return r.returncode, r.stdout + r.stderr

    def write(self, path, text):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
        return path

    def test_gives_two_ready_searches_for_every_site_that_can_be_searched(self):
        code, out = self.run_("portfolio website", "--feeling", "light carving a face")
        self.assertEqual(code, 0, out)
        for want in ("pinterest.com/search/pins/?q=portfolio%20website", "pinterest.com/search/pins/?q=light%20carving%20a%20face",
                     "cosmos.so/search/elements/light%20carving%20a%20face", "behance.net/search/projects/portfolio%20website", "dribbble.com/search/portfolio-website", "awwwards.com", "mobbin.com", "figma.com/community", "cssdesignawards.com", "thefwa.com", "httpster.net", "minimal.gallery", "recent.design", "refero.design", "framer.com/community/gallery", "designspiration.com"):
            self.assertIn(want, out)

    def test_starts_the_table_that_the_gate_checks_and_never_overwrites_it(self):
        self.run_("portfolio website", "--feeling", "calm")
        with open(self.research) as f:
            text = f.read()
        self.assertIn("| Pinterest |", text)
        self.assertIn("| Cosmos |", text)
        self.assertEqual(text.count("| Inside: "), 8)
        self.write(self.research, text.replace("| Pinterest |", "| Pinterest | mine") + "\nmy own words\n")
        self.run_("portfolio website", "--feeling", "calm")
        with open(self.research) as f:
            again = f.read()
        self.assertIn("my own words", again)
        self.assertEqual(again.count("| Pinterest |"), 1)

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
