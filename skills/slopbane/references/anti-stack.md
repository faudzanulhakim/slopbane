# Anti-stack composition (v1.7.0)

Field lesson (2026-12-10, ARANG Roastery test): a build can pass
every gate (detector, deep scan, layout check, tidiness) and still
read as stiff and pasaran. v1.6.0 changed the skin, the visual
system and the section recipes, but the composition underneath
stayed the same: a linear stack of full-width sections in stock
order (hero, proof band, tiles, dossiers, bento, marquee, footer),
each one screen, each in the same wrapper, each at the same weight.
The roast-curve thread that was supposed to tie the page together
arrived as separate segments between sections instead of one
continuous line. Nothing on the page was dominant, nothing was
remembered. The gate measured slop and never measured stiffness.

This file is the composition layer v1.6.0 was missing. It is not a
palette, a recipe, or a move. It is the shape of the whole page.
It applies on Persuade surfaces; Operate and Read surfaces keep
their five-second rule and their category grammar (see
`references/category-references.md`).

## The rule

A Persuade build is a composition, not a stack. The DESIGN.md
records four lines before BUILD, and the gate enforces them:

- `Composition arc:` the narrative order of the page in 3-5 beats
  (for example: object → evidence → act, or question → proof →
  offer). The arc is the reason the sections sit in this order;
  an arc that is just the stock order written out ("hero, proof,
  features, close") is not an arc. It is the stack confessing.
- `Dominant object:` one physical object from the product world,
  shown whole at scale, that carries one view (for example: the
  roast drum, the coffee bag, the machine). The object is named
  with its reason; "the product" without a named object is not a
  dominant object.
- `Wow moment:` one interaction or scroll moment the visitor
  remembers (for example: the roast curve draws itself as you
  scroll; the grind selector changes the bag in the hero; the
  price updates live from the roast schedule). It must be real
  and working. A decorative animation is not a moment, and a
  moment that does not work is a broken promise.
- `Thread:` the organising thread (curve, line, rail, spine) and
  the single element that carries it. A thread declared in
  DESIGN.md must be ONE continuous element (one SVG path, one
  persistent element). A thread that arrives as segments between
  sections is a diluted idea, and the stiffness audit flags it
  (`thread-segmented`). If the build has no thread, the line says
  so: `Thread: none. The dominant object carries the page.`

## What the composition must do

- **Break the stack.** At least one view must not be a
  full-width section in the stock order: an overlap, an offset,
  a section that starts mid-viewport, a view where the object
  breaks the grid. The recipes `hero-object`, `overlap-break`
  and `narrative-scroll` exist for exactly this; a plan that
  uses none of them is still a stack, however fresh its system.
- **One dominant element per view.** Exactly one element is
  clearly most important (the object, the headline, or the
  figure) and the rest defer. Two dominants cancel out; zero
  dominants is the flat page.
- **Density contrast at page level.** At least one dense view
  and one calm view; no two consecutive views at the same
  weight. A page where every section carries the same amount of
  stuff reads as a march, not a composition.
- **The thread stays whole.** See `Thread:` above. A segmented
  thread is the most common way a good organising idea dies in
  the build: each section gets its own little copy of the motif
  and the page loses the line that was supposed to hold it.
- **The wow moment is tested, not claimed.** The liveness
  check proves the interaction works on the rendered page
  (click it, scroll it, watch it change state). A moment in
  DESIGN.md that does not work in the render fails the gate
  the same way a missing action does.

## What it is not

- It is not a demand for chaos: one deliberate break per view,
  everything else disciplined, so the break reads as intent.
  Five breaks on one view is a mistake, not a composition.
- It is not a licence to break Operate surfaces: a dashboard,
  a checkout, or a tool keeps its grid and its five-second
  rule. Anti-stack is a Persuade discipline.
- It is not a skin: changing the system (Single-Hue Commit,
  Kinetic Type Hero) without changing the composition is the
  v1.6.0 mistake, repeated. The composition line in DESIGN.md
  must differ from the previous build in the same project
  family, alongside the skeleton-variety rule. A new build
  that repeats the previous arc, object and moment fails the
  plan, however clean its detector score.

## Gate hooks

- `design_gate.py`: the four record lines (arc, dominant
  object, wow moment, thread) are required in DESIGN.md. The
  identity record (product ritual, dominant object, not-copied
  line) is required beside them; see
  `references/anti-stiffness.md`.
- `stiffness_check.py`: five probes on the built HTML (
  `equal-cells`, `header-formula`, `uniform-weight`, `no-breakout`,
  `thread-segmented`) wired into the ship gate as step 7 (full gate
  only). Three or more findings fail the build; fix the composition,
  not the pixels.
- `skeleton_gate.py --check` and the skeleton-variety rule
  still apply: the composition must also differ from the
  previous build, not only from the template.
