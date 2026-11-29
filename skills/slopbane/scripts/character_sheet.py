#!/usr/bin/env python3
"""Generate a character sheet for a project: the personality every design decision answers to.

A page with character reads hand-made; a page without one reads generated.
Deterministic from project name + kind + world, so the same project always
gets the same character. Record the output in DESIGN.md; the visual verify
checks the page against it (references/character.md).

Usage:
  character_sheet.py --project "KLOUD-X" --kind software --world "air traffic control"
  character_sheet.py --project "Kopi Senja" --kind place
Stdlib only.
"""
import argparse
import hashlib
import json
import sys

TEMPERAMENTS = [
    ("precise", "says little, means all of it"),
    ("warm", "welcomes first, sells second"),
    ("blunt", "names the thing, skips the adjective"),
    ("playful", "one joke per screen, never at the user's expense"),
    ("austere", "removes until it breaks, then adds one thing back"),
    ("crafted", "shows the seams where the work is honest"),
    ("urgent", "built for 3 AM decisions"),
    ("quiet", "whitespace does the talking"),
    ("bold", "one loud move, everything else supports"),
    ("wry", "dry humor in labels, never in errors"),
]

MATERIALS = [
    ("paper and ink", "lit rooms, printed artifacts, hairlines"),
    ("brushed metal", "machined surfaces, engraved labels"),
    ("graphite and chalk", "workshop boards, hand marks"),
    ("glass and light", "only where transparency means something"),
    ("ledger and stamp", "records, entries, approvals"),
    ("canvas and thread", "stitched, patched, repairable"),
    ("concrete and paint", "industrial, one signal color"),
    ("wood and brass", "warm, weighted, slow"),
    ("screen and light", "emissive surfaces, color from content"),
    ("plastic and neon", "molded, saturated, one electric accent"),
    ("chrome and glass", "reflective, precise, cold highlights"),
    ("pixel and vector", "drawn on a grid, crisp at any size"),
    ("poster ink", "flat saturated fields, type as image"),
]

MOTIONS = [
    ("mechanical", "things slide, tick and settle like hardware"),
    ("paper", "sheets lift, flip and stack"),
    ("fluid", "one continuous line draws through states"),
    ("still", "almost nothing moves; state changes are instant and honest"),
    ("springy", "small overshoot on direct manipulation only"),
]

SIGNATURES = [
    "a status word carried in a solid tab, never color alone",
    "numbers set larger than the labels that explain them",
    "one hand-drawn-feeling diagram per page, lines slightly alive",
    "the primary action repeated as a physical object (stamp, lever, ticket)",
    "marginalia: small notes in the margin voice, like an editor's pencil",
    "a single recurring glyph drawn from the product's own object",
    "timestamps and units treated as typography, not metadata",
    "the empty state written as a sentence a person would say",
]

FORBIDDEN = [
    "gradients as decoration", "neon saturation", "glass blur stacks",
    "centered hero with two buttons", "uniform card rows", "emoji as icons",
    "stock font pairings", "pill everything", "fade-up on every block",
    "generic labels (Overview, Summary, Welcome)",
]


def pick(seed_text, items, salt):
    h = int(hashlib.sha256(f"{seed_text}:{salt}".encode()).hexdigest(), 16)
    return items[h % len(items)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--kind", default="software",
                    help="software|gaming|tech|product|service|place|read|experience")
    ap.add_argument("--world", default="", help="concept_seed world, if dealt")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    seed = f"{args.project}|{args.kind}|{args.world}"
    temp = pick(seed, TEMPERAMENTS, "temperament")
    mat = pick(seed, MATERIALS, "material")
    mot = pick(seed, MOTIONS, "motion")
    sig = pick(seed, SIGNATURES, "signature")
    sheet = {
        "project": args.project,
        "kind": args.kind,
        "world": args.world or "(not dealt yet)",
        "temperament": f"{temp[0]}: {temp[1]}",
        "material": f"{mat[0]}: {mat[1]}",
        "motion_temperament": f"{mot[0]}: {mot[1]}",
        "signature_move": sig,
        "forbidden_moves": FORBIDDEN,
        "character_test": [
            "Cover the logo: could this page belong to anyone else?",
            "Read three labels aloud: do they sound like this temperament?",
            "Squint: does the signature move dominate the texture?",
            "Find one deliberate asymmetry: is it character or accident?",
            "Check one error state: does it stay in character under stress?",
        ],
    }
    if args.json:
        print(json.dumps(sheet, indent=2, ensure_ascii=False))
    else:
        print(f"# Character sheet: {sheet['project']}")
        print(f"- Kind: {sheet['kind']}  World: {sheet['world']}")
        print(f"- Temperament: {sheet['temperament']}")
        print(f"- Material: {sheet['material']}")
        print(f"- Motion: {sheet['motion_temperament']}")
        print(f"- Signature move: {sheet['signature_move']}")
        print(f"- Forbidden: {'; '.join(FORBIDDEN)}")
        print("- Character test (visual verify):")
        for q in sheet["character_test"]:
            print(f"  - {q}")
        print("Record in DESIGN.md. Every later decision answers to this sheet.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
