#!/usr/bin/env python3
"""Token drift: DESIGN.md is a contract, not a diary.

Reads the token frontmatter from DESIGN.md (hex values listed there) and
scans the code for hex colors and font sizes that are not in the
frontmatter. Off-token values are drift: either the token frontmatter
grows a token with a job, or the code comes back on-token.

Usage: token_drift.py <project> [--design DESIGN.md]
Exit 0 on-token, 2 drift, 1 no DESIGN.md. Stdlib only.
"""
import argparse
import collections
import os
import re
import sys

HEX = re.compile(r"#[0-9a-fA-F]{6}\b")
OKLCH = re.compile(r"oklch\([^)]+\)")


def norm_oklch(s):
    return re.sub(r"\s+", "", s.lower())
SIZE = re.compile(r"font-size\s*:\s*(\d+(?:\.\d+)?px)")
EXTS = (".css", ".scss", ".html", ".jsx", ".tsx", ".vue", ".svelte")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--design", default="DESIGN.md")
    args = ap.parse_args()
    design = os.path.join(args.project, args.design)
    if not os.path.isfile(design):
        print(f"token drift: no {args.design} in project; scaffold one with mode.py init")
        return 1
    dtext = open(design, encoding="utf-8", errors="replace").read()
    tokens = {h.lower() for h in HEX.findall(dtext)} | {norm_oklch(o) for o in OKLCH.findall(dtext)}
    sizes = {s for s in SIZE.findall(dtext)}
    if not tokens:
        print("token drift: DESIGN.md lists no color tokens; fill the token frontmatter first")
        return 1
    drift = collections.Counter()
    size_drift = collections.Counter()
    for root, dirs, fs in os.walk(args.project):
        dirs[:] = [d for d in dirs if d not in ("node_modules", ".git", "dist", "build")]
        for fn in fs:
            if not fn.lower().endswith(EXTS):
                continue
            p = os.path.join(root, fn)
            if os.path.abspath(p) == os.path.abspath(design):
                continue
            try:
                text = open(p, encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            for h in HEX.findall(text):
                if h.lower() not in tokens:
                    drift[h.lower()] += 1
            for o in OKLCH.findall(text):
                if norm_oklch(o) not in tokens:
                    drift[norm_oklch(o)] += 1
            if sizes:
                for s in SIZE.findall(text):
                    if s not in sizes:
                        size_drift[s] += 1
    if not drift and not size_drift:
        print(f"token drift: clean ({len(tokens)} tokens, all code on-token)")
        return 0
    for h, c in drift.most_common(15):
        print(f"[off-token color] {h} used {c}x, not in DESIGN.md")
    for s, c in size_drift.most_common(10):
        print(f"[off-token size] font-size {s} used {c}x, not in the type ladder")
    print(f"token drift: {len(drift)} color(s), {len(size_drift)} size(s) off-token")
    return 2


if __name__ == "__main__":
    sys.exit(main())
