#!/usr/bin/env python3
"""Install the slopbane gate into a project: GitHub Actions workflow,
pre-commit hook, and an optional baseline so legacy findings do not
block adoption.

Usage:
  gate_install.py <project>              # workflow + hook
  gate_install.py <project> --baseline   # also snapshot current findings
  gate_install.py <project> --dry-run
Stdlib only.
"""
import argparse
import os
import shutil
import subprocess
import sys

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--baseline", action="store_true",
                    help="snapshot current findings; only new ones fail the gate")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    proj = os.path.abspath(args.project)
    if not os.path.isdir(proj):
        print(f"not a directory: {proj}")
        return 1
    plan = [
        (os.path.join(SKILL, "templates", "github-actions", "slopbane.yml"),
         os.path.join(proj, ".github", "workflows", "slopbane.yml")),
        (os.path.join(SKILL, "templates", "githooks", "pre-commit"),
         os.path.join(proj, ".githooks", "pre-commit")),
    ]
    for src, dst in plan:
        if args.dry_run:
            print(f"would copy {src} -> {dst}")
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        if dst.endswith("pre-commit"):
            os.chmod(dst, 0o755)
        print(f"installed {dst}")
    if not args.dry_run:
        print("activate hooks: git config core.hooksPath .githooks")
    if args.baseline:
        det = os.path.join(SKILL, "scripts-rust", "bin", "slopbane")
        if not os.path.isfile(det):
            det = os.path.join(SKILL, "scripts-go", "bin", "slopbane")
        base = os.path.join(proj, ".slopbane-baseline.json")
        cmd = [det, "--baseline", base, "."] if os.path.isfile(det) else \
            [sys.executable, os.path.join(SKILL, "scripts", "slopbane.py"), "--baseline", base, "."]
        if args.dry_run:
            print(f"would snapshot baseline via {' '.join(cmd)} (cwd={proj})")
        else:
            if os.path.exists(base):
                os.remove(base)
            out = subprocess.run(cmd, capture_output=True, text=True, cwd=proj)
            print(out.stdout.strip() or out.stderr.strip())
            wf = os.path.join(proj, ".github", "workflows", "slopbane.yml")
            if os.path.isfile(wf):
                text = open(wf).read().replace(
                    '  # BASELINE: ".slopbane-baseline.json"',
                    '  BASELINE: ".slopbane-baseline.json"')
                with open(wf, "w") as f:
                    f.write(text)
            print(f"baseline written: {base} (BASELINE enabled in the workflow)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
