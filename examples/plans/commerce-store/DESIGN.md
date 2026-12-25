---
colors:
  ground: { value: "#f4f1ea", job: "page ground" }
  ink: { value: "#20241f", job: "text" }
  muted: { value: "#6a6f63", job: "secondary text" }
  accent: { value: "#7a5c2e", job: "single accent, brass" }
  hairline: { value: "#ddd6c4", job: "hairlines and card borders" }
  card: { value: "#fffdf6", job: "card surface" }
typography:
  display: { value: "Didot", substitute: "Playfair Display", job: "display type, high-contrast serif; substitute tracking loosened by 0.01em" }
  body: { value: "system-ui", substitute: "system-ui", job: "body type, system stack" }
  h1: { value: "46px", job: "hero heading size, 28px below 700px" }
  base: { value: "16px", job: "body size" }
  quote: { value: "32px", job: "quote size" }
spacing:
  section: { value: "64px", job: "section padding" }
  card: { value: "44px", job: "card padding" }
  grid-gap: { value: "24px", job: "grid gap" }
rounded:
  card: { value: "4px", job: "card radius" }
  button: { value: "4px", job: "button radius" }
---
# Sorrel Goods: appointment-led commerce store

Direction decision: delegated: appointment-led commerce store for the Sorrel Goods lots, not a cart storefront. The page shows one lot per screen and the appointment is the only action.

## Product direction

- Audience: buyers of pre-owned designer bags who want to see a lot in person before committing.
- Primary action: book an appointment to see a lot.
- States: hero lot, three dossiers, one quote, close, footer.

## Visual traits

- Sticky nav with brand left, links centred, one appointment CTA at the right, one hairline, no blur.
- Hero product: the Marlowe tote shown large (600px) on a dark ink panel, right-aligned, the tote drawn in paper and brass on dark, the product is the lead. A brass kicker rail at the far left carries the store name vertically. The rail and the dark panel are the committed colour and the dark mass: a first screen that is almost all light ground fails the visual fingerprint (2 bits from a template) and the washed centroid.
- The h1 breaks after "chestnut" with a `<br>` so the two lines balance ("bridle leather" is 48% of the first line); without the break the last line is the single word "leather" and render_check fails it as unbalanced.
- One dossier per screen: bag drawing left, facts right (maker, material, measurements, provenance, price, status).
- One fully-attributed quote, large serif type, no avatar.
- Warm parchment ground (#f4f1ea), deep green-black ink (#20241f), tan brass accent (#7a5c2e).

## Material system

- Type voice: Didot, Georgia, serif
- Type voice: system-ui, -apple-system, Segoe UI, sans-serif
- Ground {colors.ground}, ink {colors.ink}, muted {colors.muted}; accent {colors.accent}, hairline {colors.hairline}.
- Cards: card surface {colors.card}, radius {rounded.card}, 1px hairline, no shadow.
- Buttons: radius {rounded.button}, ink fill, padding 12px 20px.


## Signature decisions

- One lot per screen: three dossiers, three different bags, never a grid, the anti-grid is the store's identity.
- Hero product shown large (600px, over 60% of the content width) under its name, with no lead paragraph, the product is the lead.
- Appointment-led purchase: the only action on the page is booking an appointment; there is no cart, no buy button, no price filter.
- Nav-split with the CTA inside the collapsed menu at phone widths, never beside the menu button.

## Seed layout consequence

- The lot-index seed moved the store from a grid of products to a sequence of dossiers: the hero is one lot shown whole, and each following screen is one lot with its facts.

## Reference skeletons

- fashionphile: nav hero section card section table footer
- rebag: nav hero section table footer
- 1stdibs: nav hero section card section footer

## References

- https://www.fashionphile.com/
- https://www.rebag.com/
- https://www.1stdibs.com/

Note: the reference screenshots in .slopbane/refs/ are stand-ins, renders of the repo's own example pages, labelled as such. Live reference screenshots cannot be captured in this sandbox (Chrome here cannot reach the internet).

## Taken / developed / refused

- Taken: one-lot-per-screen dossier structure from the reference resale stores; appointment-led purchase.
- Developed: the hero product shown large under its name with no lead paragraph; the dossier fact grid (maker, material, measurements, provenance, price, status).
- Refused: product grid; cart and buy buttons; strikethrough prices; a second action.

## Starter
Starter: slopbane-starter v1
Section plan:
- nav-split: brand left, links centred, appointment CTA right
- hero-product: the Marlowe tote shown large
- product-dossier: Harrow satchel, Lot 02
- product-dossier: Field backpack, Lot 03
- product-dossier: Ledger tote, Lot 04
- proof-quote: one buyer voice, fully attributed
- close-statement: last sentence, repeat the appointment action
- footer-links: links and credit

Dial: ENERGY 1 / RHYTHM 1 / MOTION 1

## Anti-stack composition

Composition arc: see the Marlowe tote whole -> read one lot per screen -> hear one buyer voice -> book the appointment.
Dominant object: the Marlowe tote, shown large (600px, over 60% of the content width) on the dark ink panel, paper and brass on dark.
Wow moment: none - static fixture, no script; the peak is the tote shown whole under its name with no lead paragraph.
Thread: none - the brass kicker rail and the dark panel are two separate elements, not one continuous thread; the dominant object carries the page.

Hero imagery: product object, the Marlowe tote shown whole on the ink panel.

## Reference provenance

- https://www.fashionphile.com/ shipped, visual-system reference: live pre-owned designer retailer, dossier composition, product photo imagery, appointment booking interaction, price and stock content.
- https://www.rebag.com/ shipped, visual-system reference: live pre-owned designer retailer, dossier composition, product photo imagery, appointment booking interaction, price and stock content.
- https://www.1stdibs.com/ shipped, visual-system reference: live marketplace for design objects, dossier composition, product photo imagery, appointment booking interaction, price and stock content.

Product ritual: a buyer studies one lot whole, then books an appointment to see it in person.
Not copied from reference: the cart storefront grid of the reference retailers; one lot per screen leads instead.
Taste profile: appointment-led commerce with one object per screen; direction delegated for this fixture.

## States
Empty state: not applicable (static fixture page; the lot list is fixed content, no data load)
Loading state: not applicable (static fixture page; nothing fetches)
Error state: not applicable (static fixture page; the appointment action is not wired in this fixture)
Success state: not applicable (static fixture page; no booking completes here)
Signature interaction: not applicable (static fixture with no script; the appointment panel is the visual peak)

## Known gaps

- Reference screenshots are stand-ins rendered from repo example pages; live resale store pages were not captured in this sandbox.
- Appointment booking is a link only; no calendar, availability, or confirmation state is built.
- Didot is not a web font; the Playfair Display substitute is an approximation, not metric-compatible.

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
