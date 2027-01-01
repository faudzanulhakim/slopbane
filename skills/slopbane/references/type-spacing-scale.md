# Type and spacing scale: one ladder, no invented sizes

Random sizes are the quietest template tell: 15px here, 17px
there, 22px because the heading "felt small", padding of 13px
because it looked right in one screenshot. Each choice is
defensible alone; together they read as unplanned. This file
fixes one modular type scale and one spacing scale with concrete
numbers. A project may pick a different ratio or base once, in
DESIGN.md, with a reason; after that the ladder is law and every
size on the surface comes from it. This file complements
`references/typography.md` (choosing faces, placement); where
that file gives ranges, this one gives the numbers.

## Type scale: ratio 1.2, base 16px

Minor-third ratio (1.2) on a 16px base, rounded to whole pixels.
Nine steps, from caption to display. Rem values assume the
browser default root; never set `html { font-size }` to force a
different root, because user font-size settings are an
accessibility control, not an inconvenience.

| Step | px | rem | Role | Line-height | Weight |
|---|---|---|---|---|---|
| --text-2xs | 11 | 0.6875 | uppercase labels, chips, table meta | 1.45 (16px) | 500-600 |
| --text-xs | 13 | 0.8125 | secondary UI text, captions, helper text | 1.45 (19px) | 400-500 |
| --text-sm | 16 | 1 | body text, form values, primary UI text | 1.5 (24px) | 400 |
| --text-md | 19 | 1.1875 | lead paragraph, card titles, emphasized values | 1.4 (27px) | 500-600 |
| --text-lg | 23 | 1.4375 | section headings, panel titles | 1.3 (30px) | 600 |
| --text-xl | 28 | 1.75 | page headings | 1.25 (35px) | 600-700 |
| --text-2xl | 33 | 2.0625 | hero subheads, large metric values | 1.2 (40px) | 600-700 |
| --text-3xl | 40 | 2.5 | display, landing hero | 1.15 (46px) | 700 |
| --text-4xl | 48 | 3 | display ceiling, one per surface at most | 1.1 (53px) | 700 |

Rules:

- **No size outside the ladder.** A design that "needs" 15px or
  21px uses 13/16 or 19/23 and fixes the real problem, which is
  usually weight, color, or spacing. The one permitted
  exception class is recorded in DESIGN.md with the reason:
  legal/fine-print text at 11px floor (already a step), data
  tables in dense consoles at 13px (already a step), and
  third-party embeds whose internals cannot be styled. An
  unrecorded off-ladder size is a defect the gate can grep for.
- **Hierarchy depth:** at most 4 type levels visible in one view
  on Operate surfaces (label, value, title, page heading is the
  usual four), at most 5 on Persuade surfaces including display.
  More levels means the grouping is wrong, not that the ladder
  needs another step. Adjacent levels differ by size plus one
  more signal (weight, color, case), never size alone at the
  small end: 11px vs 13px needs case or color to read as a
  level change.
- **Weights:** 400 carries content, 500-600 marks labels and
  titles, 700 is reserved for the one dominant element per view.
  If everything is semibold, the hierarchy is being faked with
  weight because the sizes are not doing their job.
- **Line-height by role, from the table.** Long-form reading
  (articles, docs prose) uses --text-sm at 1.65 (26px) or
  --text-md at 1.6; UI text never exceeds 1.5, headings never
  exceed 1.3. Single-line labels and buttons use line-height 1.2
  with padding doing the vertical work.
- **Measure:** prose columns 45-75 characters, target 65ch
  (`max-width: 65ch` on the text container, not the page).
  Below 45ch reading fragments; above 75ch the eye loses the
  return sweep. UI text blocks cap at 40ch before wrapping is
  designed rather than accidental.
- **Numbers:** `font-variant-numeric: tabular-nums` on every
  dashboard metric, table cell with numbers, price, timer, and
  count that updates live. Proportional figures in a column
  make digits jitter on update and misalign decimals; this is
  not a taste call. Right-align numeric table columns, align
  on the decimal where values share a unit.
- **Letter-spacing:** uppercase labels at 11-13px get
  +0.04em to +0.08em (0.06em default); display sizes
  (--text-2xl and up) get -0.01em to -0.02em; everything else
  gets 0. Letter-spaced body text and tight-tracked labels are
  both costume. Uppercase is for labels and chips only, never
  for sentences or buttons longer than two words.
- **Responsive behavior:** body and UI steps are fixed; they do
  not shrink on small screens, because 13px secondary text is
  already the floor. Only display steps fluid-scale, with
  clamp between ladder steps:

```css
--text-3xl: clamp(2.0625rem, 1.5rem + 2.5vw, 2.5rem); /* 33 -> 40 */
--text-4xl: clamp(2.5rem, 1.75rem + 3.75vw, 3rem);    /* 40 -> 48 */
```

  Clamp bounds are ladder steps, so even fluid type lands on the
  scale at both ends. Viewport-unit font sizing without clamp
  bounds is forbidden: it breaks zoom and user font settings.

## Spacing scale: 4px base, 8px rhythm

| Token | px | rem | Typical job |
|---|---|---|---|
| --space-0 | 0 | 0 | reset |
| --space-1 | 4 | 0.25 | icon-to-label gap, label-to-value |
| --space-2 | 8 | 0.5 | inline gaps, chip padding, tight stacks |
| --space-3 | 12 | 0.75 | control padding inline, list row padding block |
| --space-4 | 16 | 1 | card padding (compact), gutter on small screens |
| --space-5 | 24 | 1.5 | card padding (default), group separation |
| --space-6 | 32 | 2 | section separation inside a panel, page gutter |
| --space-7 | 48 | 3 | section separation on a page |
| --space-8 | 64 | 4 | major section breaks, hero padding block |
| --space-9 | 96 | 6 | landing section rhythm ceiling |

Rules:

- **Every margin, padding, and gap is a token.** 4px steps exist
  only at the small end (4, 8, 12); from 16 up the rhythm is
  8px multiples with widening jumps. Values like 10px, 14px,
  18px, 20px, 28px, 40px are off-scale and get rounded to the
  nearest token; if the layout breaks when rounded, the layout
  was depending on an accident.
- **Proximity encodes grouping.** Related elements sit one step
  closer than unrelated ones: label 4px above its value, field
  groups 24px apart, sections 48px. When everything is 16px
  from everything, spacing carries no information and borders
  get added to compensate; fix the spacing, delete the borders.
- **Padding inside, margin outside, gap between.** Components
  own their padding; parents own gaps between children via
  `gap` on flex/grid; margins are for separating a component
  from what follows it in flow, never for internal layout.
  No margin collapsing surprises: stack layouts use gap.
- **Touch and control sizing from the scale:** button height
  44px is --text-sm line (24px) plus 10px block padding, the one
  sanctioned off-token value, recorded here so it is not
  re-invented per project; compact desktop controls 36px
  (24 + 6 + 6) only in named dense consoles. Input padding
  12px inline, 8px block minimum at --text-sm.
- **Radius rides the same discipline** (one scale, recorded in
  DESIGN.md): 6 / 10 / 16 / 24px is the default ladder for
  chips, controls, cards, and panels. A radius per component
  chosen by eye is spacing slop in another unit.
- **Exceptions are recorded, not vibes.** Optical alignment
  nudges (icon baseline, badge overhang) may use 1-2px offsets
  with a comment naming the optical reason. Anything larger is
  a token or a DESIGN.md exception entry: value, where, why,
  and what breaks if it moves to the nearest token.

## Tokens (copy, then rename values only with a recorded reason)

```css
:root {
  --text-2xs: 0.6875rem; --text-xs: 0.8125rem; --text-sm: 1rem;
  --text-md: 1.1875rem;  --text-lg: 1.4375rem; --text-xl: 1.75rem;
  --text-2xl: 2.0625rem; --text-3xl: clamp(2.0625rem, 1.5rem + 2.5vw, 2.5rem);
  --text-4xl: clamp(2.5rem, 1.75rem + 3.75vw, 3rem);

  --leading-label: 1.45; --leading-body: 1.5; --leading-prose: 1.65;
  --leading-title: 1.3;  --leading-display: 1.15;
  --tracking-caps: 0.06em; --tracking-display: -0.015em;

  --space-1: 0.25rem; --space-2: 0.5rem;  --space-3: 0.75rem;
  --space-4: 1rem;    --space-5: 1.5rem;  --space-6: 2rem;
  --space-7: 3rem;    --space-8: 4rem;    --space-9: 6rem;

  --radius-sm: 6px; --radius-md: 10px; --radius-lg: 16px; --radius-xl: 24px;
}
```

Translate token names into the project's stack (Tailwind theme,
CSS-in-JS theme object, native constants) without changing the
values; the scale is the contract, the syntax is not (see
`references/universal-stack.md`). A project that already has a
scale keeps it if it is a real ladder (consistent ratio, spacing
on a 4/8 grid); this file then serves as the audit, not a
forced migration.

## Verification

- Grep pass: no `font-size` outside the nine steps (or recorded
  exceptions), no margin/padding/gap outside the spacing tokens
  beyond 1-2px optical nudges with comments.
- Ladder pass: at most 4 type levels per Operate view, 5 per
  Persuade view; adjacent levels differ by size plus weight,
  color, or case.
- Measure pass: prose containers 45-75ch, target 65ch; no
  full-width paragraphs on wide screens.
- Numbers pass: tabular-nums on metrics, tables, prices, and
  live counts; numeric columns right-aligned.
- Zoom pass: 200% browser zoom and enlarged user font settings
  keep layout intact; display clamp bounds are ladder steps;
  no viewport-unit type without clamp.
- Record pass: every exception (off-ladder size, off-token
  spacing, alternate ratio/base) is written in DESIGN.md with
  value, place, and reason; unrecorded exceptions fail the gate.
