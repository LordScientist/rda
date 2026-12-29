"""looked.py: no takes or boards until somebody has really looked. Run with: python3 -m unittest discover tests"""
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(__file__), "..", "skills", "rda", "scripts", "looked.py")

ROWS = {
    "Pinterest": "| Pinterest | portfolio hero object | opened | {p}/pin.png | hand holding a folder: one gesture, one light |",
    "Behance": "| Behance | cinematic portfolio | opened | {p}/be.png | name set small over a dark room |",
    "Awwwards": "| Awwwards | portfolio winners | opened | {p}/aw.png | cards orbit in the dark |",
    "Figma Community": "| Figma Community | portfolio website | opened | {p}/fi.png | mostly templates, smiling cut-outs, nothing kept |",
    "Cosmos": "| Cosmos | hand holding object | opened | {p}/co.png | a black egg balanced on grey fingertips |",
    **{n: "| %s | portfolio | opened | {p}/%s.png | a picture of its own, number %d here |" % (n, n.split()[0 if n == "Minimal Gallery" else -1].lower(), i) for i, n in enumerate(("Framer Gallery", "CSS Design Awards", "Httpster", "Minimal Gallery", "Recent", "The FWA", "One Page Love", "Refero", "Designspiration"))},
    **{"Inside %d" % i: "| Inside: site %d | the whole site | opened | {p}/in%d.png | scrolled to the end, room %d of the story |" % (i, i, i) for i in range(8)},
    "Mobbin": "| Mobbin | web portfolio | refused: needs an account, asked the user | | |",
    "Dribbble": "| Dribbble | portfolio hero | refused: blank page twice, five minutes apart | | |",
}
HEAD = "# Research\n## Where I looked\n| Source | Searched for | Result | Picture | What I saw |\n|---|---|---|---|---|\n"


PICTURES = ("pin.png", "be.png", "aw.png", "fi.png", "co.png", "gallery.png", "awards.png", "httpster.png", "minimal.png", "recent.png", "fwa.png", "love.png", "refero.png", "designspiration.png", *("in%d.png" % i for i in range(8)))
NOTE = "# Portfolios\n## What pulls people in\n- a (Pinterest)\n## How it's made\n- b (Behance)\n## Seen everywhere\n- c (Figma Community)\n## Worth borrowing\n- d (Awwwards)\n"


class Looked(unittest.TestCase):
    def check(self, rows, pictures=PICTURES, *more, text=None, note=NOTE):
        with tempfile.TemporaryDirectory() as d:
            for i, name in enumerate(pictures):
                with open(os.path.join(d, name), "wb") as f:
                    f.write(b"\x89PNG" + bytes([i]) * 6000)
            with open(os.path.join(d, "research.md"), "w") as f:
                f.write(text if text is not None else HEAD + "\n".join(rows).format(p=".") + "\n")
            if note:
                with open(os.path.join(d, "learned.md"), "w") as f:
                    f.write(note)
            r = subprocess.run([sys.executable, SCRIPT, os.path.join(d, "research.md"), *more], capture_output=True, text=True)
            return r.returncode, r.stdout + r.stderr

    def test_real_looking_passes(self):
        code, out = self.check(ROWS.values())
        self.assertEqual(code, 0, out)

    def test_a_site_nobody_mentions_is_named(self):
        code, out = self.check([v for k, v in ROWS.items() if k not in ("Pinterest", "Mobbin")])
        self.assertEqual(code, 1)
        self.assertIn("Pinterest", out)
        self.assertIn("Mobbin", out)

    def test_too_few_sites_really_opened(self):
        rows = [ROWS["Pinterest"], ROWS["Mobbin"], ROWS["Dribbble"]] + ["| %s | x | refused: did not load after two tries | | |" % s for s in ("Behance", "Awwwards", "Figma Community", "Cosmos")]
        code, out = self.check(rows)
        self.assertEqual(code, 1)
        self.assertIn("1 of at least 12", out)

    def test_opened_without_a_picture_does_not_count(self):
        code, out = self.check(ROWS.values(), tuple(p for p in PICTURES if p != "fi.png"))
        self.assertEqual(code, 1)
        self.assertIn("fi.png", out)

    def test_the_same_picture_twice_is_one_picture(self):
        code, out = self.check([r.replace("be.png", "pin.png") for r in ROWS.values()])
        self.assertEqual(code, 1)

    def test_lazy_reasons_are_not_reasons(self):
        for why in ("rate limited, says try again later", "HTTP 403", "CAPTCHA wall", "blocked for visitors in China", "asks for a sign-in"):
            rows = [ROWS[k] for k in ROWS if k != "Mobbin"] + ["| Mobbin | - | refused: %s | | |" % why]
            self.assertEqual(self.check(rows)[0], 0, why)
        for why in ("not needed, closed it early", "not needed", "slow connection", "enough references already", "skipped", ""):
            rows = [ROWS[k] for k in ROWS if k != "Mobbin"] + ["| Mobbin | - | refused: %s | | |" % why]
            code, out = self.check(rows)
            self.assertEqual(code, 1, why)
            self.assertIn("Mobbin", out)

    def test_opened_but_nothing_seen(self):
        code, out = self.check([r.replace("hand holding a folder: one gesture, one light", "nice") for r in ROWS.values()])
        self.assertEqual(code, 1)
        self.assertIn("Pinterest", out)

    def test_looking_without_writing_down_what_was_learned(self):
        for note in (None, "# Portfolios\nThey were all lovely.\n", NOTE + "- word\n" * 900):
            code, out = self.check(ROWS.values(), note=note)
            self.assertEqual(code, 1)
            self.assertIn("learned.md", out)

    def test_other_tables_in_the_file_are_left_alone(self):
        text = "# Research\n## Teardowns\n| Reference | Type | Grid |\n|---|---|---|\n| Studio A | serif | 12 columns |\n\n" + HEAD.split("\n", 1)[1] + "\n".join(ROWS.values()).format(p=".") + "\n\n| Studio B | sans | none |\n"
        code, out = self.check([], text=text)
        self.assertEqual(code, 0, out)

    def test_a_site_that_refuses_to_be_gone_through_is_replaced(self):
        rows = [v for k, v in ROWS.items() if k != "Inside 7"] + ["| Inside: closed site | the whole site | refused: HTTP 403 | | |"]
        code, out = self.check(rows)
        self.assertEqual(code, 1)
        self.assertIn("another", out)
        self.assertEqual(self.check(rows + [ROWS["Inside 7"]])[0], 0, "a replacement beside the refused one is fine")
        gone = [v for k, v in ROWS.items() if k not in ("The FWA", "Inside 7")] + ["| The FWA | x | refused: HTTP 403 | | |", "| Inside: the best of The FWA | x | refused: HTTP 403 | | |"]
        self.assertEqual(self.check(gone)[0], 0, "nothing to go inside when the gallery itself refuses")

    def test_says_which_words_it_reads(self):
        code, out = self.check([v.replace("| opened | {p}/be.png", "| visited | {p}/be.png") for v in ROWS.values()])
        self.assertEqual(code, 1)
        self.assertIn('"opened" or "refused', out)

    def test_no_source_is_left_out(self):
        code, out = self.check([v for k, v in ROWS.items() if k not in ("Refero", "The FWA")])
        self.assertEqual(code, 1)
        self.assertIn("Refero", out)
        self.assertIn("The FWA", out)

    def test_covers_are_not_enough(self):
        code, out = self.check([v for k, v in ROWS.items() if k != "Inside 7"])
        self.assertEqual(code, 1)
        self.assertIn("7 of 8", out)

    def used(self, table, pictures=PICTURES + tuple("side%d.png" % i for i in range(10))):
        with tempfile.TemporaryDirectory() as d:
            for i, name in enumerate(pictures):
                with open(os.path.join(d, name), "wb") as f:
                    f.write(b"\x89PNG" + bytes([i]) * 6000)
            for name, text in (("research.md", HEAD + "\n".join(ROWS.values()).format(p=".") + "\n"), ("learned.md", NOTE), ("inspired.md", table)):
                if text is not None:
                    with open(os.path.join(d, name), "w") as f:
                        f.write(text)
            r = subprocess.run([sys.executable, SCRIPT, os.path.join(d, "research.md"), "--used"], capture_output=True, text=True)
            return r.returncode, r.stdout + r.stderr

    def test_at_the_end_the_work_shows_what_inspired_it(self):
        head = "| Part of our page | Picture | What it gave us | Side by side | Fixed after looking |\n|---|---|---|---|---|\n"
        row = "| part %d | %s | the light falls from the left and stops at the hand | %s, %s | our light was too even, now it falls off |\n"
        good = head + "".join(row % (i, p, "side%d.png" % (2 * i), "side%d.png" % (2 * i + 1)) for i, p in enumerate(PICTURES[:5]))
        self.assertEqual(self.used(good)[0], 0, self.used(good)[1])
        for bad in (None, head, head + "".join(row % (i, "pin.png", "in%d.png" % i, PICTURES[6 + i]) for i in range(5)), head + "".join(row % (i, p, "in1.png", "in2.png") for i, p in enumerate(PICTURES[:5])), good.replace("side0.png", "pin.png"), good.replace("be.png", "nowhere.png"), good.replace("the light falls from the left and stops at the hand", "vibe"),
                    good.replace("side0.png, ", ""), good.replace("side0.png", "none.png"), good.replace("our light was too even, now it falls off", "")):
            self.assertEqual(self.used(bad)[0], 1, bad)

    def test_no_table_or_no_file(self):
        self.assertEqual(self.check([], text="# Research\nI looked at lots of sites.\n")[0], 1)
        r = subprocess.run([sys.executable, SCRIPT, "nowhere.md"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("nowhere.md", r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
