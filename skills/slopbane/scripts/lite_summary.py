#!/usr/bin/env python3
"""Summarize script output for lite mode: counts, verdict lines, head/tail.

Usage: command 2>&1 | python3 lite_summary.py [--lines 40]
Keeps PASS/FAIL/ERROR/verdict lines plus the first and last lines, so a
long gate or selftest log costs tens of lines of context, not thousands.
"""
import argparse
import re
import sys

KEY = re.compile(r"\b(PASS|FAIL|ERROR|WARN|verdict|score|findings?|"
                 r"checks? passed|rc=|exit)\b", re.I)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lines", type=int, default=40)
    args = ap.parse_args()
    lines = sys.stdin.read().splitlines()
    total = len(lines)
    if total <= args.lines:
        print("\n".join(lines))
        return 0
    key = [ln for ln in lines if KEY.search(ln)]
    head = lines[:5]
    tail = lines[-5:]
    shown = []
    for ln in head + key + tail:
        if ln not in shown:
            shown.append(ln)
    shown = shown[:args.lines]
    print(f"[lite_summary: {total} lines -> {len(shown)} shown, "
          f"{len(key)} verdict lines]")
    print("\n".join(shown))
    return 0


if __name__ == "__main__":
    sys.exit(main())
