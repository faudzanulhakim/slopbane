# Modern polish: the layer between correct and current

Category grammar makes a page recognizable. Polish makes it feel current instead of dated. Field lesson (2026-11-27): a dark monitoring console with the right grammar still read as "jadul" (dated) because spacing was uneven, stat cards had ragged heights, chart lines floated without craft, and labels were generic. Grammar first, then this layer, then the gate.

## Spacing discipline

- One scale, no arbitrary values: 4 / 8 / 12 / 16 / 24 / 32px. Panel padding 12 or 16, gaps between related elements 8, between groups 24.
- Equal-height cards in a row. Baselines align across panels. Numbers in a column share a right edge (tabular figures).
- Density is a choice, mess is not: dense means small type plus tight scale steps, applied uniformly.

## Surfaces and borders

- Layered darkness for elevation: page base darkest, panels one step lighter, hover/active one more. No pure black, no heavy shadows on dark UIs.
- 1px borders in a low-contrast neutral; radius 6-8px on panels, 4-6px on controls. One radius family per page.
- Accent color appears on interactive elements and the single key action, nowhere else.

## Type scale (Operate surfaces)

- Page title 20-24px semibold; panel titles 13-14px medium; body 13-14px; table data 13px; captions/labels 11-12px muted uppercase with slight tracking.
- Tabular numerals for every number that aligns in a column or updates. Mono only for IDs, IPs, code, log lines.
- Hierarchy by weight and size together, never by color alone. Muted text is for metadata, not for content the operator must read.

## Chart craft

- Time series: 1.5-2px lines, subtle horizontal gridlines only, area fill at low opacity under the lead series, end-value labels at the line ends, legend with color dots and current values, threshold lines dashed with a small label.
- Sparklines: line plus soft area fill, no axes, last point dotted.
- Bar gauges: track in line color, fill in series color, limit tick as a short vertical mark with the limit value in the caption.
- Charts never float in dead space: the plot area fills the panel, axis labels 10-11px muted.

## Microcopy specificity

- Labels name the entity and the measurement: "CPU esxi-02" beats "CPU Usage". Stat sublabels state the consequence: "vm-backup-01 mati sejak 19:41" beats "2 offline".
- Buttons say the action and its scope: "Refresh" is fine on a console; "Submit" never is.
- Empty states explain what would appear and why it is empty.
- No generic filler ("Welcome back", "Overview", "Details") where a specific label fits.

## Interaction polish

- Hover states on every row and control; visible focus ring in the accent; transitions 120-180ms on color/opacity only.
- Controls look pressable: border or fill contrast against their surface, 32-36px height on consoles, cursor pointer.
- Selected/active states are unmistakable (segmented control, active filter chip).

## Tidiness (the Linear discipline)

Dense reads tidy when every element obeys the same quiet rules; dense reads messy when they do not.

- Everything on a 4px grid: spacing, row heights (32-36px for list rows), control heights (28-32px), icon boxes (16px, optically centered). If a value is not a multiple of 4, it is a mistake or a documented optical correction.
- Numbers right-aligned, tabular figures, one decimal policy per column.
- Borders are 1px at low opacity (white 8% on dark, black 8% on light); depth comes from surface steps, never drop shadows on panels.
- Hierarchy by weight and size, not by boxes: regular text does most work, medium marks labels and titles, one accent color for selection and primary action only.
- Metadata sits next to the object it describes; status dot + text beats badge rows.
- Transitions 80-150ms, color/opacity only, no overshoot. Pressed state: scale 0.97 or a darker surface step.
- Tidiness scan before the gate: zoom the screenshot to 200% and check every gap, baseline and icon box. One ragged edge is a P1; three are a P0.

## Anti-template placement

- Tile size follows importance, not volume: one or two hero tiles (4-6 of 12 columns), feature tiles 3-4, metric cards 2-3, accent tiles 1-2. A uniform grid of identical boxes is the AI dashboard template; break it on purpose.
- Separators over boxes: group with whitespace and hairlines first; reserve bordered panels for things that are truly separate instruments. Box-everything reads as a wireframe.
- One dominant element per view. If everything is emphasized, nothing is.
- Vary row heights by content: stat row short, trend row tall, table row as tall as its rows need.
- Align to a 12-column grid so spans stay proportional (2/3/4/6/12), never arbitrary widths.

## UI copy system (Operate surfaces)

- Operator language: entity first, measurement second, unit always. "esxi-02 CPU 88% (batas 85%)" beats "CPU Usage: 88%".
- Relative time for events ("19:55, 3 mnt lalu"), absolute time for checks.
- Banned generic labels where a specific one fits: Overview, Details, Status Keseluruhan, Welcome, Dashboard (as a heading), Information, Summary. Name the thing: "Alert aktif", "Host ESXi", "Container berhenti".
- Stat sublabels state consequence or cause, never restate the number.
- Panel titles carry the question the panel answers, in the operator's words.
- Buttons: verb + object ("Refresh data", "Unduh log"), never Submit/OK/Click here.

## Interaction depth (Operate surfaces)

A modern console is judged by what happens after the first screenshot. Static polish without interaction depth reads as a mockup.

- **Command palette (Cmd/Ctrl+K)**: one searchable surface for navigate + act + search entities. Fuzzy matching, arrow-key navigation, Enter to run, shortcut hints shown next to actions, grouped results (Navigasi / Aksi / Entitas). Table stakes for any tool with more than a handful of actions.
- **Keyboard-first**: every frequent action has a shortcut, shown in tooltips and in the palette (`/` focuses filter, `r` refreshes, `1-5` jump rail sections, `Esc` closes overlays). If a frequent task needs the mouse, it is badly designed.
- **Progressive disclosure**: summary first, detail on demand. Row click opens a detail drawer (slides from right, Esc closes, focus trapped) with the entity's full state; the list stays visible behind it. Never navigate away for a peek.
- **Chart tooltips**: crosshair on hover with time + value per series, end-value labels always visible. A chart you cannot interrogate is a picture.
- **Live feel with control**: auto-refresh with a visible countdown and a pause toggle; refresh shows a 300-600ms skeleton or loading bar, never a blank flash. New data that changed gets a brief highlight, then settles.
- **Feedback**: every action confirms - toast bottom-right (auto-dismiss ~2.6s, undo where reversible), pressed states, optimistic updates with rollback on failure. Silent actions read as broken.
- **Row affordances**: hover reveals row actions (copy ID, open detail, acknowledge); IDs copy on click with a "tersalin" toast.
- **States**: skeleton on first load, empty state with a next action, error state with retry. Happy-path-only is the generated tell.

## The dated look (reject on sight)

- Uneven card heights, ragged baselines, panels with different paddings.
- Flat single-color fills with no layering; heavy drop shadows on dark themes.
- Chart lines with no fill, no end labels, default library colors.
- Generic labels and filler microcopy.
- Mixed radius families; borders in three different greys.
- Numbers in proportional figures wobbling in columns.
