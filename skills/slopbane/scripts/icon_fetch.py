#!/usr/bin/env python3
"""Fetch real brand icons from pinned open sources, with a credits file.

Two routes exist for icons (references/assets.md):
  1. Draw your own family (the default for interface glyphs).
  2. When a page names a real tool, show that tool's real mark.
This script is route 2. Sources are pinned and openly licensed:
  - logos (full colour, CC0): cdn.jsdelivr.net/gh/gilbarbara/logos
  - simple-icons (one colour, CC0): cdn.jsdelivr.net/npm/simple-icons@16
Every fetched mark is still its owner's trademark: nominative use only,
name tools the product really works with, never imply endorsement.
Writes <out>/<slug>.svg and maintains <out>/icons-credits.json.

Usage:
  icon_fetch.py --out assets/icons docker postgresql google-docs
  icon_fetch.py --out assets/icons --list docker   # check availability only
Stdlib only. Exit 0 when every icon resolved, 2 when some failed.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request

SOURCES = [
    ("logos", "https://cdn.jsdelivr.net/gh/gilbarbara/logos@master/logos/{slug}.svg", "CC0"),
    ("simple-icons", "https://cdn.jsdelivr.net/npm/simple-icons@16/icons/{slug}.svg", "CC0"),
]


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "slopbane-icon-fetch/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        data = r.read().decode("utf-8", errors="replace")
    if "<svg" not in data:
        raise ValueError("response is not an SVG")
    return data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="output directory for SVGs + credits")
    ap.add_argument("--list", action="store_true", help="check availability, download nothing")
    ap.add_argument("slugs", nargs="+", help="brand slugs, e.g. docker postgresql google-docs")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    credits_path = os.path.join(args.out, "icons-credits.json")
    credits = []
    if os.path.isfile(credits_path):
        try:
            credits = json.load(open(credits_path))
        except (ValueError, OSError):
            credits = []
    known = {c["slug"] for c in credits}
    failed = []
    for slug in args.slugs:
        slug = slug.strip().lower()
        got = None
        for name, template, lic in SOURCES:
            url = template.format(slug=slug)
            try:
                svg = fetch(url)
                got = (name, url, lic, svg)
                break
            except (urllib.error.URLError, ValueError, TimeoutError):
                continue
        if got is None:
            failed.append(slug)
            print(f"FAIL {slug}: not in pinned sources; name it in type or draw a neutral glyph")
            continue
        name, url, lic, svg = got
        if args.list:
            print(f"OK   {slug}: available from {name}")
            continue
        path = os.path.join(args.out, f"{slug}.svg")
        with open(path, "w") as f:
            f.write(svg)
        if slug not in known:
            credits.append({"slug": slug, "file": f"{slug}.svg", "source": name,
                            "url": url, "licence": lic, "trademark": True})
            known.add(slug)
        print(f"OK   {slug}: {path} (from {name}, {lic})")
    if not args.list and credits:
        with open(credits_path, "w") as f:
            json.dump(credits, f, indent=2)
        print(f"credits: {credits_path} ({len(credits)} entries)")
        print('footer line: "Product names and logos are trademarks of their owners"')
    return 2 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
