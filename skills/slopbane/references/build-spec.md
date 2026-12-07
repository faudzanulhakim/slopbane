# Build spec: replace probability with information

Models regress to the mean: every decision the brief leaves open gets filled with the most common answer in training data (the dashboard centroid: sidebar + four KPI cards + one line chart + a table). Adjectives do not constrain. A build spec does. Write the spec before building; the builder follows it literally and reports every deviation.

## The spec (write all of it, in DESIGN.md or BUILD-SPEC.md)

On Persuade surfaces (landing, commerce, company) the section plan is the shell map's equivalent: DESIGN.md `## Starter` holds one line per section (`- <recipe-id>: <the content job>`), in build order, and the built `data-section` sequence must match it (`plan-mismatch` in the layout check). The shell map stays for Operate surfaces; the two do not replace each other — a dashboard still gets a shell map, a landing page gets a section plan, and neither is a substitute for the other.

1. **Shell map**: the frame in one sketch line per zone (rail, topbar, content grid, footer/log). Name what each zone holds.
2. **Grid positions**: a 24-column grid (Grafana's unit). Every panel gets `x, y, w, h` (height unit 30px). No panel exists without coordinates; no two panels share a span unless the data shape is identical.
3. **Density dial (1-10)**: 1 = art gallery, 10 = cockpit. Landing defaults 2-3, commerce 4-5, docs 3, dashboards 8, monitoring consoles 8-9. Density cascades: spacing base (density >= 7 -> 4px base; 4-6 -> 6-8px; <= 3 -> 12px), type scale compression, row heights, control sizes. Set it once; every token follows.
4. **Token table**: every color with its role and hex, type sizes per role, spacing steps, radii. Values, not adjectives.
5. **Copy deck**: every visible string written out in the spec: panel titles, labels, sublabels, button text, empty states, log lines. The builder copies text, never invents it. If a string is not in the deck, it does not ship.
6. **Chart per data shape**: trend over time = line/area; part-to-whole = stacked bar or treemap; distribution = histogram; capacity vs limit = bar gauge with tick; single value = stat with sparkline; up/down over time = state timeline; inventory = table with inline bars and status dots. One line chart for everything is monoculture and reads as generated.
7. **Small multiples over one big chart**: per-entity mini panels (one per host, one per service) beat one chart with five overlapping lines. Density means more instruments, each smaller.
8. **Required states**: empty, loading, error, overflow (long names, many rows), narrow viewport. Named in the spec with their copy.
9. **Panel chrome**: title left (13px medium), menu affordance on hover/focus (always visible on touch), transparent or hairline panels, loading bar on refresh.
10. **Interaction inventory**: the command palette contents (navigation, actions, entities, each with its shortcut), the shortcut map, what a row click opens (detail drawer fields), chart tooltip contents, refresh behavior (interval, countdown, pause), toast copy per action, and the skeleton/empty/error states with their copy. Interactions are specified like layout: named, with exact strings, before building.

## Rules

- The spec is written before code, from the category references and the copy deck, not after seeing the result.
- Deviations from the spec are reported in the gate report with a one-line reason each. Silent deviation = the centroid creeping back.
- If the builder cannot follow a spec item, it says so instead of substituting a default.
- The visual verify compares the render against the spec (grid positions, density, copy deck strings) plus the rubric. A render that matches the spec but still reads generic means the spec was generic; fix the spec, not the pixels.
