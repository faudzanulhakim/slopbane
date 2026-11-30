#!/usr/bin/env python3
"""install.py - install slopbane into coding agents.

Copies the skill folder into the skills directory each agent reads,
and writes a one-line pointer into the agent instruction file so the
skill reloads every session. Folder matrix follows the public
documentation of each agent (project scope, with global exceptions).

Usage:
  python3 install.py --agent claude,codex,antigravity,muse,opencode
  python3 install.py --agent all --scope global
  python3 install.py --agent hermes --scope project --project-dir ~/myapp
  python3 install.py --agent claude --dry-run
  python3 install.py --agent claude --remove

Agents: claude, codex, antigravity, opencode, cursor, cline, amp,
gemini, hermes, copilot, kimi, deepseek, muse, kilo, qoder, pi, qwen, all

One route per agent: if the agent also offers a native plugin door
(see references/agents.md), pick the plugin or this folder install,
not both, or the same skill name lands twice.
"""

import argparse
import os
import shutil
import sys

SKILL_NAME = "slopbane"
POINTER = ("For UI, source code, or copy work: read PRODUCT.md and DESIGN.md for "
           "direction, then use the slopbane skill as filter and gate. "
           "Run its scripts/slopbane.py on changed files before reporting done.")
MARKER = "<!-- slopbane pointer -->"

# agent: (project skills dir, global skills dir or None for ~/+project, pointer file, trust note)
AGENTS = {
    "claude": (".claude/skills", None, "CLAUDE.md", ""),
    "codex": (".codex/skills", ".agents/skills", "AGENTS.md", ""),
    "antigravity": (".agents/skills", ".gemini/config/skills", "AGENTS.md", ""),
    "opencode": (".opencode/skills", ".config/opencode/skills", "AGENTS.md", ""),
    "cursor": (".cursor/skills", None, "AGENTS.md", ""),
    "cline": (".cline/skills", None, "AGENTS.md", ""),
    "amp": (".agents/skills", ".config/agents/skills", "AGENTS.md", ""),
    "gemini": (".gemini/skills", None, "GEMINI.md", ""),
    "hermes": (".hermes/skills", None, "AGENTS.md",
               "Hermes: run `hermes skills trust` once in the project before project skills load."),
    "copilot": (".agents/skills", None, "AGENTS.md", ""),
    "kimi": (".agents/skills", None, "AGENTS.md", ""),
    "deepseek": (".agents/skills", None, "AGENTS.md", ""),
    "muse": (".agents/skills", None, "AGENTS.md",
             "Muse: approve the workspace trust prompt on first run, or `muse skills list` shows project-skills-untrusted."),
    "kilo": (".agents/skills", None, "AGENTS.md", ""),
    "qoder": (".qoder/skills", None, "AGENTS.md", ""),
    "pi": (".pi/skills", ".pi/agent/skills", "AGENTS.md",
           "Pi: answer the trust prompt on first run, `/trust` saves it."),
    "qwen": (".qwen/skills", ".agents/skills", "QWEN.md", ""),
}
# Extra global dirs installed alongside the main one (scope=global only).
# Antigravity ships three surfaces with two global skill trees: the App/IDE
# reads ~/.gemini/config/skills, the CLI reads ~/.gemini/antigravity-cli/skills.
# Installing to both makes /slopbane resolve on every surface.
EXTRA_GLOBAL = {
    "antigravity": [".gemini/antigravity-cli/skills"],
}
# Agents that also read a second folder beside their own (collision risk).
ALSO_READS = {
    "opencode": [".claude/skills", ".agents/skills"],
    "cline": [".claude/skills"],
    "amp": [".claude/skills"],
    "copilot": [".claude/skills"],
    "muse": [".codex/skills", ".claude/skills"],
    "hermes": [".agents/skills"],
    "pi": [".agents/skills"],
    "qwen": [".agents/skills"],
}


def find_skill_source():
    here = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.dirname(here),  # scripts/ inside the skill folder
        os.path.join(os.getcwd(), "skills", SKILL_NAME),
        os.path.join(here, "skills", SKILL_NAME),
        os.getcwd(),
    ]
    for c in candidates:
        if os.path.isfile(os.path.join(c, "SKILL.md")):
            return c
    return None


def pointer_block():
    return f"\n{MARKER}\n{POINTER}\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--agent", default=None,
                    help="agent(s) to install for, comma-separated, or 'all'")
    ap.add_argument("--scope", default="project", choices=["project", "global"])
    ap.add_argument("--project-dir", default=".")
    ap.add_argument("--home", default=os.path.expanduser("~"))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--remove", action="store_true")
    ap.add_argument("--no-pointer", action="store_true")
    ap.add_argument("--list", action="store_true", help="list supported agents and exit")
    args = ap.parse_args()

    if args.list:
        for name, (proj_dir, glob_dir, pointer, note) in AGENTS.items():
            glob = glob_dir or ("~/" + proj_dir)
            extra = "".join(f" + {e}/" for e in EXTRA_GLOBAL.get(name, []))
            print(f"{name}: project {proj_dir}/, global {glob}/{extra}, pointer {pointer}")
        print("all: every agent above")
        return 0

    if not args.agent:
        ap.print_usage(sys.stderr)
        print("error: --agent is required (name one or more agents, or 'all' for every agent)", file=sys.stderr)
        print(f"known agents: {', '.join(AGENTS)}, all", file=sys.stderr)
        print("example: python3 install.py --agent claude", file=sys.stderr)
        return 2

    agents = list(AGENTS) if args.agent == "all" else [a.strip() for a in args.agent.split(",") if a.strip()]
    unknown = [a for a in agents if a not in AGENTS]
    if unknown:
        print(f"error: unknown agent(s): {', '.join(unknown)}", file=sys.stderr)
        print(f"known: {', '.join(AGENTS)}, all", file=sys.stderr)
        return 1

    source = None
    if not args.remove:
        source = find_skill_source()
        if not source:
            print("error: skill source not found (no SKILL.md near install.py or ./skills/)", file=sys.stderr)
            return 1

    base = os.path.abspath(args.project_dir) if args.scope == "project" else os.path.abspath(args.home)

    # Resolve target dirs, deduping shared folders.
    targets = {}
    for a in agents:
        proj_dir, glob_dir, pointer, note = AGENTS[a]
        rel = proj_dir if args.scope == "project" else (glob_dir or proj_dir)
        targets.setdefault(rel, []).append(a)
        if args.scope == "global":
            for extra in EXTRA_GLOBAL.get(a, []):
                targets.setdefault(extra, []).append(a)

    installed_dirs = []
    for rel, covered in sorted(targets.items()):
        dest = os.path.join(base, rel, SKILL_NAME)
        installed_dirs.append(rel)
        if args.remove:
            if os.path.isdir(dest):
                print(f"{'[dry-run] would remove' if args.dry_run else 'remove'} {dest} (covers: {', '.join(covered)})")
                if not args.dry_run:
                    shutil.rmtree(dest)
            else:
                print(f"not installed: {dest}")
            continue
        if os.path.isdir(dest) and not args.force:
            print(f"exists, skipping (use --force to replace): {dest} (covers: {', '.join(covered)})")
            continue
        print(f"{'[dry-run] would install' if args.dry_run else 'install'} -> {dest} (covers: {', '.join(covered)})")
        if not args.dry_run:
            if os.path.isdir(dest):
                shutil.rmtree(dest)
            shutil.copytree(source, dest,
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".git"))

    # Slash command files for agents with a commands folder (project scope).
    cmd_targets = {"claude": ".claude/commands", "opencode": ".opencode/commands"}
    if args.scope == "project":
        for a in agents:
            rel = cmd_targets.get(a)
            if not rel:
                continue
            cmd_dest = os.path.join(base, rel, f"{SKILL_NAME}.md")
            if args.remove:
                if os.path.isfile(cmd_dest):
                    print(f"{'[dry-run] would remove' if args.dry_run else 'remove'} {cmd_dest}")
                    if not args.dry_run:
                        os.remove(cmd_dest)
                continue
            cmd_src = os.path.join(source, "commands", f"{SKILL_NAME}.md")
            if not os.path.isfile(cmd_src):
                continue
            if os.path.isfile(cmd_dest) and not args.force:
                print(f"exists, skipping (use --force to replace): {cmd_dest}")
                continue
            print(f"{'[dry-run] would install' if args.dry_run else 'install'} -> {cmd_dest}")
            if not args.dry_run:
                os.makedirs(os.path.dirname(cmd_dest), exist_ok=True)
                shutil.copyfile(cmd_src, cmd_dest)

    # Pointer files (project scope only; global installs load by description).
    if args.scope == "project" and not args.no_pointer:
        pointer_files = sorted({AGENTS[a][2] for a in agents})
        for pf in pointer_files:
            path = os.path.join(base, pf)
            existing = ""
            if os.path.isfile(path):
                existing = open(path, encoding="utf-8", errors="replace").read()
            if args.remove:
                if MARKER in existing:
                    print(f"{'[dry-run] would clean pointer from' if args.dry_run else 'clean pointer from'} {path}")
                    if not args.dry_run:
                        kept = [ln for ln in existing.splitlines() if MARKER not in ln and POINTER not in ln]
                        open(path, "w", encoding="utf-8").write("\n".join(kept).rstrip() + "\n")
                continue
            if MARKER in existing:
                print(f"pointer already in {path}")
                continue
            print(f"{'[dry-run] would add pointer to' if args.dry_run else 'add pointer to'} {path}")
            if not args.dry_run:
                with open(path, "a", encoding="utf-8") as fh:
                    fh.write(pointer_block())

    # Collision warnings.
    for a in agents:
        for other in ALSO_READS.get(a, []):
            if other in installed_dirs and AGENTS[a][0] in installed_dirs and other != AGENTS[a][0]:
                print(f"warning: {a} also reads {other}/, and {SKILL_NAME} is now in both folders. "
                      f"Remove the copy you do not need, usually the {AGENTS[a][0]}/ one.")

    notes = sorted({AGENTS[a][3] for a in agents if AGENTS[a][3]})
    for n in notes:
        print(f"note: {n}")
    if not args.remove:
        print("done. Start a new agent session so the skill loads.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
