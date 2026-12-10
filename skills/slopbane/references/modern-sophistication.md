# Modern sophistication: canggih dan modern without reading AI-made

Field lesson (2026-11-30): builds kept passing every mechanical gate
while the user's eye still read them as template output. The missing
layer is not more rules against tells; it is the positive craft that
makes a surface read as designed by a person in 2026. This file is the
positive checklist. The detector carries the negative half
(`gradient-blob`, `centered-hero`, `no-imagery`, `stock-section-order`,
`identical-cards`, `fade-up-everywhere`); this file carries what to do
instead.

## The 2026 systems (v1.6.0)

The six fresh direction systems live in
`references/modern-2026.md` — Barely-There UI, Tactile Realism,
Kinetic Type Hero, Single-Hue Commit, Dark-First Controlled
Maximalism, Anti-Grid Editorial. The direction round must name one
of them in DESIGN.md next to the Design Read, or record a one-line
reason for not using one. A build with no named 2026 system and no
reason has not made a direction decision. The system is a
commitment for the whole build: its palette strategy, type, layout
and motion are followed as written, and its paired signature move
is executed fully with real content.

## The pasaran (stock template) tells, and their replacements

- Centered hero stack (badge pill, centered headline, sub, two CTAs):
  replace with an asymmetric split, an oversized left-aligned headline
  that breaks the grid, a product object (price card, live panel,
  screenshot) as the hero's second actor, or a full-bleed image band.
- Gradient blobs and glow orbs behind content: replace with a real
  material - texture (grid, grain, blueprint lines), a photographic
  ground, or flat color with one deliberate shape.
- Icon + title + text feature trios in identical cards: replace with
  mixed-size tiles (importance sets size), a table/list grammar, or
  numbered rows with real data in them.
- Stock section order (hero, logos, features, testimonials, pricing,
  FAQ, CTA): reorder by the product's own argument. Put the price
  table or the live object where the template puts testimonials.
- No imagery at all: a Persuade surface with zero img/svg/video reads
  as a wireframe. Ship one real visual actor: product screenshot,
  generated scene, chart, map, or a drawn diagram in the product's
  own vocabulary.
- Stat rows with round numbers and no source: compute stats from the
  page's own data, or drop the row.

## Sophistication moves (pick per surface, record in DESIGN.md)

1. One dominant element per view. If everything is medium, nothing is
   designed. Hero object, price table, or live feed - one wins.
2. Density contrast: one dense region (table, feed, log) against one
   calm region (headline, summary). Uniform density reads generated.
3. Depth system: surface steps + hairlines + one offset shadow family.
   Depth from layering, never from glow.
4. Type with character: a display voice distinct from the UI voice
   (weight, width, or a second family with a job), tabular numerals
   for data, optical sizes where available.
5. Motion signature: one choreographed entrance or state transition
   with a named easing, plus instant feedback on every control.
   Fade-up on everything is the template default; a single signature
   move is the designed one.
6. Real states: empty, loading, error, and partial states designed,
   not left as blank boxes. Live data ticks; static data explains why.
7. Microcopy with entities and consequences: name the host, the
   threshold, the next action. Generic labels ("Overview", "Details",
   "Submit") are the loudest template tell after layout.
8. Imagery direction: photos and renders chosen for the product's
   world, cropped with intent (one ratio family), never stock-photo
   filler or icon-in-circle placeholders.
9. Data-viz craft: chart type follows data shape, end labels over
   legends, threshold marks where a limit exists, no line-chart
   monoculture.
10. A breakout: one element that breaks the grid on purpose (overlap,
    bleed, rotation, oversized numeral) - the thing a template would
    never ship.

## Neat and clean (rapih): the measurable half

Clean is not minimalism; clean is consistency the eye can verify.
Caps, enforced by the detector:

- Radius scale: at most 4 steps (e.g. 8 / 12 / 16 / pill) as tokens.
  `radius-sprawl` fires at 5 distinct values.
- Elevation scale: at most 3 shadows (resting, raised, overlay).
  `shadow-sprawl` fires at 4 distinct values. Hover reuses the next
  step up.
- Type scale: at most 7 sizes with real ratio contrast.
  `font-size-sprawl` fires at 8 distinct values. Sizes 1px apart are
  one step typed twice.

Rendered audit (`scripts/tidiness_check.mjs`, run at VERIFY on
desktop and mobile widths):

- Alignment: top-level blocks share at most 4 distinct left edges.
  Nested padding indents legitimately; sibling-level blocks must line
  up on shared edges.
- Rhythm: sibling gaps land on the 4px grid (within 1px). More than
  35% off-grid gaps fails.
- No horizontal overflow past the viewport, ever.
- Rows: siblings sharing a top edge share a height (spread over 10px
  and 18% fails).
- No clipped content: hidden-overflow boxes whose content is taller
  than the box are findings, not design.

## Verify

- Detector: zero hard/purpose findings; quality findings justified in
  one line each or fixed.
- skeleton_gate --band against the lead reference: containment at or
  above the floor (grammar followed), Dice below the clone threshold.
- design_gate: at least one signature decision moves the layout.
- direction: one 2026 system from `references/modern-2026.md` is
  named in DESIGN.md, or a one-line reason for not using one is
  recorded. No named system and no reason fails the direction
  round, however clean the detector score.
- Cold finish review with screenshots: "would an audience guess an AI
  made this?" - the answer must be no, with the reason named.
