# Lite mode: same bar, small context

Use lite when token budget matters. Lite cuts reading and reporting, never
the quality bar. If a rule below conflicts with a fuller reference, the
stricter rule wins.

## Budgets (hard)

- Read this file only. Do not load the full SKILL.md body or the reference
  library. At most 2 references total, only when a named problem needs one.
- Research: exactly 3 shipped references, 3 hosts, one search round.
  Record per reference: URL, composition, imagery, interaction, content.
  No second research round unless all 3 are unusable.
- One screenshot pass: desktop hero + full page, mobile hero. Judge once,
  fix once. A second pass only if the first shows a broken layout.
- Gate once: design_gate + stiffness_check + detector on changed files.
  Re-run only the failing check after a fix, never the whole suite.
- No full selftest in lite. Targeted probe for the changed rule only.
- Script output: pipe through `scripts/lite_summary.py` (head/tail/counts)
  or grep the verdict line. Never paste full logs into context or chat.
- Report: max 12 lines. Verdict, evidence numbers, limits, next choice.
  No process narration, no repeated findings.

## Pipeline (compressed)

1. Research 3 shipped references. Synthesis matrix: taken / developed /
   refused per reference. Upgrade thesis: what the combination does
   better than each reference alone. Average or clone fails.
2. Physical structure: one place, object, or transaction ritual is the
   layout, continuous through the whole scroll. Hero-only physicality
   with template sections below fails.
3. Real evidence assets: at least 2 real photos or screenshots, named
   file and source, credit where licensed. No fake CSS gauge, chart,
   graph, or mockup standing in for evidence.
4. Section rhythm: at least 3 different shapes or densities. Repeated
   eyebrow + heading + paragraph + card grid fails.
5. Clean elegant finish: tidy one container, one spacing scale, soft
   buttons with varied radius and spring press, native scroll on phone,
   no heavy blur or parallax stack.
6. Palette from place and material, never product category. No all-green,
   corporate blue, navy-teal-amber glow, cream-coral, or poster-pop
   default. Rotate hue family between builds.
7. Build once, screenshot once, fix the named stiff points once.
   Owner eye outranks every score. If still template, rebuild structure;
   do not polish, recolor, or add controls.
8. Gate once, report in 12 lines, stop. Commit, push, release, and
   install sync are separate decisions, never bundled.
9. Stack is the project's existing stack, never an assumed
   React/Next/Tailwind default. Tokens are CSS custom properties;
   components are state/keyboard contracts implemented in the
   stack's idiom. New surface with no stack named: smallest thing
   that carries it, plain HTML/CSS/JS until a requirement proves
   otherwise. Full matrix: `references/universal-stack.md`.
10. Interaction budget: at most one signature pointer effect
    (magnetic, spotlight, tilt, or custom cursor) per surface,
    named with its job. Hover/focus/press feedback on every
    control, dropdowns keyboard-complete, scroll reveal never
    hides no-JS content, sticky header and back-to-top quiet,
    smooth anchor scroll only with reduced-motion respected.
    Transform/opacity only, one rAF driver, coarse pointers and
    reduced motion get the complete interface without effects.
    Recipes: `references/interaction-effects.md`.
11. Commerce budget: at most one signature commerce pattern
    (liquid glass price box, shimmer button, fly to cart, or
    promo marquee) per page, named with its job. Glass only on
    one surface over a real photo with measured contrast,
    shimmer on hover/focus only, marquee one slow line with a
    real promo, paused on hover and static under reduced
    motion. Hover swap desktop fine-pointer only with a real
    detail photo, quick view a native dialog with focus trap
    and Escape, sticky add to cart never covering content or
    the safe area, fly to cart confirming a real add with the
    count announced aria-live. Recipes:
    `references/commerce-patterns.md`.
12. 3D budget: one Three.js scene per page with a named job
    (product viewer, spatial data, one physical hero object);
    decorative particles, globes, and blobs refused. Lazy
    load, pixelRatio capped at 2, pause offscreen and on
    hidden tab, dispose on teardown, orbit limits set, scroll
    never trapped, information in the DOM not the canvas,
    poster fallback for no-WebGL and reduced motion. React
    Three Fiber only on existing React stacks. Recipes:
    `references/threejs-3d.md`.
13. Chart budget: Recharts only on React stacks, equivalent
    library elsewhere. Chart type chosen by the question,
    one dominant chart, metrics one compact line, no KPI
    card grid. Real data with source and time range, honest
    axes and units, one accent plus status colors from
    tokens in dark and light, fixed-height responsive
    container, loading/empty/error states, data table beside
    every chart, animation off under reduced motion.
    Recipes: `references/dashboard-charts.md`.
14. Critique loop before calling UI done: screenshot desktop
    + mobile, written findings, fix, re-screenshot, 2 rounds
    max, then owner verdict. Dashboards/tools also run
    `scripts/rendered_probe.mjs` (box density, WARN only,
    raw numbers reported). `references/visual-critique-loop.md`.
15. States: every interactive component designs loading,
    empty, error, hover, focus-visible, active, disabled,
    success, selected, or marks the cell not applicable.
    Matrix: `references/component-states.md`.
16. Scale: type ratio 1.2 on 16px, spacing 4px base / 8px
    rhythm; sizes and gaps from tokens only, never invented
    per component. `references/type-spacing-scale.md`.
17. Motion numbers: hover/press 80-120ms, menu/tooltip
    120-180ms, dialog/drawer 180-260ms, reveal 300-500ms,
    signature max 800ms, one per page; max 3 simultaneous
    per viewport, no decorative loops, transform/opacity
    only, reduced motion off. `references/motion-budget.md`.
18. Before release: fresh-account test and reference
    dataset rules in `references/fresh-account-test.md`
    and `references/reference-dataset.md`.

## Escalate to full mode when

- The surface is a dashboard or dense tool needing the full reference set.
- The gate fails twice on the same rule.
- The user asks for audit depth, release, or selftest.
Say so in one line and switch; do not silently expand the budget.
