# Dashboard charts: Recharts with honest data

A chart answers one question about real data. Recharts is the
tool when the project already runs React; the existing stack
wins (see `references/universal-stack.md`), so a Vue project
uses its chart library, an Angular project its own, and a
server-rendered page ships SVG. Never migrate a stack, and
never add React to a page, to get a chart. The rules below are
the contract; Recharts is the worked example.

## Anti-slop budget (hard)

- One dominant chart per dashboard view, answering the view's
  main question. Supporting charts are smaller and fewer. A
  grid of six equal chart cards is the dashboard centroid:
  everything emphasized, nothing answered.
- Metrics are one compact line of numbers with labels, not a
  row of bordered KPI cards with icons and sparkline garnish.
  Only problems carry status color; healthy numbers stay ink.
- Every number is real data with a source and a time range on
  the surface ("orders, last 30 days, updated 09:41"). Invented
  series, smoothed fake trends, and unlabeled axes are slop
  with a y-axis.
- One accent color for the main series, ink and muted grays for
  context series, semantic colors only for status (error,
  warning, success). A rainbow palette per series is decoration
  pretending to be encoding.
- Dark and light both work from tokens. Chart colors, grid,
  axis text, and tooltip read CSS custom properties, never
  hard-coded hex that only survives one theme.
- Animation is a short ease on first render (300-600ms) or
  none. `prefers-reduced-motion: reduce` turns chart animation
  off. Data updates do not replay a show.
- The chart never stands alone: an accessible data table with
  the same numbers sits beside it, below it, or one toggle
  away. Screen-reader and copy-paste users get the data, not a
  picture of the data.

## Pick the chart by the question

Use:

- Line: trend over time, one to three series. The default for
  "how is it moving".
- Bar: comparison across categories or periods. Horizontal
  when labels are long. Sorted when rank is the question.
- Area: cumulative totals or part-of-whole over time, used
  carefully; stacked area only when the total matters more
  than each band, and never more than four bands.
- Pie/donut: share of a whole with at most five parts and one
  dominant part worth naming. Past five parts, a sorted bar
  reads faster and lies less.
- Scatter: relationship between two measures, real points, no
  trend line unless the model is stated.
- Table: exact values, many categories, audit work. A table is
  a chart choice, not a failure to chart.

Reject:

- 3D charts of any kind, exploded pies, gauge widgets for
  values that are not physical dials.
- Dual axes hiding a correlation the data does not support.
  Two questions, two charts.
- Donut with a big number in the hole repeating the metric
  line above it.
- Sparklines in every table row and KPI card. One trend cue
  where trend is the question, silence elsewhere.
- Radar charts for product comparisons nobody can read.

## Honest axes and labels

- Bar charts start at zero. Line charts may zoom, but the axis
  range is labeled and the zoom is not used to inflate a flat
  series into drama.
- Axis titles carry the unit ("requests/min", "IDR millions"),
  tick labels are formatted for humans (1.2k, 3.4M) with the
  locale of the surface, and dates use one format everywhere.
- Legend names the series in the user's words, sits where the
  eye lands after the title, and is omitted when one series is
  already named by the title.
- Direct labels beat legends for two or three series: name the
  line at its end instead of making the reader match colors.
- Tooltip shows exact values with units and the full timestamp
  or category, formatted like the table. A tooltip that rounds
  differently from the table teaches distrust.
- Gaps in data stay gaps. Missing points break the line or show
  as empty bars; never interpolate silently across an outage.

## Layout: workbench, not card grid

- Structure: title and time range, one metric line, the main
  chart at full width of its column, then detail as a table or
  list. Secondary charts support the main question or move to
  their own view.
- Borders are scarce: separate regions with spacing and one
  hairline where needed, not a bordered card around every
  chart, metric, and legend.
- Controls (range, series toggle, export) sit in one quiet row
  near the title. One primary action per view at most; refresh
  and export are text-weight actions.
- Fixed chart height per breakpoint (for example 320px desktop,
  240px small screens) inside a responsive width. The page
  does not jump when data arrives.
- Density matches the operator: an operations dashboard is
  dense and calm, numbers semibold, labels muted, status color
  reserved for what needs action.

## Recharts recipe

```jsx
import {
  ResponsiveContainer, LineChart, Line, XAxis, YAxis,
  CartesianGrid, Tooltip,
} from 'recharts';

const fmt = new Intl.NumberFormat('id-ID', {
  notation: 'compact', maximumFractionDigits: 1 });
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

function ChartTip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="chart-tip">
      <p className="chart-tip__when">{label}</p>
      {payload.map((p) => (
        <p key={p.dataKey}>
          <span style={{ color: p.color }}>{p.name}</span>
          {' '}{fmt.format(p.value)} req/min
        </p>
      ))}
    </div>
  );
}

export function TrafficChart({ data, state }) {
  if (state === 'loading') return <div className="chart-slot"
    aria-busy="true">Loading traffic…</div>;
  if (state === 'error') return <div className="chart-slot"
    role="alert">Traffic failed to load. Retry.</div>;
  if (!data.length) return <div className="chart-slot">
    No traffic in this range.</div>;

  return (
    <figure className="chart">
      <figcaption>Requests per minute, last 24 hours</figcaption>
      <ResponsiveContainer width="100%" height={320}>
        <LineChart data={data} margin={{ top: 8, right: 16,
                                        bottom: 0, left: 0 }}>
          <CartesianGrid stroke="var(--border)" vertical={false} />
          <XAxis dataKey="time" tick={{ fill: 'var(--muted)',
            fontSize: 12 }} axisLine={false} tickLine={false} />
          <YAxis tickFormatter={fmt.format} width={44}
            tick={{ fill: 'var(--muted)', fontSize: 12 }}
            axisLine={false} tickLine={false} />
          <Tooltip content={<ChartTip />}
            cursor={{ stroke: 'var(--border)' }} />
          <Line type="monotone" dataKey="requests" name="Requests"
            stroke="var(--accent)" strokeWidth={2} dot={false}
            isAnimationActive={!calm} animationDuration={450} />
          <Line type="monotone" dataKey="errors" name="Errors"
            stroke="var(--danger)" strokeWidth={1.5} dot={false}
            isAnimationActive={!calm} animationDuration={450} />
        </LineChart>
      </ResponsiveContainer>
      <details>
        <summary>Data table</summary>
        {/* same rows, same formatting, real <table> */}
      </details>
    </figure>
  );
}
```

Rules the recipe encodes:

- `ResponsiveContainer` with a fixed height; width follows the
  column. No percentage heights collapsing to zero, no chart
  resizing the page on load.
- Colors from tokens (`var(--accent)`, `var(--muted)`,
  `var(--border)`, `var(--danger)`) so dark and light themes
  recolor the chart with the rest of the UI. Series colors are
  chosen in DESIGN.md, not from the library default palette.
- Custom tooltip styled with the same tokens and type as the
  page; the library default white box is a costume tell.
- Grid horizontal only, hairline, quiet. Vertical gridlines,
  boxed plot areas, and heavy axis lines are chartjunk.
- `dot={false}` on dense series; dots return only when points
  are few and each point matters. Stroke 2px main series,
  thinner for context.
- Animation gated by reduced motion and kept under 600ms;
  live-updating data sets `isAnimationActive={false}`.
- Bar variant: `BarChart` with `Bar radius={[4, 4, 0, 0]}`,
  zero baseline by default, one accent fill, status colors
  only on bars that mean status.

## States and data discipline

- Loading: fixed-height slot with a quiet label or skeleton in
  the chart's exact footprint. No spinner over blank space, no
  layout shift when data lands.
- Empty: say what range is empty and what would fill it. An
  empty chart frame with axes is a broken promise.
- Error: name the failure and offer retry in place. Stale data
  stays visible with its timestamp when refresh fails; blanking
  a working dashboard on one failed poll is worse.
- Live data: poll or stream at the stated interval, show
  "updated HH:MM:SS", pause when the tab is hidden. Numbers
  that change without a timestamp cannot be trusted or quoted.
- Downsample long series before rendering (a point per pixel
  is plenty); thousands of SVG nodes for a 600px chart is
  waste. Past roughly 2,000 visible points, aggregate or move
  to canvas with the same contract.
- Format once, everywhere: axis, tooltip, table, and metric
  line share the same formatter and locale.

## Accessibility contract

- The figure has a caption naming measure, range, and source.
  The chart SVG is `aria-hidden` decoration next to the data
  table, or carries `role="img"` with a one-sentence summary
  of the trend; the table carries the exact values either way.
- Keyboard users reach range controls, series toggles, and the
  table toggle in DOM order with visible focus. Tooltip-only
  values are also in the table, so hover is never the only
  door to a number.
- Color is never the only encoding: series differ by label,
  position, or dash as well as hue; status also has text.
  Check series colors for color-vision deficiency pairs.
- Contrast: axis and legend text 4.5:1 against the ground in
  both themes; the main series line clearly visible against
  grid and ground.
- Reduced motion: no chart animation, no animated counters
  counting up to the metric.

## Verify before shipping

- Real-data run: source, range, and updated time on the
  surface; tooltip, axis, and table agree to the digit.
- Both themes: tokens recolor chart, grid, tooltip; nothing
  hard-coded survives the switch.
- Empty, loading, and error states at final chart height.
- Narrow run: labels do not collide, legend wraps or drops to
  direct labels, table scrolls instead of crushing.
- Reduced-motion run: chart appears, does not perform.
- Question run: cover the title; the chart shape alone still
  points at its one question, or it is redesigned.
