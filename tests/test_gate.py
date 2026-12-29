"""gate.py and pair.mjs: one door in, one door out."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = os.path.join(os.path.dirname(__file__), "..", "skills", "rda", "scripts")


class Gate(unittest.TestCase):
    def test_both_doors_are_closed_on_an_empty_project_and_say_why(self):
        with tempfile.TemporaryDirectory() as d:
            for door, words in (("start", ("research.md", "scout")), ("finish", ("research.md", "scout", "subagent"))):
                r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "gate.py"), door, "--dir", d], capture_output=True, text=True)
                self.assertEqual(r.returncode, 1)
                self.assertIn("CLOSED", r.stdout)
                for w in words:
                    self.assertIn(w, r.stdout)

    @unittest.skipUnless(shutil.which("node"), "needs Node")
    def test_pair_puts_the_picture_and_the_page_side_by_side(self):
        with tempfile.TemporaryDirectory() as d:
            page, out = os.path.join(d, "p.html"), os.path.join(d, "pairs", "a-1.png")
            with open(page, "w") as f:
                f.write("<!doctype html><title>x</title><body style='margin:0;background:#224466'><h1 style='font-size:90px'>Ours</h1>")
            ref = os.path.join(SCRIPTS, "..", "..", "..", ".claude-plugin", "icon.png")
            r = subprocess.run(["node", os.path.join(SCRIPTS, "pair.mjs"), ref, page, "--out", out], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertGreater(os.path.getsize(out), 3000)
            self.assertEqual(subprocess.run(["node", os.path.join(SCRIPTS, "pair.mjs"), "none.png", page], capture_output=True).returncode, 2)


if __name__ == "__main__":
    unittest.main()
