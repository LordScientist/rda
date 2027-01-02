"""gate.py and pair.mjs: one door in, one door out."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "skills", "rda", "scripts"))

CORE = "".join('- core %s: no npx here. User: "ok"\n' % n for n in ("find-skills", "emil-design-eng", "apple-design", "impeccable", "frontend-design", "antialgorithm", "playwright"))


class Gate(unittest.TestCase):
    def gate(self, d, door, **files):
        for name, text in files.items():
            with open(os.path.join(d, name + ".md"), "w") as f:
                f.write(text)
        r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "gate.py"), door, "--dir", d], capture_output=True, text=True)
        self.assertNotIn("Traceback", r.stderr)
        return r.returncode, r.stdout

    def closed(self, out):
        m = re.search(r"GATE CLOSED: (.*)\.", out)
        return m.group(1).split(", ") if m else []

    def test_every_door_is_closed_on_an_empty_project_and_says_why(self):
        for door, words in (("start", ("No round for the feel", "scout")), ("build", ("four ways",)), ("finish", ("No round for the feel", "scout", "subagent"))):
            with tempfile.TemporaryDirectory() as d:
                code, out = self.gate(d, door)
                self.assertEqual(code, 1)
                self.assertIn("CLOSED", out)
                for w in words:
                    self.assertIn(w, out)

    def test_what_the_user_let_go_is_said_out_loud(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self.gate(d, "start", waived="- rounds: no gallery opens\n- tools: skills.sh is down\n")[0], 1, "the user's own words are needed")
            waived = CORE + "".join('- %s: cannot. User: "fine"\n' % n for n in ("rounds", "target", "system", "font", "tools"))
            code, out = self.gate(d, "start", waived=waived)
            self.assertEqual(code, 0, out)
            self.assertIn("OPEN, but the user let go of: core find-skills, core emil-design-eng, core apple-design, core impeccable, core frontend-design, core antialgorithm, core playwright, rounds, target, system, font, tools", out)
            self.assertEqual(self.gate(d, "start", waived=waived.replace('"', "'").replace("- rounds", "- **rounds**"))[0], 0)
            self.assertIn("can't be read", self.gate(d, "start", waived="- rounds are hard\n")[1])
            self.assertIn('User: "', self.gate(d, "start", waived="")[1], "a closed gate shows how to record it")

    def test_letting_go_of_the_rounds_does_not_let_go_of_using_what_was_found(self):
        with tempfile.TemporaryDirectory() as d:
            waived = CORE + "".join('- %s: cannot. User: "fine"\n' % n for n in ("rounds", "target", "system", "font", "version", "tools", "reviewers"))
            self.assertEqual(self.closed(self.gate(d, "finish", waived=waived)[1])[0], "inspired")

    def test_the_user_chooses_in_their_own_words(self):
        with tempfile.TemporaryDirectory() as d:
            have, line = "- have: nothing yet\n", '- target: https://example.com, for its light. User: "%s"\n'
            asks = lambda text, name: name in self.closed(self.gate(d, "start", target=text)[1])
            self.assertTrue(asks("", "target"))
            self.assertTrue(asks(line % "number three, the igloo", "target"), "what they already have wasn't looked at")
            self.assertTrue(asks(have + "- target: I liked the igloo best\n", "target"), "the user's words are needed")
            for early in ("surprise me", "Continue.", "go on", "you choose", "whatever you think"):
                self.assertTrue(asks(have + line % early, "target"), early)
            self.assertFalse(asks(have + line % "number three, the igloo", "target"))
            self.assertTrue(asks(have, "system"))
            self.assertTrue(asks('- system: Carbon. User: "continue"\n', "system"))
            self.assertFalse(asks('- system: Carbon, for its tables. User: "the blue one"\n', "system"))
            self.assertFalse(asks('- system: Carbon, for its tables. User: "you choose"\n', "system"), "after seeing them, leaving it to you is an answer")
            self.assertFalse(asks('- font: comes with the system. User: "keep it"\n', "font"))

    def test_nothing_past_the_first_screen_before_they_choose_a_version(self):
        with tempfile.TemporaryDirectory() as d:
            for i in range(4):
                with open(os.path.join(d, "%d.png" % i), "wb") as f:
                    f.write(b"\x89PNG" + bytes([i]) * 6000)
            row, pick = '| version | our page | 0.png, 1.png, 2.png, 3.png | "two" |\n', '- version: 2, with the type of 4. User: "two, but the letters of four"\n'
            self.assertEqual(self.gate(d, "build", rounds=row, target="")[0], 1, "shown, not chosen")
            self.assertEqual(self.gate(d, "build", rounds="", target=pick)[0], 1, "chosen, not shown")
            self.assertEqual(self.gate(d, "build", rounds=row, target=pick)[0], 0)

    def test_where_says_what_was_chosen_and_what_comes_next(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertIn("steps/1-understand.md", self.gate(d, "where")[1])
            self.assertIn("connect the Playwright browser first", self.gate(d, "where", brief="a portfolio")[1], "the designer has to see before anything is chosen")
            code, out = self.gate(d, "where", skills="", target='- target: https://example.com, its light. User: "number two"\n', rounds='| feel | Awwwards | a.png | "number two" |\n',
                                  times="1000\tstudy.py\n")
            self.assertEqual(code, 0)
            for want in ("number two", "steps/3-choose.md, the design system", "Awwwards"):
                self.assertIn(want, out)
            with open(os.path.join(d, "times.tsv"), "w") as f:
                f.write("1000\tstudy.py\n1120\tsystems.py\n8320\tgate.py start\n")
            out = self.gate(d, "where")[1]
            self.assertIn("2 h 00 min between systems.py and gate.py start", out)
            self.assertEqual(self.gate(os.path.join(d, "nothing"), "where")[0], 0)

    def test_launch_day(self):
        facts = "- who: Ama, ama@bread.com\n- visitors: Ghana\n- collects: email, to answer, 12 months\n- sells: nothing\n- children: no\n"
        yes = '- policies: /privacy. User: "I read it, it\'s right"\n- live: https://bread.com. User: "yes, put it online"\n'
        with tempfile.TemporaryDirectory() as d:
            def site(*fails, old=False):
                path = os.path.join(d, "launch.json")
                with open(path, "w") as f:
                    json.dump({"address": "https://bread.com", "pages": ["/"], "found": [{"level": level, "check": c, "text": "x"} for level, c in fails]}, f)
                if old:
                    os.utime(path, (1, 1))
            closed = lambda **files: self.closed(self.gate(d, "launch", **files)[1])
            self.assertEqual(closed(), ["facts", "measured", "policies", "live"])
            site(("WARN", "being found"))
            self.assertEqual(self.gate(d, "launch", launch=facts + yes)[0], 0, "no other gate is needed")
            self.assertEqual(closed(launch=facts.replace("Ghana", "[country]") + yes), ["facts"])
            self.assertEqual(closed(launch=facts + yes.replace("yes, put it online", "continue")), ["live"])
            site(old=True)
            self.assertEqual(closed(launch=facts + yes), ["measured"])
            site(("FAIL", "being found"))
            self.assertEqual(closed(), ["measured"])
            self.assertEqual(self.gate(d, "launch", waived='- measured: later. User: "launch without it"\n')[0], 0)
            no = '- policies: none. User: "just the check"\n- live: https://bread.com. User: "yes"\n'
            site(("FAIL", "policies"))
            self.assertEqual(self.gate(d, "launch", launch=no, waived="")[0], 0, "policies are optional")
            site(("FAIL", "being found"))
            self.assertEqual(closed(launch=no), ["measured"])
            self.gate(d, "launch", launch=facts + yes, waived='- measured: later. User: "launch without it"\n')
            site(("FAIL", "secrets"))
            self.assertEqual(closed(), ["secrets"], "a public key is never let go of")
            self.assertEqual(closed(waived='- secrets: fine. User: "ok"\n- live: fine. User: "ok"\n', launch=facts), ["secrets", "policies", "live"])

    def test_the_result_is_a_blend_and_not_their_old_site_again(self):
        with tempfile.TemporaryDirectory() as d:
            def gate(have, report=None):
                with open(os.path.join(d, "target.md"), "w") as f:
                    f.write("- have: %s\n- target: https://ref.example, for its light. User: \"that one\"\n" % have)
                if report is not None:
                    with open(os.path.join(d, "same.json"), "w") as f:
                        json.dump(report, f)
                return subprocess.run([sys.executable, os.path.join(SCRIPTS, "gate.py"), "finish", "--dir", d], capture_output=True, text=True).stdout.split("GATE CLOSED:")[1].split(".")[0]
            old, ref = {"url": "https://old.example/", "close": False}, {"url": "https://ref.example", "close": False}
            self.assertIn("blend", gate("https://old.example, a dark page with a hat"), "never compared")
            self.assertIn("blend", gate("https://old.example", {"sources": [ref]}), "their own site was left out")
            self.assertIn("blend", gate("https://old.example", {"sources": [old]}), "the target was left out")
            self.assertIn("blend", gate("https://old.example", {"sources": [{**old, "close": True}, ref]}))
            self.assertNotIn("blend", gate("https://old.example", {"sources": [old, ref]}))
            self.assertNotIn("blend", gate("https://old.example", {"sources": [{**old, "own": True}, ref]}))
            self.assertIn("blend", gate("https://old.example", {"sources": [old, {**ref, "own": True}]}), "the target passed off as their own site")
            self.assertNotIn("blend", gate("nothing yet", {"sources": [ref]}))
            self.assertIn("blend", gate("nothing yet", ["odd"]), "a broken report is not a pass")
            www = [{**old, "url": "HTTPS://www.Old.example"}, ref]
            self.assertNotIn("blend", gate("http://old.example/", {"sources": www}), "one address, written two ways")
            self.assertIn("blend", gate("old.example, a dark page", {"sources": [ref]}), "an address without https is an address")
            self.assertIn("blend", gate("./old/index.html", {"sources": [ref]}), "so is a page on this computer")
            for text in ("a leaflet, no site", "portfolio.fig from their designer", "a Next.js starter"):
                self.assertNotIn("blend", gate(text, {"sources": [ref]}), text)
            for text in ("old.example: a dark page", "Their site (old.example), dark", "it is old.example", "localhost:3000"):
                self.assertIn("blend", gate(text, {"sources": [ref]}), text)

    def test_help_shows_the_whole_format(self):
        for name, word in (("looked", "| Part of our page | Picture |"), ("reviewed", "Round: final"), ("equipped", "declined by the user"), ("gate", "waived.md"), ("study", "--feeling"), ("rounds", "| For | Where |"), ("systems", "--draw")):
            r = subprocess.run([sys.executable, os.path.join(SCRIPTS, name + ".py"), "--help"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, name)
            self.assertIn(word, r.stdout, name)

    def test_the_instructions_are_well_formed(self):
        steps = os.path.join(SCRIPTS, "..", "steps")
        for path in [os.path.join(SCRIPTS, "..", "SKILL.md")] + [os.path.join(steps, n) for n in os.listdir(steps)]:
            with open(path, encoding="utf-8") as f:
                fences = [line.rstrip("\n") for line in f if line.startswith("```")]
            self.assertEqual(len(fences) % 2, 0, path)
            self.assertLessEqual(set(fences[1::2]), {"```"}, "a closing fence stands alone: " + path)

    def test_a_missing_folder_name_is_not_a_crash(self):
        r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "gate.py"), "start", "--dir"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertNotIn("Traceback", r.stderr)

    @unittest.skipUnless(shutil.which("node"), "needs Node")
    def test_pair_puts_the_picture_and_the_page_side_by_side(self):
        with tempfile.TemporaryDirectory() as d:
            page, out = os.path.join(d, "p.html"), os.path.join(d, "pairs", "a-1.png")
            with open(page, "w") as f:
                f.write("<!doctype html><title>x</title><body style='margin:0;background:#224466'><h1 style='font-size:90px'>Ours</h1>")
            ref = os.path.abspath(os.path.join(SCRIPTS, "..", "..", "..", ".claude-plugin", "icon.png"))
            r = subprocess.run(["node", os.path.join(SCRIPTS, "pair.mjs"), ref, page, "--out", out], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertGreater(os.path.getsize(out), 3000)
            self.assertEqual(subprocess.run(["node", os.path.join(SCRIPTS, "pair.mjs"), "none.png", page], capture_output=True, cwd=d).returncode, 2)
            self.assertEqual(subprocess.run(["node", os.path.join(SCRIPTS, "pair.mjs"), ref, "none.png"], capture_output=True, cwd=d).returncode, 2)


if __name__ == "__main__":
    unittest.main()
