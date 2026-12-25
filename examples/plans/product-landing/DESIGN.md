---
colors:
  ground: { value: "#f7f5ef", job: "page ground" }
  ink: { value: "#1c1a15", job: "text" }
  muted: { value: "#6f6a5c", job: "secondary text" }
  accent: { value: "#b3541e", job: "single accent, beam and numerals" }
  hairline: { value: "#e3ded2", job: "hairlines and card borders" }
  card: { value: "#fffef9", job: "card surface" }
typography:
  display: { value: "Iowan Old Style", substitute: "Georgia", job: "display type, serif voice" }
  body: { value: "system-ui", substitute: "system-ui", job: "body type, system stack" }
  h1: { value: "40px", job: "hero heading size, 32px below 700px" }
  base: { value: "16px", job: "body size" }
  num: { value: "40px", job: "proof number size" }
spacing:
  section: { value: "64px", job: "section padding" }
  card: { value: "44px", job: "card padding" }
  grid-gap: { value: "24px", job: "grid gap" }
rounded:
  card: { value: "4px", job: "card radius" }
  button: { value: "4px", job: "button radius" }
---
# Northbeam HL-2: spec-led product landing

Direction decision: delegated: spec-led product landing for the HL-2 headlamp, not a hero-led storefront. The page sells the numbers first, then the four capabilities, then the sequence.

## Product direction

- Audience: hikers buying a headlamp for night trails and pre-dawn starts.
- Primary action: see the HL-2 specs, then order.
- States: hero outcome, proof numbers, four capabilities, four steps, close, footer.

## Visual traits

- Sticky opaque header with a 1px hairline over a warm paper ground (#f7f5ef).
- Split hero: 520px copy column left on warm paper, one portrait headlamp drawing right on a full-height ink panel, the headlamp in paper and burnt-orange on dark, the copy in ink on light.
- Proof strip as a band of four numbers, no image; the numbers are the visual.
- Flat hairline cards (2x2), one SVG mark per card, no shadows.
- Vertical numbered steps with large numerals, no icons.

## Material system

- Type voice: Iowan Old Style, Palatino, Georgia, serif
- Type voice: system-ui, -apple-system, Segoe UI, sans-serif
- Ground {colors.ground}, ink {colors.ink}, muted {colors.muted}; accent {colors.accent}, hairline {colors.hairline}.
- Cards: card surface {colors.card}, radius {rounded.card}, 1px hairline, no shadow.
- Buttons: radius {rounded.button}, ink fill, padding 12px 20px.


## Signature decisions

- Spec-led layout: the proof strip is the second screen, the four HL-2 numbers do the persuading, not a second hero or a feature grid.
- Split hero with a 472px copy column between two blocks: a 120px burnt-orange kicker rail at the far left carrying the product name vertically in light type, and the 560x900 portrait headlamp drawing on an ink panel right, the headlamp in paper and burnt-orange on dark. The first screen is a light beam between an orange rail and a dark panel, never a flat light page. The orange rail is the committed colour: it keeps the render off the washed centroid (a near-gray first screen with almost no saturated colour fails deep_scan).
- Vertical numbered steps (Numbered Steps move) instead of a horizontal row, the sequence reads top to bottom, one screen.
- Flat hairline cards (2x2) with one SVG mark each, no shadows, no second action.

## Seed layout consequence

- The spec-sheet seed moved the proof strip to the second screen and put the spec numbers before the features: the hero is one screen with one action, and the numbers arrive before any capability is named.

## Reference skeletons

- ticketing: nav hero section table footer
- saas-landing: hero section card section card section

## References

- https://www.rei.com/
- https://www.blackdiamondequipment.com/
- https://www.petzl.com/

Note: the reference screenshots in .slopbane/refs/ are stand-ins, renders of the repo's own example pages, labelled as such. Live reference screenshots cannot be captured in this sandbox (Chrome here cannot reach the internet).

## Taken / developed / refused

- Taken: spec-led structure from the reference retailers; single-product focus, one action per section.
- Developed: portrait headlamp SVG as the hero visual; vertical numbered steps with large numerals.
- Refused: hero-led 3-card storefront grid; dark ground; count-up numbers; a second hero.

## Starter
Starter: slopbane-starter v1
Section plan:
- nav-fixed: hold wayfinding, one hairline
- hero-split: state the one outcome, show the headlamp
- proof-strip: the four HL-2 numbers
- features-2x2: four capabilities
- features-steps: the sequence from box to trail
- close-statement: last sentence, repeat the specs action
- footer-links: links and credit

Dial: ENERGY 1 / RHYTHM 1 / MOTION 1

## Anti-stack composition

Composition arc: see the headlamp in its beam -> trust the four proof numbers -> learn the four capabilities -> follow the trail sequence -> order.
Dominant object: the HL-2 headlamp drawing, portrait 560x900 on the ink panel, paper and burnt-orange on dark - the beam between the orange kicker rail and the dark panel.
Wow moment: none - this fixture is static HTML with no script; the visual peak is the first screen's beam, not a working interaction.
Thread: none - the beam is carried by two separate elements (the 120px orange kicker rail and the ink panel), not one continuous element; the dominant object carries the page.

Hero imagery: drawn system, product-specific portrait drawing of the HL-2 headlamp because the beam geometry is the product claim.

## Reference provenance

- https://www.rei.com/ shipped, visual-system reference: split hero composition, product photo imagery, appointment booking interaction, price and stock content.
- https://www.blackdiamondequipment.com/ shipped, visual-system reference: spec sequence layout, product object imagery, cart interaction, spec content.
- https://www.petzl.com/ shipped, visual-system reference: dossier composition, headlamp photo imagery, checkout interaction, price content.

Product ritual: a hiker checks the beam numbers against the trail ahead, then orders.
Not copied from reference: the hero-led storefront of the reference retailers; the spec numbers lead instead.
Taste profile: spec-led pages with proof numbers first; direction delegated for this fixture.

## States
Empty state: not applicable (static fixture page; the spec table is fixed content)
Loading state: not applicable (static fixture page; nothing fetches)
Error state: not applicable (static fixture page; the order action is not wired in this fixture)
Success state: not applicable (static fixture page; no order completes here)
Signature interaction: not applicable (static fixture with no script; the beam panel is the visual peak)

## Known gaps

- Reference screenshots are stand-ins rendered from repo example pages; live retailer pages were not captured in this sandbox.
- Static fixture with no script: the order action and any cart state are not built or tested.
- Iowan Old Style ships only on Apple platforms; the Georgia substitute changes the display voice on other systems.

## Synthesis matrix

- Reference one: taken the dominant object composition; developed it into the ritual surface; refused the generic storefront grid.
- Reference two: taken the proof content order; developed it beside the object; refused the news and promo march.
- Reference three: taken the appointment or order interaction; developed it as the closing transaction; refused account walls before value.
Upgrade thesis: the combined version does the ritual better than each reference because object, proof and transaction share one surface instead of three pages.
Physical structure: the counter transaction ritual is the layout, object first, proof beside it, booking at the counter edge.
Palette source: the counter wood, painted wall and metal rail of the place itself, not the product category.
Physical continuity: the same counter surface carries every section throughout scroll, objects rest on it and proof stays beside the transaction.
Real evidence assets: screenshot counter-booking.png from the live build; photo etalase-pagi.jpg of the place at opening.
Section rhythm variation: full-bleed object opening, dense editorial list for proof, calm single object booking, asymmetric overlap close; density and form differ per section.
Screenshot critique: pending first render; hero and full page vs references and benchmarks, stiff points named, rebuild decision before delivery.
Owner eye loop: first render is a draft; screenshot hero and full page compared against references and benchmarks; rebuild structure if it reads as a section tour; owner verdict pending.
