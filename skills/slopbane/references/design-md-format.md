# DESIGN.md format: token frontmatter, known gaps, font substitutes

Since v1.8.0 the token frontmatter at the top of DESIGN.md is the
single source of truth for design tokens. It replaces the markdown
tokens table, which could not be validated: names drifted between
builds, values hid in prose, and nothing checked that a token
carried a reason. The frontmatter is machine-readable, the
vocabulary is closed, and design_gate validates the whole record
before BUILD. The body of DESIGN.md stays what it was: the decision
record (product direction, visual traits, material system,
signature decisions, composition, taken/developed/refused).

## The frontmatter

```yaml
---
colors:
  ground: { value: "#f7f5ef", job: "page ground" }
  ink: { value: "#1c1a15", job: "text" }
  accent: { value: "#b3541e", job: "single accent, beam and numerals" }
typography:
  display: { value: "Iowan Old Style", substitute: "Georgia", job: "display type, serif voice" }
  body: { value: "system-ui", substitute: "system-ui", job: "body type, system stack" }
  h1: { value: "40px", job: "hero heading size, 32px below 700px" }
spacing:
  section: { value: "64px", job: "section padding" }
rounded:
  card: { value: "4px", job: "card radius" }
---
```

Four groups, all required: colors, typography, spacing, rounded.
Required tokens: colors.ground, colors.ink, colors.accent,
typography.display, typography.body, at least one spacing token,
at least one rounded token. Block style is equally valid:

```yaml
colors:
  ground:
    value: "#f7f5ef"
    job: page ground
```

## Closed vocabulary

Token names come from fixed lists. A name outside the list fails
the gate. Free naming is how token sets rot: every build invents
its own role names, synonyms pile up (muted, mute, ink-muted,
ink-subtle), and no tool can compare two records. The lists are
small on purpose. Extending one is a schema change to this file and
scripts/design_tokens.py together, never a per-build choice.

- colors: ground, surface, card, ink, muted, hairline, accent,
  accent-2, accent-3, tint, on-accent, link, success, warning,
  error, info
- typography: display, body, mono (family roles); h1, h2, h3, lead,
  base, num, quote, small, caption (size roles)
- spacing: unit, section, card, grid-gap, gutter, stack
- rounded: card, button, pill, input, chip

A build that needs a second or third accent uses accent-2 and
accent-3 and says in the job what each one is for. Status colors
use the semantic names. Hue names (violet, sky, lime) are not token
names: they describe the current value, and the value will change
before the job does.

## Fields: value, job, substitute

Every token carries value and job. The job is the one-phrase reason
the token exists: "single accent, beam and numerals" is a job,
"accent color" is a restatement. A token without a job is inventory
without intent, and the gate rejects it.

Typography family roles (display, body, mono) also carry
substitute: the fallback family that ships when the named font is
unavailable. Record the correction the substitute needs in the job
when there is one, for example "display type; substitute tracking
loosened by 0.01em" or "body type; substitute line-height tightened
from 1.47 to 1.44". A substitute equal to the value is allowed only
when the job says the font is a system or open font, so the record
shows the fallback was considered and not copied by reflex.
Substitute belongs on family roles only; a size role carrying one
fails the gate.

Value discipline, enforced by the gate:

- colors: lowercase #rrggbb hex, quoted. An unquoted hex reads as a
  YAML comment and fails with that message.
- spacing, rounded, type sizes: a number with a unit (px, rem, em),
  plain 0, or a clamp() of those. Unitless sizes fail.
- TODO placeholders in value, job, or substitute fail. The scaffold
  ships TODOs so the gate stays red until the record is real.

## References in the body

Body prose references tokens as {colors.accent}, {rounded.card},
{typography.h1}. Every reference must resolve to a defined token;
a reference to an undefined token fails the gate. Reference tokens
in the Material system section instead of repeating hex values
there. The frontmatter holds the values once, the body holds the
reasons, and the two cannot drift apart silently.

## Known gaps

Every Persuade DESIGN.md carries a Known gaps section: at least one
specific uncovered state, surface, or limit, written plainly.

```markdown
## Known gaps

- Reference screenshots are stand-ins; live pages were not captured.
- The order action is a link only; no cart state is built.
- The display font ships on one platform; the substitute changes
  the voice elsewhere.
```

"None" is accepted only with a recorded reason of substance. A
build that claims no gaps and gives no reason has not looked, and
the gate treats the claim that way. Gaps are not confessions to
minimize; they are the boundary of what the record can be trusted
for, and the next build reads them first.

## Provenance, identity, taste records (v1.9.0)

Three body records join the format. Full doctrine lives in
`references/anti-stiffness.md`. The shapes the gate reads:

```markdown
## Reference provenance

- https://shop.example/ shipped, visual-system reference: live store, viewed 2026-12-14.
- https://concept.example/ concept, feature ideas only: prompt tutorial concept.

Product ritual: flipping the crate, pulling one sleeve out, lowering the needle.
Dominant object: the record on the platter with the tonearm.
Not copied from reference: the category tile row and the two-line headline.
Taste profile: calm dark surfaces with generous radius; covers lead; one accent.
```

Every reference URL needs its class on its own provenance line.
Required URLs come from the References section when one exists.
Without that section, every URL outside the provenance lines needs
a class. A concept line that claims the visual-system reference
role fails. The identity record needs the ritual line, the dominant
object line, and the not-copied line. The taste record is one
`Taste profile:` line, or a `Taste experiment:` line when the
direction leaves the profile on purpose.

## States and signature interaction records (v2.0.0)

Two body records join the format. Full doctrine lives in
`references/clean-modern.md`. The shapes the gate reads:

```markdown
## States
Empty state: the crate shows three starter records and one add action.
Loading state: skeleton rows hold the list height while records load.
Error state: the failed sync names the record and offers retry.
Success state: the saved record lands at the top of the crate.
Signature interaction: the record disc spins on hover of the player bar, 300ms ease-out.
```

Each state line names what the user sees. A state that cannot occur
records not applicable with a reason on the same line. A surface
with no data states at all records one exemption line with the
reason: `States record: not applicable (static page, no data load)`.
The signature interaction names the element and the movement; a
vague-only record fails. Operate and Read surfaces may record the
signature interaction as not applicable with a reason.

## Operate and Read exemption

Operate and Read surfaces may record exemption lines instead of the
frontmatter and the Known gaps section, the same pattern as the
composition record. The composition exemption also excuses the
identity record. Provenance has no exemption: references on an
Operate surface still carry their class.

```markdown
Tokens: not applicable (Operate surface - category grammar leads).
Known gaps: not applicable (Operate surface - the five-second rule leads).
Composition: not applicable (Operate surface - the five-second rule leads).
Taste profile: not applicable (Operate surface - category grammar leads).
```

The exemption excuses absence. A frontmatter that is present is
always validated, exemption line or not.

## Parser strictness

scripts/design_tokens.py parses a strict subset of YAML, stdlib
only. It accepts groups at indent 0, token names at indent 2,
fields at indent 4 or in a one-line flow mapping, plain or quoted
string scalars, and full-line comments. Everything else is an
error with a line number: tabs, duplicate groups, tokens, or
fields, unknown groups, unknown fields, lists, anchors, block
scalars, inline comments. Two failure shapes deserve naming
because they are the ones real files ship:

- Unquoted colon in a plain scalar: job: accent: beam. YAML reads
  a nested mapping there. Quote the value.
- Unquoted hex: value: #f7f5ef. YAML reads a comment and the value
  vanishes. Quote hex values.

Quote any value that contains a comma when using flow mappings,
including clamp() sizes. The gate prints the first errors it
finds; fix them in order and re-run.

## Consumers and migration

spec_compliance.py, token_export.py, promise_check.py, and
builder_brief.py read the frontmatter through design_tokens.py.
CSS variable names stay stable across the format change:
colors.ground exports as --ground, typography.display as
--font-display, typography.base as --size-base, spacing.grid-gap
as --gap-grid, rounded.button as --radius-btn. Substitute families
count as on-spec fonts in spec compliance: shipping the recorded
fallback is compliance.

Projects written before v1.8.0 keep working in the measurement
tools, which fall back to the legacy tokens table when no
frontmatter parses. The gate is stricter than the readers: a
Persuade DESIGN.md without frontmatter fails design_gate until it
migrates. Migration is mechanical: move each table row into its
group, rename hue names to role names (brand to accent, amber to
warning), split font rows into family and size roles, add a
substitute to each family role, and write the Known gaps section
the old record never had.
