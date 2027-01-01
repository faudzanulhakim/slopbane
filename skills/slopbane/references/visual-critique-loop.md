# Visual critique loop: look at the render before calling it done

A green gate is not a verdict. The detector reads code, the
geometry checks read boxes, and neither one has seen the page the
way a person sees it. Builds have passed every gate and still read
as a generated template at first glance: too many separated boxes,
too many buttons, too much explanatory text. This loop is the
mandatory look. It runs after the build renders and before any
claim that the result looks right.

The loop does not promise a page nobody can fault. It produces
written findings, fixes them, and hands the owner before/after
evidence. The final verdict on whether a build looks generated or
looks like itself belongs to the owner's eye, never to a score.

## The loop (hard budget)

1. **Screenshot both widths.** Desktop 1440px and mobile 390px,
   first viewport plus any surface the change touched (dialog,
   menu, empty state, error state). Same scroll position and same
   data before and after, or the comparison proves nothing.
2. **Write the critique before editing.** One pass per axis below,
   findings in writing, each tied to something visible in the
   screenshot: where it is, what it does to the page. "Looks off"
   is not a finding. A finding names the element and the cost.
3. **Fix the findings, smallest change first.** Merge panels
   before restyling them, cut text before shrinking it, demote
   actions before recoloring them. Never add decoration to make a
   number or a screenshot look better; the fix must remove the
   cause named in the finding.
4. **Screenshot again, same widths, same position.** Compare
   against the written findings one by one: fixed, partly fixed,
   or still there. A finding that survives the fix is reported as
   surviving, not quietly dropped.
5. **Two rounds maximum, then the owner's verdict.** If two
   critique-fix rounds have not settled it, stop polishing and
   present the evidence. A third round of the same hands usually
   moves the problem sideways. The owner decides: accept, change
   direction, or rebuild the visual system.

Budget: two rounds, two widths, findings written before the first
edit of each round. No round starts from memory of the last
screenshot; look again.

## The seven axes

Critique each axis on both screenshots. An axis with no finding
gets one line saying so; silence reads as "not looked at".

### 1. Hierarchy

Use: one thing on the screen is plainly first, the eye lands
there without searching, and heading sizes step down in a clear
order. Reject: every block the same weight, four headings at one
size, the primary action visually equal to three secondary ones,
a metric number and its label competing at the same size. The
generated tell is flat emphasis: everything bold, nothing first.

### 2. Spacing

Use: gaps follow one scale, related items sit closer than
unrelated ones, and the page breathes unevenly on purpose (tight
inside a group, open between groups). Reject: one uniform gap
everywhere, padding identical on every box regardless of content,
sections separated by the same margin as list rows. Uniform
spacing is the metronome that makes a layout feel stamped out.

### 3. Card density

Use: a bordered box exists because its content is one object the
user acts on as a unit; everything else is rows, a table, a strip,
or plain text on the ground. Reject: every metric in its own
bordered box, boxes nested inside boxes three deep, a grid of
near-identical tiles where a table would read faster. Count the
bordered containers in the first viewport; when the count needs
two hands, the page is a tile wall, not a workbench. The rendered
probe (`scripts/rendered_probe.mjs`) counts this from computed
styles, so utility-class boxes with no telling class name are
still counted.

### 4. Buttons and actions

Use: one primary action per surface, secondary actions quieter,
rare or destructive actions behind a menu. Reject: a button on
every row plus a toolbar of buttons plus a button in every box,
all the same size and weight; explanatory buttons ("Learn more",
"Get started") where a label would do. Count visible actions in
the first viewport. If the user must read twelve buttons to find
the one that matters, the page has no primary action.

### 5. Text density

Use: labels name things, numbers carry the meaning, and prose
appears only where a decision needs it. Reject: a paragraph under
every heading explaining the heading, helper text under every
field, empty-state essays, marketing sentences inside a tool.
Count roughly how much of the first viewport is sentences versus
data. A dashboard that reads like a brochure is generated until
proven otherwise.

### 6. Color

Use: one accent doing one job, status colors reserved for status,
and the ground carrying most of the surface. Reject: accent on
buttons, badges, icons, links, and chart series at once; colored
chips for neutral facts; every box tinted a different pastel.
Color that decorates everything signals nothing.

### 7. Component states

Use: hover, focus, active, disabled, loading, empty, and error
states each look deliberate and reachable by keyboard. Reject:
hover-only information, a focus ring removed or invisible, empty
states that are blank boxes, loading that shifts the layout.
Screenshot at least one non-default state per surface the change
touched; the default state is the one state guaranteed to look
fine in a demo.

## Evidence report (before/after)

Every loop closes with evidence, not adjectives:

- Screenshot paths: before and after, desktop 1440 and mobile
  390, named so the pair is obvious
  (`critique/round1-1440-before.png`, `critique/round1-1440-after.png`).
- Probe numbers when available: the rendered probe's raw counts
  (bordered containers, nesting depth, boxed-area share, visible
  actions, text characters, identical-sibling groups) before and
  after. Raw numbers, not a summary grade.
- Findings list with a status per finding: fixed, partly fixed,
  still open, or accepted by the owner.
- Rounds used, and the open question for the owner when the two
  rounds ran out.

Forbidden claims: "looks good", "clean now", "no longer reads as
generated", or any verdict argued from a detector score, a gate
PASS, or probe numbers alone. Those instruments measure tells;
they do not see the page. The honest sentence is: findings were
X, fixes were Y, evidence is at these paths, verdict is yours.

## When the loop may be skipped

Use: changes with no visible surface. Backend logic, data
pipelines, CLI flags, tests, copy edits inside strings nobody
renders yet, dependency bumps with no rendered difference. The
skip is stated in the report ("no visual surface changed"), not
assumed silently.

Reject: skipping because the gate passed, because the change was
"only CSS", because the page was already critiqued last week, or
because a screenshot tool was inconvenient. Any change to layout,
spacing, color, typography, component structure, or visible text
runs the loop, including one-line CSS changes; one line is exactly
how a tile wall starts. A redesign, a new page, or a new component
always runs both widths and at least one non-default state.

If no browser is available to screenshot, say so plainly and hand
over the findings that could be made from the code, marked as
unrendered. Never describe a screenshot that was not taken.

## Compact critique report format

```text
Visual critique - <page/surface> - round <1|2>
Shots: <path>-1440-before.png / -1440-after.png / -390-before.png / -390-after.png
Probe: boxes <n>-><n>, depth <n>-><n>, boxed area <n>%-><n>%,
       actions <n>-><n>, text chars <n>-><n>, identical groups <n>-><n>
Hierarchy:   <finding or "no finding"> [fixed|partly|open]
Spacing:     <finding> [status]
Card density: <finding> [status]
Actions:     <finding> [status]
Text density: <finding> [status]
Color:       <finding> [status]
States:      <finding> [status]
Open for owner: <the one decision left, or "none">
```

One line per axis, findings before fixes, numbers raw. The report
is short on purpose: if the critique needs a page of prose, the
page under critique probably does too.
