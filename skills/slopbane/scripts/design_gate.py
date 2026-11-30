#!/usr/bin/env python3
"""DESIGN.md gate: the direction record is enforceable, not aspirational.

Field lesson (2026-11-28): every slop failure that day traced back to a
DESIGN.md that was thin, article-based, or skipped. This checker fails
the gate when the record is missing its load-bearing sections:

  - reference URLs (at least 3 http links)
  - a Visual traits section (from actually viewed screenshots/demos)
  - a Material system section (depth/edge/geometry/surface/type)
  - taken / developed / refused record
  - Signature decisions: at least 3 screenshot-visible decisions that
    appear in no reference (identity presence, not just absence of tells)
  - Seed layout consequence: how the seed world changed the layout
    itself, not only labels or figures
  - Reference skeletons: region order of each viewed reference, so the
    skeleton gate can measure layout divergence
  - Direction decision: a recorded line naming who chose the direction
    (user-picked, delegated, or user example). Field lesson 2026-11-30:
    every build the agent directed alone was rejected by eye; every
    accepted build had the direction chosen by the user. An unrecorded
    direction is an agent guess, and the gate refuses it.
  - reference screenshots present in .slopbane/refs/ (warn if absent)

Usage: design_gate.py <project> [--strict]
Exit 0 pass, 2 fail, 1 infra error. Stdlib only.
"""
# slopbane-disable console-log: CLI checker; printed verdicts are the product
import argparse
import os
import re
import sys

def section_body(text, title_rx):
    m = re.search(r"^##.*" + title_rx + r".*?$(.*?)(?=^##|\Z)", text, re.I | re.M | re.S)
    return m.group(1) if m else ""


def signature_ok(text):
    body = section_body(text, r"signature decisions")
    bullets = [ln for ln in body.splitlines() if re.match(r"\s*[-*]\s+\S", ln)]
    return len(bullets) >= 3


LAYOUT_WORDS = re.compile(
    r"\b(grid|layout|asymmetr\w*|asimetris|overlap|tumpang|full-bleed|sticky|split|"
    r"sidebar|column|kolom|diagonal|offset|breakout|masonry|horizontal|pinned|"
    r"layer\w*|lapis\w*|order|urutan|density|kepadatan|whitespace|rail|"
    r"drill-down|drawer|panel|section order|region)\b", re.I)


def signature_layout_ok(text):
    # Field lesson 2026-11-30: color/type-only signatures still read as the
    # stock template; at least one signature must move the layout itself.
    body = section_body(text, r"signature decisions")
    bullets = [ln for ln in body.splitlines() if re.match(r"\s*[-*]\s+\S", ln)]
    return any(LAYOUT_WORDS.search(b) for b in bullets)


def seed_layout_ok(text):
    body = section_body(text, r"seed layout consequence")
    return len([ln for ln in body.splitlines() if ln.strip()]) >= 1


def direction_decision_ok(text):
    return bool(re.search(
        r"(?im)^\s*[-*]?\s*direction decision:\s*.*\b(user|delegated|example)\b", text))


def ref_skeletons_ok(text):
    body = section_body(text, r"reference skeletons")
    return bool(re.search(r"^\s*[-*]\s*[\w .-]+:\s*\S+", body, re.M))


CHECKS = [
    ("reference URLs (>=3)", lambda t: len(re.findall(r"https?://[^\s)]+", t)) >= 3),
    ("Visual traits section", lambda t: bool(re.search(r"^##.*visual traits", t, re.I | re.M))),
    ("Material system section", lambda t: bool(re.search(r"^##.*material system", t, re.I | re.M))),
    ("taken/developed/refused record", lambda t: all(w in t.lower() for w in ("taken", "developed", "refused")) or all(w in t.lower() for w in ("diambil", "dikembangkan", "ditolak"))),
    ("tokens table", lambda t: bool(re.search(r"^##.*token", t, re.I | re.M)) or t.count("#") >= 6 and "|" in t),
    ("Signature decisions (>=3)", signature_ok),
    ("Signature includes a layout decision", signature_layout_ok),
    ("Seed layout consequence", seed_layout_ok),
    ("Reference skeletons", ref_skeletons_ok),
    ("Direction decision recorded", direction_decision_ok),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--strict", action="store_true", help="missing .slopbane/refs screenshots also fail")
    args = ap.parse_args()
    path = os.path.join(args.project, "DESIGN.md")
    if not os.path.isfile(path):
        print(f"DESIGN GATE FAIL: no DESIGN.md in {args.project}")
        return 2
    text = open(path, encoding="utf-8", errors="replace").read()
    failed = []
    for name, fn in CHECKS:
        ok = fn(text)
        print(f"  {'PASS' if ok else 'FAIL'}  {name}")
        if not ok:
            failed.append(name)
    refs = os.path.join(args.project, ".slopbane", "refs")
    shots = []
    if os.path.isdir(refs):
        shots = [f for f in os.listdir(refs) if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))]
    if shots:
        print(f"  PASS  reference screenshots in .slopbane/refs ({len(shots)})")
    else:
        print("  WARN  no reference screenshots in .slopbane/refs/ (view real products, save shots there)")
        if args.strict:
            failed.append("reference screenshots")
    if failed:
        print(f"DESIGN GATE FAIL: missing {', '.join(failed)}")
        return 2
    print("DESIGN GATE PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
