#!/usr/bin/env python3
"""project_audit.py - inventory an existing project before a redesign.

Reports stack signals, pages and routes, component files, fonts and
colors in use, detector score per file (via slopbane.py beside this
script), and a borrowed-parts skeleton to fill in by eye. Read-only:
it never edits the project.

Usage:
  python3 project_audit.py <project-dir>
  python3 project_audit.py --json <project-dir>
  python3 project_audit.py --out audit.md <project-dir>
"""

import argparse
import json
import os
import re
import subprocess
import sys
from collections import Counter

SKIP_DIRS = {"node_modules", ".git", "dist", "build", ".next", "__pycache__",
             "vendor", ".venv", "venv", "target", ".turbo", "coverage"}
PAGE_HINTS = ("page.", "index.", "route.", "app.", "main.", "home.", "layout.")
COMPONENT_HINTS = ("component", "components", "ui/", "widgets")
STACK_FILES = {
    "package.json": "node", "next.config.js": "nextjs", "next.config.ts": "nextjs",
    "vite.config.ts": "vite", "vite.config.js": "vite", "astro.config.mjs": "astro",
    "nuxt.config.ts": "nuxt", "svelte.config.js": "svelte", "angular.json": "angular",
    "composer.json": "php", "requirements.txt": "python", "pyproject.toml": "python",
    "go.mod": "go", "Cargo.toml": "rust", "Gemfile": "ruby", "tailwind.config.js": "tailwind",
    "tailwind.config.ts": "tailwind",
}
FONT_RX = re.compile(r"font-family\s*:\s*([^;}{]+)|font-\[([^\]]+)\]|family=([A-Za-z+ ]+)", re.I)
COLOR_RX = re.compile(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b|rgb\([^)]+\)|hsl\([^)]+\)")
TEXT_EXT = {".html", ".css", ".jsx", ".tsx", ".js", ".ts", ".vue", ".svelte", ".py", ".md"}


def walk(root):
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in sorted(files):
            yield os.path.join(dirpath, f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--out")
    args = ap.parse_args()
    root = os.path.abspath(args.project)
    if not os.path.isdir(root):
        print(f"error: not a directory: {root}", file=sys.stderr)
        return 1

    files = list(walk(root))
    rel = [os.path.relpath(f, root) for f in files]
    stack = sorted({v for f in rel for k, v in STACK_FILES.items() if os.path.basename(f) == k})
    pkg_deps = []
    pkg_path = os.path.join(root, "package.json")
    if os.path.exists(pkg_path):
        try:
            pkg = json.load(open(pkg_path, encoding="utf-8"))
            pkg_deps = sorted({**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}.keys())
        except (OSError, json.JSONDecodeError):
            pkg_deps = ["(package.json unreadable)"]
    pages = [r for r in rel if any(h in os.path.basename(r).lower() for h in PAGE_HINTS)]
    components = [r for r in rel if any(h in r.lower() for h in COMPONENT_HINTS)]
    fonts = Counter()
    colors = Counter()
    ext_counts = Counter(os.path.splitext(r)[1].lower() for r in rel)
    for f, r in zip(files, rel):
        if os.path.splitext(r)[1].lower() not in TEXT_EXT:
            continue
        try:
            text = open(f, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        for m in FONT_RX.finditer(text):
            name = next((g for g in m.groups() if g), "").strip().strip("'\"")
            if name:
                fonts[name.split(",")[0].strip()] += 1
        for m in COLOR_RX.finditer(text):
            colors[m.group(0).lower()] += 1

    detector = os.path.join(os.path.dirname(os.path.abspath(__file__)), "slopbane.py")
    scores = []
    total_score = None
    if os.path.exists(detector):
        proc = subprocess.run([sys.executable, detector, "--json", root],
                              capture_output=True, text=True)
        try:
            data = json.loads(proc.stdout)
            total_score = data["score"]
            for res in data["results"]:
                if res["findings"]:
                    raw = sum({"hard": 10, "purpose": 5, "quality": 3, "advisory": 1}[f["severity"]]
                              for f in res["findings"])
                    scores.append({"file": os.path.relpath(res["path"], root),
                                   "score": min(100, raw), "findings": len(res["findings"]),
                                   "rules": sorted({f["rule"] for f in res["findings"]})})
            scores.sort(key=lambda s: -s["score"])
        except (json.JSONDecodeError, KeyError):
            total_score = None

    report = {
        "project": root, "files": len(rel), "stack": stack,
        "dependencies": pkg_deps[:60], "extensions": dict(ext_counts.most_common(12)),
        "pages": pages[:60], "components": components[:80],
        "fonts": dict(fonts.most_common(12)), "colors": dict(colors.most_common(16)),
        "slop_score_total": total_score, "worst_files": scores[:15],
    }

    if args.json:
        print(json.dumps(report, indent=2))
        return 0

    lines = [f"# Project audit: {root}", "",
             f"Files scanned: {len(rel)}. Stack signals: {', '.join(stack) or 'none detected'}.",
             f"Detector total slop score: {total_score if total_score is not None else 'not run'}/100.", "",
             "## Pages and routes (heuristic)", ""]
    lines += [f"- {p}" for p in pages[:30]] or ["- none detected by name, check the router by hand"]
    lines += ["", "## Components (heuristic)", ""]
    lines += [f"- {c}" for c in components[:30]] or ["- none detected by path"]
    lines += ["", "## Fonts in use", ""]
    lines += [f"- {k}: {v}" for k, v in fonts.most_common(10)] or ["- none found in text files"]
    lines += ["", "## Colors in use (top)", ""]
    lines += [f"- {k}: {v}" for k, v in colors.most_common(14)] or ["- none found"]
    lines += ["", "## Worst files by detector score", ""]
    lines += [f"- {s['file']}: {s['score']}/100, {s['findings']} findings ({', '.join(s['rules'][:6])})"
              for s in scores[:15]] or ["- no findings, or detector not run"]
    lines += ["", "## Borrowed-parts skeleton (fill by eye from screenshots)", "",
              "- Hero or first viewport: what is borrowed, what replaces it",
              "- Icon set: source, relevance per icon, replacement plan",
              "- Cards and stat blocks: identical shapes, hierarchy reason or rebuild",
              "- Empty, loading, error states: present or missing per surface",
              "- Copy: buzzwords, generic CTAs, claims without sources",
              "- Dead controls and nav to nowhere",
              "- Mock or placeholder data wired as real",
              "- Footer and nav structure: template or content-driven", ""]
    out_text = "\n".join(lines)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(out_text)
        print(f"wrote {args.out}")
    else:
        print(out_text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
