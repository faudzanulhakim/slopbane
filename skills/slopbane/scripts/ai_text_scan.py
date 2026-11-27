#!/usr/bin/env python3
# slopbane-disable placeholder-identity: the patterns below name the placeholders they hunt
# slopbane-disable ai-comment: the patterns below name the narration they hunt
"""ai_text_scan.py - worklist of AI-voiced text inside code.

Report-only companion to the detector rules ai-comment,
commented-code, emoji-comment and placeholder-identity (see
references/code-slop.md, "AI text in code: the removal pass").
Lists every candidate with file, line and the suggested action so
the cleanup is surgical and auditable. Never edits anything.

Usage: ai_text_scan.py <path...> [--json]
Exit codes: 0 no candidates, 2 candidates found, 1 usage error.
"""

import argparse
import json
import os
import re
import sys

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", "__pycache__",
             ".slopbane", ".untemplated", ".anti-slop", "vendor", ".venv"}
CODE_EXTS = {".py", ".js", ".jsx", ".ts", ".tsx", ".vue", ".svelte", ".go",
             ".rs", ".php", ".rb", ".java", ".kt", ".swift", ".html", ".htm",
             ".css", ".md"}

PATTERNS = [
    ("ai-comment", "delete, or rewrite as the why in one line",
     re.compile(r"(//|#|/\*)\s*(This (function|component|method|class|hook|file)|The (function|component) (handles|renders|returns|creates|is responsible)|Helper (function|method) to|Here we|First, we|Finally,|Note: this|Ensure that|This will|This allows|This ensures)")),
    ("commented-code", "delete (git is the archive)",
     re.compile(r"^\s*(//|#)\s*(const|let|var|function|return|import|export|if\s*\(|for\s*\(|while\s*\(|class\s+\w+|def\s+\w+)")),
    ("emoji-comment", "remove the emoji",
     re.compile(r"(//|#|/\*).{0,40}[\U0001F300-\U0001FAFF\u2600-\u27BF]")),
    ("placeholder-identity", "replace with the real name from PRODUCT.md, or label as sample",
     re.compile(r"John Doe|Jane Doe|example\.(com|org)|user@example|test@test|Acme (Corp|Inc)|Company Name|Your Company")),
    ("ai-string", "rewrite: name the entity, the state, the next action",
     re.compile(r"Oops!|Something went wrong|Welcome back!|Great job!|An error occurred|Please try again later")),
    ("banner-comment", "delete the banner",
     re.compile(r"(//|#|/\*)\s*[=\-*#]{4,}")),
]


def iter_files(paths):
    for p in paths:
        if os.path.isfile(p):
            yield p
        elif os.path.isdir(p):
            for root, dirs, files in os.walk(p):
                dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
                for fn in sorted(files):
                    yield os.path.join(root, fn)


def main():
    ap = argparse.ArgumentParser(description="AI text in code: removal worklist (report only)")
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    hits = []
    for path in iter_files(args.paths):
        if os.path.splitext(path)[1].lower() not in CODE_EXTS:
            continue
        try:
            with open(path, encoding="utf-8", errors="ignore") as fh:
                lines = fh.read().splitlines()
        except OSError:
            continue
        for i, line in enumerate(lines, 1):
            for rule, action, rx in PATTERNS:
                if rx.search(line):
                    hits.append({"file": path, "line": i, "rule": rule,
                                 "action": action, "text": line.strip()[:160]})
                    break

    if args.json:
        print(json.dumps({"candidates": len(hits), "hits": hits}, indent=2))
    else:
        by_file = {}
        for h in hits:
            by_file.setdefault(h["file"], []).append(h)
        for path in sorted(by_file):
            print(f"\n{path}")
            for h in by_file[path]:
                print(f"  L{h['line']} [{h['rule']}] {h['action']}")
                print(f"      {h['text']}")
        print(f"\n{len(hits)} AI-text candidates in {len(by_file)} files. "
              "Report only: edit comments and strings, never logic, in the removal pass.")
    return 2 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
