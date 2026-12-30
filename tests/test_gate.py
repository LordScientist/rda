"""gate.py and pair.mjs: one door in, one door out."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "skills", "rda", "scripts"))


class Gate(unittest.TestCase):
    def test_both_doors_are_closed_on_an_empty_project_and_say_why(self):
        with tempfile.TemporaryDirectory() as d:
            for door, words in (("start", ("research.md", "scout")), ("finish", ("research.md", "scout", "subagent"))):
                r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "gate.py"), door, "--dir", d], capture_output=True, text=True)
                self.assertEqual(r.returncode, 1)
                self.assertIn("CLOSED", r.stdout)
                for w in words:
                    self.assertIn(w, r.stdout)

    def test_what_the_user_let_go_is_said_out_loud(self):
        with tempfile.TemporaryDirectory() as d:
            def gate(text):
                with open(os.path.join(d, "waived.md"), "w") as f:
                    f.write(text)
                r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "gate.py"), "start", "--dir", d], capture_output=True, text=True)
                return r.returncode, r.stdout
            self.assertEqual(gate("- sources: five sites refuse this country\n- tools: skills.sh is down\n")[0], 1, "the user's own words are needed")
            code, out = gate('- core find-skills: no npx here. User: "ok"\n- core apple-design: no npx here. User: "ok"\n- core impeccable: no npx here. User: "ok"\n- core frontend-design: no npx here. User: "ok"\n- core playwright: no npx here. User: "ok"\n- core spacex: no npx here. User: "ok"\n- core meta: no npx here. User: "ok"\n- target: they asked me to pick. User: "you choose"\n- sources: five sites refuse this country. User: "fine, go on without them"\n- tools: skills.sh is down. User: "skip it"\n')
            self.assertEqual(code, 0, out)
            self.assertIn("OPEN, but the user let go of: core find-skills, core apple-design, core impeccable, core frontend-design, core playwright, core spacex, core meta, target, sources, tools", out)
            self.assertEqual(gate("- core find-skills: no npx here. User: 'ok'\n- core apple-design: no npx here. User: 'ok'\n- core impeccable: no npx here. User: 'ok'\n- core frontend-design: no npx here. User: 'ok'\n- core playwright: no npx here. User: 'ok'\n- core spacex: no npx here. User: 'ok'\n- core meta: no npx here. User: 'ok'\n- target: mine to pick. User: 'you choose'\n- **sources**: five refuse. User: 'go on'\n- **tools**: down. User: 'skip it'\n")[0], 0)
            self.assertIn("can't be read", gate("- sources are hard to open\n")[1])
            self.assertIn('User: "', gate("")[1], "a closed gate shows how to record it")

    def test_letting_go_of_some_sources_does_not_let_go_of_using_the_rest(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "waived.md"), "w") as f:
                f.write("".join('- %s: cannot. User: "fine"\n' % n for n in ("core find-skills", "core apple-design", "core impeccable", "core frontend-design", "core playwright", "core spacex", "core meta", "target", "sources", "tools", "reviewers")))
            r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "gate.py"), "finish", "--dir", d], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)
            self.assertIn("GATE CLOSED: inspired", r.stdout)

    def test_the_user_picks_the_target_from_pictures(self):
        with tempfile.TemporaryDirectory() as d:
            def gate(text):
                with open(os.path.join(d, "target.md"), "w") as f:
                    f.write(text)
                return subprocess.run([sys.executable, os.path.join(SCRIPTS, "gate.py"), "start", "--dir", d], capture_output=True, text=True).stdout
            closed = "sources, target"
            self.assertIn(closed, gate(""))
            line = '- target: https://example.com, for its light. User: "%s"\n'
            self.assertIn(closed, gate(line % "number three, the igloo"), "no wall was shown")
            with open(os.path.join(d, "wall.png"), "wb") as f:
                f.write(b"\x89PNG" + b"1" * 6000)
            wall = "- wall: wall.png\n"
            self.assertIn(closed, gate(wall + line % "number three, the igloo"), "what they already have wasn't looked at")
            wall += "- have: nothing yet\n"
            for early in ("surprise me", "Continue.", "go on"):
                self.assertIn(closed, gate(wall + line % early), early)
            self.assertIn(closed, gate(wall + "- target: I liked the igloo best\n"), "the user's words are needed")
            for early in ("you choose", "whatever you think"):
                self.assertIn(closed, gate(wall + line % early), early)
            self.assertNotIn(closed, gate(wall + line % "number three, the igloo"))
            self.assertNotIn(closed, gate("- have: nothing yet\n- wall: they brought it\n" + line % "I want it like this one"), "their own target needs no wall")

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
        for name, word in (("looked", "| Part of our page | Picture |"), ("reviewed", "Round: final"), ("equipped", "declined by the user"), ("gate", "waived.md"), ("study", "--feeling")):
            r = subprocess.run([sys.executable, os.path.join(SCRIPTS, name + ".py"), "--help"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, name)
            self.assertIn(word, r.stdout, name)

    def test_the_instructions_are_well_formed(self):
        with open(os.path.join(SCRIPTS, "..", "SKILL.md"), encoding="utf-8") as f:
            fences = [line.rstrip("\n") for line in f if line.startswith("```")]
        self.assertEqual(len(fences) % 2, 0)
        self.assertEqual(set(fences[1::2]), {"```"}, "a closing fence stands alone")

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
