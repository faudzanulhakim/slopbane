#!/usr/bin/env python3
"""project_profile.py - recognize what kind of project this is (stdlib only).

Direction fails when it treats every project as a landing page. This
script profiles a project directory (or a name + description for a new
project) and reports: surface kind (landing, dashboard, commerce, docs,
tool), stack signals, existing colors and fonts, page/component counts,
and mood keywords. The direction round consumes this profile: category
references for the surface, concept_seed with the right --surface, and
palette.py with the assigned world.

Usage:
  python3 project_profile.py <project-dir>
  python3 project_profile.py --name "Toko Kopi" --desc "jual biji kopi online"
  python3 project_profile.py <project-dir> --json
"""

import argparse
import collections
import json
import os
import re
import sys

SURFACE_SIGNALS = {
    "dashboard": ["dashboard", "monitoring", "admin", "console", "metrics",
                  "alert", "grafana", "vcenter", "docker", "server", "panel"],
    "commerce": ["shop", "cart", "checkout", "product", "price", "toko",
                 "jual", "beli", "keranjang", "katalog", "order"],
    "docs": ["docs", "documentation", "guide", "api reference", "tutorial",
             "manual", "panduan", "dokumentasi"],
    "landing": ["landing", "hero", "pricing", "features", "testimonial",
                "signup", "cta", "jasa", "layanan", "paket"],
    "tool": ["tool", "app", "editor", "generator", "calculator", "tracker",
             "planner", "converter", "alat"],
}

MOOD_WORDS = ["playful", "serius", "formal", "santai", "berani", "tenang",
              "modern", "klasik", "retro", "minimal", "ramai", "elegan",
              "fun", "bold", "calm", "warm", "dark", "bright", "gen z",
              "anak muda", "profesional", "kreatif"]

HEX_RX = re.compile(r"#[0-9a-fA-F]{6}\b")
FONT_RX = re.compile(r"font-family\s*:\s*([^;}{]+)", re.I)
TEXT_EXT = {".html", ".htm", ".css", ".js", ".jsx", ".ts", ".tsx", ".vue",
            ".svelte", ".md", ".json", ".py"}


def scan_dir(root):
    colors = collections.Counter()
    fonts = collections.Counter()
    words = collections.Counter()
    files = 0
    pages = 0
    components = 0
    for dirpath, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d not in
                   ("node_modules", ".git", "__pycache__", ".slopbane", "dist")]
        for name in names:
            ext = os.path.splitext(name)[1].lower()
            if ext not in TEXT_EXT:
                continue
            files += 1
            if ext in (".html", ".htm"):
                pages += 1
            if ext in (".jsx", ".tsx", ".vue", ".svelte"):
                components += 1
            try:
                text = open(os.path.join(dirpath, name),
                            encoding="utf-8", errors="ignore").read()
            except OSError:
                continue
            colors.update(h.lower() for h in HEX_RX.findall(text))
            for f in FONT_RX.findall(text):
                fam = f.split(",")[0].strip().strip("'\"").lower()
                if fam and fam not in ("inherit", "initial", "unset"):
                    fonts[fam] += 1
            low = text.lower()
            for w in MOOD_WORDS:
                if w in low:
                    words[w] += 1
    return colors, fonts, words, files, pages, components


def guess_surface(text_blob):
    scores = {}
    low = text_blob.lower()
    for surface, signals in SURFACE_SIGNALS.items():
        scores[surface] = sum(low.count(s) for s in signals)
    best = max(scores, key=scores.get)
    if scores[best] == 0:
        return "landing", scores
    return best, scores


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project", nargs="?", default="")
    ap.add_argument("--name", default="")
    ap.add_argument("--desc", default="")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    colors = fonts = words = collections.Counter()
    files = pages = components = 0
    blob = f"{args.name} {args.desc}"
    root = args.project
    if root and os.path.isdir(root):
        colors, fonts, words, files, pages, components = scan_dir(root)
        blob += " " + os.path.basename(os.path.abspath(root))
        for key in ("PRODUCT.md", "DESIGN.md", "README.md"):
            p = os.path.join(root, key)
            if os.path.isfile(p):
                try:
                    blob += " " + open(p, encoding="utf-8",
                                       errors="ignore").read()[:4000]
                except OSError:
                    pass
    surface, scores = guess_surface(blob)
    mode = {"dashboard": "Operate", "tool": "Operate", "docs": "Read",
            "commerce": "Operate", "landing": "Persuade"}[surface]
    profile = {
        "surface": surface,
        "surface_scores": scores,
        "visitor_mode": mode,
        "existing_colors": [c for c, _ in colors.most_common(8)],
        "existing_fonts": [f for f, _ in fonts.most_common(5)],
        "mood_keywords": [w for w, _ in words.most_common(5)],
        "files": files, "pages": pages, "components": components,
        "next_commands": [
            f"python3 scripts/concept_seed.py --mode {mode} --surface {surface} --seed \"<project>\"",
            "python3 scripts/palette.py --world <assigned-world> --surface " + surface + " --seed \"<project>\"",
            "research 3-5 category references per references/category-references.md",
        ],
    }
    if args.json:
        print(json.dumps(profile, indent=2))
        return 0
    print(f"SURFACE: {surface} (visitor mode {mode})")
    print(f"scores: {scores}")
    if profile["existing_colors"]:
        print("existing colors:", ", ".join(profile["existing_colors"]))
    if profile["existing_fonts"]:
        print("existing fonts:", ", ".join(profile["existing_fonts"]))
    if profile["mood_keywords"]:
        print("mood keywords:", ", ".join(profile["mood_keywords"]))
    print(f"files {files}, pages {pages}, components {components}")
    print("NEXT:")
    for c in profile["next_commands"]:
        print(" ", c)
    return 0


if __name__ == "__main__":
    sys.exit(main())
