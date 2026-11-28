#!/usr/bin/env python3
"""Anti-convergence across projects: fingerprint each project's visual
identity (palette, type, skeleton) and warn when a new project lands
too close to one already shipped. The used-worlds registry stops the
same world twice; this stops the same *look* twice.

Fingerprint = top palette hexes + font families + section skeleton,
hashed and stored in ~/.slopbane/fingerprints.json.

Usage:
  convergence.py --register <project>
  convergence.py --check <project>     # warn on similarity > 0.7
  convergence.py --list
Exit 0 ok, 2 too similar, 1 infra error. Stdlib only.
"""
import argparse
import collections
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deep_scan import iter_files, read_text, section_kinds


def iter_texts(paths):
    return [(p, read_text(p)) for p in iter_files(paths)]

REG = os.path.expanduser("~/.slopbane/fingerprints.json")
HEX_RX = re.compile(r"#[0-9a-fA-F]{6}\b")
FONT_RX = re.compile(r"font-family\s*:\s*([^;}{]+)|font-\[([^\]]+)\]")


def fingerprint(project):
    texts = iter_texts([project])
    colors = collections.Counter()
    fonts = collections.Counter()
    skeletons = []
    for path, text in texts:
        if path.lower().endswith((".css", ".scss", ".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte")):
            for h in HEX_RX.findall(text):
                colors[h.lower()] += 1
            for m in FONT_RX.findall(text):
                fam = (m[0] or m[1]).split(",")[0].strip().strip("'\"").lower()
                if fam and fam not in ("inherit", "initial"):
                    fonts[fam] += 1
        if path.lower().endswith((".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte")):
            kinds = section_kinds(text)
            if kinds:
                skeletons.append(">".join(kinds))
    top_colors = sorted(c for c, _ in colors.most_common(8))
    top_fonts = sorted(f for f, _ in fonts.most_common(3))
    skeleton = collections.Counter(skeletons).most_common(1)
    skeleton = skeleton[0][0] if skeleton else ""
    raw = json.dumps({"colors": top_colors, "fonts": top_fonts, "skeleton": skeleton}, sort_keys=True)
    return {
        "project": os.path.basename(os.path.abspath(project)),
        "colors": top_colors, "fonts": top_fonts, "skeleton": skeleton,
        "hash": hashlib.sha256(raw.encode()).hexdigest()[:12],
    }


def similarity(a, b):
    def jac(x, y):
        x, y = set(x), set(y)
        if not x and not y:
            return 1.0
        return len(x & y) / max(1, len(x | y))
    c = jac(a["colors"], b["colors"])
    f = jac(a["fonts"], b["fonts"])
    s = 1.0 if a["skeleton"] == b["skeleton"] and a["skeleton"] else 0.0
    return round(0.5 * c + 0.3 * f + 0.2 * s, 3)


def load():
    if os.path.isfile(REG):
        try:
            return json.load(open(REG))
        except (ValueError, OSError):
            return []
    return []


def save(items):
    os.makedirs(os.path.dirname(REG), exist_ok=True)
    with open(REG, "w") as f:
        json.dump(items, f, indent=2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--register", metavar="PROJECT")
    ap.add_argument("--check", metavar="PROJECT")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()
    items = load()
    if args.list:
        for it in items:
            print(f"{it['project']}: {it['hash']} colors={','.join(it['colors'][:3])} fonts={','.join(it['fonts'])}")
        print(f"{len(items)} registered")
        return 0
    target = args.register or args.check
    if not target:
        ap.print_help()
        return 1
    fp = fingerprint(target)
    worst = (0.0, None)
    for it in items:
        if it["project"] == fp["project"]:
            continue
        s = similarity(fp, it)
        if s > worst[0]:
            worst = (s, it)
    if args.register:
        items = [i for i in items if i["project"] != fp["project"]] + [fp]
        save(items)
        print(f"registered {fp['project']} ({fp['hash']})")
    if worst[1] and worst[0] > 0.7:
        print(f"CONVERGENCE WARNING: {fp['project']} is {worst[0]:.0%} similar to {worst[1]['project']} "
              f"(palette/type/skeleton). Change a signature decision before shipping.")
        return 2
    if worst[1]:
        print(f"closest registered project: {worst[1]['project']} at {worst[0]:.0%} similarity (threshold 70%)")
    else:
        print("no other registered projects to compare against")
    return 0


if __name__ == "__main__":
    sys.exit(main())
