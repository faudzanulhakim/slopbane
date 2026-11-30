#!/usr/bin/env python3
"""Comp gate: a reference image is a measured contract, not a mood board.

Compares a build screenshot against the comp (the user's example, an
approved mock, a reference capture) with three readings:
  - SSIM structural similarity (windowed, grayscale)
  - masked pixel mismatch share (rect masks exclude logos/photos/dynamic
    areas that legitimately differ)
  - a region grid: per-cell SSIM + mismatch, worst cells named, so the
    next fix pass knows WHERE the build diverges

PASS needs SSIM >= --min-ssim (default 0.72) and masked mismatch
<= --max-mismatch (default 8%). Hard veto: any grid cell under 0.30
SSIM means a whole region is wrong regardless of the global score.

Usage:
  comp_gate.py <comp.png> <build.png> [--mask x,y,w,h ...]
               [--min-ssim 0.72] [--max-mismatch 8] [--json]
Exit 0 pass, 2 fail, 1 infra error. Stdlib only.
"""
# slopbane-disable console-log: CLI gate; printed verdicts are the product
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deep_scan import decode_png

C1 = (0.01 * 255) ** 2
C2 = (0.03 * 255) ** 2


def gray_rows(path):
    width, height, channels, colortype, palette, rows = decode_png(path)
    out = []
    for row in rows:
        line = []
        for x in range(width):
            off = x * channels
            if colortype == 3:
                idx = row[off] * 3
                r, g, b = palette[idx], palette[idx + 1], palette[idx + 2]
            elif channels >= 3:
                r, g, b = row[off], row[off + 1], row[off + 2]
            else:
                r = g = b = row[off]
            line.append(0.2126 * r + 0.7152 * g + 0.0722 * b)
        out.append(line)
    return width, height, out


def ssim_window(a, b):
    n = len(a)
    if n == 0:
        return 1.0
    ma = sum(a) / n
    mb = sum(b) / n
    va = sum((v - ma) ** 2 for v in a) / n
    vb = sum((v - mb) ** 2 for v in b) / n
    cov = sum((a[i] - ma) * (b[i] - mb) for i in range(n)) / n
    num = (2 * ma * mb + C1) * (2 * cov + C2)
    den = (ma * ma + mb * mb + C1) * (va + vb + C2)
    return num / den if den else 1.0


def compare(comp_path, build_path, masks):
    w1, h1, g1 = gray_rows(comp_path)
    w2, h2, g2 = gray_rows(build_path)
    w, h = min(w1, w2), min(h1, h2)
    if w == 0 or h == 0:
        raise ValueError("empty image")
    masked = [[False] * w for _ in range(h)]
    for (mx, my, mw, mh) in masks:
        for y in range(max(0, my), min(h, my + mh)):
            for x in range(max(0, mx), min(w, mx + mw)):
                masked[y][x] = True
    # Windowed SSIM over 16x16 windows, masked pixels excluded.
    win = 16
    scores = []
    mismatch = 0
    counted = 0
    for wy in range(0, h, win):
        for wx in range(0, w, win):
            a, b = [], []
            for y in range(wy, min(h, wy + win)):
                for x in range(wx, min(w, wx + win)):
                    if masked[y][x]:
                        continue
                    a.append(g1[y][x])
                    b.append(g2[y][x])
                    counted += 1
                    if abs(g1[y][x] - g2[y][x]) > 24:
                        mismatch += 1
            if len(a) >= 16:
                scores.append(ssim_window(a, b))
    ssim = sum(scores) / len(scores) if scores else 1.0
    mismatch_pct = 100.0 * mismatch / counted if counted else 0.0
    # Region grid 4x4: per-cell SSIM + mismatch.
    cells = []
    for cy in range(4):
        for cx in range(4):
            x0, x1 = cx * w // 4, (cx + 1) * w // 4
            y0, y1 = cy * h // 4, (cy + 1) * h // 4
            a, b = [], []
            mm = 0
            for y in range(y0, y1):
                for x in range(x0, x1):
                    if masked[y][x]:
                        continue
                    a.append(g1[y][x])
                    b.append(g2[y][x])
                    if abs(g1[y][x] - g2[y][x]) > 24:
                        mm += 1
            if not a:
                continue
            cells.append({
                "cell": f"r{cy + 1}c{cx + 1}",
                "ssim": round(ssim_window(a, b), 3),
                "mismatch_pct": round(100.0 * mm / len(a), 1),
            })
    cells.sort(key=lambda c: c["ssim"])
    return {
        "ssim": round(ssim, 4),
        "mismatch_pct": round(mismatch_pct, 2),
        "worst_cells": cells[:3],
        "veto_cells": [c for c in cells if c["ssim"] < 0.30],
        "size": [w, h],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("comp")
    ap.add_argument("build")
    ap.add_argument("--mask", action="append", default=[],
                    help="x,y,w,h rectangle to exclude (repeatable)")
    ap.add_argument("--min-ssim", type=float, default=0.72)
    ap.add_argument("--max-mismatch", type=float, default=8.0)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    masks = []
    for m in args.mask:
        parts = [int(v) for v in m.split(",")]
        if len(parts) != 4:
            print(f"bad mask: {m} (want x,y,w,h)", file=sys.stderr)
            return 1
        masks.append(tuple(parts))
    try:
        r = compare(args.comp, args.build, masks)
    except (OSError, ValueError) as e:
        print(f"comp gate infra error: {e}", file=sys.stderr)
        return 1
    passed = (r["ssim"] >= args.min_ssim and r["mismatch_pct"] <= args.max_mismatch
              and not r["veto_cells"])
    if args.json:
        print(json.dumps({**r, "pass": passed}, indent=2))
    else:
        verdict = "COMP PASS" if passed else "COMP FAIL"
        print(f"{verdict}: SSIM {r['ssim']:.3f} (min {args.min_ssim}), "
              f"masked mismatch {r['mismatch_pct']:.1f}% (max {args.max_mismatch}%)")
        for c in r["worst_cells"]:
            print(f"  worst {c['cell']}: SSIM {c['ssim']:.3f}, mismatch {c['mismatch_pct']:.1f}%")
        for c in r["veto_cells"]:
            print(f"  VETO {c['cell']}: SSIM {c['ssim']:.3f} - a whole region is wrong")
    return 0 if passed else 2


if __name__ == "__main__":
    sys.exit(main())
