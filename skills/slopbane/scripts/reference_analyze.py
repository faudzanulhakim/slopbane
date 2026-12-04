#!/usr/bin/env python3
"""Analyze reference screenshots: palette, density, token candidates.

The screenshot pipeline for reference research: save real product
screenshots into <project>/.slopbane/refs/, then run this to extract
measurable visual traits (dominant palette, near-gray share, saturation
profile, edge density as a density proxy) and token candidates with
WCAG contrast ratios. Research becomes numbers, not vibes.

Usage:
  reference_analyze.py <project>            # analyze .slopbane/refs/*.{png,jpg,jpeg,webp}
  reference_analyze.py --png <file>         # analyze one screenshot (png, jpg, or webp)
  reference_analyze.py <project> --distance <build-shot.png>
      # phash distance from build shot to each reference (clone check)
Exit 0 ok, 2 clone-close (distance mode), 1 infra error. PNG decodes
with the stdlib; JPG/WebP need Pillow (pip install Pillow) and fail
with a clear message without it.
"""
# slopbane-disable console-log: CLI analyzer; printed measurements are the product
import argparse
import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from phash import dhash, load_image


def pixels(path):
    width, height, rows = load_image(path)
    step = max(1, (width * height) // 120000)
    counts = collections.Counter()
    total = 0
    seen = 0
    edges = 0
    prev = None
    for row in rows:
        for rgb in row:
            seen += 1
            if seen % step:
                continue
            counts[(rgb[0] // 16, rgb[1] // 16, rgb[2] // 16)] += 1
            if prev is not None and sum(abs(a - b) for a, b in zip(rgb, prev)) > 90:
                edges += 1
            prev = rgb
            total += 1
    return width, height, counts, total, edges


def rel_luminance(r, g, b):
    def f(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contrast(rgb1, rgb2):
    l1, l2 = rel_luminance(*rgb1), rel_luminance(*rgb2)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def apca_lc(fg, bg):
    """APCA 0.98G lightness contrast Lc for fg text on bg. fg/bg = (r,g,b) 0-255.
    |Lc| >= 75 body text, >= 60 large text, >= 45 UI components, < 30 invisible.
    WCAG ratios misjudge saturated colors; APCA models perceived contrast."""
    def y(c):
        r, g, b = (v / 255.0 for v in c)
        yy = (r ** 2.4) * 0.2126729 + (g ** 2.4) * 0.7151522 + (b ** 2.4) * 0.0721750
        if yy <= 0.022:
            yy += (0.022 - yy) ** 1.414
        return yy
    txt_y, bg_y = y(fg), y(bg)
    if abs(bg_y - txt_y) < 0.0005:
        return 0.0
    if bg_y > txt_y:  # dark text on light bg
        sapc = (bg_y ** 0.56 - txt_y ** 0.57) * 1.14
        return 0.0 if sapc < 0.1 else (sapc - 0.027) * 100
    sapc = (bg_y ** 0.65 - txt_y ** 0.62) * 1.14  # light text on dark bg
    return 0.0 if sapc > -0.1 else (sapc + 0.027) * 100


def analyze(path):
    w, h, counts, total, edges = pixels(path)
    top = counts.most_common(8)
    grays = sum(c for (r, g, b), c in counts.items() if abs(r - g) <= 1 and abs(g - b) <= 1)
    sat = 0
    for (r, g, b), c in counts.items():
        mx, mn = max(r, g, b), min(r, g, b)
        if mx and (mx - mn) / mx > 0.6:
            sat += c
    density = edges / max(1, total)
    print(f"{os.path.basename(path)}: {w}x{h}, {len(counts)} color buckets, near-gray {grays/total:.0%}, saturated {sat/total:.0%}, edge density {density:.2f} ({'dense' if density > 0.22 else 'medium' if density > 0.12 else 'sparse'})")
    print("  dominant palette -> token candidates (contrast vs white / vs black):")
    for (r, g, b), c in top[:6]:
        rgb = (r * 16 + 8, g * 16 + 8, b * 16 + 8)
        print(f"    #{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}  {c/total:.0%}  WCAG vs #fff {contrast(rgb, (255,255,255)):.1f}:1 vs #000 {contrast(rgb, (0,0,0)):.1f}:1  APCA Lc on white {abs(apca_lc(rgb, (255,255,255))):.0f} on black {abs(apca_lc(rgb, (0,0,0))):.0f}")
    return {"gray": grays / total, "sat": sat / total, "density": density}


IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project", nargs="?")
    ap.add_argument("--png")
    ap.add_argument("--distance", metavar="BUILD_SHOT")
    args = ap.parse_args()
    if args.png:
        try:
            analyze(args.png)
        except (ValueError, OSError) as e:
            print(f"reference_analyze: cannot decode {args.png} ({e})", file=sys.stderr)
            return 1
        return 0
    if not args.project:
        ap.print_help()
        return 1
    refs = os.path.join(args.project, ".slopbane", "refs")
    if not os.path.isdir(refs):
        print(f"no .slopbane/refs in {args.project}: save real product screenshots there first")
        return 1
    files = sorted(f for f in os.listdir(refs) if f.lower().endswith(IMAGE_EXTS))
    if not files:
        print("no image screenshots (.png/.jpg/.jpeg/.webp) in .slopbane/refs")
        return 1
    for f in files:
        try:
            analyze(os.path.join(refs, f))
        except (ValueError, OSError) as e:
            print(f"reference_analyze: cannot decode {f} ({e})", file=sys.stderr)
            return 1
    if args.distance:
        try:
            bh = dhash(args.distance)
        except (ValueError, OSError) as e:
            print(f"reference_analyze: cannot decode {args.distance} ({e})", file=sys.stderr)
            return 1
        worst = (65, None)
        for f in files:
            try:
                d = bin(bh ^ dhash(os.path.join(refs, f))).count("1")
            except (ValueError, OSError) as e:
                print(f"reference_analyze: cannot decode {f} ({e})", file=sys.stderr)
                return 1
            print(f"  distance to {f}: {d} bits")
            if d < worst[0]:
                worst = (d, f)
        if worst[0] <= 10:
            print(f"CLONE WARNING: build is {worst[0]} bits from reference {worst[1]} - too close, develop identity")
            return 2
        print(f"closest reference: {worst[1]} at {worst[0]} bits (clone threshold 10)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
