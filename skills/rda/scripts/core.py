#!/usr/bin/env python3
"""The tools every project starts with. They come first, and the agent doesn't get to argue.

Usage:
    python3 core.py .rda/skills.md            before anything else: installed, connected and read
    python3 core.py .rda/skills.md --final    before you finish: each one was used

The list is in core_tools.json. For each skill: ask the user once for all that are missing, install, open its
SKILL.md, and put that path in the table. For the Playwright browser: connect it to the agent you are running
in, then ask the user to restart the agent or open a new chat, because it only appears after that.

    | Name | Decision | Read | Used for |
    |---|---|---|---|
    | emilkowalski/skills/apple-design | installed | ~/.agents/skills/apple-design/SKILL.md | springs and drag on the gallery |
    | microsoft/playwright-mcp | installed | | visited the sources and tested the menu |

"dropped" and "declined" don't count here. Only the user can let one go, in .rda/waived.md (see gate.py).
It looks for names in the agents' skill folders and MCP settings, and never prints what the settings hold.
Exit codes: 0 passed, 1 not yet. Standard library only.
"""
import glob
import json
import os
import sys

import equipped

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "core_tools.json"), encoding="utf-8") as _f:
    CORE = json.load(_f)

HOME = os.path.expanduser("~")
SKILL_FOLDERS = [os.path.join(".agents", "skills"), os.path.join(".claude", "skills"), os.path.join(".codex", "skills"), os.path.join(".cursor", "skills"),
                 os.path.join(".gemini", "skills"), os.path.join(".gemini", "antigravity", "skills"), os.path.join(".claude", "plugins", "**", "skills")]
APPS = [os.path.join(HOME, ".config", "Claude"), os.path.join(HOME, "Library", "Application Support", "Claude"), os.path.join(os.environ.get("APPDATA") or HOME, "Claude")]
SETTINGS = [os.path.join(HOME, *p) for p in ((".claude.json",), (".gemini", "config", "mcp_config.json"), (".gemini", "antigravity", "mcp_config.json"), (".gemini", "settings.json"),
            (".cursor", "mcp.json"), (".codex", "config.toml"), (".codeium", "windsurf", "mcp_config.json"), (".config", "Code", "User", "mcp.json"))]
SETTINGS += [os.path.join(a, "claude_desktop_config.json") for a in APPS] + [".mcp.json", os.path.join(".cursor", "mcp.json"), os.path.join(".vscode", "mcp.json"), os.path.join(".gemini", "settings.json")]


def find_skill(name):
    """The SKILL.md of an installed skill, in this project or for this user, or None."""
    places = [os.path.join(root, folder) for root in (".", HOME) for folder in SKILL_FOLDERS]
    places += [os.path.join(a, "local-agent-mode-sessions", "*", "*", "rpm", "plugin_*", "skills") for a in APPS]
    for place in places:
        found = sorted(glob.glob(os.path.join(place, name, "SKILL.md"), recursive=True))
        if found:
            return found[-1]
    return None


def find_mcp(package):
    """The settings file that connects this MCP server, or None. Only its name is looked for."""
    for path in SETTINGS:
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                if package in f.read():
                    return path
        except OSError:
            continue
    return None


def main(argv):
    if "--help" in argv or "-h" in argv or not [a for a in argv if a != "--final"]:
        print(__doc__.strip())
        return 0 if "--help" in argv or "-h" in argv else 1
    final, table = "--final" in argv, next(a for a in argv if a != "--final")
    missing, todo = [], []
    os.makedirs(os.path.dirname(os.path.abspath(table)), exist_ok=True)
    equipped.start_table(table, [(t["id"], False) for t in CORE["skills"] + CORE["mcp"]])
    rows = equipped.rows(table)
    for tool in CORE["skills"]:
        source, _, name = tool["id"].rpartition("/")
        path, (_, read, _) = find_skill(name), rows[tool["id"]]
        if not path:
            missing.append("%s: %s.%s\n      npx -y skills add %s --skill %s -g -y" % (name, tool["for"], " Note: %s." % tool["note"] if tool.get("note") else "", source, name))
        elif os.path.basename(read) != "SKILL.md" or not os.path.isfile(os.path.expanduser(read)):
            todo.append("%s is installed. Open %s, and put that path under Read." % (name, path))
    for tool in CORE["mcp"]:
        if not find_mcp(tool["package"]):
            missing.append("%s (MCP): %s.\n%s" % (tool["name"], tool["for"], "\n".join("      %s: %s" % s for s in tool["setup"].items())))
    for tool in CORE["skills"] + CORE["mcp"]:
        decision, _, used = rows[tool["id"]]
        if any(tool["id"].endswith("/" + m.split(":")[0].split(" ")[0]) or m.startswith(tool.get("name", "-") + " ") for m in missing):
            continue  # said above; its row comes after the install
        if not decision.lower().startswith(("installed", "already here")):
            todo.append('%s: its decision has to be "installed" or "already here". It is not yours to drop.' % tool["id"])
        elif final and len(used.split()) < 4:
            todo.append("%s: say what you used it for, in four words or more." % tool["id"])
    if missing:
        print("NOT YET. These come before anything else. Ask the user for one yes to all of them, then install:")
        for m in missing:
            print("  - " + m)
        print("Then fill in their rows in %s. The MCP browser appears only after the agent is restarted or a new chat is opened: ask the user to do that once." % table)
    if todo:
        print("%sFor the core tools:" % ("" if missing else "NOT YET. "))
        for t in todo:
            print("  - " + t)
    if missing or todo:
        return 1
    print("CORE: %s, all installed%s." % (", ".join([t["id"].rpartition("/")[2] for t in CORE["skills"]] + [t["name"] for t in CORE["mcp"]]), " and used" if final else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
