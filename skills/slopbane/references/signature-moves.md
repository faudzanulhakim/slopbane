# Signature moves

A signature move is a named, reusable decision that makes a build
recognizable as crafted, not generated. Pick at least one per build,
record it in DESIGN.md under Signature decisions with its name, and
execute it fully. A move half-applied reads as an accident.

## The Breakout

One element per view deliberately breaks the grid: overlaps a section
edge, rotates a few degrees, or bleeds past the container. Everything
else stays disciplined so the breakout reads as intent. The detector
and deep scan both reward a named breakout and flag its absence as
rigidity.

## Hard Offset

Depth from a solid offset shadow in the ink color (4px 4px 0), never
blur. Hover grows the offset and translates the element. Pairs with
flat grounds and saturated accents; the material answer to glass and
glow.

## Sticker Tag

A rotated, saturated label stuck onto a card or hero object, carrying
real data (price, discount computed from tiers, stock state), never
decorative text. Rotation -3 to 3 degrees, one per card at most.

## Ledger Line

Data presented as ruled ledger rows: mono numerals, hairline rules,
right-aligned figures, totals that actually sum. For prices, quotas,
and tables where the numbers are the product.

## Marquee Band

A full-bleed band in the ink color with a slow text ticker of real
content (live orders, schedule, prices), masked where privacy needs
it. Motion pauses on hover and honors reduced-motion.

## Vending Shelf

Products arranged as physical stock on a shelf inside one hero
object: rows of items with prices, one item highlighted as the
current pick. Turns a catalog into a place.

## Numbered Steps

Checkout or onboarding as numbered steps with visible state (done,
current, locked), each step card the same height, the primary action
inside the current step only. Kills the generic three-icon row.

## Rules

- Name the move in DESIGN.md; unnamed decoration does not count.
- One move per view dominates; two competing moves cancel out.
- A move must carry real content or state. A sticker with fake text
  is slop wearing a costume.
- Do not reuse the same move as the previous build in the same
  project family; convergence is measured.
