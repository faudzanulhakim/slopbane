#!/usr/bin/env python3
"""Repo self-check: the skill's own bookkeeping must not rot.

Verifies, mechanically:
  1. Version lockstep: every manifest that carries a version agrees.
  2. Rule coverage: every detector rule has an entry in references/fixes.md.
  3. Script references: every scripts/<name> named in SKILL.md exists.
  4. Mode parity: every mode in commands/slopbane.md exists in mode.py.

Usage: repo_check.py [repo-root]   (default: the skill root above scripts/)
Exit 0 consistent, 2 drift found, 1 infra error. Stdlib only.
"""
# slopbane-disable console-log: CLI checker; printed verdicts are the product
import json
import os
import re
import subprocess
import sys


def read(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def json_version(path):
    try:
        data = json.loads(read(path))
    except (OSError, ValueError):
        return None
    return data.get("version")


def find_skill_root(root):
    # Accept either the skill dir itself or a repo containing skills/slopbane.
    if os.path.isfile(os.path.join(root, "SKILL.md")):
        return root
    cand = os.path.join(root, "skills", "slopbane")
    if os.path.isfile(os.path.join(cand, "SKILL.md")):
        return cand
    return root


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(here)
    skill = find_skill_root(root)
    problems = []

    # 1. Version lockstep across every manifest we can find.
    version_files = []
    for base in (root, skill):
        for name in ("plugin.json", "package.json"):
            p = os.path.join(base, name)
            if os.path.isfile(p):
                version_files.append(p)
        for plug in (".claude-plugin", ".cursor-plugin", ".codex-plugin",
                     ".kimi-plugin", ".qoder-plugin", ".cline-plugin",
                     ".omp-plugin"):
            p = os.path.join(base, plug, "plugin.json")
            if os.path.isfile(p):
                version_files.append(p)
    versions = {}
    for p in sorted(set(version_files)):
        v = json_version(p)
        if v:
            versions.setdefault(v, []).append(os.path.relpath(p, root))
    if len(versions) > 1:
        detail = "; ".join(f"{v}: {', '.join(fs)}" for v, fs in sorted(versions.items()))
        problems.append(f"version drift across manifests ({detail})")

    # 2. Every detector rule documented in fixes.md.
    fixes_path = os.path.join(skill, "references", "fixes.md")
    det = os.path.join(skill, "scripts", "slopbane.py")
    if os.path.isfile(fixes_path) and os.path.isfile(det):
        fixes = read(fixes_path)
        try:
            r = subprocess.run([sys.executable, det, "--list-rules"],
                               capture_output=True, text=True, timeout=60)
            rules = [ln.split()[0] for ln in r.stdout.splitlines()
                     if ln and re.fullmatch(r"[a-z][a-z0-9-]+", ln.split()[0])]
        except (OSError, subprocess.SubprocessError):
            rules = []
            problems.append("could not list detector rules")
        missing = [rule for rule in rules if rule not in fixes]
        if missing:
            problems.append(f"{len(missing)} detector rule(s) missing from references/fixes.md: {', '.join(missing[:8])}")

    # 3. Scripts named in SKILL.md exist.
    skill_md = os.path.join(skill, "SKILL.md")
    if os.path.isfile(skill_md):
        text = read(skill_md)
        named = set(re.findall(r"scripts/([A-Za-z0-9_.-]+)", text))
        for name in sorted(named):
            if not os.path.isfile(os.path.join(skill, "scripts", name)):
                problems.append(f"SKILL.md names scripts/{name} but it does not exist")

    # 4. Command modes exist in mode.py.
    cmd_path = os.path.join(root, "commands", "slopbane.md")
    mode_path = os.path.join(skill, "scripts", "mode.py")
    if os.path.isfile(cmd_path) and os.path.isfile(mode_path):
        cmd = read(cmd_path)
        m = re.search(r"argument-hint:\s*(.+)", cmd)
        hint = m.group(1) if m else ""
        cmd_modes = [w for w in re.split(r"[\s|]+", hint)
                     if re.fullmatch(r"[a-z][a-z0-9-]+", w)]
        mode_src = read(mode_path)
        for cm in cmd_modes:
            if f'"{cm}"' not in mode_src and f"'{cm}'" not in mode_src:
                problems.append(f"commands/slopbane.md routes to mode '{cm}' but mode.py does not define it")

    if problems:
        print(f"REPO CHECK FAIL: {len(problems)} problem(s):")
        for p in problems:
            print(f"  {p}")
        return 2
    print(f"repo check: consistent (versions in lockstep, rules documented, scripts present, modes aligned)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
