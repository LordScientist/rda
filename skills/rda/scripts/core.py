#!/usr/bin/env python3
"""The tools every project starts with. They come first, and the agent doesn't get to argue.

Usage:
    python3 core.py .rda/skills.md            before anything else: installed, connected and read
    python3 core.py .rda/skills.md --final    before you finish: each one was used

The list is in core_tools.json. Tools for 3D scenes aren't here: that is another plugin's work. For each skill: ask the user once for all that are missing, install, and put the
path of its SKILL.md in the table. For the Playwright browser: connect it to the agent you are running
in, ask the user to restart the agent or open a new chat, because it only appears after that, then open any page
with it, take a picture, and put the picture's path under Read. That shows it really works here.

    | Name | Decision | Read | Used for |
    |---|---|---|---|
    | emilkowalski/skills/apple-design | installed | ~/.agents/skills/apple-design/SKILL.md | springs and drag on the gallery |
    | microsoft/playwright-mcp | installed | refs/pinterest-1.png | visited the sources and tested the menu |

Put the path in now and open each skill when its step comes, which this says too. Don't read them all at the start.

"dropped" and "declined" don't count here. Only the user can let one go, by name, in .rda/waived.md (see gate.py).
It looks for names in the agents' skill folders and MCP settings, and never prints what the settings hold.
Exit codes: 0 passed, 1 not yet. Standard library only.
"""
import glob
import json
import os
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


def online_every_time(package):
    """Started by npx in a way that asks the internet first, every time. On a slow connection that takes longer than an agent waits."""
    found = [[str(s.get("command"))] + [str(a) for a in s.get("args") or []] for path in SETTINGS for s in servers(path)]
    mine = [" ".join(c) for c in found if package in " ".join(c)]
    return any("npx" in c and "offline" not in c for c in mine)


def main(argv):
    if "--help" in argv or "-h" in argv or not [a for a in argv if not a.startswith("--")]:
        print(__doc__.strip())
        return 0 if "--help" in argv or "-h" in argv else 1
    without = {a[len("--without="):] for a in argv if a.startswith("--without=")}
    final, table = "--final" in argv, next(a for a in argv if not a.startswith("--"))
    os.makedirs(os.path.dirname(os.path.abspath(table)), exist_ok=True)
    keep = lambda tools: [t for t in tools if (t.get("name") or t["id"].rpartition("/")[2]) not in without]
    skills, mcp = keep(CORE["skills"]), keep(CORE["mcp"])
    missing, gone, todo = [], set(), []
    equipped.start_table(table, [(t["id"], False) for t in skills + mcp])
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
            todo.append("%s is installed. Put this path under Read: %s. Open it %s." % (name, path, tool["when"]))
    for tool in mcp:
        read = os.path.expanduser(rows[tool["id"]][1])  # a path from .rda, or from the project
        if read.lower().endswith((".png", ".jpg", ".jpeg", ".webp")) and (os.path.isfile(read) or os.path.isfile(os.path.join(os.path.dirname(os.path.abspath(table)), read))):
            continue  # it has taken a picture, so it works in this agent, however it was added
        settings = find_mcp(tool["package"])
        if settings:
            slow = " It asks the internet for updates at every start, and can time out on a slow connection: if it does, and the user agrees, put \"--prefer-offline\" before \"%s@latest\" in its args." % tool["package"]
            todo.append("%s is in %s. If that is the agent you are in, open any page with it, take a picture, and put its path under Read. "
                        "If its tools aren't there, ask the user to restart the agent or open a new chat. In another agent, connect it there too.%s" % (tool["name"], settings, slow if online_every_time(tool["package"]) else ""))
        else:
            lacks(tool, "%s (MCP): %s.\n%s" % (tool["name"], tool["for"], "\n".join("      %s: %s" % s for s in tool["setup"].items())))
    for tool in skills + mcp:
        decision, _, used = rows[tool["id"]]
        if tool["id"] in gone:
            continue  # said above; its row comes after the install
        if not decision.lower().startswith(("installed", "already here")):
            todo.append('%s: its decision has to be "installed" or "already here". It is not yours to drop.' % tool["id"])
        elif final and len(used.split()) < 4:
            todo.append("%s: say what you used it for, or why this job had no need of it, in four words or more." % tool["id"])
    if missing:
        print("NOT YET. These come before any design work. Name them to the user together with the scout's picks, wait for one yes, then install:")
        for m in missing:
            print("  - " + m)
        print("If the installer reports a security problem, show it to the user and let them decide; don't add --yes or --bypass-audit yourself.")
        print("Then fill in their rows in %s. The MCP browser appears only after the agent is restarted or a new chat is opened: ask the user to do that once." % table)
    if todo:
        print("%sFor the core tools:" % ("" if missing else "NOT YET. "))
        for t in todo:
            print("  - " + t)
    if missing or todo:
        return 1
    if not final:
        print("OPEN EACH WHEN ITS STEP COMES: %s." % "; ".join("%s %s" % (t["id"].rpartition("/")[2], t["when"]) for t in skills))
    print("CORE: %s, installed%s." % (", ".join([t["id"].rpartition("/")[2] for t in skills] + [t["name"] for t in mcp]), " and used" if final else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
