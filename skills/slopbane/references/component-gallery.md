# Component references: component.gallery first, MCP optional

Component-level grammar (how a tabs, dialog, table, toast or
command palette should behave) comes from real design systems, not
from memory. The primary free source is **component.gallery**:
The Component Gallery by Iain Bean, a curated, searchable catalog
of ~60 interface components across ~95 real design systems, with
thousands of cross-system examples and a naming reference (aliases
like Accordion = Collapse = Disclosure). Free, no account.

## How to use it

1. **Start from the component, not the page.** When a build needs
   a dialog, a data table, a combobox, a stepper: look the
   component up on component.gallery first. Compare how 3-5 real
   systems solve it (states, keyboard behavior, anatomy, naming).
2. **Extract grammar, never pixels.** Take the interaction
   contract: what states exist, what the keyboard does, what the
   parts are called, where focus goes. Do not take the visual
   identity: colors, radii, type and spacing come from this
   product's DESIGN.md and world, per `references/direction.md`.
3. **Record the extraction.** In DESIGN.md, one line per borrowed
   component: component name, source systems consulted, the
   grammar taken, and what was deliberately changed. Unrecorded
   borrowing drifts into imitation.
4. **Use the naming reference.** When naming components in code
   and copy, prefer the catalog's canonical name (and note the
   alias if the team uses another). Consistent names are part of
   code that reads human-written.
5. **Cross-check the category.** For Operate surfaces, component
   grammar from the gallery must still pass the category-first
   rule in `references/category-references.md`: a monitoring
   console's table behaves like a console table, whatever the
   gallery's marketing-site examples do.

## The anti-imitation rule

A reference sets the floor for behavior; it never sets the look.
If a screenshot of the result could be mistaken for one of the
reference systems, the borrowing went too far: change the surface
language (palette roles, type voice, density, signature element)
until the component is recognizably this product's, while keeping
the behavioral grammar that made the reference worth consulting.

## Optional: reference MCP servers

When the agent environment offers an MCP server that serves
component or design-system references (docs search, component
catalogs, token lookups), it may be used as a second source next
to component.gallery:

- Treat MCP results exactly like gallery results: grammar in,
  pixels out; record what was taken in DESIGN.md.
- The skill must work identically with no MCP configured.
  component.gallery (plain web) is the baseline; an MCP is an
  accelerator, never a dependency.
- Never let an MCP's default theme, tokens or component styling
  become the product's identity. If the MCP serves ready-made
  components, restyle them to DESIGN.md tokens before they ship,
  or rebuild the component from its grammar.
- Paid or account-gated reference sources are optional extras.
  The free path (component.gallery + product docs + engineering
  blogs) must always be sufficient to finish the job.
