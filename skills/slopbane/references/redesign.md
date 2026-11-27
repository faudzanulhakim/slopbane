# Redesign: unslopping a project that already exists

Refinement versus redesign semantics, world replacement, the eight-step unslop workflow, borrowed-parts audit, and After mode. Use this file when the project already ships and the job is to change how it looks and reads without breaking what it does.

## Slop severity tiers (decide the intervention from evidence)

Run the detector and deep_scan first, then act by tier. The tier is recorded in the session; skipping tiers needs a written reason.

- **Tier 0 - clean** (detector 0 blocking, deep vibe <= 15, visual verify passes): no redesign. Report and stop; do not churn a working page.
- **Tier 1 - polish** (findings are quality/advisory only, grammar and bones sound): tidiness + microcopy pass in place. Same layout, same content.
- **Tier 2 - repair** (purpose-gate findings, broken category grammar in spots, stock pairing or familiar palette): typeset + layout repair on the existing bones. Content and routes preserved; components rebuilt where they fail.
- **Tier 3 - drastic** (hard-gate findings, deep vibe > 40, or the screenshot fails category similarity): full replace-direction redesign. Keep content, data and working functions; replace shell, type, palette and composition. A Tier 3 verdict is shown to the user with the evidence before rebuilding.
- Continuation rule: an existing project is never restarted from zero by default. Inventory first, preserve what works, and let the tier decide how much changes.

## First decision: preserve or replace

- Refinement preserves. The incumbent identity, behavior, copy and everything outside the named scope stay. Work is polish, harden, clarify, adapt on the existing world. Ask before replacing factual copy or adding claims.
- Redesign replaces. Product truth, content, function, native affordances and constraints stay. The old look becomes evidence and anti-reference. Choose a replacement world through direction.md, replace DESIGN.md, and never split the difference into polish on the discarded look.
- State which one this run is, in one line, before touching files. When the user words are ambiguous, ask once with the two options named plainly.

## Step 1: Inventory what exists (no edits yet)

Run `scripts/project_audit.py <project>` and read its output. It reports stack, pages and routes, components, fonts and colors in use, detector score per file, and a borrowed-parts skeleton. Then add what a script cannot see:

- Screenshot every key surface at 1440px and at phone width (`before.png` per surface). Judge by render, never by code alone. When the app cannot run, use committed screenshots or fixtures and say so.
- List the product truth that must survive: features, real content, prices, data, flows, legal text, analytics hooks, SEO routes.
- List the constraints: stack idioms, component library, brand commitments, performance budget, supported browsers and devices.
- Write or refresh PRODUCT.md from the code and the user answers. Ask only what cannot be inferred.

## Step 2: Borrowed-parts audit

Walk every surface and list each part that could belong to any product: stock icon set, gradient hero, identical stat cards, empty empty-states, template footer, generic illustration, buzzword copy, dead controls, mock data wired as real. For each part record: where it is, detector rule ids when they fire, what replaces it from this product world, or why it stays. This list becomes the work plan and the final checklist.

## Step 3: Direction for the replacement world (redesign only)

Run the anti-convergence round in direction.md, with the old look added to the rut list: the current design is also a candidate nobody may pick again. Use `scripts/concept_seed.py --mode <mode>` to assign the direction and deal challengers, weigh them on audience identification and product clarity, and present one committed direction with its honest risk. The user picks, or says just do it and the pick is recorded with its reason.

For refinement, skip this step. The world stays, DESIGN.md is documented from the existing code instead (`document` pass: extract palette, type, spacing, radius and elevation actually in use).

## Step 4: Migration plan (slices, not a big bang)

Write the plan into `REDESIGN-PLAN.md` from the template before editing:

- Slice order by risk: tokens and browser surfaces first, then shared chrome (nav, buttons, cards, forms), then one representative surface end to end, then the rest surface by surface, then copy, then code-shape cleanup.
- Each slice names: files touched, borrowed parts it removes, states and breakpoints to recheck, and how to roll it back (git commit per slice is the default rollback).
- Content that is still undecided goes through the content ask-gate in direction.md at its slice, never invented to fill the gap.
- Assets follow assets.md: plan, confirmed total or cap, icon sheet and hero approved before the rest.

## Step 5: Rebuild slice by slice

- Keep features, content, routes and section order unless the plan says otherwise. Change how it looks and how the code reads, not what the product does.
- Apply ui-slop.md, copy-slop.md and code-slop.md per slice. Code-shape cleanup rides along only in files the slice already touches, unless the user approved a separate code pass.
- Run `scripts/slopbane.py` on the slice files. Use `--baseline` (see gates.md) so pre-existing findings outside the slice do not block it, and new findings inside the slice do.
- Screenshot the slice beside its before shot. Fix what one look shows before moving on. At most three check renders per slice.

## Step 6: Regression pass

- Click through every interactive element on changed surfaces, in every shipped theme and breakpoint. Record it element by element.
- Run the project build, linter and tests. Compare against the pre-redesign run from Step 1 when one exists.
- Walk the borrowed-parts list again. Anything still borrowed is listed in the report with its reason: provider missing, budget, user declined, out of scope.
- Check the things redesigns quietly break: focus order, alt text, heading levels, form labels, empty and error states, overflow at 360px, reduced motion, print styles when they exist.

## Step 7: Before and after, and the report

- Build a local before/after compare page (both shots at the same width, side by side or slider). It stays on the machine unless the user says yes to publishing, with the destination and audience named.
- Close with the gates.md report, plus two redesign lines: preserve or replace and why, and the rollback point (commit or branch) for the whole run.
- Update DESIGN.md to the shipped world and PRODUCT.md to any truth that changed. Stale context files are how the next session re-slops the project.

## The rescue flow: a finished project that still reads as slop

When the project works but looks generated (the common case: built
fast by an AI, shipped, now embarrassing), run the rescue flow. It
is the tier system above at full commitment, with research first:

1. **Audit before touching anything.** `project_audit.py` +
   detector + deep_scan + screenshots of every screen. Inventory
   what must survive: routes, data, functions, content, real
   users' habits. The rescue replaces the visual system, never
   the product.
2. **Classify the project kind** (`project_profile.py`): landing,
   dashboard, commerce, docs, tool. The kind decides the grammar
   floor; everything below serves it.
3. **Research how this kind of product flows, online.** Before
   designing, search the web for the category's real flow: what
   screens exist, in what order, what the primary task's path
   looks like, what states (empty, loading, error, success) real
   products handle. Sources in authority order: the category's
   own product docs and engineering blogs, component.gallery for
   component grammar (see `references/component-gallery.md`),
   teardowns for what to avoid, Pinterest/Dribbble for visual
   range only. Record the flow map in DESIGN.md: screens, order,
   primary path, states. If the existing project's flow fights
   the category flow, the category flow wins and the change is
   reported, not smuggled.
4. **Replace the whole visual system in one direction round.**
   Palette from `palette.py` (category-first on Operate), type
   from `references/typography.md`, icons redrawn as one family
   with a signature glyph (`references/assets.md`), assets
   replaced or redrawn, copy rewritten entity-first. Partial
   rescues (new colors on the old skeleton) keep the template
   bones and fail the taste audit.
5. **Anti-imitation check.** The research sets the floor for
   behavior; the seed world and signature set the identity. Put
   the new screenshot next to the references: if it could be
   mistaken for one of them, it is a copy, not a redesign:
   change the surface language until it is recognizably this
   product while keeping the flow grammar.
6. **Migrate in slices, verify each.** Same migration discipline
   as Step 4-6 above: tokens first, then shell, then screens;
   click-through and detector/deep_scan after every slice; the
   before/after page at the end.

## Hard rules for redesigns

- Never redesign on a dirty working tree without naming it. Commit or stash first, or record the exact state in the plan.
- Never delete a working feature, route or content to make the design cleaner. Removing a section needs the user yes when it carries product truth.
- Never ship a slice that fails the hard gate in gates.md, even when the old version failed it too. New work meets the floor.
- Never claim the redesign is done from code reading alone. Render, click, measure, then report.
