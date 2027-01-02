"""The instructions: short at the start, one file for each step, and nothing that points nowhere."""
import os
import re
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "skills", "rda"))


def text(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8") as f:
        return f.read()


class Steps(unittest.TestCase):
    def test_what_is_read_at_the_start_stays_short(self):
        self.assertLess(len(text("SKILL.md").split()), 1400, "move it into the step where it is needed")
        for name in os.listdir(os.path.join(ROOT, "steps")):
            self.assertLess(len(text("steps", name).split()), 1000, name)

    def test_every_step_is_listed_and_leads_to_the_next(self):
        names = sorted(os.listdir(os.path.join(ROOT, "steps")), key=lambda n: int(n.split("-")[0]))
        for name, following in zip(names, names[1:] + [None]):
            self.assertIn("steps/" + name, text("SKILL.md"))
            self.assertIn("**Done when**", text("steps", name))
            if following:
                self.assertIn("steps/" + following, text("steps", name))

    def test_every_file_and_script_it_names_exists(self):
        places = ["SKILL.md"] + [os.path.join(d, n) for d in ("steps", "references") for n in os.listdir(os.path.join(ROOT, d))]
        for place in places:
            for path in re.findall(r"`((?:steps|references|scripts)/[\w.-]+\.\w+)", text(place)) + re.findall(r"(?:python3|node) (scripts/[\w.-]+)", text(place)):
                if path not in ("scripts/seed.py", "scripts/moves.py"):  # antialgorithm's own
                    self.assertTrue(os.path.exists(os.path.join(ROOT, path)), "%s names %s" % (place, path))

    def test_the_glass_guide_comes_with_its_picture(self):
        self.assertIn("../assets/glass.png", text("references", "glass.md"))
        for name in ("glass.png", "glass.html"):
            self.assertTrue(os.path.getsize(os.path.join(ROOT, "assets", name)))
        for place in (("references", "senior-review.md"), ("references", "anti-slop.md")):
            self.assertIn("references/glass.md", text(*place))

    def test_the_designer_sees_and_never_reads_code(self):
        step = text("steps", "3-choose.md")
        self.assertIn("Playwright browser", step)
        self.assertIn("never sees code", step)


if __name__ == "__main__":
    unittest.main()
