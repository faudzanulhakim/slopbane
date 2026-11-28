#!/usr/bin/env python3
"""Layout skeleton extractor: the block structure of a page, matched
against known template skeletons.

Extracts the top-level block sequence (header, hero, cards row,
feature grid, testimonials, pricing, faq, cta, footer...) from HTML
and compares it to catalogued template skeletons. An exact or
near-exact match means the page is a template wearing new paint.

Usage: skeleton.py <file-or-dir>
Exit 0 no template match, 2 template skeleton matched. Stdlib only.
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deep_scan import section_kinds

TEMPLATES = {
    "saas-landing": ["nav", "hero", "logos", "features", "features", "testimonials", "pricing", "faq", "cta", "footer"],
    "saas-landing-short": ["nav", "hero", "features", "pricing", "cta", "footer"],
    "agency-onepager": ["nav", "hero", "about", "services", "work", "testimonials", "cta", "footer"],
    "product-launch": ["nav", "hero", "features", "gallery", "specs", "pricing", "faq", "footer"],
    "dashboard-shell": ["sidebar", "topbar", "stats", "chart", "table"],
    "blog-index": ["nav", "hero", "posts", "posts", "newsletter", "footer"],
}


def similarity(a, b):
    if not a or not b:
        return 0.0
    sa, sb = set(a), set(b)
    jac = len(sa & sb) / max(1, len(sa | sb))
    order = sum(1 for x, y in zip(a, b) if x == y) / max(len(a), len(b))
    return round(0.5 * jac + 0.5 * order, 3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    args = ap.parse_args()
    files = []
    for p in args.paths:
        if os.path.isdir(p):
            for root, dirs, fs in os.walk(p):
                dirs[:] = [d for d in dirs if d not in ("node_modules", ".git", "dist", "build")]
                files += [os.path.join(root, f) for f in fs if f.lower().endswith((".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte"))]
        elif os.path.isfile(p):
            files.append(p)
    worst = (0.0, None, None)
    for f in files:
        try:
            text = open(f, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        kinds = section_kinds(text)
        if len(kinds) < 3:
            continue
        for name, tpl in TEMPLATES.items():
            s = similarity(kinds, tpl)
            if s > worst[0]:
                worst = (s, name, f)
        print(f"{f}: skeleton {' > '.join(kinds)}")
    if worst[1] and worst[0] >= 0.75:
        print(f"TEMPLATE SKELETON: {worst[2]} matches '{worst[1]}' at {worst[0]:.0%}. "
              "Reorder, merge or invent a section; paint does not fix structure.")
        return 2
    if worst[1]:
        print(f"closest template skeleton: '{worst[1]}' at {worst[0]:.0%} (threshold 75%)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
