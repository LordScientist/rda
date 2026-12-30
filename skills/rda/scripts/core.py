#!/usr/bin/env python3
"""The tools every project starts with. They come first, and the agent doesn't get to argue.

Usage:
    python3 core.py .rda/skills.md            before anything else: installed, connected and read
    python3 core.py .rda/skills.md --final    before you finish: each one was used
    python3 core.py .rda/skills.md --3d       this job has a 3D scene: its tools are needed too

The list is in core_tools.json. 3D jobs are noticed from the scout, the brief or package.json. For each skill: ask the user once for all that are missing, install, open its
SKILL.md, and put that path in the table. For the Playwright browser: connect it to the agent you are running
in, ask the user to restart the agent or open a new chat, because it only appears after that, then open any page
with it, take a picture, and put the picture's path under Read. That shows it really works here.

    | Name | Decision | Read | Used for |
    |---|---|---|---|
    | emilkowalski/skills/apple-design | installed | ~/.agents/skills/apple-design/SKILL.md | springs and drag on the gallery |
    | microsoft/playwright-mcp | installed | refs/pinterest-1.png | visited the sources and tested the menu |

spacex and meta are texts to learn from, kept in ~/.rda/designs. Read them for their reasons; using them is up to you.

"dropped" and "declined" don't count here. Only the user can let one go, by name, in .rda/waived.md (see gate.py).
It looks for names in the agents' skill folders and MCP settings, and never prints what the settings hold.
Exit codes: 0 passed, 1 not yet. Standard library only.
"""
import glob
import json
import os
import re
import sys

try:
    import tomllib
except ImportError:  # before Python 3.11: Codex settings are then not read, and the picture alone is the proof
    tomllib = None

import equipped

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "core_tools.json"), encoding="utf-8") as _f:
    CORE = json.load(_f)

HOME = os.path.expanduser("~")
SKILL_FOLDERS = [os.path.join(".agents", "skills"), os.path.join(".claude", "skills"), os.path.join(".codex", "skills"), os.path.join(".cursor", "skills"),
                 os.path.join(".gemini", "skills"), os.path.join(".gemini", "antigravity", "skills"), os.path.join(".gemini", "config", "skills"), os.path.join(".claude", "plugins", "**", "skills")]
APPS = [os.path.join(HOME, ".config", "Claude"), os.path.join(HOME, "Library", "Application Support", "Claude"), os.path.join(os.environ.get("APPDATA") or HOME, "Claude")]
SETTINGS = [os.path.join(HOME, *p) for p in ((".claude.json",), (".gemini", "config", "mcp_config.json"), (".gemini", "antigravity", "mcp_config.json"), (".gemini", "settings.json"),
            (".cursor", "mcp.json"), (".codex", "config.toml"), (".codeium", "windsurf", "mcp_config.json"), (".config", "Code", "User", "mcp.json"), ("Library", "Application Support", "Code", "User", "mcp.json"))]
SETTINGS += [os.path.join(a, "claude_desktop_config.json") for a in APPS] + [".mcp.json", os.path.join(".cursor", "mcp.json"), os.path.join(".vscode", "mcp.json"), os.path.join(".gemini", "settings.json")]


def find_skill(name):
    """The SKILL.md of an installed skill, in this project or for this user, or None."""
    places = [os.path.join(root, folder) for root in (".", HOME) for folder in SKILL_FOLDERS]
    places += [os.path.join(a, "local-agent-mode-sessions", "*", "*", "rpm", "plugin_*", "skills") for a in APPS]
    for place in places:
        found = sorted(p for p in glob.glob(os.path.join(place, name, "SKILL.md"), recursive=True) if os.path.join("plugins", "marketplaces") not in p)
        if found:
            return found[-1]
    return None


def servers(path):
    """The MCP servers a settings file switches on for this folder. Anything unreadable switches on none."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
        data = (tomllib.loads(text) if tomllib else {}) if path.endswith(".toml") else json.loads(text)
    except (OSError, ValueError):
        return []
    if not isinstance(data, dict):
        return []
    projects = data.get("projects") if isinstance(data.get("projects"), dict) else {}
    groups = [d.get(k) for d in (data, projects.get(os.getcwd()) or {}) if isinstance(d, dict) for k in ("mcpServers", "mcp_servers", "servers")]
    return [s for g in groups if isinstance(g, dict) for s in g.values() if isinstance(s, dict) and not s.get("disabled") and s.get("enabled") is not False]


def find_mcp(package):
    """The settings file that connects this MCP server here, or None."""
    return next((path for path in SETTINGS for s in servers(path) if package in json.dumps([s.get("command"), s.get("args")])), None)


def wants_3d(table, rows):
    """Is this a 3D job? The scout, the brief, the project's packages or an earlier --3d can say so."""
    kit = CORE["kits"]["3d"]
    if any(t["id"] in rows for t in kit["skills"] + kit["guides"]):
        return True
    folder = os.path.dirname(os.path.abspath(table))
    report, package = [load(p) for p in (os.path.join(folder, "scout.json"), os.path.join(folder, os.pardir, "package.json"))]
    brief = re.sub(r"\b(no|not|without|avoid)( any)? 3d\b", "", str(report.get("brief", "")), flags=re.I)
    used = [name for part in ("dependencies", "devDependencies") if isinstance(package.get(part), dict) for name in package[part]]
    return report.get("kind") == "3d" or bool(re.search(r"\b(3d|three\.?js|webgl|webgpu|r3f|gltf)\b", brief, re.I)) or any(p in used for p in kit["packages"])


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def main(argv):
    if "--help" in argv or "-h" in argv or not [a for a in argv if not a.startswith("--")]:
        print(__doc__.strip())
        return 0 if "--help" in argv or "-h" in argv else 1
    without = {a[len("--without="):] for a in argv if a.startswith("--without=")}
    final, table = "--final" in argv, next(a for a in argv if not a.startswith("--"))
    kit = CORE["kits"]["3d"] if "--3d" in argv or wants_3d(table, equipped.rows(table)) else {"skills": [], "guides": []}
    keep = lambda tools: [t for t in tools if (t.get("name") or t["id"].rpartition("/")[2]) not in without]
    skills, mcp, designs, guides = keep(CORE["skills"] + kit["skills"]), keep(CORE["mcp"]), keep(CORE["designs"]), keep(kit["guides"])
    missing, gone, todo = [], set(), []
    os.makedirs(os.path.dirname(os.path.abspath(table)), exist_ok=True)
    equipped.start_table(table, [(t["id"], False) for t in skills + designs + guides + mcp])
    rows = equipped.rows(table)

    def lacks(tool, text):
        gone.add(tool["id"])
        missing.append(text)

    def opened(read, ending):
        return read.replace("\\", "/").endswith(ending) and os.path.isfile(os.path.expanduser(read))

    for tool in skills:
        source, _, name = tool["id"].rpartition("/")
        path, read = find_skill(name), rows[tool["id"]][1]
        if not path:
            lacks(tool, "%s: %s.%s\n      npx -y skills add %s --skill %s -g" % (name, tool["for"], " Note: %s." % tool["note"] if tool.get("note") else "", source, name))
        elif not opened(read, "%s/SKILL.md" % name):
            todo.append("%s is installed. Open %s, and put that path under Read." % (name, path))
    for tool in designs:
        path = os.path.join(HOME, ".rda", "designs", tool["name"] + ".md")
        if not os.path.isfile(path) or os.path.getsize(path) < 2000:
            lacks(tool, '%s (text to learn from): %s.\n      curl -fsSL --create-dirs -o "%s" %s' % (tool["name"], tool["for"], path, tool["url"]))
        elif not opened(rows[tool["id"]][1], "designs/%s.md" % tool["name"]):
            todo.append("%s is here. Open %s, and put that path under Read." % (tool["name"], path))
    for tool in guides:
        path = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "references", tool["file"]))
        if not opened(rows[tool["id"]][1], tool["file"]):
            todo.append("%s: %s. It comes with RDA: open %s, and put that path under Read." % (tool["name"], tool["for"], path))
    for tool in mcp:
        read = os.path.expanduser(rows[tool["id"]][1])  # a path from .rda, or from the project
        if read.lower().endswith((".png", ".jpg", ".jpeg", ".webp")) and (os.path.isfile(read) or os.path.isfile(os.path.join(os.path.dirname(os.path.abspath(table)), read))):
            continue  # it has taken a picture, so it works in this agent, however it was added
        settings = find_mcp(tool["package"])
        if settings:
            todo.append("%s is in %s. If that is the agent you are in, open any page with it, take a picture, and put its path under Read. "
                        "If its tools aren't there, ask the user to restart the agent or open a new chat. In another agent, connect it there too." % (tool["name"], settings))
        else:
            lacks(tool, "%s (MCP): %s.\n%s" % (tool["name"], tool["for"], "\n".join("      %s: %s" % s for s in tool["setup"].items())))
    for tool in skills + designs + guides + mcp:
        decision, _, used = rows[tool["id"]]
        if tool["id"] in gone:
            continue  # said above; its row comes after the install
        if not decision.lower().startswith(("installed", "already here")):
            todo.append('%s: its decision has to be "installed" or "already here". It is not yours to drop.' % tool["id"])
        elif final and len(used.split()) < 4:
            todo.append("%s: say what you used it for, in four words or more%s." % (tool["id"], ", or why it didn't suit this project" if tool in designs else ""))
    if missing:
        print("NOT YET. These come before any design work. Name them to the user together with the scout's picks, wait for one yes, then install:")
        for m in missing:
            print("  - " + m)
        if any(t["id"] in gone for t in designs):
            print(CORE["designs_note"])
        print("If the installer reports a security problem, show it to the user and let them decide; don't add --yes or --bypass-audit yourself.")
        print("Then fill in their rows in %s. The MCP browser appears only after the agent is restarted or a new chat is opened: ask the user to do that once." % table)
    if todo:
        print("%sFor the core tools:" % ("" if missing else "NOT YET. "))
        for t in todo:
            print("  - " + t)
    if missing or todo:
        return 1
    print("CORE: %s, installed%s." % (", ".join([t["id"].rpartition("/")[2] for t in skills] + [t["name"] for t in designs + guides + mcp]), " and used" if final else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
