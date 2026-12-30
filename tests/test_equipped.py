"""equipped.py: found is not enough. Every pick is installed, declined or dropped for a reason, and then used."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(__file__), "..", "skills", "rda", "scripts", "equipped.py")
SCOUT = {"recommended": [{"id": "good/type/typography"}], "recommended_plugins": [{"id": "bold/web#awwwards"}]}
HEAD = "| Name | Decision | Read | Used for |\n|---|---|---|---|\n"
TYPE = "| good/type/typography | already here | {d}/SKILL.md | set the type scale on boards A and B |\n"


class Equipped(unittest.TestCase):
    def check(self, rows, *more, scout=SCOUT):
        with tempfile.TemporaryDirectory() as d:
            for name, text in (("scout.json", json.dumps(scout)), ("SKILL.md", "---\nname: x\n---\nwords\n"), ("README.md", "words\n"), ("skills.md", HEAD + rows.format(d=d))):
                with open(os.path.join(d, name), "w") as f:
                    f.write(text)
            r = subprocess.run([sys.executable, SCRIPT, os.path.join(d, "skills.md"), *more], capture_output=True, text=True)
            return r.returncode, r.stdout + r.stderr

    def test_installed_and_read_passes(self):
        code, out = self.check(TYPE + "| bold/web#awwwards | installed | {d}/SKILL.md | |\n")
        self.assertEqual(code, 0, out)

    def test_a_pick_nobody_decided_on_is_named(self):
        for row in ("", "| bold/web#awwwards | | | |\n", "| bold/web#awwwards | waiting for the user | | |\n"):
            code, out = self.check(TYPE + row)
            self.assertEqual(code, 1, row)
            self.assertIn("bold/web#awwwards", out)

    def test_installed_means_its_instructions_were_opened(self):
        for read in ("", "yes", "/nowhere/SKILL.md", "/etc/hostname"):
            code, out = self.check(TYPE + "| bold/web#awwwards | installed | %s | |\n" % read)
            self.assertEqual(code, 1, read)

    def test_the_user_may_decline_and_a_misfit_may_be_dropped_with_a_reason(self):
        self.assertEqual(self.check(TYPE + "| bold/web#awwwards | declined by the user | | |\n")[0], 0)
        self.assertEqual(self.check(TYPE + "| bold/web#awwwards | dropped: only works with React, and this site is plain HTML | | |\n")[0], 0)
        for fair in ("React only", "the user already has a good enough skill for type"):
            self.assertEqual(self.check(TYPE + "| bold/web#awwwards | dropped: %s | | |\n" % fair)[0], 0, fair)
        for lazy in ("dropped", "dropped: not needed", "dropped: enough already"):
            self.assertEqual(self.check(TYPE + "| bold/web#awwwards | %s | | |\n" % lazy)[0], 1, lazy)

    def test_at_the_end_everything_installed_was_used(self):
        rows = TYPE + "| bold/web#awwwards | installed | {d}/SKILL.md | %s |\n"
        code, out = self.check(rows % "", "--final")
        self.assertEqual(code, 1)
        self.assertIn("bold/web#awwwards", out)
        self.assertEqual(self.check(rows % "planned the scroll and scored the first screen", "--final")[0], 0)

    def test_a_library_copied_by_hand_can_be_settled(self):
        scout = {"recommended": [], "recommended_libraries": [{"id": "dashersw/liquid-glass-js", "always": True}]}
        code, out = self.check("| dashersw/liquid-glass-js | installed | container.js | |\n", scout=scout)
        self.assertEqual(code, 1)
        self.assertIn("https://raw.githubusercontent.com/dashersw/liquid-glass-js/HEAD/README.md", out, "it says how to get the guide")
        self.assertEqual(self.check("| dashersw/liquid-glass-js | installed | {d}/README.md | |\n", scout=scout)[0], 0)

    def test_nothing_found_is_fine_and_no_scout_is_not(self):
        self.assertEqual(self.check("", scout={"recommended": [], "recommended_plugins": []})[0], 0)
        r = subprocess.run([sys.executable, SCRIPT, "/nowhere/skills.md"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("scout", r.stdout)
        self.assertNotIn("Traceback", self.check("", scout=[])[1])
        self.assertEqual(self.check("", scout={})[0], 1, "an empty report is no report")

    def test_a_new_row_never_joins_the_last_one(self):
        sys.path.insert(0, os.path.dirname(SCRIPT))
        import equipped
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "skills.md")
            with open(path, "w") as f:
                f.write(HEAD + "| a/b | declined by the user | | |")
            equipped.start_table(path, [("c/d", False)])
            self.assertEqual(set(equipped.rows(path)), {"a/b", "c/d"})


if __name__ == "__main__":
    unittest.main()
