#!/usr/bin/env python3
"""Comp spec: measure a reference screenshot into a buildable spec.

Turns a comp (user example, approved mock, reference capture) into
numbers a build can be checked against:
  - dominant palette with roles (ground, surface, ink, accent candidates)
  - layout bands: horizontal bands segmented by row color profile,
    each with its dominant color and height share
  - region grid: 4x4 cells with dominant color (where ink sits)
  - text bands: row clusters with high edge density (where type lives),
    with band heights as a type-rhythm estimate

This is measurement, not taste: the spec says what the comp IS, the
direction round decides what the build takes from it. Pair with
comp_gate.py to verify the build against the comp.

Usage: comp_spec.py <comp.png> [--json]
Exit 0 ok, 1 infra error. Stdlib only.
"""
# slopbane-disable console-log: CLI analyzer; printed measurements are the product
import argparse
import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deep_scan import decode_png


def rgb_rows(path):
    width, height, channels, colortype, palette, rows = decode_png(path)
    out = []
    for row in rows:
        line = []
        for x in range(width):
            off = x * channels
            if colortype == 3:
                idx = row[off] * 3
                line.append((palette[idx], palette[idx + 1], palette[idx + 2]))
            elif channels >= 3:
                line.append((row[off], row[off + 1], row[off + 2]))
            else:
                v = row[off]
                line.append((v, v, v))
        out.append(line)
    return width, height, out


def hexof(rgb):
    return "#%02x%02x%02x" % rgb


def dominant(pixels, top=8):
    counts = collections.Counter()
    for r, g, b in pixels:
        counts[(r // 16 * 16, g // 16 * 16, b // 16 * 16)] += 1
    total = sum(counts.values()) or 1
    return [{"hex": hexof(c), "share_pct": round(100.0 * n / total, 1)}
            for c, n in counts.most_common(top)]


def spec(path):
    w, h, rows = rgb_rows(path)
    step = max(1, (w * h) // 200000)
    sampled = []
    for y in range(0, h, step):
        for x in range(0, w, step):
            sampled.append(rows[y][x])
    palette = dominant(sampled)
    # Roles: most common = ground; darkest common = ink; most saturated
    # with share >= 1% = accent candidate.
    def lum(hexs):
        r, g, b = (int(hexs[i:i + 2], 16) for i in (1, 3, 5))
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    def sat(hexs):
        r, g, b = (int(hexs[i:i + 2], 16) / 255 for i in (1, 3, 5))
        mx, mn = max(r, g, b), min(r, g, b)
        return 0 if mx == mn else (mx - mn) / (1 - abs(mx + mn - 1) or 1)

    roles = {"ground": palette[0]["hex"] if palette else None}
    dark = [p for p in palette if lum(p["hex"]) < 90]
    roles["ink"] = dark[0]["hex"] if dark else None
    acc = [p for p in palette if p["share_pct"] >= 1 and sat(p["hex"]) > 0.35]
    roles["accent"] = acc[0]["hex"] if acc else None
    # Layout bands: group consecutive rows by their dominant color bucket.
    row_dom = []
    for y in range(h):
        c = collections.Counter()
        for x in range(0, w, max(1, w // 200)):
            r, g, b = rows[y][x]
            c[(r // 32, g // 32, b // 32)] += 1
        row_dom.append(c.most_common(1)[0][0])
    bands = []
    start = 0
    for y in range(1, h + 1):
        if y == h or row_dom[y] != row_dom[start]:
            if y - start >= max(4, h // 100):
                mid = rows[(start + y) // 2][w // 2]
                bands.append({
                    "y0_pct": round(100.0 * start / h, 1),
                    "y1_pct": round(100.0 * y / h, 1),
                    "height_pct": round(100.0 * (y - start) / h, 1),
                    "dominant": hexof(mid),
                })
            start = y
    # Region grid 4x4 dominant colors.
    grid = []
    for cy in range(4):
        row_cells = []
        for cx in range(4):
            px = []
            for y in range(cy * h // 4, (cy + 1) * h // 4, max(1, h // 200)):
                for x in range(cx * w // 4, (cx + 1) * w // 4, max(1, w // 200)):
                    px.append(rows[y][x])
            row_cells.append(dominant(px, 1)[0]["hex"] if px else None)
        grid.append(row_cells)
    # Text bands: rows whose horizontal edge density is high.
    edge_rows = []
    for y in range(h):
        edges = 0
        prev = None
        for x in range(0, w, 2):
            r, g, b = rows[y][x]
            v = r + g + b
            if prev is not None and abs(v - prev) > 90:
                edges += 1
            prev = v
        edge_rows.append(edges)
    threshold = max(4, int(0.02 * (w // 2)))
    text_bands = []
    start = None
    for y in range(h + 1):
        hot = y < h and edge_rows[y] >= threshold
        if hot and start is None:
            start = y
        if not hot and start is not None:
            if y - start >= 6:
                text_bands.append({"y0_pct": round(100.0 * start / h, 1),
                                   "height_px": y - start})
            start = None
    return {
        "size": [w, h],
        "palette": palette,
        "roles": roles,
        "layout_bands": bands[:12],
        "region_grid": grid,
        "text_bands": text_bands[:20],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("comp")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    try:
        s = spec(args.comp)
    except (OSError, ValueError) as e:
        print(f"comp spec infra error: {e}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(s, indent=2))
        return 0
    print(f"comp spec: {s['size'][0]}x{s['size'][1]}")
    print("palette (dominant first):")
    for p in s["palette"]:
        print(f"  {p['hex']}  {p['share_pct']}%")
    print(f"roles: ground {s['roles']['ground']}, ink {s['roles']['ink']}, accent {s['roles']['accent']}")
    print("layout bands (top to bottom):")
    for b in s["layout_bands"]:
        print(f"  {b['y0_pct']:5.1f}%..{b['y1_pct']:5.1f}%  h={b['height_pct']:.1f}%  {b['dominant']}")
    print("region grid (4x4 dominant):")
    for row in s["region_grid"]:
        print("  " + "  ".join(str(c) for c in row))
    print(f"text bands: {len(s['text_bands'])} (heights px: "
          + ", ".join(str(t["height_px"]) for t in s["text_bands"][:12]) + ")")
    return 0


if __name__ == "__main__":
    sys.exit(main())
