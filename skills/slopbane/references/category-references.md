# Category references: research the category before the direction round

## Why this step exists

Anti-convergence fights the category default. That is right for Persuade surfaces (landing pages, marketing) and wrong for Operate surfaces (dashboards, admin tools, consoles), where category conventions are the usability: an operator must read the tool in five seconds, at 3 AM, without learning a new visual language. A monitoring console styled like an aircraft checklist fails not because it is ugly, but because it ignores how every real monitoring tool (Grafana, Datadog, Portainer, vSphere Client) organizes status, trends, and detail. Category competence comes first; character is applied inside it.

## Recognize the surface first

Name the surface kind in the Design Read before anything else:

- **landing / marketing** (Persuade): anti-convergence leads. Category default is the rut.
- **dashboard / monitoring / admin / console** (Operate): category grammar leads. Seed round supplies surface language only; layout, density plus status semantics come from category references.
- **commerce** (Operate/Persuade mix): category grammar for product/cart/checkout flows; character in brand surfaces.
- **docs / reference** (Read): category grammar for navigation/search/code blocks; character in type and tone.
- **tool / app** (Operate/Experience): category grammar for the core task flow; character in empty states, microcopy, one signature mechanism.

## The research procedure (before the seed round)

1. Search the web for the category's real tools and design write-ups. Use queries like "<category> dashboard design best practices", "<leading tool> UI", "<category> UI examples". Pinterest/Dribbble/Behance are allowed for visual range; product docs plus engineering blogs (Grafana, Datadog, Portainer, vSphere) are the authority for grammar.
2. Collect 3 to 5 references. For each, extract in writing: layout skeleton (what sits where), density (how much per screen), status semantics (which colors mean ok/warn/critical, and nothing else), type scale, component anatomy (panel/table/meter/filter), plus the one mechanism that makes the tool fast to read.
3. Record the extraction in DESIGN.md under "Category references": reference name, what was taken (grammar), what was NOT taken (their look, their brand). References set the craft bar and the grammar, never the clothes. Never clone a named product's overall look unless the user explicitly asks.
4. Run the seed round after, with the category grammar as a constraint: challengers supply form and surface language; the category supplies layout, density, and semantics. For Operate surfaces, reject any direction that breaks the five-second rule (the top of the screen must answer the surface's main question).

## Worked example: monitoring dashboards

From Grafana/Portainer practice (researched 2026-11-27):

- Five-second rule: top row answers "is the system healthy right now" (stat panels with threshold colors).
- Row structure: status row, symptom trends (rate, errors, latency: RED for services; utilization, saturation, errors: USE for resources), resource detail, dependency health, logs/events at the bottom.
- Threshold colors are semantics, not decoration: green normal, amber warning, red critical, used nowhere else.
- Panel types by question: stat for one value, gauge/bar-gauge for capacity, time series for trends, table for breakdowns, state timeline for up/down.
- Variables/filters (environment, service, instance) so one view covers the fleet.
- Portainer pattern: environment cards with counts, container list with status and quick actions, resource graphs per container.

A slopbane monitoring page takes this grammar (status row, RED/USE rows, threshold semantics, filters) and applies its own surface language inside it (its palette from the audience world, its type, one signature mechanism). It never replaces the grammar with a costume.

## Recording

The gate report names: surface kind, references consulted (3-5, with what grammar was taken from each), and the category-competence check from visual-verify.md. "No references needed" is only acceptable for Persuade surfaces, and even there one category scan prevents accidental clones.
