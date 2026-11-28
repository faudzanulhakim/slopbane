#!/usr/bin/env python3
"""Anti-convergence across projects: fingerprint each project's visual
identity (palette, type, skeleton) and warn when a new project lands
too close to one already shipped. The used-worlds registry stops the
same world twice; this stops the same *look* twice.

Fingerprint = top palette hexes + font families + section skeleton +
material traits (shadow style, radius family, mono usage, dashed
separators, border density), hashed and stored in
~/.slopbane/fingerprints.json. Palette is not texture: five builds can
share one surface treatment under five palettes (field lesson
2026-11-28), so texture convergence warns too.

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


SHADOW_RX = re.compile(r"box-shadow\s*:\s*([^;}{]+)")
RADIUS_RX = re.compile(r"border-radius\s*:\s*(\d+)px")
BORDER_RX = re.compile(r"border(?!-radius)(?:-[a-z]+)?\s*:\s*(?!0\b|none)")


def material_traits(texts):
    hard = soft = borders = mono = dashed = 0
    radii = []
    for _path, text in texts:
        for m in SHADOW_RX.findall(text):
            parts = re.findall(r"-?\d+(?:px)?", m)
            if len(parts) >= 3 and parts[2] in ("0", "0px"):
                hard += 1
            elif len(parts) >= 3:
                soft += 1
        radii += [int(v) for v in RADIUS_RX.findall(text)]
        borders += len(BORDER_RX.findall(text))
        mono += len(re.findall(r"font-family\s*:[^;}{]*(mono|Mono|MONO)", text))
        dashed += len(re.findall(r"\b(dashed|dotted)\b", text))
    if hard and soft:
        shadow = "mixed"
    elif hard:
        shadow = "hard-offset"
    elif soft:
        shadow = "soft"
    else:
        shadow = "none"
    if radii:
        med = sorted(radii)[len(radii) // 2]
        radius = "sharp" if med <= 6 else "medium" if med <= 14 else "round"
    else:
        radius = "none"
    return {
        "shadow": shadow,
        "radius": radius,
        "mono_labels": mono >= 2,
        "dashed_separators": dashed >= 2,
        "border_density": "high" if borders >= 12 else "low",
    }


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
    material = material_traits(texts)
    raw = json.dumps({"colors": top_colors, "fonts": top_fonts, "skeleton": skeleton, "material": material}, sort_keys=True)
    return {
        "project": os.path.basename(os.path.abspath(project)),
        "colors": top_colors, "fonts": top_fonts, "skeleton": skeleton, "material": material,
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
    ma, mb = a.get("material") or {}, b.get("material") or {}
    keys = ["shadow", "radius", "mono_labels", "dashed_separators", "border_density"]
    m = (sum(1 for k in keys if ma.get(k) == mb.get(k) and k in ma) / len(keys)) if ma and mb else 0.0
    return round(0.35 * c + 0.2 * f + 0.15 * s + 0.3 * m, 3)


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
              f"(palette/type/skeleton/material). Change a signature decision before shipping.")
        print(f"  material here: {fp.get('material')} vs {worst[1].get('material')}")
        return 2
    if worst[1]:
        print(f"closest registered project: {worst[1]['project']} at {worst[0]:.0%} similarity (threshold 70%)")
    else:
        print("no other registered projects to compare against")
    return 0


if __name__ == "__main__":
    sys.exit(main())
