# Design rules: the numbers behind "looks right"

Taste decides direction; these rules decide execution. Every rule
is measurable, and `scripts/design_check.py` checks the static half
while the browser gate checks the rendered half.

## Spacing

- One scale: multiples of 4px (4, 8, 12, 16, 24, 32, 48, 64). Over
  25% off-scale values is drift, reported by design_check and
  deep_scan.
- Section rhythm: one vertical padding value repeated reads as a
  metronome (deep_scan flags it); vary by section weight, not by
  random 13px nudges.
- Related items closer than unrelated ones: gap inside a group is
  half the gap between groups.

## Typography

- One ladder, at most 7 steps, ratio roughly 1.2-1.33 between
  steps. More steps is sprawl (deep_scan).
- Line-height: body text 1.45-1.65; headings 1.05-1.25; nothing
  under 1.35 for running text (design_check).
- Measure: 55-75 characters per line for prose.
- Uppercase labels always carry letter-spacing 0.06-0.12em
  (design_check: uppercase-no-tracking).
- Numbers that align in columns use tabular figures.

## Contrast

- Body text (under 18px, or under 14px bold): 4.5:1 minimum.
- Large text (18px+, or 14px+ bold): 3:1 minimum.
- Non-text UI (borders that carry meaning, icons, focus rings):
  3:1 against adjacent colors.
- Measured twice: statically where color and background share a
  rule (design_check), and in the render for every text node
  (browser gate). The render wins.

## Hierarchy

- One h1 per page. Heading levels never skip (design_check).
- Size is not the only signal: weight, spacing and position carry
  hierarchy before size grows.
- One primary action per view. Secondary actions are visibly
  quieter (outline or text), never a second filled accent.
- The eye lands on the primary first: it is the largest filled
  element, or the only one in the accent color.

## Buttons and controls

- Touch target at least 40px tall (44px on touch-first surfaces);
  estimated from font-size and padding by design_check, verified
  in the render.
- Horizontal padding at least 2x vertical padding.
- Button labels are verbs with objects ("Tambah ke keranjang",
  not "OK" or "Submit").
- Disabled state is visible without hover and never the only
  signal (add the reason in text).

## Layout

- Content max-width set once (1100-1280px typical); full-bleed
  only for deliberate bands.
- One grid: columns and gutters from the spacing scale; elements
  align to column edges, not to each other by eyeball.
- Optical alignment beats mathematical: round shapes overshoot
  baselines slightly; icons align to text cap-height.
- No horizontal scroll at any width (browser gate, P0).

## Charts

- Bar and column axes start at zero. A truncated axis manufactures
  a difference the data does not have.
- One axis per chart. Dual axes let any two series be made to
  "correlate" by rescaling; if the comparison matters, normalize
  and say so.
- Categorical color is a small named set, never a rainbow ramp.
  More than six hues means the encoding wants labels, not color.
- Every chart says what it is: title in the product's words, unit
  on the axis, source or window in the caption line. A chart that
  needs the surrounding paragraph to be legible is decoration.
- No 3D, no exploded slices, no chart junk: the ink that is not
  data must earn its place.
- Charts are usable without a mouse: values reachable by keyboard
  focus or present in an adjacent table.

## Craft floor

- Design with real content at real lengths, including the
  extremes: the longest name, the empty list, the overflowing
  table, the error at the worst moment. A layout that only works
  with the demo strings is not finished.
- Dark mode is a designed system, not an inversion and not a
  filter: surfaces, ink, and accent chosen and measured in dark,
  with the same contrast floors as light.
- Performance is a design constraint: image weight, font count,
  and animation cost are decided in DESIGN.md like color is. A
  hero that needs 4MB to say hello has failed before taste starts.
- States are part of the component, not follow-up work: default,
  hover, focus, active, disabled, loading, empty, error. A
  component missing states is a screenshot, not a component.

## Where it runs

design_check at visual verify with the audit pack; contrast and
overflow again in the browser gate. Findings are P1 except
contrast under 3:1 and overflow, which are P0.
