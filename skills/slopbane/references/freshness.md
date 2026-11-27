# Freshness: the identity layer above category grammar

Category grammar is the floor. It is not the design. A console
that perfectly matches Grafana/Datadog grammar and nothing else
has converged on the category centroid: competent, correct, and
indistinguishable from every other generated console. That is
the second-order slop this layer exists to kill: slop that
passed every detector because it copied the category instead of
the template.

## The rule

Every surface gets grammar from its category AND an identity
layer from its own world. The identity layer is three decisions,
made before building, recorded in DESIGN.md:

1. **Signature data treatment.** One way this product renders
   its core data that no other tool in the category uses: a
   chart form, a gauge form, a table treatment, a number style.
   It must be functional (reads faster or clearer), not
   decoration. Examples: capacity as stacked "envelope" bars
   with headroom shading; hosts as flight-strip rows with
   perforated state tabs; latency as a dotted step-line with
   incident markers burned in.
2. **Material decision.** One surface/material choice with a
   reason: light-first paper ops instead of the default dark
   console, engineering graph grid under panels, ink-on-paper
   contrast hierarchy, a single signal color reserved for live
   data only. "Dark because dashboards are dark" is not a
   reason; it is the centroid talking.
3. **Motion signature.** One recurring motion behavior that
   means something: numbers that tick like odometers on
   refresh, a data line that draws left-to-right on load,
   state changes that slide a strip. One signature, repeated
   consistently, beats twelve hover effects.

## Anti-convergence check (category edition)

The screenshot-similarity test cuts both ways. A screenshot
mistakable for a *reference product* (Grafana, Datadog, Linear,
Stripe) is a copy, not a design, even when every token differs.
Before the gate, place the screenshot mentally beside the
category's best-known tool: if the layout, chart forms and
panel chrome could swap logos without anyone noticing, the
identity layer is missing. Fix the signature treatment first;
recoloring is not identity.

## Freshness audit (runs with the taste audit)

1. Cover the logo: could this be the category's flagship tool?
   If yes, fail.
2. Name the signature data treatment in one sentence. If you
   cannot, there is none.
3. Name the material decision and its reason. "Default" fails.
4. Squint: does one element still dominate, and is it the
   signature, not a stock hero tile?
5. Would an operator recognize this screen from across the
   room, in grayscale, in three seconds? Fresh reads at
   distance; templates blur together.

A freshness FAIL is P1 at visual verify, same as taste. The fix
is never "more polish": it is a stronger signature decision,
taken in the direction round, not sprinkled on at the end.

## Where freshness comes from

The product's own objects and rituals: what the operators
actually watch, print, tape to monitors, shout across the room.
A VM fleet is watched like air traffic; a backup system like a
ledger; a deploy pipeline like a production line. The world
supplies the signature; the category supplies the grammar that
keeps it usable. Direction cards (`references/direction.md`)
must each name their signature treatment, material decision
and motion signature: a card without all three is not a
direction, it is a palette.
