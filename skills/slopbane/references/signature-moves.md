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

## Type-as-Hero

The headline is the visual: one oversized display line at hero
scale, set once, with no hero image competing against it. Execute
it fully, a variable display face, weight and width as the design
axes, the headline tightening as it grows, one choreographed
entrance and then stillness. It must carry real content: the one
sentence that says what the product does, in the product's own
words, never a generic claim. Mistake to avoid: a second display
face or a background image fighting the headline for the same
first screen.

## Single-Hue Field

The whole view is one committed hue: ground, surface, text,
accent and hairline all drawn from a single OKLCH ramp. Execute it
fully. The ramp does every job, hierarchy comes from hue steps
and weight, and the hue is saturated enough to own the page.
It must carry real content: the hue sorts real categories or
states, one block per section job, never colour for its own sake.
Mistake to avoid: a second accent sneaking in "for contrast".
That is the move failing, not a flourish.

## Tactile Surface

A real material from the product world as the ground: paper stock,
grain, blueprint lines, bench marks, texture a person could have
touched. Execute it fully: the material frames the layout (ruled
lines, tickets, cards as physical objects), one object shown whole
per view, density varying by content weight. It must carry real
content: the texture comes from the subject world (a print shop's
job ticket, a kitchen's order ticket), never a downloaded grain
overlay. Mistake to avoid: texture on every surface, or texture
behind dense data where it hurts reading.

## Kinetic Headline

The hero headline moves once, with meaning: words that settle, a
line that draws, weight shifting as the line lands. Then the page
goes still. Execute it fully: one named easing, one entrance,
reduced-motion gets the final state designed, not broken. It must
carry real content: the headline is the product's real claim, and
the motion answers what changed (the line arriving), never
decorates. Mistake to avoid: animating every word on the page, or
a looping headline that never settles.

## Barely-There Hairline

Structure from almost nothing: one typeface, borders thinned to
low-opacity hairlines, whitespace and weight doing the work of
chrome. Execute it fully: the weight ladder carries the hierarchy,
tabular numerals carry the data, one oversized display line per
view gives the quiet a voice. It must carry real content: rules
and rows that separate real sections and real figures, never
decoration lines. Mistake to avoid: hairlines so faint they vanish
at phone width, or grey-on-grey text that fails contrast.

## Dark-First Depth

A dark ground designed first, with depth from layering, not glow:
surface steps, hairlines, one offset shadow family, one owned
accent at full saturation. Execute it fully: layered, overlapping
compositions with unequal importance, one dominant element per
view, dense regions against calm ones. It must carry real content:
the layers hold real panels, real data, real states, depth that
organises, not depth that decorates. Mistake to avoid: glow orbs
or violet-fuchsia gradients, which put the build straight back on
the glow centroid.

## Dominant Object

One physical object from the product world, shown whole at
scale, carrying a whole view: the roast drum, the coffee bag,
the machine, the instrument. Execute it fully: the object is
photographed or rendered once, large enough to judge, and the
copy defers to it instead of describing it. It must carry real
content: the object is the product itself, with its real
measurements, materials or state visible. Never a stock photo
of a generic object. Mistake to avoid: a small product shot
floating in a copy column; that is hero-split, not this move.
Pairs with the anti-stack composition (`references/anti-stack.md`).

## The Overlap

Two layers deliberately share space: text over the object, a
card crossing a section edge, a figure breaking the grid. Execute
it fully. The overlap is the composition, not a decoration:
one deliberate overlap per view, everything else disciplined
so it reads as intent. It must carry real content: the overlap
puts two real things in relation (the price over the bag, the
claim over the drum), never a shape overlapping a shape.
Mistake to avoid: overlaps everywhere, which reads as a pile,
not a composition. Pairs with the anti-stack composition.

## Scroll Choreography

The page changes as the visitor scrolls, once per beat: the
roast curve draws itself, the object settles into place, the
figure updates from the live source. Execute it fully: one
named scroll moment per beat, each answering what changed,
reduced-motion gets the final state designed, not broken. It
must carry real content: the motion is driven by the product's
real state (the roast progressing, the schedule advancing),
never a reveal animation applied to every section. Mistake to
avoid: scroll reveals on everything. Motion on every element
is decoration, and the page never goes still. Pairs with the
anti-stack composition.

## Rules

- Name the move in DESIGN.md; unnamed decoration does not count.
- One move per view dominates; two competing moves cancel out.
- A move must carry real content or state. A sticker with fake text
  is slop wearing a costume.
- Do not reuse the same move as the previous build in the same
  project family; convergence is measured.
- The move must differ from the previous build in the same project
  family, same rule as the skeleton-variety rule: no two
  consecutive builds in one family may share the same page plan +
  hero recipe + signature move combination. Record the previous
  build's move and the new build's deliberate difference in one
  line in the DESIGN.md Starter plan.
