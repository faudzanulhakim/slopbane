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
# slopbane-disable vague-todo: scaffold placeholders keep the design gate red until the record is filled
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

SCAFFOLD = """---
colors:
  ground: {{ value: "TODO", job: "page ground" }}
  ink: {{ value: "TODO", job: "primary text" }}
  accent: {{ value: "TODO", job: "one accent, named jobs only" }}
typography:
  display: {{ value: "TODO", substitute: "TODO", job: "display type voice" }}
  body: {{ value: "TODO", substitute: "TODO", job: "body type voice" }}
  base: {{ value: "TODO", job: "base font size, type scale at most 7 steps" }}
spacing:
  unit: {{ value: "4px", job: "spacing grid unit, all spacing multiples" }}
rounded:
  card: {{ value: "TODO", job: "card radius" }}
---

# DESIGN.md: {name}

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

## Reference provenance
- TODO: one line per reference URL above, classed shipped (live product, may anchor the visual system) or concept (mockup or generated concept, feature ideas only)

## Identity
Product ritual: TODO (the action the product serves, in physical terms)
Dominant object: TODO (the object the ritual handles, shown whole at scale)
Not copied from reference: TODO (one composition element deliberately not taken)

Taste profile: TODO (the owner's proven taste in one line, or a Taste experiment line with explicit approval)

## States
Empty state: TODO (what the user sees with no data, and the first action)
Loading state: TODO (what holds the layout while data loads)
Error state: TODO (the failed thing named, plus the recovery)
Success state: TODO (the specific outcome confirmed)
Signature interaction: TODO (one named brand-driven interaction: element, trigger, movement, duration; or not applicable with a reason)
## Synthesis matrix
- Reference one: taken TODO; developed TODO; refused TODO
- Reference two: taken TODO; developed TODO; refused TODO
- Reference three: taken TODO; developed TODO; refused TODO
Upgrade thesis: TODO (what the combined version does better than each reference, not a clone, not an average)
Physical structure: TODO (the activity, place or transaction ritual that is the layout)
Owner eye loop: first render is a draft; screenshot hero and full page compared against references and benchmarks; rebuild structure if it reads as a section tour; owner verdict pending
Palette source: TODO (place and materials the colours come from, never the product category: plant is not green, coffee is not brown, gaming is not purple)
Physical continuity: TODO (same place/object throughout scroll and every section, never hero only)
Real evidence assets: TODO (2+ real screenshots/photos with file/source, or none with consequence: no fake CSS visuals, typographic evidence)
Section rhythm variation: TODO (3+ distinct forms/densities, never eyebrow+h2+paragraph+grid repeated)
Screenshot critique: pending first render; hero and full page vs references and benchmarks, stiff points named, rebuild or ship decision before delivery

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

## Signature decisions
- TODO: a screenshot-visible decision present in no reference
- TODO: second
- TODO: third (at least one signature must move the layout itself: grid, asymmetry, overlap, region order, density - color/type-only signatures fail the gate)

## Known gaps
- TODO: one uncovered state, surface, or limit, named specifically (or none with a reason)
{starter_section}"""

STARTER_SECTION = """
## Starter
Starter: slopbane-starter v1
Section plan:
- TODO: <recipe-id>: <pekerjaan konten section ini>
"""

# Starter scope v1 is Persuade only (O1): landing + commerce surfaces.
# dashboard / docs / tool are Operate/Read surfaces and get no starter.
STARTER_SURFACES = {"commerce", "landing"}
STARTER_VERSION = "slopbane-starter v1"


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
    ap.add_argument("--no-starter", action="store_true",
                    help="skip copying the starter frame (Persuade projects only)")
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
    starter_copied = False
    if not os.path.exists(design):
        consequence = assigned.get("signature", "TODO: one layout consequence of the seed world")
        starter_section = ""
        if not a.no_starter and a.surface in STARTER_SURFACES:
            starter_section = STARTER_SECTION
        with open(design, "w") as f:
            f.write(SCAFFOLD.format(name=name, brief=a.brief or "TODO",
                                    seed_consequence=consequence,
                                    starter_section=starter_section))
        print(f"\n== scaffolded {design}")
    else:
        print(f"\n== DESIGN.md exists, left untouched")

    # Starter frame (v1 Persuade only): copy starter.html + starter.css
    # only when the project has no index.html yet. Never overwrites.
    if a.no_starter:
        print("\n== starter: skipped (--no-starter)")
    elif a.surface not in STARTER_SURFACES:
        print(f"\n== starter: not copied (surface {a.surface} is outside "
              "the v1 Persuade scope: landing/commerce only)")
    else:
        index = os.path.join(proj, "index.html")
        if os.path.exists(index):
            print("\n== starter: index.html exists, left untouched")
        else:
            src_dir = os.path.normpath(os.path.join(HERE, "..", "starter"))
            copied = []
            for fname in ("starter.html", "starter.css"):
                src = os.path.join(src_dir, fname)
                dst = os.path.join(proj, "index.html" if fname == "starter.html" else fname)
                if os.path.exists(src):
                    with open(src, "rb") as fsrc, open(dst, "wb") as fdst:
                        fdst.write(fsrc.read())
                    copied.append(os.path.basename(dst))
            if copied:
                starter_copied = True
                print(f"\n== starter: copied {STARTER_VERSION} -> {', '.join(copied)}")
                print("   Replace every placeholder token in starter.css with the "
                      "DESIGN.md token before shipping - a build that ships the "
                      "placeholders fails spec compliance by design.")
            else:
                print("\n== starter: source files not found under "
                      f"{src_dir} - nothing copied")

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
