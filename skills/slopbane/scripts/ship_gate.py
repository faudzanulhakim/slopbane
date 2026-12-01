#!/usr/bin/env python3
"""Ship gate: the single hard exit. A build is not done until this passes.

Field lesson (2026-12-01): builds by agents on other machines read as
slop and untidy despite the skill being installed, because each gate
was optional and advisory findings were waved through. This aggregator
makes the whole chain mandatory and binary:

  1. design_gate --strict   (direction + product direction recorded,
                             references actually viewed)
  2. detector               (score <= 10, zero hard, zero purpose,
                             no no-imagery finding)
  3. design_check           (zero findings: spacing, type, contrast,
                             touch targets, hover feedback)
  4. deep_scan              (vibe <= 25, genericness <= 40, no
                             centroid hit, no GENERIC FAIL)
  5. skeleton_gate --band   (follows lead reference grammar without
                             cloning it) and --check (not a clone of a
                             previous registered build)
  6. tidiness_check         (rendered neatness: aligned edges, 4px
                             gaps, no overflow, even rows) when node
                             and a headless browser are available

Usage: ship_gate.py <project> [--html <file>] [--shot <png>]
       [--skip-render] [--max-score N] [--max-vibe N] [--max-generic N]
Exit 0 = ship, 2 = blocked (reasons printed), 1 = infra error.
Stdlib only; sibling scripts resolved relative to this file.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def run(args, timeout=300):
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout)


def find_html(project, explicit):
    if explicit:
        return explicit
    for name in ("index.html",):
        p = os.path.join(project, name)
        if os.path.isfile(p):
            return p
    for root, _dirs, files in os.walk(project):
        if ".slopbane" in root:
            continue
        for f in sorted(files):
            if f.endswith(".html"):
                return os.path.join(root, f)
    return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--html", default="")
    ap.add_argument("--shot", default="")
    ap.add_argument("--skip-render", action="store_true")
    ap.add_argument("--max-score", type=int, default=10)
    ap.add_argument("--max-vibe", type=int, default=25)
    ap.add_argument("--max-generic", type=int, default=40)
    args = ap.parse_args()
    project = args.project
    py = sys.executable
    blocked = []

    def step(name, ok, detail=""):
        print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f" - {detail}" if detail else ""))
        if not ok:
            blocked.append(name)

    print(f"SHIP GATE: {project}")

    # 1. design gate (strict)
    r = run([py, os.path.join(HERE, "design_gate.py"), project, "--strict"])
    step("design_gate --strict", r.returncode == 0,
         "" if r.returncode == 0 else "direction record incomplete")

    html = find_html(project, args.html)
    if not html:
        print("SHIP GATE FAIL: no HTML file found in project")
        return 2

    # 2. detector
    r = run([py, os.path.join(HERE, "slopbane.py"), "--json", html])
    try:
        data = json.loads(r.stdout)
        findings = [f for res in data.get("results", []) for f in res.get("findings", [])]
        score = data.get("score", 100)
        hard = sum(1 for f in findings if f.get("severity") == "hard")
        purpose = sum(1 for f in findings if f.get("severity") == "purpose")
        no_imagery = any(f.get("rule") == "no-imagery" for f in findings)
        ok = score <= args.max_score and hard == 0 and purpose == 0 and not no_imagery
        step("detector", ok,
             f"score {score} (max {args.max_score}), hard {hard}, purpose {purpose}"
             + (", no-imagery" if no_imagery else ""))
    except Exception:
        step("detector", False, "could not parse detector output")

    # 3. design_check
    r = run([py, os.path.join(HERE, "design_check.py"), html])
    step("design_check", r.returncode == 0 and "clean" in r.stdout,
         "" if "clean" in r.stdout else r.stdout.strip().splitlines()[-1] if r.stdout.strip() else "findings present")

    # 4. deep scan
    deep_args = [py, os.path.join(HERE, "deep_scan.py"), html, "--json", "--fail-over", "100"]
    if args.shot:
        deep_args += ["--shot", args.shot]
    r = run(deep_args)
    try:
        data = json.loads(r.stdout)
        vibe = data.get("vibe_score", 100)
        generic = data.get("subscores", {}).get("genericness", 0)
        centroid = (data.get("shot_meta") or {}).get("centroid")
        ok = vibe <= args.max_vibe and generic <= args.max_generic and not centroid
        step("deep_scan", ok,
             f"vibe {vibe} (max {args.max_vibe}), genericness {generic} (max {args.max_generic})"
             + (f", centroid {centroid}" if centroid else ""))
    except Exception:
        step("deep_scan", False, "could not parse deep_scan output")

    # 5. skeleton band + clone check (stage DESIGN.md + html together
    # when the build output lives outside the project dir, e.g. an
    # artifact export)
    skel_dir = project
    if not os.path.isfile(os.path.join(project, "index.html")):
        import tempfile
        skel_dir = tempfile.mkdtemp(prefix="shipgate-")
        design = os.path.join(project, "DESIGN.md")
        if os.path.isfile(design):
            shutil.copy(design, os.path.join(skel_dir, "DESIGN.md"))
        shutil.copy(html, os.path.join(skel_dir, "index.html"))
    r = run([py, os.path.join(HERE, "skeleton_gate.py"), "--band", skel_dir])
    step("skeleton band vs lead reference", r.returncode == 0,
         "" if r.returncode == 0 else "reference ignored or cloned")
    r = run([py, os.path.join(HERE, "skeleton_gate.py"), "--check", skel_dir])
    step("skeleton clone check vs previous builds", r.returncode == 0,
         "" if r.returncode == 0 else "too similar to a registered build")

    # 6. tidiness (rendered neatness)
    if args.skip_render:
        print("  SKIP  tidiness_check (--skip-render)")
    elif shutil.which("node"):
        r = run(["node", os.path.join(HERE, "tidiness_check.mjs"), html], timeout=180)
        step("tidiness_check (rendered neatness)", r.returncode == 0,
             "" if r.returncode == 0 else "rendered layout is untidy")
    else:
        print("  SKIP  tidiness_check (node not available)")

    if blocked:
        print(f"SHIP GATE FAIL: blocked by {', '.join(blocked)}")
        print("Fix the direction or the build; do not lower the thresholds to pass.")
        return 2
    print("SHIP GATE PASS: build may ship")
    return 0


if __name__ == "__main__":
    sys.exit(main())
