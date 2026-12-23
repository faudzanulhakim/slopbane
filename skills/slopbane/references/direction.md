# Direction: deciding what it should look and read like

Design Read, three dials, visitor modes, concept-seed anti-convergence, PRODUCT.md and DESIGN.md, insight step, content ask-gate. This file is an original synthesis.

## The core problem

A filter alone leaves a void. Remove gradients, pills and buzzwords and the model fills the space with the safest average of its training data: flat white, thin grey borders, Inter, centered hero, three cards. That sterile default is also slop. Direction must be added on purpose, before any code.

## Step 1: Write the Design Read (one line, mandatory)

Before building, state:

`Reading this as: <surface kind> for <audience>, in a <visual language>, dial ENERGY <1-3> / RHYTHM <1-3> / MOTION <1-3>, mode <Persuade|Operate|Read|Experience>.`

- ENERGY answers how hard the design says hello. 1 is calm and institutional, 2 is confident product, 3 is bold and expressive.
- RHYTHM answers how much sections differ from each other. 1 is a uniform grid on purpose, 3 is asymmetric and mixed.
- MOTION answers how much movement and why. 1 is hover and focus only, 2 is transitions and scroll reveals, 3 is choreography.
- Mode names what visitor success looks like. Persuade: decide and act (landing, pricing). Operate: finish a task (dashboard, settings, tools). Read: understand (docs, articles). Experience: be inside the work (portfolio, gallery).

If the brief pins a look, honor it. A pinned brief beats every warning in this skill. Redirecting a clear brief toward your own taste is failure.

## Step 2: Find the insight (one line each)

- Who uses it, in what real scene (place, light, device, hurry or calm).
- What objects fill their day. Those objects become the imagery and icons.
- The one mechanism that makes this product different from the category.

Pick light or dark from the use scene, never from the category. A tool used at night in a warehouse and a tool used at noon in an office do not get the same theme by habit.

## Step 3: Anti-convergence round (when no direction exists)

Models converge on the category default. Break that before writing code:

1. Name the page this category always ships, and its predictable opposite. Both are the rut. Neither may be a candidate.
2. List seven concrete visual systems from the audience world: artifacts, places, rituals, publications, notation systems, identity programs, data graphics, interfaces they read daily. Each gets one line on why it resonates and one line on how it looks (ground, main colors, type voices, one signature). Span at least three different material answers (depth, edge, geometry, surface, type texture per `references/material-system.md`, which is vocabulary for describing references, never a menu to pick from). Near duplicates count once. Research shipped references on the internet before this list hardens into directions; a visual system with no shipped reference behind it is a guess.
3. Turn the strongest material into three to five complete directions, each derived from a shipped reference found in research. Each direction states: name, reference URL and the trait taken from it, palette (2 to 3 core colors plus 1 accent), type pairing with a reason, composition of the first viewport, signature detail, motion level, and honest risk. Author the directions as a JSON file (schema in `scripts/direction_cards.py`) with each direction built as a mini surface holding real product content; the tool validates provenance and skeleton distance, then renders the cards for the pick. Every direction also names its identity layer per `references/freshness.md`: signature data treatment, material decision with its reason, and motion signature. A card without all three is not a direction, it is a palette.
4. Present the directions. The user picks. If the user says just do it, pick one, say which and why in one line, and record the pick in the report.
5. Write the pick into DESIGN.md (visual system) and PRODUCT.md (audience, job, constraints, real content sources). Later work reads those files instead of re-deciding.

A direction the user pins whole, in their own words, skips the round. A reference product sets the craft bar, not the world. Never clone a popular product overall look unless the user explicitly asks.

Adapt the round to the project in front of you: seed `concept_seed.py` with the project name, audience and stack, read the existing tokens and fonts from `project_audit.py` as constraints, and draw palette and type candidates from the objects in the audience world recorded in PRODUCT.md. Reject any candidate that matches a stock font pairing or a familiar palette from `references/vibe-tells.md` before presenting it; those are templates now, however disciplined they look.

Recognize the surface kind first and research its category before the round (see `references/category-references.md`): name the surface (landing, dashboard, commerce, docs, tool) in the Design Read, collect 3 to 5 real references for Operate and Read surfaces, and record the extracted grammar (layout skeleton, density, status semantics, component anatomy) in DESIGN.md. For Operate surfaces the category grammar leads and the seed supplies surface language only; reject any direction that breaks the five-second rule. For Persuade surfaces anti-convergence still leads, with one category scan to prevent accidental clones.

Profile the project before the round with `scripts/project_profile.py` (surface kind, existing colors and fonts, mood keywords), deal the world with `concept_seed.py --surface <surface>` (add `--mix` to fuse form from one world with material from another, `--avoid-used` so consecutive projects do not converge, `--register-used` to record the pick), then generate color from the world with `scripts/palette.py` per `references/palette.md`: role-based colors, WCAG contrast pairs, familiar combos rejected, one job per color recorded in DESIGN.md. On Operate surfaces use `palette.py --category-first`: the category visual profile (theme, density, type class, panel types from `references/category-references.md`) outranks the world, which supplies only the accent hue and label style.

Section recipes are chosen, never dealt: on a starter project, read the Job + direction (the dials, the seed world, the signature move) and pick the recipe that serves that section's job, recording a one-line reason per section in the DESIGN.md `## Starter` plan. The taste-skill deal mechanism (an unseeded random draw, "deal, never choose") is rejected here on purpose: without a seed the choice cannot be reproduced, and without a measurement the variation cannot be proved. If two recipes fit one slot, the reason line decides — and the layout check + design_gate enforce the plan that was written.

Name one 2026 system at DIRECTION: the round names one system
from `references/modern-2026.md` in DESIGN.md next to the Design
Read, or records a one-line reason for not using one. A build
with no named system and no reason has not made a direction
decision.

## Skeleton variety (v1.6.0)

No two consecutive builds in the same project family may share
the same page plan + hero recipe + signature move combination.
The DESIGN.md Starter plan must record the previous build's
skeleton and the new build's deliberate difference in one line,
for example: `Skeleton: prev (a) + hero-split + Hard Offset ->
new (d) + hero-kinetic + Kinetic Headline. Hero recipe and move
changed, plan changed.` Design_gate and the layout check enforce
the plan as written: they check the recorded difference exists and
the built sections match the plan. They never auto-approve a
repeat. A new build that repeats the previous combination fails
the plan, however clean its detector score; fix the plan, not the
pixels.

## Anti-stack composition (v1.7.0)

A Persuade build is a composition, not a stack. See
`references/anti-stack.md`. DESIGN.md records four lines before
BUILD, and the gate enforces them:

- `Composition arc:` the narrative order in 3-5 beats (object →
  evidence → act, question → proof → offer). An arc that is just
  the stock order written out is not an arc.
- `Dominant object:` one physical object from the product world,
  shown whole at scale, named with its reason.
- `Wow moment:` one real, working interaction or scroll moment
  the visitor remembers.
- `Thread:` the organising thread and the single element that
  carries it, or `Thread: none` with the reason.

The composition must differ from the previous build in the same
project family, alongside the skeleton-variety rule: a new build
that repeats the previous arc, object and moment fails the plan,
however clean its detector score. On Operate and Read surfaces
this section does not apply. The five-second rule and the
category grammar lead there, and the DESIGN.md records one line
saying so instead of the four lines above.

## Token frontmatter and known gaps (v1.8.0)

Tokens live in the YAML frontmatter at the top of DESIGN.md, the
single source of truth the gate validates. See
`references/design-md-format.md` for the schema. The rules that
shape the direction round:

- Closed vocabulary per group (colors, typography, spacing,
  rounded). Role names only: accent, accent-2, warning. Hue names
  are not token names.
- Every token carries value + job. Typography family roles also
  carry substitute, with tracking or weight corrections noted in
  the job when the fallback needs them.
- Body prose references tokens as {colors.accent} instead of
  repeating hex values. References must resolve.
- A Known gaps section records one specific uncovered state,
  surface, or limit, or none with a recorded reason.

Operate and Read surfaces may record the exemption lines instead,
the same pattern as the composition record.

## Anti-stiffness record (v1.9.0)

See `references/anti-stiffness.md`. Three records join DESIGN.md
before BUILD, and the gate enforces them:

- Reference provenance: every reference URL is classed `shipped`
  (a live product; may anchor the visual system) or `concept` (a
  mockup or generated concept; feature ideas only). A concept
  recorded as the visual-system reference fails the gate.
- Identity record: `Product ritual:`, `Dominant object:`, and one
  `Not copied from reference:` line. The composition comes from
  the product ritual. References give the family of feel only.
- Taste profile: the owner's proven taste in one line, or a
  `Taste experiment:` declaration with explicit approval.

Builder briefs lock the feel, the dominant object or ritual, and
the prohibitions. Radius, density, and exact palette stay open in
the brief unless they are the product identity. A brief that locks
zero radius with flat blocks and packed density is a stiffness
warning and needs an explicit owner decision first.

## Clean modern record (v2.0.0)

See `references/clean-modern.md`. Two records join DESIGN.md before
BUILD, and the gate enforces them:

- States record: `Empty state:`, `Loading state:`, `Error state:`
  and `Success state:` lines for the primary surface, each naming
  what the user sees, or not applicable with a reason.
- Signature interaction: one named brand-driven interaction with
  its element and movement. A vague record fails, the same bar as
  signature decisions.

The direction round also names the editorial centroid beside the
washed and glow centroids: cream ground, serif display, terracotta
accent, eyebrow over every heading. Landing there without a product
reason is a direction failure.

## Presenting design choices at project start

When a project starts, the user picks the design direction from presented options, not from a single take-it-or-leave-it proposal. Present 2-3 directions (the assigned world plus challengers that survive the category grammar), each as a compact card:

- **Name + world** (one line: what physical world it borrows from)
- **Palette**: the 5-7 role hexes from palette.py as swatches or a hex list
- **Type**: the pairing and its one-line reason
- **Layout**: the shell and grid in one line (rail + topbar + 24-col, or single column, or split)
- **Signature mechanism**: the one thing only this direction does
- **Risk**: one honest line on what could go wrong

Mark one `(recommended)` with a reason of five words or fewer. The pick (or delegation) is recorded in the session. A direction that breaks category grammar on an Operate surface is not presented as an equal option; it is presented as rejected, with the reason.

## Step 4: Content ask-gate (never invent to fill a gap)

Trigger it when the user does not know what a section should hold or what to call it, or when you cannot infer the content from the product itself.

1. Ask for the user reference first: URL, screenshot, Figma link, or a few lines of text. Read it before recommending anything. The user reference beats any pattern library when they disagree.
2. With no reference, recommend from real design-system components (component.gallery is a free read-only source). Name the component in English, explain it in the user language, give one or two alternatives.
3. Always offer choose your own and write it yourself (cap 3,000 characters per section).
4. After the pick, collect the real content for it: real features, real prices, real names, real data. Known content is built, not asked about.

Never invent statistics, testimonials, customers, prices, capabilities or proof. A stand-in is labeled as a stand-in in the report and in code (`data-assumed` or an honest placeholder such as `[REAL DATA]`), never disguised as final.

## Step 5: Liveliness levers (positive requirements)

Removing slop is the floor. Add these deliberately:

- One focal point per screen. Exactly one element is clearly most important, the rest defer.
- Hierarchical contrast on purpose: size, weight and color steps you can name.
- Whitespace as structure: more space above a heading than below it, tight groups, generous separation.
- One deliberate accent, used sparingly at the key moment. Zero accents is sterile, an accent everywhere is slop.
- One identity motif: a pattern, gesture or typographic voice specific to this product, repeated.
- Pictures carry the character, chrome stays quiet: navigation, buttons and cards use calm neutrals and one accent, custom imagery gets the color and attention.
- Theme the browser surfaces nobody draws: text selection, caret, scrollbar, focus ring, underline offset, tabular numerals. Cheapest signal that a page was built rather than assembled.

## Conflict protocol

When DESIGN.md, a brand guide or a user writing sample asks for a named slop pattern, do not silently follow it and do not silently override it. Name the element, name the rule, ask keep or drop, record the answer in one line. A bold palette or unusual typeface is identity, not slop, and never needs this question.
