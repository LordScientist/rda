"""rounds.py: the user chooses from pictures, in as many rounds as it takes."""
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(__file__), "..", "skills", "rda", "scripts", "rounds.py")
HEAD = "| For | Where | Pictures | User said |\n|---|---|---|---|\n"
FEEL = '| feel | Awwwards | a.png, b.png, c.png | "number 2" |\n'
SYSTEM = '| system | Linear, Stripe | d.png, e.png | "Linear" |\n'
FONT = '| font | specimen | f.png | "the third" |\n'
VERSION = '| version | our page | g.png, h.png, i.png, j.png | "two" |\n'


class Rounds(unittest.TestCase):
    def run_(self, table, *kinds, target="", pictures="abcdefghij", small="", why=None):
        with tempfile.TemporaryDirectory() as d:
            for i, name in enumerate(pictures):
                with open(os.path.join(d, name + ".png"), "wb") as f:
                    f.write(b"\x89PNG" + bytes([i]) * (10 if name in small else 6000))
            for name, text in (("rounds.md", table), ("target.md", target), ("designer.md", "".join("- %s.png: the page holds its breath, then light | borrow: silence | https://x.com\n" % n for n in "abcdefghij") if why is None else why)):
                with open(os.path.join(d, name), "w") as f:
                    f.write(text)
            r = subprocess.run([sys.executable, SCRIPT, d, *kinds], capture_output=True, text=True)
            self.assertNotIn("Traceback", r.stderr)
            return r.returncode, r.stdout

    def test_one_round_each_is_enough_when_the_first_lands(self):
        self.assertEqual(self.run_(HEAD + FEEL + SYSTEM + FONT), (0, "ROUNDS: feel from Awwwards; system from Linear, Stripe; font from specimen.\n"))

    def test_more_rounds_are_welcome_but_need_new_pictures(self):
        no = '| feel | Mobbin | %s | "too plain" |\n'
        self.assertEqual(self.run_(HEAD + no % "g.png, h.png, i.png" + FEEL + SYSTEM + FONT)[0], 0)
        code, out = self.run_(HEAD + no % "a.png, b.png, c.png" + FEEL + SYSTEM + FONT)
        self.assertEqual(code, 1, "the same pictures shown twice are one round")
        self.assertIn("Awwwards", out)

    def test_each_choice_is_asked_for_by_name(self):
        for left_out, name in ((SYSTEM + FONT, "feel"), (FEEL + FONT, "system"), (FEEL + SYSTEM, "font")):
            code, out = self.run_(HEAD + left_out)
            self.assertEqual(code, 1)
            self.assertIn("No round for the %s" % name, out)

    def test_pictures_must_exist_and_the_user_must_have_answered(self):
        self.assertEqual(self.run_(HEAD + FEEL + SYSTEM + FONT, pictures="abdef")[0], 1)
        self.assertEqual(self.run_(HEAD + FEEL + SYSTEM + FONT, small="c")[0], 1)
        self.assertIn("what they said", self.run_(HEAD + FEEL.replace('"number 2"', "") + SYSTEM + FONT)[1])
        self.assertIn("what they said", self.run_(HEAD + FEEL.replace('"number 2"', '""') + SYSTEM + FONT)[1])

    def test_what_they_brought_themselves_needs_no_round(self):
        self.assertEqual(self.run_(HEAD + SYSTEM + FONT, target="- wall: they brought it\n")[0], 0)
        self.assertEqual(self.run_(HEAD + FEEL + SYSTEM, target='- font: comes with the system. User: "keep it"\n')[0], 0)
        self.assertEqual(self.run_(HEAD + FEEL + FONT, target='- system: they already use Carbon. User: "stay with it"\n')[0], 0)

    def test_one_picture_is_enough_for_what_they_found_themselves(self):
        own = '| feel | found by the user | g.png | "this one, I found it" |\n'
        self.assertEqual(self.run_(HEAD + FEEL.replace('"number 2"', '"let me look"') + own + SYSTEM + FONT)[0], 0)
        self.assertEqual(self.run_(HEAD + own.replace("g.png", "gone.png") + SYSTEM + FONT)[0], 1)

    def test_a_part_is_optional_and_needs_one_sheet(self):
        part = '| part | card: spacex, meta | %s | "meta" |\n'
        self.assertEqual(self.run_(HEAD + FEEL + SYSTEM + FONT + part % "h.png")[0], 0)

    def test_the_feel_is_chosen_with_a_designers_eyes(self):
        good = "- a.png: the page holds its breath, then light\n- b.png: one loud word and then nothing\n"
        code, out = self.run_(HEAD + FEEL + SYSTEM + FONT, why=good)
        self.assertEqual(code, 1)
        self.assertIn("c.png", out, "every picture needs its reason")
        code, out = self.run_(HEAD + FEEL + SYSTEM + FONT, why=good + "- c.png: a clean layout with smooth GSAP movement\n")
        self.assertEqual(code, 1)
        self.assertIn("GSAP", out)
        self.assertEqual(self.run_(HEAD + FEEL + SYSTEM + FONT, why=good + "- c.png: it feels like walking into a dark room | borrow: the hero component | https://css.com\n")[0], 0, "only the reason is judged")

    def test_four_versions_before_the_rest_is_built(self):
        self.assertEqual(self.run_(HEAD + VERSION, "version")[0], 0, "only the versions are looked at here")
        self.assertEqual(self.run_(HEAD + VERSION.replace(", j.png", ""), "version")[0], 1)
        self.assertEqual(self.run_(HEAD + FEEL, "version")[0], 1)

    def test_an_empty_project_and_a_wrong_call(self):
        self.assertEqual(self.run_("")[0], 1)
        self.assertEqual(self.run_("", "feel")[0], 1)


if __name__ == "__main__":
    unittest.main()
