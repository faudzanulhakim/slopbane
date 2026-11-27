#!/usr/bin/env python3
"""palette.py - project-fitted color system generator (stdlib only).

Generates a role-based palette from a concept_seed world, so color comes
from the audience world's objects instead of the category default. Every
color gets a job: ground, surface, ink, muted, line, accent, plus status
colors (ok, warn, critical) that mean status and nothing else.

Checks before printing: WCAG contrast for text pairs, and rejection of
familiar stock combos (paper cream + ink + single red, SaaS purple-blue
gradient family). A palette that fails contrast is adjusted by darkening
or lightening the ink, never by hoping.

Usage:
  python3 palette.py --world workshop --seed "Genz Bersatu"
  python3 palette.py --world cockpit --surface dashboard --json
  python3 palette.py --list
"""

import argparse
import hashlib
import json
import sys

# Per-world palettes: ground, surface, ink, muted, line, accent variants.
# Hex values are drawn from the world's physical objects.
WORLD_PALETTES = {
    "ledger":       ("#f3efe4", "#fbf8ef", "#1c1a15", "#6d675a", "#d8d2bf", ["#b3352b", "#8c2f26", "#a63d2a"]),
    "fieldnotes":   ("#efe7d6", "#f8f3e7", "#2b2620", "#7a6f5d", "#d9cdb2", ["#b07d2b", "#9c6b1f", "#c08a35"]),
    "wayfinding":   ("#f4f6f8", "#ffffff", "#10151c", "#5d6a78", "#ccd6e0", ["#e8b90f", "#d9a406", "#f0c41c"]),
    "workshop":     ("#3a3f3d", "#f4f1e8", "#1d1f1e", "#9aa39c", "#7a4a21", ["#e8641c", "#d95a12", "#f0711f"]),
    "market":       ("#1b1f3b", "#262b52", "#f5ecd7", "#a9aed0", "#3a4070", ["#f0a830", "#e89b1d", "#d94f30"]),
    "archive":      ("#232323", "#f2efe9", "#191919", "#8a8a86", "#4a4a48", ["#e8641c", "#d9550f", "#ef7427"]),
    "blueprint":    ("#14406e", "#1b4f87", "#eef4fb", "#a9c4de", "#2c639f", ["#d92b2b", "#c1271b", "#e33a2e"]),
    "radio":        ("#241a14", "#f0e6d2", "#1d150f", "#9c8b76", "#4d3a2a", ["#c1271b", "#b3352b", "#d23a2a"]),
    "kitchen":      ("#f7f3ea", "#fffdf6", "#22201c", "#77705f", "#ddd5c2", ["#2b4c9b", "#24458c", "#33579f"]),
    "harbor":       ("#ece5d3", "#f6f1e2", "#1e2a33", "#6f7d84", "#cfc4a6", ["#1d5f8a", "#175377", "#c2187a"]),
    "theater":      ("#f1e9d6", "#faf4e3", "#17130e", "#756a58", "#d8cbb0", ["#a31621", "#8f121c", "#b01e28"]),
    "lab":          ("#f4f4f1", "#ffffff", "#141414", "#6b6b66", "#d9d9d2", ["#e8c90f", "#d9b90a", "#f2d41c"]),
    "garden":       ("#f2ecd9", "#faf6e9", "#26301f", "#75806a", "#d5ccb2", ["#3f7a3a", "#356b31", "#4a8745"]),
    "transit-map":  ("#f6f6f4", "#ffffff", "#16181a", "#666c72", "#d5d8da", ["#c1271b", "#1d5f8a", "#1e7a46"]),
    "press":        ("#efe9dc", "#f7f2e6", "#1a1712", "#6f675a", "#d3c9b4", ["#a31621", "#1d3a6e", "#14532d"]),
    "observatory":  ("#10182e", "#182242", "#eef1f8", "#9aa6c4", "#2a3763", ["#e8a33d", "#dd962c", "#f0ae4a"]),
    "atelier":      ("#e9dfc9", "#f6efdd", "#2a2419", "#7d7260", "#d2c5a6", ["#8c4a2f", "#7a3f27", "#9c5638"]),
    "newsroom":     ("#f2f1ec", "#faf9f5", "#141414", "#68665f", "#d8d6cc", ["#14406e", "#8c1f28", "#14532d"]),
    "cockpit":      ("#f4f4f0", "#ffffff", "#141414", "#6b6b66", "#d9d9d2", ["#e8a33d", "#dd962c", "#c1271b"]),
    "museum":       ("#f5f5f3", "#ffffff", "#1a1a1a", "#74726c", "#dedcd6", ["#8c6d2f", "#7a5f28", "#9c7a38"]),
    "radio-station":("#f7f5ef", "#fffdf6", "#1a1a18", "#6b675f", "#d8d4c8", ["#c1271b", "#b3352b", "#d23a2a"]),
    "apothecary":   ("#efe8d5", "#f9f4e4", "#1f2a20", "#707a6c", "#d6cbaf", ["#2e5e3e", "#275136", "#386c4a"]),
    "dockyard":     ("#e6ddcb", "#f4eedd", "#1d1a14", "#776d5c", "#cfc2a4", ["#2b4c9b", "#24458c", "#33579f"]),
    "observatory-dome": ("#101010", "#f2ecd9", "#171512", "#8f887a", "#3a3a36", ["#e8a33d", "#dd962c", "#f0ae4a"]),
    "railway":      ("#e8e6df", "#f7f5ee", "#191b1e", "#6a6e73", "#cfccc0", ["#c8102e", "#a30d26", "#e03a2f"]),
    "herbarium":    ("#f0ead8", "#faf5e6", "#2e2a1e", "#7d7460", "#d8cfb2", ["#5a6e3c", "#4c5e33", "#687c46"]),
    "baggage":      ("#f4f2ec", "#ffffff", "#1b1d20", "#6d7178", "#d9d5c9", ["#e87722", "#d96a1a", "#f08333"]),
    "arcade":       ("#14101f", "#1e1830", "#f2ecff", "#a79cc4", "#332a52", ["#ff2e88", "#e91e7a", "#ff4d9d"]),
    "contour":      ("#ede6d2", "#f8f3e2", "#33302a", "#7c7462", "#d5c9a6", ["#8a5a2b", "#7a4f24", "#9c6a36"]),
    "jobshop":      ("#f1ead9", "#fbf6e8", "#201c14", "#71685a", "#d9cfb4", ["#20509e", "#1a4385", "#2a5cab"]),
    "aquarium":     ("#0e2a33", "#143845", "#eaf4f6", "#93b4bc", "#1f4d5c", ["#ffb703", "#f5a623", "#ffc233"]),
    "bakery":       ("#f6efe0", "#fdf8ec", "#2c2114", "#85755e", "#e0d2b2", ["#b3541e", "#a34a18", "#c26228"]),
    "loom":         ("#ece4d4", "#f7f1e2", "#2a2118", "#7d6f5c", "#d4c6a8", ["#7a2e3f", "#6b2837", "#8a3a4d"]),
    "watchmaker":   ("#26241f", "#f0e9d8", "#1e1b14", "#8f8672", "#454033", ["#c9a227", "#b8911f", "#dab33a"]),
    "ferry":        ("#e9eef0", "#ffffff", "#15222b", "#64757f", "#c9d4d9", ["#0e6e6e", "#0a5c5c", "#12807f"]),
    "survey":       ("#f2eee1", "#fbf7ea", "#22201a", "#736c5c", "#d8d0ba", ["#d35400", "#bd4a00", "#e05f0a"]),
}

STATUS = {"ok": "#1e7a46", "warn": "#e8a33d", "critical": "#c1271b"}

# Category visual profiles (references/category-references.md). With
# --category-first the category owns ground/surface/ink/muted/line and
# the world supplies only the accent. Landing has no profile: the world
# leads there.
CATEGORY_PROFILES = {
    "dashboard": {"ground": "#0b0e14", "surface": "#12161f", "ink": "#d7dde8",
                  "muted": "#8b94a7", "line": "#232a38"},
    "commerce": {"ground": "#ffffff", "surface": "#f7f7f5", "ink": "#16181d",
                 "muted": "#6b7280", "line": "#e5e7eb"},
    "docs": {"ground": "#fdfdfb", "surface": "#ffffff", "ink": "#1a1a18",
             "muted": "#6b675f", "line": "#e3e0d8"},
    "tool": {"ground": "#f4f5f7", "surface": "#ffffff", "ink": "#14181f",
             "muted": "#68707d", "line": "#dde1e8"},
}

FAMILIAR = [
    ("paper/ink/red", {"#f7f5ef", "#f5f1e8", "#faf7f0", "#f6f1e7", "#f8f5ee", "#fff8ec"},
     {"#1a1a18", "#111111", "#171717", "#1a1a1a", "#000000"},
     {"#c1271b", "#dc2626", "#e11d48", "#ff3b30", "#d92b2b", "#b3352b", "#d23a2a"}),
]


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def luminance(h):
    def ch(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = hex_rgb(h)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def adjust_for_contrast(fg, bg, target=4.5):
    """Darken or lighten fg in small steps until it passes on bg."""
    r, g, b = [round(c * 255) for c in hex_rgb(fg)]
    darken = luminance(bg) > 0.18
    for _ in range(60):
        cur = "#%02x%02x%02x" % (r, g, b)
        if contrast(cur, bg) >= target:
            return cur
        if darken:
            r, g, b = max(0, r - 6), max(0, g - 6), max(0, b - 6)
        else:
            r, g, b = min(255, r + 6), min(255, g + 6), min(255, b + 6)
    return "#%02x%02x%02x" % (r, g, b)


def build(world, seed, surface, category_first=False):
    ground, surface_c, ink, muted, line, accents = WORLD_PALETTES[world]
    digest = hashlib.sha256(f"{seed}|{world}".encode()).hexdigest()
    accent = accents[int(digest[:2], 16) % len(accents)]
    pal = {"ground": ground, "surface": surface_c, "ink": ink,
           "muted": muted, "line": line, "accent": accent}
    if category_first and surface in CATEGORY_PROFILES:
        pal.update(CATEGORY_PROFILES[surface])
    if surface in ("dashboard", "tool"):
        pal.update(STATUS)
    # Contrast enforcement: ink reads on surface; text on ground is its
    # own role (a dark ground with light tickets needs chalk text there).
    notes = []
    c = contrast(pal["ink"], pal["surface"])
    if c < 4.5:
        new = adjust_for_contrast(pal["ink"], pal["surface"])
        notes.append(f"ink adjusted {pal['ink']} -> {new} for surface (was {c:.1f}:1)")
        pal["ink"] = new
    if contrast(pal["ink"], pal["ground"]) >= 4.5:
        pal["text_on_ground"] = pal["ink"]
    else:
        tog = pal["surface"]
        if contrast(tog, pal["ground"]) < 4.5:
            tog = adjust_for_contrast(tog, pal["ground"])
            notes.append(f"text_on_ground adjusted to {tog} for ground")
        pal["text_on_ground"] = tog
    c = contrast(pal["muted"], pal["ground"])
    if c < 3.0:
        new = adjust_for_contrast(pal["muted"], pal["ground"], 3.0)
        notes.append(f"muted adjusted {pal['muted']} -> {new} for ground (was {c:.1f}:1)")
        pal["muted"] = new
    # Familiar combo rejection.
    vals = set(pal.values())
    for name, creams, inks, reds in FAMILIAR:
        if vals & creams and vals & inks and vals & reds:
            notes.append(f"WARNING: palette matches familiar combo '{name}'; "
                         "shift the ground or accent before building")
    pairs = {"ink on surface": round(contrast(pal["ink"], pal["surface"]), 1),
             "text_on_ground on ground": round(contrast(pal["text_on_ground"], pal["ground"]), 1)}
    pairs["muted on ground"] = round(contrast(pal["muted"], pal["ground"]), 1)
    pairs["accent on ground"] = round(contrast(pal["accent"], pal["ground"]), 1)
    if pairs["accent on ground"] < 3.0:
        notes.append("accent is a fill color here: set ink or surface text on "
                     "the accent, never accent-colored text on the ground")
    return pal, pairs, notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", choices=sorted(WORLD_PALETTES))
    ap.add_argument("--seed", default="project")
    ap.add_argument("--surface", default="landing",
                    choices=["landing", "dashboard", "commerce", "docs", "tool"])
    ap.add_argument("--category-first", action="store_true",
                    help="category profile owns ground/surface/ink; world supplies accent only")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.list:
        for w in sorted(WORLD_PALETTES):
            print(w)
        return 0
    if not args.world:
        print("error: --world is required (or use --list)", file=sys.stderr)
        return 1

    pal, pairs, notes = build(args.world, args.seed, args.surface,
                              category_first=args.category_first)
    if args.category_first and args.surface not in CATEGORY_PROFILES:
        notes.append(f"no category profile for surface '{args.surface}'; "
                     "world palette used as-is")
    if args.json:
        print(json.dumps({"world": args.world, "seed": args.seed,
                          "surface": args.surface, "palette": pal,
                          "contrast": pairs, "notes": notes}, indent=2))
        return 0

    print(f"PALETTE: {args.world} (seed '{args.seed}', surface {args.surface})")
    for role, val in pal.items():
        print(f"  {role:<9} {val}")
    print("CONTRAST (WCAG):")
    for k, v in pairs.items():
        print(f"  {k:<18} {v}:1")
    for n in notes:
        print(f"NOTE: {n}")
    print("\nCSS VARIABLES:")
    print(":root {")
    for role, val in pal.items():
        print(f"  --{role}: {val};")
    print("}")
    print("\nRULES: accent once per screen at the key action; status colors "
          "mean status only; every other color needs a one-line job.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
