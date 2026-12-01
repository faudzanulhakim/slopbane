# Glossary

Slopbane's own vocabulary. Use these terms in DESIGN.md records,
gate reports, and verdicts so every agent and every build speaks the
same language.

- **Slop**: output an audience would guess an AI made. The one test
  everything else serves.
- **Centroid**: a statistical center of generated design. Two are
  named: the *washed centroid* (flat editorial restraint, no
  identity) and the *glow centroid* (dark ground, violet-fuchsia
  gradient, glass, glow orbs, pills). Landing on either is a
  direction failure, fixed by changing direction, never by retinting.
- **Vibe score**: deep_scan's 0-100 composite of token, structure,
  copy, code, and genericness tells. Lower is further from template.
- **Genericness**: share of a page's sections whose kind is stock
  (hero, features, testimonials, pricing, faq, cta, logos, how).
  At 60%+ the build hard-fails (GENERIC FAIL) however good the skin.
- **Ship gate**: the single hard exit (`scripts/ship_gate.py`). A
  build is not done until it passes; thresholds are never lowered
  to pass.
- **Design gate**: the direction record check (`design_gate.py`):
  references viewed, product direction specific, tokens complete,
  signatures concrete. Must pass `--strict` before BUILD.
- **Product direction**: the six product decisions (audience, job to
  be done, primary action, content inventory, states, trust surface)
  recorded before any visual direction. Every line must fail the
  swap test.
- **Swap test**: if a line of product direction could describe a
  different product unchanged, rewrite it.
- **Signature decision**: a screenshot-visible choice present in no
  reference, recorded in DESIGN.md. At least three per build, at
  least one moving the layout.
- **Signature move**: a named reusable signature decision from
  `references/signature-moves.md` (The Breakout, Hard Offset,
  Sticker Tag, Ledger Line, Marquee Band, Vending Shelf, Numbered
  Steps).
- **Skeleton band**: the build must contain at least 35% of the lead
  reference's grammar and stay under 70% Dice similarity to it:
  follow the reference, never clone it, never ignore it.
- **Taste profile**: the user's recorded accepted/rejected direction
  families (`~/.slopbane/taste-profile.json`). REJECTED-BEFORE
  families block at the ship gate.
- **Divergence**: measured distance from the slop exemplar corpus
  (`examples/exemplars/`). Similarity above 0.5 fails.
- **Convergence**: measured similarity to previous builds of the same
  author. Two builds in a row must not share a world family or 4+ of
  5 material answers.
- **Liveness**: rendered proof that controls answer the pointer,
  clicks change state, and focus is visible. Checked in the browser,
  not the source.
- **Tidiness**: rendered neatness: aligned edges, gaps on the 4px
  grid, no overflow, even rows. A build can be original and still
  fail for being a mess.
