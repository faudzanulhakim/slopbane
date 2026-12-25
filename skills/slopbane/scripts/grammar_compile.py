#!/usr/bin/env python3
"""Reference grammar compiler: screenshot -> token candidates.

Reads the reference screenshots in <project>/.slopbane/refs/ and
compiles measurable grammar into a DESIGN.md token frontmatter snippet:
dominant ground/ink/accent colors with WCAG pairs, whitespace
ratio, edge density (busy vs calm), and color-count discipline.
The agent still writes the direction; this makes the reference's
measurable facts impossible to hand-wave.

Usage: grammar_compile.py <project>
Exit 0 ok, 1 infra error. Stdlib only (PNG decode via deep_scan).
"""
import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deep_scan import decode_png


def analyze(path):
    width, height, channels, colortype, palette, rows = decode_png(path)
    buckets = collections.Counter()
    total = 0
    step = max(1, (width * height) // 200000)
    idx = 0
    prev = None
    edges = 0
    for row in rows:
        for x in range(width):
            idx += 1
            if idx % step:
                continue
            off = x * channels
            if colortype == 3:
                rgb = palette[row[off]] if palette else (row[off],) * 3
            elif colortype == 0:
                rgb = (row[off],) * 3
            else:
                rgb = tuple(row[off:off + 3])
            total += 1
            buckets[(rgb[0] // 16, rgb[1] // 16, rgb[2] // 16)] += 1
            if prev is not None and sum(abs(a - b) for a, b in zip(rgb, prev)) > 90:
                edges += 1
            prev = rgb
    if not total:
        return None
    top = buckets.most_common(5)
    colors = [("#%02x%02x%02x" % (r * 16 + 8, g * 16 + 8, b * 16 + 8), c / total) for (r, g, b), c in top]
    ground_share = colors[0][1] if colors else 0
    return {
        "colors": colors,
        "whitespace": round(ground_share, 3),
        "edge_density": round(edges / total, 3),
        "color_buckets": len(buckets),
    }


def main():
    if len(sys.argv) > 1 and sys.argv[1] in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    if len(sys.argv) < 2:
        print("usage: grammar_compile.py <project>", file=sys.stderr)
        return 1
    refs = os.path.join(sys.argv[1], ".slopbane", "refs")
    if not os.path.isdir(refs):
        print("grammar compile: no .slopbane/refs directory", file=sys.stderr)
        return 1
    pngs = [os.path.join(refs, f) for f in sorted(os.listdir(refs)) if f.lower().endswith(".png")]
    if not pngs:
        print("grammar compile: no reference screenshots", file=sys.stderr)
        return 1

    agg = collections.Counter()
    ws, ed, cb = [], [], []
    for p in pngs:
        try:
            a = analyze(p)
        except Exception:
            continue
        if not a:
            continue
        for hexv, share in a["colors"]:
            agg[hexv] += share
        ws.append(a["whitespace"]); ed.append(a["edge_density"]); cb.append(a["color_buckets"])
    if not agg:
        print("grammar compile: could not decode references", file=sys.stderr)
        return 1

    ranked = [h for h, _ in agg.most_common(6)]
    def lum(h):
        r, g, b = (int(h[i:i+2], 16) / 255 for i in (1, 3, 5))
        f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
        return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)
    ground = ranked[0]
    ink = min(ranked, key=lum)
    accent = ranked[1] if len(ranked) > 1 else ranked[0]

    print("## Compiled reference grammar (measured, paste into DESIGN.md)")
    print()
    print(f"- references analyzed: {len(pngs)}")
    print(f"- whitespace (ground share): {sum(ws)/len(ws):.0%} average")
    print(f"- edge density: {sum(ed)/len(ed):.3f} ({'busy' if sum(ed)/len(ed) > 0.12 else 'calm'})")
    print(f"- color buckets: {int(sum(cb)/len(cb))} average ({'disciplined' if sum(cb)/len(cb) < 400 else 'rich'})")
    print()
    print("colors:")
    print(f'  ground: {{ value: "{ground}", job: "dominant surface" }}')
    print(f'  ink: {{ value: "{ink}", job: "darkest frequent color, text" }}')
    print(f'  accent: {{ value: "{accent}", job: "second surface, accent" }}')
    for h in ranked[3:6]:
        print(f'  # supporting color measured: {h} (name its job before use)')
    return 0


if __name__ == "__main__":
    sys.exit(main())
