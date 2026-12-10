# Modern UI without the slop

Modern is a technique layer, not a look. The generated "modern" look
(gradient hero, glass cards, neon on near-black, pill buttons) is a
costume. Real modern UI is built from current platform capability
used with restraint, and it reads hand-coded because the details are
finished.

## Platform techniques that read modern

- **OKLCH color**: perceptually even palettes, predictable contrast
  steps, no muddy midpoints. Derive ramps in OKLCH; keep neon out.
- **Fluid type and space**: `clamp()` scales that respond to the
  viewport instead of breakpoint jumps. One ladder, fluid between
  steps.
- **Container queries**: components respond to their own box, not
  the window. Cards that work in a sidebar and a hero alike.
- **Native dialog and popover**: real focus management, Esc, light
  dismiss, top layer. Hand-rolled modals read as generated.
- **View transitions**: one meaningful transition between states
  (list to detail, theme switch), never animation on everything.
- **Scroll-driven animation**: progress, reveals tied to scroll
  position, sparingly. Parallax on a cafe page is a costume.
- **`:has()` and subgrid**: parent-aware styling and aligned card
  internals without wrapper soup.
- **Variable fonts**: weight and width as design axes (a headline
  that tightens as it grows), one file instead of six.
- **Designed focus**: `:focus-visible` rings in the brand voice,
  visible at 200% zoom, never `outline: none` (detector: hard).
- **Reduced motion respected**: `prefers-reduced-motion` gets the
  still version of every signature, designed, not broken.
- **Selection color, scrollbar, print styles**: the details only a
  person who finished the job writes.

## 2026 techniques (v1.6.0)

The six direction systems in `references/modern-2026.md` are the
2026 layer on top of the platform baseline above. Each technique
belongs to one system; use it only inside that system, never as a
sprinkle across systems:

- **Barely-there hairlines**: borders thinned to low-opacity
  hairlines, structure from whitespace and typographic weight.
  One typeface, weight contrast doing the hierarchy work.
- **Tactile texture from the product world**: a real material —
  paper stock, grain, blueprint lines, bench marks — as the
  ground, drawn from the subject world. A grain overlay is a
  filter, not a material.
- **Kinetic type for the hero only**: the headline is the visual,
  one variable display face at hero scale, one choreographed
  entrance, then stillness. Never animate every word on the page.
- **Single-hue OKLCH ramps**: the entire palette from one
  committed hue — tints, shades, desaturated variants. Hue
  discipline is the identity; a second hue is a direction
  failure.
- **Dark-first with a reason**: the ground is designed dark
  first, depth from layering (surface steps, hairlines, one
  offset shadow family), one owned accent. Dark without a
  use-scene reason is the centroid.
- **Controlled maximalism with unequal importance**: layered,
  overlapping compositions, rich detail held by one strict
  hierarchy — one dominant element per view, dense regions
  against calm ones. Maximalism without a hierarchy is noise.

The direction round names one 2026 system in DESIGN.md, or
records a one-line reason for not using one (see
`references/modern-2026.md` and `references/direction.md`).

## The hand-coded checklist

Run at visual verify beside the taste, freshness and character
audits. Each item is a thing generators skip:

1. Optical alignment: icons and punctuation corrected by eye, not
   just by grid math.
2. Baseline rhythm: text sits on a shared rhythm across columns.
3. One deliberate asymmetry per view, recorded in DESIGN.md.
4. Every state designed: empty, loading, error, offline, overflow,
   long names, missing images.
5. Keyboard path complete: tab order logical, shortcuts shown,
   Esc closes what it opened.
6. Numbers tabular wherever they compare; units always present.
7. Touch targets 40px+ on coarse pointers; hover never required.
8. The 404 and the footer have a voice consistent with the
   character sheet.
9. Source reads hand-written: comments state why, names carry
   intent, no narration (see `references/code-slop.md`).
10. Performance budget: no layout shift from late fonts or images
    (width/height or aspect-ratio everywhere; detector flags gaps).

## What modern is not

- Not a gradient. Not neon. Not glass. Not a bento grid by default
  (bento is a layout for unequal importance, not a style).
- Not dark mode as identity. Dark is a material decision with a
  reason or it is the centroid.
- Not animation count. One signature motion, executed well, beats
  twelve effects.
- Not a framework's default theme with a new accent color.

Modern plus character plus category grammar is the whole formula:
grammar makes it usable, character makes it someone's, technique
makes it current. Missing any one of the three reads as slop in a
different direction.
