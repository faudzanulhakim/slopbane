#!/usr/bin/env python3
"""Motion audit: animation slop, measured.

Checks:
  layout-animation    animating width/height/top/left/margin (jank + tell)
  reduced-motion      animations present but no prefers-reduced-motion anywhere
  animation-sprawl    more than 6 distinct keyframe animations in one project
  infinite-decoration infinite animations on non-loading elements
Exit 0 clean, 2 findings. Stdlib only.
"""
import argparse
import os
import re
import sys

EXTS = (".css", ".scss", ".html", ".jsx", ".tsx", ".vue", ".svelte")
LAYOUT_PROP = re.compile(r"(transition|animation)[^;}{]*\b(width|height|top|left|right|bottom|margin|padding)\b")
KEYFRAMES = re.compile(r"@keyframes\s+([\w-]+)")
INFINITE = re.compile(r"animation[^;}{]*\binfinite\b")
LOADER_HINT = re.compile(r"(spin|loader|loading|skeleton|pulse|progress)", re.IGNORECASE)


def audit(paths):
    findings = []
    keyframes = set()
    reduced = False
    has_motion = False
    files = []
    for p in paths:
        if os.path.isdir(p):
            for root, dirs, fs in os.walk(p):
                dirs[:] = [d for d in dirs if d not in ("node_modules", ".git", "dist", "build")]
                files += [os.path.join(root, f) for f in fs if f.lower().endswith(EXTS)]
        elif os.path.isfile(p):
            files.append(p)
    for f in files:
        try:
            text = open(f, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        if "prefers-reduced-motion" in text:
            reduced = True
        if re.search(r"@keyframes|animation\s*:|transition\s*:", text):
            has_motion = True
        keyframes.update(KEYFRAMES.findall(text))
        for i, line in enumerate(text.splitlines(), 1):
            if LAYOUT_PROP.search(line):
                findings.append(f"{f}:{i} [layout-animation] animating a layout property: {line.strip()[:80]}")
            if INFINITE.search(line) and not LOADER_HINT.search(line):
                findings.append(f"{f}:{i} [infinite-decoration] infinite animation outside a loader: {line.strip()[:80]}")
    if has_motion and not reduced:
        findings.append("[reduced-motion] project animates but never honors prefers-reduced-motion")
    if len(keyframes) > 6:
        findings.append(f"[animation-sprawl] {len(keyframes)} distinct keyframe animations; motion has no single signature")
    return findings


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    args = ap.parse_args()
    findings = audit(args.paths)
    if not findings:
        print("motion audit: clean")
        return 0
    for f in findings:
        print(f)
    print(f"motion audit: {len(findings)} finding(s)")
    return 2


if __name__ == "__main__":
    sys.exit(main())
