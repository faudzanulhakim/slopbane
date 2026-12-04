#!/usr/bin/env python3
"""One-prompt kickoff: seed + reference plan + DESIGN.md scaffold + gate.

Field lesson (2026-11-30): reference research existed as prose doctrine and
design_gate enforced it, but under one-prompt pressure the steps were skipped
entirely - most visibly on artifact builds, which never got a project dir, so
the gate never ran. This script makes the research path the path of least
resistance: one command creates the project, rolls the taste-aware seed,
prints the reference hunt plan, scaffolds DESIGN.md with every gate-required
section, then runs design_gate --strict and exits with its verdict. A build
(or a builder handoff) that starts here cannot silently skip research: the
gate stays red until refs are captured and the record is filled.
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

SCAFFOLD = """# DESIGN.md: {name}

Direction decision: TBD

## Brief
{brief}

## Product direction
- Audience: TODO (who exactly, in what situation - must fail the swap test)
- Job to be done: TODO (the one outcome, in the user's words)
- Primary action: TODO (the single action this screen exists for + what happens after)
- Content inventory: TODO (real entities, fields, values, ranges, counts)
- States: TODO (empty, loading, error, success, edge cases)
- Trust surface: TODO (computed numbers and mechanics, not badge claims)

## Reference URLs
- TODO: URL of a real product you opened and screenshotted
- TODO: second real product
- TODO: third real product

## Visual traits
TODO: per reference, what you actually saw (type voice, color behavior,
card/list anatomy, density, one not-generated tell). Screenshots live in
`.slopbane/refs/` - view them, do not describe from memory.

## Taken / Developed / Refused
- Taken: TODO
- Developed: TODO
- Refused: TODO

## Material system
- Ground: TODO
- Surface: TODO
- Type voice: TODO
- Data treatment: TODO
- Signature: TODO

## Seed layout consequence
{seed_consequence}

## Reference skeletons
- TODO-name: topbar, hero, grid, footer

## Tokens
| token | value | job |
|---|---|---|
| --ground | TODO | page ground |
| --ink | TODO | primary text |
| --accent | TODO | one accent, named jobs only |
| --font-display | TODO | display type voice |
| --size-base | TODO | base font size (type scale <= 7 steps) |
| --space-unit | 4px | spacing grid unit (all spacing multiples) |

## Signature decisions
- TODO: a screenshot-visible decision present in no reference
- TODO: second
- TODO: third (at least one signature must move the layout itself: grid, asymmetry, overlap, region order, density - color/type-only signatures fail the gate)
"""


def run(args):
    return subprocess.run([sys.executable] + args, capture_output=True, text=True)


def main():
    ap = argparse.ArgumentParser(description="slopbane one-prompt kickoff")
    ap.add_argument("project", help="project directory to create/use")
    ap.add_argument("--surface", required=True,
                    choices=["commerce", "dashboard", "docs", "landing", "tool"])
    ap.add_argument("--brief", default="", help="one-line product brief")
    ap.add_argument("--mode", default="Persuade",
                    choices=["Persuade", "Operate", "Read", "Experience"])
    ap.add_argument("--seed", default=None, help="concept_seed seed string")
    a = ap.parse_args()

    proj = os.path.abspath(a.project)
    refs = os.path.join(proj, ".slopbane", "refs")
    os.makedirs(refs, exist_ok=True)
    name = os.path.basename(proj.rstrip("/")) or "project"

    seed_args = [os.path.join(HERE, "concept_seed.py"), "--mode", a.mode,
                 "--surface", a.surface, "--avoid-used", "--json"]
    if a.seed:
        seed_args += ["--seed", a.seed]
    seed_run = run(seed_args)
    seed = {}
    try:
        seed = json.loads(seed_run.stdout)
    except json.JSONDecodeError:
        print("seed roll failed:", seed_run.stderr.strip()[:300])

    assigned = seed.get("assigned", {})
    print(f"== seed: {assigned.get('name', '?')} (family {assigned.get('family', '?')})")
    if assigned:
        print(f"   ground: {assigned.get('ground', '')}")
        print(f"   type:   {assigned.get('type', '')}")
        print(f"   signature: {assigned.get('signature', '')}")
    if seed.get("assigned_conflict"):
        print("   TASTE CONFLICT: assigned world matches a rejected family - "
              "name it in DESIGN.md or reroll")
    rejected = seed.get("rejected_before") or []
    if rejected:
        print("   rejected before (do not propose): " + ", ".join(rejected))

    hunt = run([os.path.join(HERE, "reference_hunt.py"), a.surface,
                "--project", name, "--search", "--out", proj])
    print("\n== reference hunt plan")
    print(hunt.stdout.strip())
    if hunt.returncode != 0:
        print("   warning: reference search did not complete "
              f"({hunt.stderr.strip()[:200]}) - plan printed above, "
              "run reference_hunt.py --search by hand before the gate")

    design = os.path.join(proj, "DESIGN.md")
    if not os.path.exists(design):
        consequence = assigned.get("signature", "TODO: one layout consequence of the seed world")
        with open(design, "w") as f:
            f.write(SCAFFOLD.format(name=name, brief=a.brief or "TODO",
                                    seed_consequence=consequence))
        print(f"\n== scaffolded {design}")
    else:
        print(f"\n== DESIGN.md exists, left untouched")

    gate = run([os.path.join(HERE, "design_gate.py"), "--strict", proj])
    print("\n== design gate (strict)")
    print(gate.stdout.strip())
    if gate.returncode != 0:
        print("\nNext actions before BUILD or any builder handoff:")
        print("1. Open 2-3 real products from the hunt plan, screenshot them "
              "into .slopbane/refs/, and view the screenshots.")
        print("2. Fill Reference URLs + Visual traits + Taken/Developed/Refused "
              "from what you saw (run reference_analyze.py on the shots).")
        print("3. Record the Direction decision (user-picked / delegated / "
              "user example) and the material system + tokens.")
        print("4. Re-run: design_gate.py --strict " + proj)
    return gate.returncode


if __name__ == "__main__":
    sys.exit(main())
