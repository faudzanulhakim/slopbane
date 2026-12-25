# Anti-stiffness: provenance, feel briefs, ritual identity (v1.9.0)

Field lesson 2026-12-14: three builds of one collection app were
rejected by eye in one morning while the format gate stayed green.
The first used a generic dashboard skeleton under a warm paper skin.
The second copied a print-led concept page as its visual system.
That concept turned out to be the output of a prompt tutorial. The
reference itself was generated, so the build read as generated, and
its locked zero radius made the interface literally stiff. The third
copied the owner's own accepted page composition whole. That read as
a template too, only with a different source. The fourth build took
its composition from the product ritual instead. This document turns
those rejections into rules the gate can hold.

## 1. Reference provenance

Every reference in DESIGN.md carries a class. The class decides what
the reference is allowed to teach.

- `shipped`: a live product, shop, or app that real users touch. A
  shipped reference may anchor the visual system. Its density has
  survived real content. Its spacing has survived real states.
- `concept`: a mockup, a prompt tutorial result, or a generated
  concept image. A concept reference may supply feature ideas only.
  It may never anchor the visual system, because its look was never
  tested against real content or real use.

Record one line per reference under a Reference provenance heading:

    ## Reference provenance
    - https://shop.example/ shipped, visual-system reference: live store, viewed 2026-12-14.
    - https://concept.example/ concept, feature ideas only: prompt tutorial concept.

design_gate fails when a reference URL has no class. It also fails
when a concept reference is recorded as the visual-system reference.
When the class is unclear, treat the reference as concept until a
live product proves otherwise. A screenshot with no product behind
it is a concept, however polished it looks.

## 2. Feel brief, not spec brief

A builder brief locks three things only:

1. The feel, in plain words. Example: calm and spacious.
2. The dominant object or the product ritual. Example: the record
   on the platter, the sleeve pulled from the crate.
3. The prohibitions. Example: no uniform card grid as the whole
   page, no copied reference composition.

Radius, density, and the exact palette stay open in the brief unless
one of them is the product identity itself. DESIGN.md tokens record
the decisions after they are made. Tokens are a record of choices.
They are not a cage built before the first render.

Stiffness warning: a brief that locks zero radius together with flat
blocks and packed density will produce a stiff interface on purpose.
That combination needs an explicit owner decision before the build
starts, recorded in DESIGN.md. The same warning applies to a brief
that locks one spacing value for every section, or one card size for
every record. Locked uniformity reads as stiffness even when every
individual value looks deliberate.

## 3. Identity from the product ritual

References give the family of feel. The composition comes from the
product ritual: the physical or habitual action the product serves.
A vinyl collection is browsed by flipping a crate and reading
spines. A roastery sells a roast curve and a bag. A ticketing page
sells a seat and a date. The dominant object is the thing the ritual
handles, shown whole and at scale.

DESIGN.md records three lines:

    Product ritual: flipping the crate, pulling one sleeve out, lowering the needle.
    Dominant object: the record on the platter with the tonearm.
    Not copied from reference: the category tile row and the two-line headline.

Copying a reference composition whole counts as a template, the same
as a generic grid. The skeleton band already measures layout
divergence from references. The not-copied line names the deliberate
difference before the build, so divergence is a decision and not an
accident. Operate and Read surfaces may record the exemption line
instead, the same pattern as the composition record.

## 4. Taste profile

DESIGN.md records the owner's proven taste profile in one line:

    Taste profile: calm dark surfaces with generous radius; covers lead; one accent.

The profile comes from accepted builds, not from a questionnaire.
When the direction leaves the profile on purpose, record the
departure as an experiment and get explicit approval before building:

    Taste experiment: print-led flat colour blocks, outside the recorded profile, approved by the owner.

An unrecorded profile means the agent's default taste picks the
direction. The default drifts toward loud systems that show off.
The recorded profile is the counterweight. It belongs to the owner
of the project. No profile ships as a universal default in this
skill; each project records its own.

## 5. Human-eye checkpoint

The gate measures patterns. It does not measure whether a page is
good to look at. Gate green is never reported as good. Every build
report separates two verdicts:

- Gate result: the mechanical checks, with their numbers.
- Visual judgment: pending until the owner looks, or the owner's
  verdict in the owner's words.

Calibration examples, both gate-green and eye-rejected:

- A coffee roastery demo passed every gate and still read as stiff.
  The composition was a linear stack under a changed skin. That
  rejection produced the stiffness audit.
- A vinyl collection demo passed the format gate three builds in a
  row. The eye rejected a generic dashboard skeleton, then a copied
  prompt-tutorial concept, then a copied composition. That sequence
  produced this document.

When the eye rejects a gate-green build, the rejection is data about
the direction. Record it in the taste profile before proposing the
next direction. Never defend the build with its scores.

The positive craft layer that replaces the rejected direction lives
in `references/clean-modern.md` (v2.0.0): calm density, designed
states, quiet signature motion, and the editorial centroid named
beside the washed and glow centroids.

## The pendulum template (field lesson 2026-12-23)

Refusing one family must not install its opposite. After bright
poster-pop was refused and down-weighted, the next fresh build swung
to a generic calm-dark template: dark ground, flat vector mountain
illustration as the hero, a three-item checklist under the headline,
search with filter chips, and a side summary card. The owner read it
as generated on sight. The skeleton had changed colour, not kind.

Three rules close the swing:

- Accepted taste constrains feel, never palette or layout. Clean,
  rounded, spacious, photo-led, one accent, calm: calm is a feel,
  not a dark ground default. Ground colour is derived per project
  from the researched references.
- Hero imagery is recorded and gated. Commerce and landing heroes
  lead with a real photo, the product object, or the ritual scene.
  Flat generic vector illustration is not a hero. Illustration
  passes only as a drawn system justified as product-specific.
- Hero checklist plus filter chips plus side summary card is a named
  convergence pattern. The stiffness audit flags it as
  template-skeleton. Derive the layout from the product ritual
  instead: the counter, the crate, the plan, the receipt, whatever
  the product actually does with hands.

Reference traits must name composition and imagery type. Colour-only
traits let any template claim it was researched.


## Research, combine, upgrade (owner correction 2026-12-25)

Approved benchmarks were not produced by refusing families or
counting controls. They came from researching shipped references,
combining what each does best, and upgrading past each one. The
checklist era that followed produced contained hero cards,
alternating rows, dashboard costumes and numbered section tours:
every rule satisfied, the eye still reading generated. Those
records and counters were rolled back.

The positive pipeline, enforced by design_gate:

1. Research at least three shipped references on different hosts.
   Traits name composition, imagery, interaction and content.
   Screenshot or open each one; a URL authored without looking
   is not research.
2. Synthesis matrix: per reference, taken, developed, refused.
3. Upgrade thesis: what the combined version does better than
   each reference. Averaging is template. Cloning is template.
4. Physical structure: the activity, place or transaction ritual
   is the layout. Living floor plan, bakery shopfront with tray
   quota and paper receipt, tile table, slot cabinet with lever
   and shared balance. A list, panel set or section tour is not
   a place.
5. Owner eye loop: first render is a draft. Screenshot hero and
   full page, critique against references and benchmarks, name
   where it is weaker, rebuild structure if it reads as a
   section tour. Never deliver a section tour. Owner verdict
   stays pending until the owner speaks.

Visual repetition is measured on the built HTML by the stiffness
audit: numbered tour, alternating bands, pill density, identical
cards, dashboard costume, over-explaining copy, contained hero,
alternating rows, flat box plan. Three findings fail. The probes
catch repetition; they do not create identity. Identity comes
from the synthesis.

## Prop costume and category palette (2026-12-25)

A physical prop is not a physical structure. Planks, signs, receipts,
pins and tape pasted onto a repeated section skeleton read as costume,
however rich the interactions. The stiffness audit flags prop-costume,
identical zones, container repeat, script-font sprawl (handwritten
accent in more than two roles), repeated material gradients, and the
category palette centroid: plant equals green, finance equals green
or blue, coffee equals brown, gaming equals purple. Palette derives
from the place and its materials, recorded as the palette source in
the pre-build contract (references/builder-brief.md). No contract, no
build: a builder handed only a topic invents the category template.

## Hero-only physical object (2026-12-25 portfolio)

A night ops desk lived in the hero, then the page became plain navy
sections: eyebrow handwriting explaining the metaphor, heading,
paragraph, grid, repeated. Zero real images, fake CSS gauge and
graph visuals, traffic dots on every window, navy teal amber glow.
Skin changed, skeleton identical to the rejected rack version.

Rule: one place persists throughout scroll. Section form and
density vary. Evidence is real screenshots or photos, or explicit
none with no fake visuals. Metaphor explained in copy means layout
failed to embody it. Stiffness probes: section-formula-repeat,
physical-structure-ends, no-real-assets, repeated-window-chrome,
ai-dark-glow.
