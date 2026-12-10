# Modern 2026: six fresh direction systems

Field lesson (2026-12-09): the skill had the rules to reject the
template, but its own direction catalog still converged on one look.
The seed worlds skew analog-editorial, the seven signature moves get
reused, and the starter plans repeat the same skeleton. A build can
pass every gate and still read as the same page in a different coat.
These six systems are the 2026 answer to that monotony: each one is
a complete visual system, not a palette swap, and each one is chosen
at DIRECTION, named in DESIGN.md, and executed fully.

The 2026 ground they share, from the reference hunt of the same
week: restraint is the answer to AI sameness, not louder decoration.
The strongest current work puts typography forward as the hero,
commits hard to one dominant colour, designs dark-first when the
use scene is dark, fills the layout with controlled detail instead
of empty calm, and lets a real material texture carry the warmth.
None of these systems uses a purple-to-blue gradient, a single
default grotesque for everything, or a centered hero plus three
equal cards as the default shape. If a build lands on any of those
three, it has not picked a system — it has picked the average.

How to use this file: the direction round names one system below
(or records a one-line reason for not using one — see
`references/direction.md`). The system names the palette strategy,
the type, the layout, the motion, and the signature move it pairs
with (see `references/signature-moves.md`). The seed worlds in
`scripts/concept_seed.py` carry the same six systems so the roll
can deal them; a pinned user direction still beats the roll.

## 1. Barely-There UI

Restraint as the signal: one typeface doing most of the work,
borders thinned to low-opacity hairlines, structure from whitespace
and typographic weight instead of chrome.

- When to use: dashboards, developer platforms, tools built on data
  and trust, Read surfaces where the content is the product.
- When NOT to use: Persuade surfaces that need one memorable
  moment to convert, or any page with no strong type voice — quiet
  without a voice reads as unfinished, not minimal.
- Palette strategy: near-white or near-black ground, one ink, one
  accent used once. Colour steps come from opacity on the ink, not
  from new hues. OKLCH ramps keep the steps even.
- Type: one grotesque family, weight contrast doing the hierarchy
  work. Tabular numerals wherever figures compare. No second
  display face — the weight ladder is the voice.
- Layout: hairline rules separate, generous whitespace separates,
  one oversized display line per view. No cards unless the content
  is a list of objects; rules and rows carry the structure.
- Motion: hover and focus only. Nothing enters, nothing scrolls
  into place. The stillness is the point.
- Risk: too quiet to read as designed. Needs exactly one dominant
  element or it lands on the washed centroid.
- What to avoid: grey-on-grey text that fails contrast, hairlines
  so faint they vanish at phone width, a second accent sneaking in
  "just for the CTA".
- Pairs with: Barely-There Hairline (signature move).

## 2. Tactile Realism

A real material from the product world as the ground: paper stock,
grain, blueprint lines, graph paper, bench marks — texture a person
could have touched, carrying real information.

- When to use: brands that want to signal a person made the work;
  products with a physical world (workshops, kitchens, print shops,
  field work, craft) where the material is the story.
- When NOT to use: pure software with no physical counterpart, or
  any surface where texture would sit behind dense data and hurt
  reading. Texture behind a table is noise.
- Palette strategy: ground from the material (paper, timber, steel),
  one flat accent drawn from the same world, ink for text. No
  decorative gradient — the material supplies the depth.
- Type: a grotesque with a texture note, mono only for measurements
  and figures. Labels set small and quiet so the material speaks.
- Layout: the material is the frame — ruled lines, tickets, cards
  as physical objects, one object shown whole per view. Density
  varies by content weight, like a bench, not a grid.
- Motion: one physical gesture — a card that settles, a ticket that
  slides in once. Motion answers what moved, never decorates.
- Risk: texture as decoration lies about the process. If the grain
  does not come from the subject world, it is a filter, not a
  material.
- What to avoid: grain overlays, stock paper textures, fake wear,
  handwriting fonts, texture on every surface instead of one.
- Pairs with: Tactile Surface (signature move).

## 3. Kinetic Type Hero

The headline is the visual. Oversized type at hero scale, set in
motion once, carrying the whole first screen — no hero image, no
supporting visual competing with it.

- When to use: Persuade surfaces with one sentence worth shouting;
  launches, portfolios, editorial statements, any page whose words
  are the product.
- When NOT to use: Operate surfaces, commerce where the product
  must be seen to be judged, or any headline that does not earn its
  size. Type at poster scale with nothing to say is shouting.
- Palette strategy: flat ground, one ink, one accent reserved for
  the headline moment. The type carries the colour; nothing else
  competes.
- Type: one variable display face at hero scale — weight and width
  as the motion axes, the headline tightening as it grows. Body in
  a quiet companion face. One scale, fluid between steps.
- Layout: the headline is the layout. One oversized line (or two
  at most), left on the grid or breaking it, the action below it.
  Everything else on the first screen defers.
- Motion: one choreographed entrance for the headline — words that
  settle, a line that draws — then stillness. Reduced-motion gets
  the final state, designed, not broken.
- Risk: the words must earn the scale. A generic claim at 200px
  reads louder and emptier than the same claim at 40px.
- What to avoid: animating every word on the page, a second
  display face fighting the hero, a background image behind the
  type, a badge pill above the headline.
- Pairs with: Kinetic Headline (signature move), recipe
  `hero-kinetic` in `sections/sections-library.md`.

## 4. Single-Hue Commit

One saturated colour, committed hard. The entire palette is built
from that hue — tints, shades, desaturated variants — and nothing
else is allowed in.

- When to use: brands with one colour they own; SaaS, fintech,
  commerce where a single hue can carry recognition across every
  surface.
- When NOT to use: products whose data needs categorical colour
  (statuses, charts with many series), or a hue picked because it
  is fashionable this season. A borrowed hue is a costume.
- Palette strategy: one hue in OKLCH, the ramp doing all the work
  — ground, surface, text, accent, hairline. Hue discipline is the
  identity: a second hue is a direction failure, not a flourish.
- Type: one grotesque family; hierarchy from hue steps and weight,
  not from a second colour. Numerals tabular, labels quiet.
- Layout: colour blocks sort real categories — one block per
  section job, flat, with hard edges. Importance sets size, not
  colour variety.
- Motion: one motion signature in the hue — a state change that
  deepens the hue, a hover that steps up the ramp. Motion stays
  inside the system.
- Risk: one hue done timidly reads as a tint accident. Commit hard
  or pick another system; a half-committed hue is the worst of
  both.
- What to avoid: a second accent "for contrast", gradients inside
  the hue (a ramp is steps, not a blend), neon saturation that
  fails contrast.
- Pairs with: Single-Hue Field (signature move).

## 5. Dark-First Controlled Maximalism

Designed dark first, not given a dark toggle — and filled with
controlled detail: layered compositions, overlapping elements,
rich colour, all held by one strict hierarchy.

- When to use: SaaS and developer tools, entertainment, portfolios,
  any audience that lives in dark interfaces and expects density.
  Best when the product has real content to fill the layers.
- When NOT to use: Read surfaces, print-like documents, or any
  product whose audience reads in daylight on paper. Dark as
  identity without a use-scene reason is the centroid.
- Palette strategy: dark-first ground with layered surfaces (steps
  + hairlines + one offset shadow family), one owned accent at full
  saturation, white type. Depth from layering, never from glow.
- Type: heavy grotesque titles, quiet sans for metadata, tabular
  figures. One display voice distinct from the UI voice.
- Layout: layered, overlapping compositions with unequal
  importance — one dominant element per view, dense regions against
  calm ones. Maximalism is controlled by the hierarchy, not by
  emptying the page.
- Motion: one signature motion with a named easing, plus instant
  feedback on every control. One meaningful transition between
  states, never animation on everything.
- Risk: maximalism without a hierarchy is noise. If nothing
  dominates, the page is a pile, not a design.
- What to avoid: glow orbs, violet-fuchsia gradients, glass panels
  stacked on glass, equal-sized bento cells, animation count as
  craft.
- Pairs with: Dark-First Depth (signature move).

## 6. Anti-Grid Editorial

Off-grid editorial composition: asymmetric columns, overlapping
elements, oversized numerals and rules as structure — a magazine
page, not a framework grid.

- When to use: editorial, publishing, luxury, portfolios, any
  Persuade or Read surface where the reading order itself is the
  argument.
- When NOT to use: Operate surfaces where the five-second rule
  governs (dashboards, tools, checkout) — a broken grid there
  costs comprehension, not just neatness.
- Palette strategy: editorial ground (paper white or ink black),
  one spot colour, rules in ink. Colour is a decision, not a
  wash: one spot colour doing one job.
- Type: oversized serif or grotesque display, column rules as
  structure, folios and running labels as metadata. Hierarchy from
  size and position, not from boxes.
- Layout: off-center content, overlapping elements, a diagonal or
  staggered flow. One deliberate break per view; everything else
  disciplined so the break reads as intent.
- Motion: scroll reveals on the one or two elements that earn
  them, sparingly. The page reads first as a spread, then moves.
- Risk: a broken grid without a reason reads as a mistake. Every
  break needs a product reason recorded in DESIGN.md.
- What to avoid: five breaks on one view, centered stacks, cards
  in equal rows, decoration that comes from no object in the
  product world.
- Pairs with: The Breakout (signature move), recipe
  `features-asymmetric` in `sections/sections-library.md`.

## The 2026 rule

At DIRECTION, name one system from this file and record it in
DESIGN.md next to the Design Read, or record a one-line reason for
not using one. A build with no named system and no reason has not
made a direction decision — it has drifted back to the average.
The system is a commitment for the whole build: the palette
strategy, the type, the layout and the motion above are followed
as written, and the signature move it pairs with is executed
fully with real content. Swapping systems mid-build without
recording the swap is a direction failure, not a fix.
