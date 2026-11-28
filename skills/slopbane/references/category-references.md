# Category references: research the category before the direction round

## Why this step exists

Anti-convergence fights the category default. That is right for Persuade surfaces (landing pages, marketing) and wrong for Operate surfaces (dashboards, admin tools, consoles), where category conventions are the usability: an operator must read the tool in five seconds, at 3 AM, without learning a new visual language. A monitoring console styled like an aircraft checklist fails because it ignores how every real monitoring tool (Grafana, Datadog, Portainer, vSphere Client) organizes status, trends, and detail. Category competence comes first; character is applied inside it.

## Recognize the surface first

Name the surface kind in the Design Read before anything else:

- **landing / marketing** (Persuade): anti-convergence leads. Category default is the rut.
- **dashboard / monitoring / admin / console** (Operate): category grammar leads. Seed round supplies surface language only; layout, density plus status semantics come from category references.
- **commerce** (Operate/Persuade mix): category grammar for product/cart/checkout flows; character in brand surfaces.
- **docs / reference** (Read): category grammar for navigation/search/code blocks; character in type and tone.
- **tool / app** (Operate/Experience): category grammar for the core task flow; character in empty states, microcopy, one signature mechanism.

## The research procedure (before the seed round)

Use several source kinds, not one search. Each kind answers a different question:

- **Product docs and engineering blogs** (Grafana, Datadog, Portainer, Linear, Baymard): the authority for grammar - layout skeleton, density, status semantics, component anatomy.
- **component.gallery** (The Component Gallery, free, no account): the first stop for component-level grammar - how real design systems build tabs, dialogs, tables, comboboxes, toasts (states, keyboard behavior, anatomy, canonical names). Extract behavior, never the look; see `references/component-gallery.md`. An optional reference MCP server may supplement it, never replace the free path.
- **Design write-ups and teardowns** ("why AI dashboards look generic", design-system blogs): the authority for what to avoid and why.
- **Pinterest / Dribbble / Behance**: visual range only - what the category can look like at its best. Never take a composition from a shot; shots are marketing, not tools.
- **Open-source repos and design-system tokens** (GitHub): real token values (spacing scales, radii, type ladders) from shipped products.
- **The user's own references**: outrank everything above when provided.

1. Search the web for the category's real tools and design write-ups. Use queries like "<category> dashboard design best practices", "<leading tool> UI", "<category> UI examples". Pinterest/Dribbble/Behance are allowed for visual range; product docs plus engineering blogs (Grafana, Datadog, Portainer, vSphere) are the authority for grammar.
2. Collect 3 to 5 references. For each, extract in writing: layout skeleton (what sits where); density (how much per screen); status semantics (which colors mean ok/warn/critical, and nothing else); type scale; component anatomy (panel/table/meter/filter); plus the one mechanism that makes the tool fast to read.
3. Record the extraction in DESIGN.md under "Category references": reference name, what was taken (grammar), what was NOT taken (their look, their brand). References set the craft bar and the grammar, never the clothes. Never clone a named product's overall look unless the user explicitly asks.
4. Run the seed round after, with the category grammar as a constraint: challengers supply form and surface language; the category supplies layout plus density plus semantics. For Operate surfaces, reject any direction that breaks the five-second rule (the top of the screen must answer the surface's main question).

## The category rule (Operate surfaces, softened 2026-11-28)

Convergence audit finding: when the category decided theme, density, type class, chart types AND panel anatomy, builds landed on the category centroid by construction (a finance dashboard that was Mercury's skeleton in different colors). The category now decides less, and the layout must diverge:

- The category decides: data semantics / status meaning / table anatomy / density floor / type class (sans for consoles, never display serif). Operators must read the surface in five seconds; that part is usability, not taste.
- The shell and layout skeleton must diverge from the flagship reference. Record each reference's region order in DESIGN.md (Reference skeletons) and run `scripts/skeleton_gate.py --check`: 70%+ skeleton similarity to a reference or a previous build fails. Same region order in new colors is a clone, not a design.
- The seed world must produce at least one layout consequence (Seed layout consequence in DESIGN.md): a region order change, a panel anatomy change, a data treatment that reshapes a panel. Naming and figures alone do not count.
- Generate color with `palette.py --category-first --surface <surface>` as a starting point; the world and the direction pick may move the accent and one surface.
- A direction whose screenshot could not be operated by the category's users in five seconds is rejected before code. Field lesson (2026-11-27): a monitoring page built on cream apothecary paper with serif headings passed every detector and still read as wrong, because real consoles are dark and dense and sans and chart-first. The world was a costume; the category is the usability. The opposite failure (2026-11-28): a finance page that copied the flagship's skeleton exactly and read as generated. Usability from the category, layout from the direction.

## Category visual profiles (researched 2026-11-27)

### dashboard / monitoring / admin (Grafana, Datadog, Portainer, vSphere)

- Theme: dark console (near-black blue-grey ground, slightly lighter panels, thin low-contrast borders). Light theme exists but dark is the operator default for always-on screens.
- Density: high. 12-14px sans, tabular numerals, many panels per screen, small panel titles.
- Components: stat panels (one big number + threshold color + optional sparkline); time-series charts (trends over 1-6h); bar gauges with limit ticks; tables with status dots and color-coded cells; state timelines; log tail in mono.
- Layout: toolbar (time range / refresh / filters) on top; status row; trends; detail tables; logs at the bottom.
- Color: neutral greys carry the page; green/amber/red mean status only; one accent for interactive elements.
- Shell anatomy (Grafana 11 / Datadog): slim left icon rail or sidebar nav; topbar with breadcrumb (folder / dashboard name), time-range picker, refresh control, filter variables; panel chrome = title left, small menu affordance on hover, transparent or lightly bordered panels; 12-column grid with varied panel spans (hero stat wide, trends mid, tables full) - never a uniform grid of identical boxes. Widget groups with their own headers. High-density mode on wide screens: two halves side by side instead of stretched panels.

### commerce / store (Baymard product-page research)

- Above the fold answers in one screen: product title; gallery (large, swipeable, 5+ images); price (plain, full, next to CTA); variant buttons (not dropdowns); Add to Cart; one trust signal.
- Buy box: price plus variants plus delivery/returns info beside the CTA; trust cues under the button. Sticky Add to Cart bar on mobile.
- Below: accordions for details/specs; reviews with counts; related products.
- Theme: light, product-first, generous white space around the gallery; brand color concentrated on the CTA and price, not spread over chrome.
- Type: one clean sans; price larger than body; never hide price behind interaction.

### docs / article / blog (editorial typography practice)

- One centered reading column: 45-75 characters per line (about 65ch, 620-720px), left-aligned text inside it.
- Body 16-18px, line-height 1.5-1.7; serif or readable sans body; clear heading scale for skimming.
- Hierarchy stack: section label; headline; deck (one-line summary); byline/dateline muted; body; pull quotes from real text only; captions muted.
- Images and code may break out wider than the column on purpose; prose never does.
- Navigation: table of contents or section nav; search; prev/next; code blocks with copy affordance.

### landing / marketing (Persuade)

- Category scan only, to avoid accidental clones. Anti-convergence leads: the seed world supplies ground, type, palette and signature. Five-second rule applies to the offer, not to operability.

### tool / app (Operate/Experience)

- The core task flow follows the category's proven flow (editor / generator / tracker conventions); character lives in empty states plus microcopy plus one signature mechanism. Density matches the task: creation tools breathe, management tools pack.

## Worked example: monitoring dashboards

From Grafana/Portainer practice (researched 2026-11-27):

- Five-second rule: top row answers "is the system healthy right now" (stat panels with threshold colors).
- Row structure: status row, symptom trends (rate, errors, latency: RED for services; utilization, saturation, errors: USE for resources), resource detail, dependency health, logs/events at the bottom.
- Threshold colors are semantics, not decoration: green normal, amber warning, red critical, used nowhere else.
- Panel types by question: stat for one value, gauge/bar-gauge for capacity, time series for trends, table for breakdowns, state timeline for up/down.
- Variables/filters (environment, service, instance) so one view covers the fleet.
- Portainer pattern: environment cards with counts, container list with status and quick actions, resource graphs per container.

A slopbane monitoring page takes this grammar (status row, RED/USE rows, threshold semantics, filters) and the category visual profile (dark console, dense sans, stat panels, time-series, tables), then applies its own surface language inside it (accent hue and label style from the audience world, one signature mechanism). It never replaces the grammar or the visual profile with a costume.

## Recording

The gate report names the surface kind; the references consulted (3-5, with what grammar was taken from each); and the category-competence check from visual-verify.md. "No references needed" is only acceptable for Persuade surfaces, and even there one category scan prevents accidental clones.
