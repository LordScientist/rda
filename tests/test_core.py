"""core.py: a few tools every project starts with. The agent can't argue them away."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "skills", "rda", "scripts"))
SKILLS = ("apple-design", "impeccable", "frontend-design")
IDS = {"apple-design": "emilkowalski/skills/apple-design", "impeccable": "pbakaus/impeccable/impeccable", "frontend-design": "anthropics/skills/frontend-design"}
STUDIES = {"voltagent/awesome-design-md/spacex": "spacex.md", "voltagent/awesome-design-md/meta": "meta.md"}
KIT = ("threejs-fundamentals", "threejs-lighting", "threejs-materials")
MCP = {"mcpServers": {"playwright": {"command": "npx", "args": ["@playwright/mcp@latest"], "env": {"TOKEN": "do-not-print-me"}}}}


class Core(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home, self.project = os.path.join(tmp.name, "home"), os.path.join(tmp.name, "project")
        os.makedirs(os.path.join(self.project, ".rda"))
        os.makedirs(self.home)
        self.table = os.path.join(self.project, ".rda", "skills.md")

    def put(self, path, text):
        path = os.path.join(self.home, path)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
        return path

    def install(self, *names, where=".agents/skills"):
        return {n: self.put("%s/%s/SKILL.md" % (where, n), "---\nname: %s\n---\n" % n) for n in names}

    def picture(self):
        path = os.path.join(self.project, ".rda", "browser.png")
        with open(path, "wb") as f:
            f.write(b"\x89PNG" + b"1" * 6000)
        return path

    def studies(self):
        return {i: self.put(".rda/designs/" + f, "---\nname: study\n---\n" + "x" * 3000) for i, f in STUDIES.items()}

    def rows(self, paths, used="", browser=True, studies=True, extra=()):
        with open(self.table, "w") as f:
            f.write("| Name | Decision | Read | Used for |\n|---|---|---|---|\n")
            for n, p in paths.items():
                f.write("| %s | installed | %s | %s |\n" % (IDS[n], p, used))
            for i, p in (self.studies() if studies else {}).items():
                f.write("| %s | installed | %s | %s |\n" % (i, p, used))
            for i, p in extra:
                f.write("| %s | installed | %s | %s |\n" % (i, p, used))
            f.write("| microsoft/playwright-mcp | installed | %s | %s |\n" % (self.picture() if browser else "", used))

    def run_(self, script="core.py", *args):
        env = {**os.environ, "HOME": self.home, "USERPROFILE": self.home, "APPDATA": self.home}
        r = subprocess.run([sys.executable, os.path.join(SCRIPTS, script), *(args or (".rda/skills.md",))], capture_output=True, text=True, cwd=self.project, env=env)
        return r.returncode, r.stdout + r.stderr

    def test_an_empty_computer_is_told_exactly_what_to_install(self):
        code, out = self.run_()
        self.assertEqual(code, 1)
        for want in ("npx -y skills add emilkowalski/skills --skill apple-design -g", "npx -y skills add pbakaus/impeccable --skill impeccable -g", "npx -y skills add anthropics/skills --skill frontend-design -g",
                     "claude mcp add -s user playwright", "Antigravity", '"@playwright/mcp@latest"'):
            self.assertIn(want, out)
        self.assertIn("warning", out.lower(), "what the security checks say is not hidden")
        self.assertIn("restart", out)
        self.assertNotIn("not yours to drop", out, "one message for each missing tool")
        self.assertFalse([l for l in out.splitlines() if "skills add" in l and ("bypass" in l or "-y" in l.split("skills add")[1])], "no install command overrides the security block")
        self.assertNotIn("-g -y", out, "--yes would also override the installer's security block")
        with open(self.table) as f:
            self.assertIn("| emilkowalski/skills/apple-design |", f.read())

    def test_installed_read_and_connected_passes(self):
        paths = self.install(*SKILLS)
        self.put(".gemini/config/mcp_config.json", json.dumps(MCP))
        self.rows(paths)
        code, out = self.run_()
        self.assertEqual(code, 0, out)

    def test_every_place_an_agent_keeps_them_counts(self):
        for where in (".claude/skills", ".gemini/antigravity/skills", ".claude/plugins/cache/m/p/1.0/skills", ".gemini/config/skills", ".config/Claude/local-agent-mode-sessions/a/b/rpm/plugin_1/skills"):
            self.rows(self.install(*SKILLS, where=where))
            self.assertNotIn("skills add", self.run_()[1], where)
        self.rows(self.install(*SKILLS), browser=False)
        for path, text in ((".claude.json", json.dumps(MCP)), (".cursor/mcp.json", json.dumps(MCP)), (".codex/config.toml", '[mcp_servers.playwright]\ncommand = "npx"\nargs = ["@playwright/mcp@latest"]\n'), (".gemini/settings.json", json.dumps(MCP))):
            full = self.put(path, text)
            code, out = self.run_()
            self.assertEqual(code, 1, "settings alone don't prove the browser works")
            self.assertIn(path, out)
            self.assertIn("take a picture", out)
            self.assertNotIn("claude mcp add", out)
            os.remove(full)

    def test_settings_that_do_not_connect_it_here_are_not_a_connection(self):
        other = {"projects": {"/some/other": MCP, }, "history": ["@playwright/mcp"]}
        off = {"mcpServers": {"playwright": {**MCP["mcpServers"]["playwright"], "disabled": True}}}
        for text in (other, off):
            self.put(".claude.json", json.dumps(text))
            self.assertIn("claude mcp add", self.run_()[1])
        self.put(".claude.json", json.dumps({"projects": {self.project: MCP}}))
        self.assertNotIn("claude mcp add", self.run_()[1])

    def test_the_brand_studies_are_fetched_as_plain_text_and_read(self):
        self.put(".claude.json", json.dumps(MCP))
        self.rows(self.install(*SKILLS), studies=False)
        code, out = self.run_()
        self.assertEqual(code, 1)
        for want in ("curl -fsSL --create-dirs", os.path.join(".rda", "designs", "spacex.md"), "templates/meta.md", "not affiliated"):
            self.assertIn(want, out)
        self.assertNotIn("npx getdesign", out, "its installer reports usage; the text alone is enough")
        self.studies()
        self.assertIn("put that path under Read", self.run_()[1], "there, but nobody opened it")
        self.put(".rda/designs/spacex.md", "404 not found")
        self.assertIn("templates/spacex.md", self.run_()[1], "an error page is not a study")

    def test_3d_work_brings_its_own_tools(self):
        paths = self.install(*SKILLS)
        self.put(".claude.json", json.dumps(MCP))
        self.rows(paths)
        self.assertEqual(self.run_()[0], 0, "a flat project isn't asked for them")
        def scout(**report):
            with open(os.path.join(self.project, ".rda", "scout.json"), "w") as f:
                json.dump(report, f)
        scout(kind="website", brief="a calm shop, no 3D please")
        self.assertEqual(self.run_()[0], 0, "no 3D means no 3D")
        for report in ({"kind": "3d", "brief": "a watch"}, {"kind": "website", "brief": "a portfolio with 3D transitions"}):
            scout(**report)
            self.rows(paths)
            code, out = self.run_()
            self.assertEqual(code, 1, report)
            for name in KIT:
                self.assertIn("--skill " + name, out)
            self.assertIn("3d-design.md", out)
        scout(kind="website", brief="a watch")
        with open(os.path.join(self.project, "package.json"), "w") as f:
            json.dump({"dependencies": {"three": "^0.188.0"}}, f)
        self.assertEqual(self.run_()[0], 1, "three.js in the project is 3D, whatever the brief said")
        ours = os.path.join(SCRIPTS, "..", "references", "3d-design.md")
        kit = self.install(*KIT)
        self.rows(paths, extra=[("cloudai-x/threejs-skills/" + n, p) for n, p in kit.items()] + [("lordscientist/rda/3d-design", ours)])
        code, out = self.run_()
        self.assertEqual(code, 0, out)

    def test_asking_for_3d_directly(self):
        self.assertIn("--skill threejs-lighting", self.run_("core.py", ".rda/skills.md", "--3d")[1])
        self.assertIn("--skill threejs-lighting", self.run_()[1], "and it is remembered")

    def test_a_skill_only_listed_in_a_marketplace_is_not_installed(self):
        self.install(*SKILLS, where=".claude/plugins/marketplaces/m/skills")
        self.assertIn("skills add emilkowalski/skills", self.run_()[1])

    def test_another_skills_instructions_do_not_count(self):
        self.install(*SKILLS)
        wrong = self.put(".agents/skills/rda/SKILL.md", "x")
        self.rows({n: wrong for n in SKILLS})
        self.assertEqual(self.run_()[0], 1)

    def test_never_prints_what_is_in_the_settings(self):
        self.put(".claude.json", json.dumps(MCP))
        self.assertNotIn("do-not-print-me", self.run_()[1])

    def test_installed_but_never_opened_is_not_enough(self):
        self.install(*SKILLS)
        self.put(".claude.json", json.dumps(MCP))
        code, out = self.run_()
        self.assertEqual(code, 1)
        self.assertIn("open", out.lower())

    def test_the_agent_cannot_drop_one(self):
        paths = self.install(*SKILLS)
        self.put(".claude.json", json.dumps(MCP))
        for excuse in ("dropped: this site has no gestures at all", "declined by the user"):
            self.rows(paths)
            with open(self.table) as f:
                text = f.read()
            with open(self.table, "w") as f:
                f.write(text.replace("apple-design | installed |", "apple-design | %s |" % excuse))
            self.assertEqual(self.run_()[0], 1, excuse)

    def test_the_picture_can_be_given_from_the_project_or_from_its_folder(self):
        paths = self.install(*SKILLS)
        full = self.picture()
        for path in (".rda/browser.png", "browser.png", full):
            self.rows(paths)
            with open(self.table) as f:
                text = f.read()
            with open(self.table, "w") as f:
                f.write(text.replace(full, path))
            self.assertEqual(self.run_()[0], 0, path)

    def test_at_the_end_each_one_was_used(self):
        paths = self.install(*SKILLS)
        self.put(".claude.json", json.dumps(MCP))
        self.rows(paths)
        self.assertEqual(self.run_("core.py", ".rda/skills.md", "--final")[0], 1)
        self.rows(paths, "opened the sources and tested the menu")
        self.assertEqual(self.run_("core.py", ".rda/skills.md", "--final")[0], 0)

    def test_the_gate_asks_for_them_first_and_only_the_user_can_let_go(self):
        code, out = self.run_("gate.py", "start")
        self.assertEqual(code, 1)
        self.assertLess(out.index("apple-design"), out.index("research.md"), "the tools come before the sources")
        self.assertIn("GATE CLOSED: core", out)
        with open(os.path.join(self.project, ".rda", "waived.md"), "w") as f:
            f.write("".join('- %s: cannot. User: "go on"\n' % n for n in ("core Playwright", "sources", "tools", "target")))
        code, out = self.run_("gate.py", "start")
        self.assertEqual(code, 1, "letting go of one tool is not letting go of all")
        self.assertIn("apple-design", out)
        self.rows(self.install(*SKILLS), browser=False)
        code, out = self.run_("gate.py", "start")
        self.assertEqual(code, 0, out)
        self.assertIn("core playwright", out)

    def test_broken_or_empty_settings_do_not_crash_it(self):
        for text in ("", "{not json", "\x00"):
            self.put(".gemini/config/mcp_config.json", text)
            self.assertNotIn("Traceback", self.run_()[1])


if __name__ == "__main__":
    unittest.main()
