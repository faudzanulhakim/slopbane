#!/usr/bin/env python3
# slopbane-disable patch-script: this file is a codemod; string replacement is its stated purpose
"""Mechanical auto-fixes for the zero loop: the findings a regex can
safely repair without taste. Everything else stays a human fix per
references/fixes.md.

Fixes applied (each reported, never silent):
  em-dash          -> comma (or period before a capital)
  throat-clearing  -> opener phrase removed, next word capitalized
  arrow-link       -> arrow stripped from link text
  emoji-bullet     -> emoji bullet stripped from list items
  tiny-text        -> font-size under 12px bumped to 12px (px only)
  side-tab         -> colored left-border stripe classes removed
  gradient-text    -> bg-clip-text/text-transparent/gradient classes removed
  pill-everything  -> rounded-full on non-interactive elements -> rounded-md
  buzzword         -> REPORT ONLY: listed with line numbers; a person
                      writes the specific claim (never auto-rewritten)
  scaffold-title   -> NOT fixed (needs the real title; reported only)

Usage:
  autofix.py <path>...           # dry-run report (default)
  autofix.py --write <path>...   # apply
Exit 0 clean/no-op, 2 when fixes are pending (dry-run) or applied.
Stdlib only.
"""
import argparse
import os
import re
import sys

EXTS = (".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte", ".css", ".scss", ".md", ".txt")

THROAT = re.compile(
    r"(Here'?s (the thing|what|this|that|why|the problem)|The (uncomfortable )?truth is|"
    r"Let me be clear|It turns out|Let that sink in|Full stop\.|Make no mistake|Can we talk about)"
    r"[:.,]?\s*", re.IGNORECASE)
ARROW_LINK = re.compile(r"(>[^<]{2,40}?)\s*(→|➜|⟶)\s*(</a>)")
EMOJI_BULLET = re.compile(r"(^|\n|<li[^>]*>)\s*(✅|🚀|💡|🔥|⭐|👉|📌|🎯|💪|✨|🔹|✔️|➡️)\s*")
TINY = re.compile(r"(font-size\s*:\s*)([0-9]|1[01])(\.\d+)?px")
EMDASH = re.compile(r"\s*—\s*")
SIDE_TAB = re.compile(r"\s*\bborder-l-(2|4|8)\b|\s*\bborder-l-[a-z]+-\d+\b")
GRAD_TEXT = re.compile(r"\s*\b(bg-clip-text|text-transparent|bg-gradient-to-[a-z]+|from-[a-z]+-\d+|via-[a-z]+-\d+|to-[a-z]+-\d+)\b")
PILL = re.compile(r"(<(div|section|article|li|span|p)[^>]*class=\"[^\"]*?)\brounded-full\b")
BUZZ = re.compile(r"\b(seamless|revolutionary|cutting-edge|game-changer|supercharge|unlock|elevate|empower|effortless|ultimate|powerful|intelligent|delve|leverage|robust|streamline|transformative|holistic|world-class|state-of-the-art|synergy|reimagine|unleash|harness|turbocharge)\b", re.IGNORECASE)


def fix_emdash(text):
    def repl(m):
        after = text[m.end():m.end() + 1]
        return ". " if after.isupper() else ", "
    return EMDASH.sub(repl, text)


def fix_throat(text):
    def repl(m):
        rest = text[m.end():m.end() + 1]
        return rest.upper() if rest else ""
    # capitalize the first letter after the removed opener
    out = THROAT.sub(lambda m: "\x00", text)
    out = re.sub(r"\x00([a-z])", lambda m: m.group(1).upper(), out)
    return out.replace("\x00", "")


def fix_file(path, write):
    try:
        text = open(path, encoding="utf-8", errors="replace").read()
    except OSError:
        return []
    orig = text
    fixes = []
    steps = [
        ("em-dash", fix_emdash),
        ("throat-clearing", fix_throat),
        ("arrow-link", lambda t: ARROW_LINK.sub(r"\1\3", t)),
        ("emoji-bullet", lambda t: EMOJI_BULLET.sub(lambda m: m.group(1), t)),
        ("tiny-text", lambda t: TINY.sub(r"\g<1>12px", t)),
        ("side-tab", lambda t: SIDE_TAB.sub("", t)),
        ("gradient-text", lambda t: GRAD_TEXT.sub("", t)),
        ("pill-everything", lambda t: PILL.sub(r"\1rounded-md", t)),
    ]
    buzz_lines = [i + 1 for i, line in enumerate(text.splitlines()) if BUZZ.search(line)]
    if buzz_lines:
        fixes.append(f"buzzword (report only, lines {','.join(map(str, buzz_lines[:5]))})")
    for rule, fn in steps:
        new = fn(text)
        if new != text:
            fixes.append(rule)
            text = new
    if fixes and write:
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    return fixes


def iter_files(paths):
    for p in paths:
        if os.path.isdir(p):
            for root, dirs, files in os.walk(p):
                dirs[:] = [d for d in dirs if d not in ("node_modules", ".git", "dist", "build")]
                for fn in files:
                    if fn.lower().endswith(EXTS):
                        yield os.path.join(root, fn)
        elif os.path.isfile(p):
            yield p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="apply fixes (default: dry-run report)")
    ap.add_argument("paths", nargs="+")
    args = ap.parse_args()
    total = 0
    for path in iter_files(args.paths):
        fixes = fix_file(path, args.write)
        if fixes:
            total += len(fixes)
            verb = "fixed" if args.write else "would fix"
            print(f"{path}: {verb} {', '.join(fixes)}")
    if total == 0:
        print("autofix: nothing mechanical to fix")
        return 0
    print(f"autofix: {total} mechanical fix(es) {'applied' if args.write else 'pending (run with --write)'}; re-run the detector")
    return 2


if __name__ == "__main__":
    sys.exit(main())
