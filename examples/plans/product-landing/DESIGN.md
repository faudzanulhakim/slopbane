# Northbeam HL-2 — spec-led product landing

Direction decision: delegated — spec-led product landing for the HL-2 headlamp, not a hero-led storefront. The page sells the numbers first, then the four capabilities, then the sequence.

## Product direction

- Audience: hikers buying a headlamp for night trails and pre-dawn starts.
- Primary action: see the HL-2 specs, then order.
- States: hero outcome, proof numbers, four capabilities, four steps, close, footer.

## Visual traits

- Sticky opaque header with a 1px hairline over a warm paper ground (#f7f5ef).
- Split hero: 520px copy column left on warm paper, one portrait headlamp drawing right on a full-height ink panel — the headlamp in paper and burnt-orange on dark, the copy in ink on light.
- Proof strip as a band of four numbers, no image; the numbers are the visual.
- Flat hairline cards (2x2), one SVG mark per card, no shadows.
- Vertical numbered steps with large numerals, no icons.

## Material system

- Type voice: Iowan Old Style, Palatino, Georgia, serif
- Type voice: system-ui, -apple-system, Segoe UI, sans-serif
- Ground #f7f5ef, ink #1c1a15, muted #6f6a5c; accent #b3541e, hairline #e3ded2.
- Cards: warm white #fffef9, radius 4px, 1px hairline, no shadow.
- Buttons: radius 4px, ink fill, padding 12px 20px.

## Tokens

| token | value | job |
|---|---|---|
| --ground | #f7f5ef | page ground |
| --ink | #1c1a15 | text |
| --muted | #6f6a5c | secondary text |
| --accent | #b3541e | single accent, beam and numerals |
| --hairline | #e3ded2 | hairlines and card borders |
| --card | #fffef9 | card surface |
| --font-display | Iowan Old Style | display type |
| --font-body | system-ui | body type |
| --type-h1 | 40px | hero heading size (32px below 700px) |
| --type-body | 16px | body size |
| --type-num | 40px | proof number size |
| --space-section | 64px | section padding |
| --space-card | 44px | card padding |
| --gap-grid | 24px | grid gap |
| --radius-card | 4px | card radius |
| --radius-btn | 4px | button radius |

## Signature decisions

- Spec-led layout: the proof strip is the second screen — the four HL-2 numbers do the persuading, not a second hero or a feature grid.
- Split hero with a 472px copy column between two blocks: a 120px burnt-orange kicker rail at the far left carrying the product name vertically in light type, and the 560x900 portrait headlamp drawing on an ink panel right, the headlamp in paper and burnt-orange on dark. The first screen is a light beam between an orange rail and a dark panel, never a flat light page. The orange rail is the committed colour: it keeps the render off the washed centroid (a near-gray first screen with almost no saturated colour fails deep_scan).
- Vertical numbered steps (Numbered Steps move) instead of a horizontal row — the sequence reads top to bottom, one screen.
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
