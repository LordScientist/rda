"""reviewed.py: somebody who didn't make it has to look at it, and be answered."""
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(__file__), "..", "skills", "rda", "scripts", "reviewed.py")


def review(who="design specialist, agent a1", verdict="fix first", picture="shot.png", points=3, answer="Answer: fixed, the title is now 20 pixels larger", final=False):
    return "# Review\nReviewer: %s\n%sLooked at: %s\nVerdict: %s\n" % (who, "Round: final\n" if final else "", picture, verdict) + "".join("- point %d about the first screen. %s\n" % (i, answer) for i in range(points))


GOOD = {"1-design.md": review(), "1-motion.md": review("motion specialist, agent b2"), "2-final.md": review("final auditor, agent c3", "ship", points=0, final=True)}


class Reviewed(unittest.TestCase):
    def check(self, files):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "reviews"))
            with open(os.path.join(d, "reviews", "shot.png"), "wb") as f:
                f.write(b"\x89PNG" + b"1" * 6000)
            for name, text in files.items():
                with open(os.path.join(d, "reviews", name), "w", errors="surrogateescape") as f:
                    f.write(text)
            r = subprocess.run([sys.executable, SCRIPT, os.path.join(d, "reviews")], capture_output=True, text=True)
            return r.returncode, r.stdout + r.stderr

    def test_two_specialists_answered_and_a_final_yes(self):
        code, out = self.check(GOOD)
        self.assertEqual(code, 0, out)

    def test_nobody_was_sent(self):
        code, out = self.check({})
        self.assertEqual(code, 1)
        self.assertIn("subagent", out)

    def test_marking_your_own_work_does_not_count(self):
        for who in ("me", "self", "the same agent that built it", "lead agent", ""):
            self.assertEqual(self.check({**GOOD, "1-motion.md": review(who)})[0], 1, who)

    def test_one_reviewer_under_two_names_is_one(self):
        self.assertEqual(self.check({"1-design.md": review("design, agent a1"), "1-motion.md": review("motion, agent a1"), "2-final.md": GOOD["2-final.md"]})[0], 1)

    def test_every_point_needs_an_answer(self):
        code, out = self.check({**GOOD, "1-design.md": review(answer="")})
        self.assertEqual(code, 1)
        self.assertIn("1-design.md", out)

    def test_a_review_without_pictures_or_with_nothing_to_say(self):
        self.assertEqual(self.check({**GOOD, "1-design.md": review(picture="none.png")})[0], 1)
        self.assertEqual(self.check({**GOOD, "1-design.md": review(points=0)})[0], 1)
        self.assertEqual(self.check({**GOOD, "1-design.md": review(points=2)})[0], 0, "two real points are a review")

    def test_file_names_do_not_decide_which_review_is_last(self):
        code, out = self.check({"design.md": GOOD["1-design.md"], "motion.md": GOOD["1-motion.md"], "final.md": GOOD["2-final.md"]})
        self.assertEqual(code, 0, out)

    def test_ordinary_ways_of_writing_a_review_are_understood(self):
        bold = GOOD["1-design.md"].replace("Reviewer:", "**Reviewer:**").replace("Verdict:", "**Verdict:**")
        good_part = GOOD["1-motion.md"].replace("- point 0", "## Good: keep these\n- the opening is calm\n\n## Needs fixing\n- point 0")
        wrapped = GOOD["1-design.md"].replace(" Answer: fixed, the title", "\n  Answer: fixed, the title")
        for files in ({"1-design.md": bold}, {"1-motion.md": good_part}, {"1-design.md": wrapped}, {"1-design.md": review("lead typographer, agent x1")},
                      {"1-design.md": review("design, agent id: x1"), "1-motion.md": review("motion, agent id: x2"), "2-final.md": review("final, agent id: x3", "ship", points=0, final=True)}):
            code, out = self.check({**GOOD, **files})
            self.assertEqual(code, 0, out)

    def test_the_final_word(self):
        final = GOOD["2-final.md"] + "\n## Rules\n- Yes, every fixed item is really fixed\n"
        self.assertEqual(self.check({**GOOD, "2-final.md": final})[0], 0, "a final yes needs no answers")
        self.assertEqual(self.check({**GOOD, "3-final.md": review("another auditor, agent d4", "drop", final=True)})[0], 1, "another final says no")

    def test_ids_are_found_in_a_sentence(self):
        who = {n: review("a new agent with id %s" % i, v, final=f, points=p) for n, i, v, f, p in (("a.md", "x1", "fix first", False, 3), ("b.md", "x1", "fix first", False, 3), ("c.md", "x2", "ship", True, 0))}
        self.assertEqual(self.check(who)[0], 1, "two of them are one agent")

    def test_odd_bytes_do_not_crash_it(self):
        self.assertNotIn("Traceback", self.check({**GOOD, "1-design.md": review() + "caf\udce9\n"})[1])

    def test_nobody_has_said_yes_yet(self):
        code, out = self.check({k: v for k, v in GOOD.items() if k != "2-final.md"})
        self.assertEqual(code, 1)
        self.assertIn("ship", out)


if __name__ == "__main__":
    unittest.main()
