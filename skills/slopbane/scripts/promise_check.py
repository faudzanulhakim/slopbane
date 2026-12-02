#!/usr/bin/env python3
"""Measured vs promised: DESIGN.md is a contract, the render must keep it.

Field lesson (2026-12-02): builds drift from their own DESIGN.md in ways
token checks cannot see - the spec promises a dark ground and the render
ships light, the accent token names one hue family and the dominant
surface paints another. Token compliance (spec_compliance.py) checks the
code against the tokens; this check measures the RENDER against the
promise:

  - ground lightness: a dark ground token (HSL lightness < 0.30) must
    render dark (mean lightness <= 0.55); a light ground token (> 0.70)
    must render light (mean lightness >= 0.45). Mid-tone promises are
    not judged - the render has room to breathe.
  - dominant surface: when one flat color covers > 40% of the render,
    it must sit near the promised ground (RGB distance <= 140).
  - accent hue: when the dominant surface is saturated and covers
    > 30% of the render, its hue must sit within 60 degrees of the
    promised accent token's hue.

Measurements come from deep_scan's screenshot analysis (bucketed pixel
shares), so the numbers match the deep gate exactly.

Usage: promise_check.py <project> --shot <png>
Exit 0 = promise kept, 2 = mismatch, 1 = nothing to measure (no tokens
or no screenshot). Stdlib only.
"""
# slopbane-disable console-log: CLI checker; printed verdicts are the product
import argparse
import importlib.util
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load_deep_scan():
    spec = importlib.util.spec_from_file_location(
        "deep_scan", os.path.join(HERE, "deep_scan.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def norm_hex(h):
    h = h.lower()
    if len(h) == 4:
        return "#" + "".join(c * 2 for c in h[1:])
    return h[:7]


def parse_named_tokens(design_path):
    """Tokens table -> {token-name-lower: hex}. Same table shape as
    spec_compliance.py, but keeps the name so ground/accent can be found."""
    tokens = {}
    try:
        text = open(design_path, encoding="utf-8", errors="replace").read()
    except OSError:
        return tokens
    in_tokens = False
    for line in text.splitlines():
        if re.match(r"^##\s+Tokens\b", line, re.I):
            in_tokens = True
            continue
        if in_tokens and re.match(r"^##\s+", line):
            break
        if not in_tokens or not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2 or cells[0].lower() in ("token", "---"):
            continue
        m = re.search(r"#[0-9a-fA-F]{3,8}\b", cells[1])
        if m:
            tokens[cells[0].lower()] = norm_hex(m.group(0))
    return tokens


def find_token(tokens, names):
    for name in names:
        for key, val in tokens.items():
            if name in key:
                return val
    return None


def hex_rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def lightness(rgb):
    return (max(rgb) + min(rgb)) / 2 / 255


def hue_sat(rgb):
    r, g, b = (c / 255 for c in rgb)
    mx, mn = max(r, g, b), min(r, g, b)
    if mx == mn:
        return 0.0, 0.0
    d = mx - mn
    sat = d / mx if mx else 0.0
    if mx == r:
        hue = (60 * ((g - b) / d) + 360) % 360
    elif mx == g:
        hue = 60 * ((b - r) / d) + 120
    else:
        hue = 60 * ((r - g) / d) + 240
    return hue, sat


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--shot", required=True)
    args = ap.parse_args()

    design = os.path.join(args.project, "DESIGN.md")
    if not os.path.isfile(design) or not os.path.isfile(args.shot):
        print("promise check: nothing to measure (no DESIGN.md or no screenshot)")
        return 1
    tokens = parse_named_tokens(design)
    ground = find_token(tokens, ("--ground", "--bg", "--background", "--paper", "--surface"))
    accent = find_token(tokens, ("--accent", "--primary", "--brand"))
    if not ground and not accent:
        print("promise check: nothing to measure (no ground/accent token in DESIGN.md)")
        return 1

    deep = load_deep_scan()
    _score, _findings, meta = deep.analyze_shot(args.shot)
    if not meta:
        print("promise check: nothing to measure (screenshot unreadable)")
        return 1

    problems = []
    mean_light = meta.get("mean_lightness")
    dominant_rgb = meta.get("dominant_rgb")
    dominant_share = meta.get("dominant_share", 0)

    if ground and mean_light is not None:
        promised = lightness(hex_rgb(ground))
        if promised < 0.30 and mean_light > 0.55:
            problems.append(
                f"ground promised dark ({ground}, lightness {promised:.2f}) "
                f"but render measures light (mean lightness {mean_light:.2f})")
        elif promised > 0.70 and mean_light < 0.45:
            problems.append(
                f"ground promised light ({ground}, lightness {promised:.2f}) "
                f"but render measures dark (mean lightness {mean_light:.2f})")
        if dominant_rgb and dominant_share > 0.40:
            grgb = hex_rgb(ground)
            dist = math.sqrt(sum((a - b) ** 2 for a, b in zip(grgb, dominant_rgb)))
            if dist > 140:
                problems.append(
                    f"dominant surface {dominant_rgb} covers {dominant_share:.0%} of the render "
                    f"but sits {dist:.0f} RGB units from promised ground {ground}")

    if accent and dominant_rgb and dominant_share > 0.30:
        ahue, asat = hue_sat(hex_rgb(accent))
        dhue, dsat = hue_sat(tuple(dominant_rgb))
        if asat > 0.35 and dsat > 0.35:
            gap = abs(ahue - dhue) % 360
            gap = min(gap, 360 - gap)
            if gap > 60:
                problems.append(
                    f"accent promised hue {ahue:.0f}deg ({accent}) but the dominant "
                    f"saturated surface measures hue {dhue:.0f}deg")

    if problems:
        print(f"promise check: {len(problems)} mismatch(es) - the render broke the DESIGN.md promise")
        for p in problems:
            print(f"  - {p}")
        return 2
    print("promise check: render keeps the DESIGN.md promise "
          f"(mean lightness {mean_light}, dominant {dominant_rgb} at {dominant_share:.0%})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
