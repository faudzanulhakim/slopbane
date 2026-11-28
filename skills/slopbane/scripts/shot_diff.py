#!/usr/bin/env python3
"""Screenshot regression: pixel-diff two shot directories.

Capture with scripts/browser_gate.mjs --shots <dir> (or any tool that
writes PNGs), approve a baseline dir, then diff later captures
against it. Reports per-file changed-pixel share; fails over the
threshold so a layout shift cannot slip through a green detector.

Usage:
  shot_diff.py <baseline-dir> <current-dir> [--threshold 0.5]
Threshold is percent of pixels changed (default 0.5).
Exit 0 within threshold, 2 regression, 1 infra error.
Stdlib only (PNG decoder shared with deep_scan).
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deep_scan import decode_png


def _rows_rgb(path):
    width, height, channels, colortype, palette, rows = decode_png(path)
    out = []
    for row in rows:
        line = []
        for x in range(width):
            off = x * channels
            if colortype == 3:
                line.append(palette[row[off]] if palette else (row[off],) * 3)
            elif colortype == 0:
                line.append((row[off],) * 3)
            else:
                line.append(tuple(row[off:off + 3]))
        out.append(line)
    return width, height, out


def diff_pct(a_path, b_path):
    aw, ah, arows = _rows_rgb(a_path)
    bw, bh, brows = _rows_rgb(b_path)
    if (aw, ah) != (bw, bh):
        return 100.0, f"size changed {aw}x{ah} -> {bw}x{bh}"
    total = aw * ah
    changed = 0
    for y in range(ah):
        for x in range(aw):
            pa, pb = arows[y][x], brows[y][x]
            if abs(pa[0] - pb[0]) > 8 or abs(pa[1] - pb[1]) > 8 or abs(pa[2] - pb[2]) > 8:
                changed += 1
    return changed / total * 100, ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("baseline")
    ap.add_argument("current")
    ap.add_argument("--threshold", type=float, default=0.5)
    args = ap.parse_args()
    if not os.path.isdir(args.baseline) or not os.path.isdir(args.current):
        print("shot_diff: both arguments must be directories")
        return 1
    names = sorted(f for f in os.listdir(args.baseline) if f.endswith(".png"))
    if not names:
        print("shot_diff: no PNGs in baseline dir")
        return 1
    worst = 0.0
    failed = False
    for name in names:
        cur = os.path.join(args.current, name)
        if not os.path.isfile(cur):
            print(f"{name}: MISSING in current")
            failed = True
            continue
        try:
            pct, note = diff_pct(os.path.join(args.baseline, name), cur)
        except Exception as e:
            print(f"{name}: cannot decode ({e})")
            failed = True
            continue
        worst = max(worst, pct)
        mark = "FAIL" if pct > args.threshold else "ok"
        if pct > args.threshold:
            failed = True
        print(f"{name}: {pct:.2f}% pixels changed {note} [{mark}]")
    print(f"shot_diff: worst {worst:.2f}% (threshold {args.threshold}%)")
    return 2 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
