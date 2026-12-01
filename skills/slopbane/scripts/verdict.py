#!/usr/bin/env python3
"""verdict.py - record an eye verdict AND learn from it in one step.

Recording a rejection in the taste profile is necessary but passive.
This wrapper does both halves: (1) records the verdict via
taste_profile.py, (2) when the verdict is "rejected" and a build
directory is given, runs rule_miner.py against the accepted example
builds and prints candidate rules for human approval. Candidates are
never applied automatically - the human decides which become rules.

Usage:
  verdict.py rejected --family "<family>" --project <name> \
      [--note "..."] [--build <dir-with-index.html>] \
      [--accepted <dir> ...]

Exit 0 recorded (candidates printed when mined), 1 usage/io error.
"""
import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXAMPLES = os.path.join(HERE, "..", "examples")
DEFAULT_ACCEPTED = ["modern-popular.html", "clean-modern.html", "vibe-fixed.html"]


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    sys.stdout.write(r.stdout)
    sys.stderr.write(r.stderr)
    return r.returncode


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("verdict", choices=["accepted", "rejected"])
    ap.add_argument("--family", required=True)
    ap.add_argument("--project", required=True)
    ap.add_argument("--note", default="")
    ap.add_argument("--build", default="",
                    help="rejected build dir (with index.html) to mine")
    ap.add_argument("--accepted", nargs="*", default=None,
                    help="accepted build dirs to diff against")
    args = ap.parse_args()
    py = sys.executable

    cmd = [py, os.path.join(HERE, "taste_profile.py"), "record",
           "--verdict", args.verdict, "--family", args.family,
           "--project", args.project]
    if args.note:
        cmd += ["--note", args.note]
    rc = run(cmd)
    if rc != 0:
        return rc

    if args.verdict == "rejected" and args.build:
        accepted = args.accepted
        if not accepted:
            accepted = [os.path.join(EXAMPLES, n) for n in DEFAULT_ACCEPTED
                        if os.path.isfile(os.path.join(EXAMPLES, n))]
        print("\n--- rule miner: candidate rules from this rejection ---")
        print("(candidates only - a human approves which become rules)")
        rc = run([py, os.path.join(HERE, "rule_miner.py"), args.build,
                  "--accepted", *accepted])
        if rc != 0:
            print("rule miner produced no candidates (or failed); verdict still recorded")
    return 0


if __name__ == "__main__":
    sys.exit(main())
