# Taste: the frontend judgment layer

Rules keep a page from being wrong. Taste is what makes it worth
looking at twice. This file is the judgment layer above the gates:
the detector cannot score it, so the visual verify scores it by eye
(see `references/visual-verify.md`).

## What taste is, operationally

Taste is a small number of strong decisions, executed consistently,
with everything else quiet. A page with taste can answer, in one
sentence each:

1. **What is the one memorable decision?** A type voice, a layout
   move, a color commitment, an artifact. If there are five, there
   are none. Pick one signature and let it carry the page; demote
   the rest to supporting roles.
2. **What was removed?** Taste shows in the deletions: the second
   accent color, the decorative divider, the card that only filled
   the grid. A design that only ever added things has no editor.
3. **Where does the eye land first, second, third?** Hierarchy is a
   sequence, not a pile of emphasis. One dominant element per view;
   the second element visibly quieter; the rest texture.
4. **What does the whitespace do?** Empty space is a material with
   a job: it separates, it breathes, it makes the dense parts read
   dense. Uniform padding everywhere is not whitespace design, it
   is the absence of it.
5. **Does the type have a voice?** Type is the loudest taste signal
   on most pages. A chosen pairing with a reason (see
   `references/typography.md`) beats a correct scale in a default
   face. If the fonts could belong to any product, the page has no
   voice yet.

## House rules (win over everything else in this file)

1. **No caption or description under any image, render or visual.** Licence credits go in one footer line.
2. **Every visual renders, never an empty ground,** at desktop, laptop, tablet and phone widths. Verify in a real browser at all four before the gate.
3. **Equal left and right content edges.** Ragged margins read as unfinished.
4. **Hover micro-animations, specified:** a linked card lifts 2px, a photo zooms 1.02-1.03 inside its frame, buttons step on hover and press on click, underlines draw. No tilt, no carousels, no timed tabs.
5. **Real photographs lead** for place, product and service pages: the product, the people, the rooms, the work. Licensed stand-ins of the same kind when the client has none; a product render only when the brief asks for 3D.
6. **Real brand icons in their own colours** when a page names a tool: never a drawn look-alike, never a letter in a circle where a real mark exists. A fictional client's own mark is designed, never borrowed.
7. **Effects are kind-gated.** Shader effects, scenes, dark grounds and loops only where the trade has a technical subject (software, gaming, tech, fintech, hardware). A cafe, bakery, guesthouse or shop gets photographs, flat colour and type. Classify the kind first (software / gaming / tech / product / service / place) and let it decide what is allowed.
8. **Contact hygiene:** street and district only, no house number, postcode or coordinates; no register or VAT numbers; no phone in a real format; contacts on `.example`.
9. **Neon and gradient are slop signals, not style.** Saturated neon hexes and decorative gradients announce generated UI faster than any layout tell (detector: `neon-color`, `ai-gradient`). Identity comes from decisions, not saturation.

## Dealt moments

Every Persuade page carries one memorable moment (two on a long page, never three): the one place where the page does something a visitor remembers, in a section of its own. Moments are **dealt, never chosen by taste**: assigned from the kind's list by the seed, recorded in session state with history so consecutive projects do not repeat. Photo- and type-led moments for place/product/service; the wider list (scenes, counters, pinned chapters) only for tech kinds. A moment counts against the page's effect budget; besides it, the page has only the hero entrance and the hover layer.

## Taste moves that work

- **Commit to one extreme, then discipline it.** Very large type
  with very small labels. A near-black ground with one hot accent.
  A dense cockpit with zero decoration. Half-measures read as
  template because the template is the average of all half-measures.
- **Borrow from the product's physical world, not from other
  websites.** Ticket stubs, tide tables, bench cards, cue sheets
  (the concept-seed worlds). A website that looks like another
  website is a copy of a copy.
- **Let one element break the grid on purpose.** A full-bleed
  artifact, an oversized numeral, a margin note. One deliberate
  break reads as design; zero breaks read as a framework default;
  five breaks read as noise.
- **Density contrast.** One dense zone and one quiet zone on the
  same screen. Uniform density is the generated look.
- **Finish the details nobody asked for.** Tabular numerals,
  aligned baselines, optical icon corrections, a focus ring in the
  product's own color, an empty state that names the entity. Taste
  is mostly invisible until it is missing.
- **Motion with a reason.** One orchestrated moment (a panel that
  slides with the data, a number that settles) beats twelve hover
  effects. If removing the animation loses nothing, remove it.

## Taste failures (reject on sight)

- **The average page:** centered hero, three cards, logo strip,
  testimonial, FAQ, CTA: every section at the same volume.
- **Decoration without a source:** blobs, glows, gradient meshes,
  floating shapes that come from no object in the product world.
- **Borrowed identity:** another product's palette, type pairing
  or layout worn as a costume (see the anti-imitation rule in
  `references/redesign.md`).
- **Costume worlds:** the seed world applied as clip-art (wood
  texture, paper grain, neon) instead of as a system of artifacts
  that carry real data.
- **Everything emphasized:** bold, colored, shadowed and rounded
  at once. Emphasis is a budget; spend it on one thing per view.
- **Stock everything:** stock photos, stock icons, stock type,
  stock copy. Each one is a small vote for "generated".
- **Over-correction:** deviation worn as a costume. Brutalism on a
  medical dashboard, scroll-jacking on a pricing page, a serif
  display face on a warehouse tool: the genre mismatch reads as
  generated just as fast as the template does. The target is
  intentionality, not distance from the average; a weird choice
  still needs its one-line reason, and "not the default" is not
  one.

## The taste audit (run at visual verify)

Ask, looking at the screenshot only:

1. Cover the logo. Could this be any other product in the
   category? If yes, taste FAIL.
2. Squint, or blur the screenshot. Is there exactly one dominant
   element, and can you still tell what business this is from the
   blurred shape alone? If everything shouts, nothing does, or
   the blur could be any SaaS page, FAIL.
3. Name the one memorable decision in a sentence. If you cannot,
   FAIL.
4. Find one thing that should be deleted. If deleting it changes
   nothing, it should already be gone: FAIL until removed.
5. Zoom to 200%. Do the details (alignment, numerals, icon
   weight, focus states) still look decided? If they dissolve,
   FAIL.

A taste FAIL is a P1: fix before the gate, even when every
detector score is green. Scores measure the absence of tells;
taste measures the presence of a point of view.
