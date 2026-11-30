#!/usr/bin/env python3
"""Wiring preservation: a redesign must not silently lose connections.

Inventories a page's wiring (link hrefs, script/img srcs, element ids,
form actions) and diffs two snapshots, so a redesign can prove it kept
every connection the original had. Added wiring is fine; lost wiring
is a finding.

Usage:
  wiring.py <before> <after>          diff two files or directories
  wiring.py --snapshot <path>         print the inventory as JSON
Exit 0 nothing lost, 2 wiring lost, 1 infra error. Stdlib only.
"""
# slopbane-disable console-log: CLI checker; printed verdicts are the product
import argparse
import json
import os
import re
import sys

EXTS = (".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte", ".astro")
HREF_RX = re.compile(r"""href\s*=\s*["']([^"']+)["']""")
SRC_RX = re.compile(r"""src\s*=\s*["']([^"']+)["']""")
ID_RX = re.compile(r"""\bid\s*=\s*["']([^"']+)["']""")
ACTION_RX = re.compile(r"""action\s*=\s*["']([^"']+)["']""")


def inventory(path):
    files = []
    if os.path.isdir(path):
        for root, _dirs, names in os.walk(path):
            for n in names:
                if n.lower().endswith(EXTS):
                    files.append(os.path.join(root, n))
    elif os.path.isfile(path):
        files = [path]
    inv = {"hrefs": set(), "srcs": set(), "ids": set(), "actions": set()}
    for f in files:
        text = open(f, encoding="utf-8", errors="replace").read()
        inv["hrefs"].update(HREF_RX.findall(text))
        inv["srcs"].update(SRC_RX.findall(text))
        inv["ids"].update(ID_RX.findall(text))
        inv["actions"].update(ACTION_RX.findall(text))
    return {k: sorted(v) for k, v in inv.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--snapshot", metavar="PATH")
    args = ap.parse_args()
    if args.snapshot:
        print(json.dumps(inventory(args.snapshot), indent=2))
        return 0
    if len(args.paths) != 2:
        ap.print_usage(sys.stderr)
        print("error: give <before> <after>, or --snapshot <path>", file=sys.stderr)
        return 1
    before = inventory(args.paths[0])
    after = inventory(args.paths[1])
    lost = []
    for kind in ("hrefs", "srcs", "ids", "actions"):
        for item in before[kind]:
            if item not in after[kind]:
                lost.append(f"{kind[:-1]} lost: {item}")
    if lost:
        print(f"WIRING FAIL: {len(lost)} connection(s) present before are gone after:")
        for line in lost:
            print(f"  {line}")
        return 2
    total = sum(len(v) for v in before.values())
    print(f"WIRING PASS: all {total} connections from before are still present after")
    return 0


if __name__ == "__main__":
    sys.exit(main())
