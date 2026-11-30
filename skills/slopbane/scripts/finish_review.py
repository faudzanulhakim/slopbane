#!/usr/bin/env python3
"""Finish review: assemble a cold-review brief, record the verdict.

The builder grading its own work is how detector-clean slop ships.
This script packages what a fresh reviewer needs - and nothing else:
the DESIGN.md direction contract, gate results, and screenshot paths -
into <project>/.slopbane/finish-brief.md, deliberately without build
history, apologies, or score talk. A reviewer (subagent or human)
reads the brief cold and returns one verdict: ship, fix, or rebuild.
The verdict is recorded in .slopbane/finish-reviews.json; a "fix"
verdict lists items, and the next brief carries them as open items
until a later verdict closes them.

Usage:
  finish_review.py brief <project> [--shot <png> ...]
  finish_review.py verdict <project> --verdict ship|fix|rebuild --note "..."
Exit 0 ok, 1 infra error. Stdlib only.
"""
# slopbane-disable console-log: CLI tool; printed paths are the product
import argparse
import json
import os
import re
import sys

CONTRACT_HEADINGS = ("Direction decision", "Visual traits", "Material system",
                     "Signature decisions", "Seed layout consequence")


def slopbane_dir(project):
    d = os.path.join(project, ".slopbane")
    os.makedirs(d, exist_ok=True)
    return d


def extract_contract(design_md):
    lines = []
    capture = False
    for line in design_md.splitlines():
        if line.startswith("## "):
            capture = any(h.lower() in line.lower() for h in CONTRACT_HEADINGS)
        if capture or line.startswith("Direction decision:"):
            lines.append(line)
    return "\n".join(lines).strip()


def cmd_brief(args):
    project = args.project
    design_path = os.path.join(project, "DESIGN.md")
    if not os.path.isfile(design_path):
        print(f"no DESIGN.md in {project}", file=sys.stderr)
        return 1
    contract = extract_contract(open(design_path, encoding="utf-8").read())
    shots = list(args.shot or [])
    shots_dir = os.path.join(project, "shots")
    if os.path.isdir(shots_dir):
        shots += [os.path.join(shots_dir, n) for n in sorted(os.listdir(shots_dir))
                  if n.lower().endswith(".png")]
    reviews_path = os.path.join(slopbane_dir(project), "finish-reviews.json")
    open_items = []
    if os.path.isfile(reviews_path):
        try:
            history = json.load(open(reviews_path))
            for entry in history:
                if entry.get("verdict") == "fix":
                    open_items.append(entry.get("note", ""))
                elif entry.get("verdict") == "ship":
                    open_items = []
        except (ValueError, OSError):
            pass
    brief = [
        "# Finish review brief (cold)",
        "",
        "You are reviewing a finished build you did not watch being made.",
        "Judge only what is in front of you: the screenshots and the contract below.",
        "One test decides: would an audience guess an AI made this?",
        "Return one verdict: ship / fix (list the items) / rebuild (name the direction problem).",
        "Detector scores are not evidence either way; do not ask for them.",
        "",
        "## Direction contract (from DESIGN.md)",
        "",
        contract or "(no contract sections found - that is itself a finding)",
        "",
        "## Screenshots",
        "",
    ]
    brief += [f"- {s}" for s in shots] or ["- (none supplied - request captures before judging)"]
    if open_items:
        brief += ["", "## Open fix items from earlier verdicts", ""]
        brief += [f"- {i}" for i in open_items]
    out = os.path.join(slopbane_dir(project), "finish-brief.md")
    open(out, "w", encoding="utf-8").write("\n".join(brief) + "\n")
    print(f"finish brief written: {out} ({len(shots)} screenshot(s), {len(open_items)} open item(s))")
    return 0


def cmd_verdict(args):
    path = os.path.join(slopbane_dir(args.project), "finish-reviews.json")
    history = []
    if os.path.isfile(path):
        try:
            history = json.load(open(path))
        except (ValueError, OSError):
            history = []
    history.append({"verdict": args.verdict, "note": args.note})
    json.dump(history, open(path, "w", encoding="utf-8"), indent=2)
    print(f"verdict recorded: {args.verdict} ({len(history)} total)")
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("brief")
    p.add_argument("project")
    p.add_argument("--shot", action="append")
    p = sub.add_parser("verdict")
    p.add_argument("project")
    p.add_argument("--verdict", required=True, choices=["ship", "fix", "rebuild"])
    p.add_argument("--note", required=True)
    args = ap.parse_args()
    return {"brief": cmd_brief, "verdict": cmd_verdict}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
