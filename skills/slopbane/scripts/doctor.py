#!/usr/bin/env python3
"""Doctor: is slopbane actually installed and wired on this machine?

Field lesson (2026-12-01): builds from agents on other machines read
as slop because the install was partial - skill present but no
per-mode entries, no pointer, no taste profile. Doctor checks each
surface and says exactly what is missing and how to fix it.

Usage: doctor.py [--project <dir>]
Exit 0 healthy, 2 problems found, 1 infra error. Stdlib only.
"""
import argparse
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

AGENT_DIRS = {
    "claude": [".claude/skills"],
    "codex": [".agents/skills", ".codex/skills"],
    "antigravity": [".gemini/config/skills", ".gemini/antigravity-cli/skills", ".agents/skills"],
    "opencode": [".config/opencode/skills", ".opencode/skills"],
    "cursor": [".cursor/skills"],
    "cline": [".cline/skills"],
    "gemini": [".gemini/skills"],
    "hermes": [".hermes/skills"],
    "kilo": [".config/kilo/skills", ".kilo/skills"],
    "qwen": [".agents/skills", ".qwen/skills"],
    "pi": [".pi/agent/skills", ".pi/skills"],
    "qoder": [".qoder/skills"],
}
MODE_NAMES = ["slopbane-start", "slopbane-direction", "slopbane-build",
              "slopbane-redesign", "slopbane-unslop", "slopbane-code",
              "slopbane-copy", "slopbane-bolder", "slopbane-quieter",
              "slopbane-overdrive", "slopbane-gate", "slopbane-lite"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", default=".")
    ap.add_argument("--home", default=os.path.expanduser("~"))
    args = ap.parse_args()
    home = args.home
    problems = []

    def line(ok, text):
        print(f"  {'OK  ' if ok else 'MISS'}  {text}")
        if not ok:
            problems.append(text)

    print("SLOPBANE DOCTOR")
    found_any = False
    for agent, dirs in AGENT_DIRS.items():
        hits = [d for d in dirs if os.path.isfile(os.path.join(home, d, "slopbane", "SKILL.md"))]
        if hits:
            found_any = True
            line(True, f"{agent}: skill at {hits[0]}")
            if agent == "antigravity":
                modes = [m for m in MODE_NAMES
                         if os.path.isfile(os.path.join(home, hits[0], m, "SKILL.md"))]
                line(len(modes) == len(MODE_NAMES),
                     f"antigravity: {len(modes)}/{len(MODE_NAMES)} per-mode entries"
                     + ("" if len(modes) == len(MODE_NAMES) else " - reinstall with --force"))
    if not found_any:
        line(False, "no agent has the skill installed globally - run install.py --scope global")

    taste = os.path.join(os.environ.get("SLOPBANE_HOME") or os.path.join(home, ".slopbane"),
                         "taste-profile.json")
    if os.path.isfile(taste):
        try:
            data = json.load(open(taste, encoding="utf-8"))
            line(True, f"taste profile: {len(data.get('verdicts', []))} verdicts")
        except Exception:
            line(False, "taste profile unreadable")
    else:
        line(False, "taste profile missing - import it: taste_profile.py import <export.json>")

    proj = os.path.abspath(args.project)
    for pf in ("AGENTS.md", "CLAUDE.md", "GEMINI.md", "QWEN.md"):
        p = os.path.join(proj, pf)
        if os.path.isfile(p) and "slopbane pointer" in open(p, encoding="utf-8", errors="replace").read():
            line(True, f"project pointer in {pf}")
            break
    else:
        print("  INFO  no project pointer file (global installs load by description)")

    line(bool(shutil.which("node")), "node available (rendered checks)" if shutil.which("node") else "node missing - rendered checks will skip")
    chrome = os.environ.get("CHROME_BIN") or shutil.which("chromium") or shutil.which("google-chrome")
    print(f"  {'OK  ' if chrome else 'INFO'}  chromium: {chrome or 'not on PATH (caches are searched too)'}")

    if problems:
        print(f"DOCTOR: {len(problems)} problem(s) - fix the MISS lines above")
        return 2
    print("DOCTOR: healthy")
    return 0


if __name__ == "__main__":
    sys.exit(main())
