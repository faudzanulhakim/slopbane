#!/usr/bin/env python3
"""Icon consistency checker: one drawn family, mechanically verified.

Scans inline SVGs in UI files and reports family drift: mixed
viewBox grids, mixed stroke widths, mixed fill/stroke styles. The
icon system (references/assets.md) allows exactly one family per
product plus fetched brand marks; this makes that checkable.

Usage: icon_check.py <paths>
Exit 0 one family, 2 drift. Stdlib only.
"""
import argparse
import collections
import os
import re
import sys

SVG = re.compile(r"<svg\b[^>]*>", re.IGNORECASE)
VIEWBOX = re.compile(r"viewBox=[\"']([^\"']+)[\"']")
STROKE_W = re.compile(r"stroke-width=[\"']?([\d.]+)")
EXTS = (".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    args = ap.parse_args()
    grids = collections.Counter()
    strokes = collections.Counter()
    styles = collections.Counter()
    total = 0
    files = []
    for p in args.paths:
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
        for m in SVG.finditer(text):
            tag = m.group(0)
            total += 1
            vb = VIEWBOX.search(tag)
            grids[vb.group(1) if vb else "(none)"] += 1
            sw = STROKE_W.search(tag)
            if sw:
                strokes[sw.group(1)] += 1
            if 'fill="none"' in tag or "fill='none'" in tag:
                styles["stroke"] += 1
            elif "fill=" in tag:
                styles["fill"] += 1
            else:
                styles["default"] += 1
    if total == 0:
        print("icon check: no inline SVGs found")
        return 0
    findings = []
    if len(grids) > 1:
        findings.append(f"[icon-grid-drift] {len(grids)} viewBox grids in one product: {dict(grids)}")
    if len(strokes) > 1:
        findings.append(f"[icon-stroke-drift] stroke widths mixed: {dict(strokes)}")
    if styles.get("stroke") and styles.get("fill"):
        findings.append(f"[icon-style-mix] stroke icons and fill icons mixed: {dict(styles)}")
    if not findings:
        print(f"icon check: {total} SVGs, one family (grid {list(grids)[0]}, stroke {list(strokes) or ['default']})")
        return 0
    for f in findings:
        print(f)
    print(f"icon check: {len(findings)} drift finding(s) across {total} SVGs")
    return 2


if __name__ == "__main__":
    sys.exit(main())
