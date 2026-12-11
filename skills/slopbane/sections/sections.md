# Sections library — how to use it

A starter frame plus a library of twenty section recipes. The library is
a complement to real references, never a replacement: every project still
starts from reference research (DESIGN.md, `design_gate --strict`), and
the recipe is chosen from the Job + direction, not dealt and not picked
by taste alone.

## The workflow

1. **Write the plan first.** In DESIGN.md, section `## Starter`, one
   line per section: `- <recipe-id>: <the content job of this section>`.
   The order written is the order built (`plan-mismatch` enforces it).
2. **Read only the recipes you use.** Open `sections-library.md` at the
   recipe ids in your plan. Do not read the whole library and do not
   copy a plan wholesale — the plan is yours, the recipes are parts.
3. **Build exactly like that.** Each recipe states its numbers at 1440
   and at 390, its copy limits, its visual, its motion. The numbers in
   the library are the same numbers `layout_check.mjs` enforces; a
   selftest probe compares the two and fails on drift.
4. **Choose with a reason.** If two recipes fit one slot, write one line
   in DESIGN.md naming the job, the direction (dials, seed world,
   signature move), and why this recipe serves it. Never roll a die:
   there is no unseeded random draw anywhere in this slice.

## The hard cross-section rules

These are enforced by the layout check (§6 of the gate), not by taste:

- One idea per section, one h2, one action (a pair only in the hero).
- Neighbouring sections never share a recipe.
- A card layout (2x2 / bento) is used at most 2x per page.
- Imageless sections only for price-tiers / FAQ / spec tables / forms /
  statement moments, each once, and two imageless sections never sit
  next to each other.
- A short section (<495px desktop, <464px at 390) is merged into the
  section above it.
- Whole objects (a product / a place shown whole) appear at most in the
  hero + 2 sections.

## The starter frame

`starter/starter.html` + `starter/starter.css` is the frame, not a look.
It ships with placeholder tokens that must be replaced with the DESIGN.md
token before shipping — a build that ships them fails spec compliance
(off-token fonts) by design. The frame gives you: fixed nav, one section
per screen on Persuade (min-width 1024px), one `.wrap` (1120px, 64px
gutter at >=1024px, 24px below 700px), fluid type (max 7 sizes), and
focus / reduced-motion states. It has no look of its own: the seed and
the signature move must break the frame, or the build fails the
signature-layout and skeleton-band gates.

## The six page plans

`sections-library.md` ends with six complete page plans: (a) product
landing, (b) commerce store in the Bag Vault pattern (one product per
screen, dossier not grid), (c) company / operations in the mining-site
pattern, (d) Fresh 2026 landing (Kinetic Type Hero), (e) asymmetric
commerce (Single-Hue Commit), (f) anti-stack landing (Dominant Object
+ Scroll Choreography). A plan is a starting order, not a template: swap a recipe when
the Job says so, and record the reason in DESIGN.md.

## What the library does not do

- No photos or icons (separate slice).
- No palette / font dealing (the seed + `palette.py` own colour and
  type; the library is composition and layout only).
- No Operate / Read starters (v1 is Persuade: landing, commerce,
  company). Dashboard / docs / tool surfaces do not get the starter.
