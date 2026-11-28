#!/usr/bin/env python3
# slopbane-disable console-log: CLI emitter; printed CSS is the product
"""Motion recipes: named, production-grade CSS motion, emitted not improvised.

motion_audit.py checks motion; this script *makes* it. Each recipe is a
small CSS block with a real easing curve, a duration from the scale,
and a prefers-reduced-motion guard. Pick by surface job, not by vibe:

  fade-up        entrance for cards/sections (opacity + 8px rise)
  drawer-in      cart/panel slide from edge
  pop            button/chip press feedback (scale .97 -> 1)
  tick           number change flash for dashboards
  shimmer        skeleton loading sweep
  marquee        slow infinite strip (logos/tickers)
  chart-draw     stroke-dashoffset line draw for SVG charts
  stagger        parent class: children fade-up in sequence

Usage: motion_recipes.py fade-up drawer-in [--out file.css]
       motion_recipes.py --list
Easing canon (see references/motion-playbooks.md):
  out-expo  cubic-bezier(.16,1,.3,1)   entrances
  out-quart cubic-bezier(.25,1,.5,1)   general
  in-out    cubic-bezier(.65,0,.35,1)  moves between states
  spring-ish cubic-bezier(.34,1.56,.64,1)  playful pops only, never dashboards
Duration scale: 120ms micro, 200ms small, 320ms panel, 500ms page.
Stdlib only.
"""
import argparse
import sys

RECIPES = {
    "fade-up": """
@keyframes sb-fade-up { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }
.sb-fade-up { animation: sb-fade-up 320ms cubic-bezier(.16,1,.3,1) both; }""",
    "drawer-in": """
@keyframes sb-drawer-in { from { transform: translateX(100%); } to { transform: none; } }
.sb-drawer { animation: sb-drawer-in 320ms cubic-bezier(.25,1,.5,1) both; }""",
    "pop": """
.sb-pop { transition: transform 120ms cubic-bezier(.25,1,.5,1); }
.sb-pop:active { transform: scale(.97); }""",
    "tick": """
@keyframes sb-tick { 0% { color: var(--sb-tick, #2e9e5b); } 100% { color: inherit; } }
.sb-tick { animation: sb-tick 600ms ease-out; }""",
    "shimmer": """
@keyframes sb-shimmer { from { background-position: -200% 0; } to { background-position: 200% 0; } }
.sb-shimmer { background: linear-gradient(90deg, rgba(127,127,127,.12) 25%, rgba(127,127,127,.28) 50%, rgba(127,127,127,.12) 75%); background-size: 200% 100%; animation: sb-shimmer 1400ms linear infinite; }""",
    "marquee": """
@keyframes sb-marquee { from { transform: translateX(0); } to { transform: translateX(-50%); } }
.sb-marquee-track { display: flex; width: max-content; animation: sb-marquee 28s linear infinite; }""",
    "chart-draw": """
@keyframes sb-chart-draw { from { stroke-dashoffset: var(--sb-len, 1000); } to { stroke-dashoffset: 0; } }
.sb-chart-line { stroke-dasharray: var(--sb-len, 1000); animation: sb-chart-draw 900ms cubic-bezier(.25,1,.5,1) both; }""",
    "stagger": """
.sb-stagger > * { opacity: 0; animation: sb-fade-up 320ms cubic-bezier(.16,1,.3,1) both; }
.sb-stagger > *:nth-child(1) { animation-delay: 0ms; } .sb-stagger > *:nth-child(2) { animation-delay: 40ms; }
.sb-stagger > *:nth-child(3) { animation-delay: 80ms; } .sb-stagger > *:nth-child(4) { animation-delay: 120ms; }
.sb-stagger > *:nth-child(5) { animation-delay: 160ms; } .sb-stagger > *:nth-child(6) { animation-delay: 200ms; }""",
}

GUARD = """
@media (prefers-reduced-motion: reduce) {
  .sb-fade-up, .sb-drawer, .sb-tick, .sb-shimmer, .sb-marquee-track, .sb-chart-line, .sb-stagger > * { animation: none; opacity: 1; transform: none; }
  .sb-pop { transition: none; }
}"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("recipes", nargs="*")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    if args.list or not args.recipes:
        print("recipes:", ", ".join(RECIPES))
        return 0
    unknown = [r for r in args.recipes if r not in RECIPES]
    if unknown:
        print(f"unknown recipe(s): {unknown}; known: {', '.join(RECIPES)}")
        return 2
    names = list(dict.fromkeys(args.recipes))
    if "stagger" in names and "fade-up" not in names:
        names.insert(0, "fade-up")
    css = "/* slopbane motion recipes: " + ", ".join(names) + " */" + "".join(RECIPES[n] for n in names) + GUARD + "\n"
    if args.out:
        open(args.out, "w").write(css)
        print(f"wrote {args.out} ({len(names)} recipes + reduced-motion guard)")
    else:
        print(css)
    return 0


if __name__ == "__main__":
    sys.exit(main())
