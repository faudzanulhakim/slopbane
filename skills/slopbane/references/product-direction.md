# Product direction: decide what the product IS before how it looks

Visual direction fails when product direction is vague. A build with no
named audience, no primary action, and invented content reads as a
template no matter how good the skin is, because every section is
filler. Write the product direction into DESIGN.md before any visual
work; the gate requires it.

## The six product decisions (all required, all specific)

1. **Audience** - who exactly, in what situation. "Small business
   owners" is vague; "warung owners in Indonesia checking today's
   orders on a phone between customers" decides density, language,
   and touch targets.
2. **Job to be done** - the one outcome the user hires this screen
   for, in their words. Not "manage finances" but "know whether
   today's cash covers tomorrow's stock order".
3. **Primary action** - the single action the screen exists to make
   happen, and what happens after it (next screen, state change,
   confirmation). Everything else is secondary and must look it.
4. **Content inventory** - the real data the screen carries: entity
   names, fields, realistic values and ranges, counts. Invented
   lorem-grade content ("Product A, $99") is a template tell; real
   shapes (SKU, Min-Maks, per-1.000 pricing) force real layout.
5. **States** - empty, loading, error, success, and the edge cases
   the data implies (zero balance, sold out, overdue). A screen with
   only a happy path is a mockup, not a product.
6. **Trust surface** - what makes this believable to its audience:
   prices with math shown, no-password claims backed by the form
   itself, status that updates. Trust is a mechanic, not a badge row.

## Specificity test

Every product-direction line must fail the swap test: if the sentence
could describe a different product unchanged, rewrite it. "Modern
dashboard for managing your business" swaps into anything. "Saldo
checkout for SMM services priced per 1.000, refill guaranteed 30
days" swaps into nothing else.

## How product direction drives design

- Audience + situation -> density, type size, language register.
- Job to be done -> region order: the answer to the job comes first.
- Primary action -> one dominant element; secondary actions quieter.
- Content inventory -> component anatomy (a price per 1.000 needs a
  quantity mechanic, not a generic card).
- States -> real empty/error designs, not afterthoughts.
- Trust surface -> computed numbers over claims, always.

## Anti-generic product tells

- Sections that exist because templates have them (testimonials with
  no names, "features" that restate the headline).
- Metrics with no source ("10K+ happy users").
- CTAs that name no action ("Get Started", "Learn More").
- Pricing with no unit, no math, fake strikethrough discounts.
- A "why us" section whose claims fit every competitor.
