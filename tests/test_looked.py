"""looked.py: what the user chose can be found in the work. Run with: python3 -m unittest discover tests"""
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(__file__), "..", "skills", "rda", "scripts", "looked.py")
HEAD = "| Part of our page | Picture | What it gave us | Side by side | Fixed after looking |\n|---|---|---|---|---|\n"
ROW = "| part %d | ref.png | the light falls from the left and stops at the hand | side%d.png, side%d.png | our light was too even, now it falls off |\n"
GOOD = HEAD + "".join(ROW % (i, 2 * i, 2 * i + 1) for i in range(3))


class Looked(unittest.TestCase):
    def used(self, table):
        with tempfile.TemporaryDirectory() as d:
            for i, name in enumerate(["ref.png"] + ["side%d.png" % n for n in range(8)]):
                with open(os.path.join(d, name), "wb") as f:
                    f.write(b"\x89PNG" + bytes([i]) * 6000)
            for name, text in (("rounds.md", '| feel | Mobbin | ref.png | "that one" |\n'), ("inspired.md", table)):
                if text is not None:
                    with open(os.path.join(d, name), "w") as f:
                        f.write(text)
            r = subprocess.run([sys.executable, SCRIPT, d], capture_output=True, text=True)
            self.assertNotIn("Traceback", r.stderr)
            return r.returncode, r.stdout

    def test_three_parts_from_the_one_they_chose(self):
        self.assertEqual(self.used(GOOD)[0], 0, self.used(GOOD)[1])

    def test_what_does_not_count(self):
        for bad in (None, HEAD, HEAD + ROW % (0, 0, 1) + ROW % (1, 2, 3), HEAD + "".join(ROW % (i, 0, 1) for i in range(3)),
                    GOOD.replace("side0.png", "ref.png"), GOOD.replace("| ref.png", "| nowhere.png", 1), GOOD.replace("the light falls from the left and stops at the hand", "vibe"),
                    GOOD.replace("side0.png, ", ""), GOOD.replace("side0.png", "none.png"), GOOD.replace("our light was too even, now it falls off", "")):
            self.assertEqual(self.used(bad)[0], 1, bad)


if __name__ == "__main__":
    unittest.main()
