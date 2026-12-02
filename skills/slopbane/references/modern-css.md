# Modern CSS baseline: build with the platform, not around it

Generated UI reaches for JavaScript and legacy CSS habits because the
training corpus predates the platform. The 2026 baseline below is
supported in every evergreen browser. Using it is not decoration: each
item replaces a fragile pattern the detector flags, and each one makes
the surface harder to mistake for a template because the behavior is
native, not simulated.

## Layout

- **Container queries over viewport queries for components.** A card
  that adapts to its container (`@container (min-width: 420px)`) works
  in a sidebar, a grid cell, or a modal without new breakpoints.
  Viewport media queries remain for page-level structure only.
- **Subgrid for card anatomy.** `grid-template-rows: subgrid` makes
  heading, body and CTA tracks are shared across a row, so card
  content aligns by construction. Ragged heading baselines and CTA
  bottoms (tidiness_check measures both) are a subgrid-shaped problem.
- **Logical properties.** `margin-inline`, `padding-block`,
  `inset-inline-start` instead of left/right pairs. Direction-agnostic
  by default; physical properties only when the design is truly
  physical (a shadow offset, a border on one named side).
- **No float columns.** Floats wrap text around media; layout belongs
  to grid and flex. The detector flags float-plus-percentage-width
  blocks (`float-layout`).

## Cascade and tokens

- **`@layer` for cascade order.** Declare the layer order once
  (`@layer reset, tokens, base, components, utilities;`) and stop
  fighting specificity with `!important`. Unlayered styles beat
  layered ones; that is a tool, not a surprise, once named.
- **`@scope` for component boundaries.** Scope component styles to
  their subtree instead of inventing ever-longer class names.
- **oklch + color-mix tokens.** Define palette tokens in oklch;
  derive states with `color-mix(in oklch, var(--accent) 85%, black)`
  instead of hand-picking a second hex that drifts from the brand
  hue. `light-dark()` carries the dark-mode pair in one token.
- **`@property` for animatable custom properties.** Register typed
  properties (`syntax: "<length>"`) so gradients and angles
  in variables actually interpolate instead of snapping.

## Motion

- **Scroll-driven animations instead of scroll listeners.**
  `animation-timeline: scroll()` and `view()` run on the compositor.
  A `scroll` event listener mutating styles (`scroll-listener`) is
  main-thread work on every scroll tick; IntersectionObserver covers
  the state-change cases.
- **`@starting-style` for entry animation.** Animate elements from
  their first painted state (dialogs, popovers, inserted cards)
  without a JavaScript class-flip dance.
- **View transitions for state changes.** `document.startViewTransition`
  for route and list changes that would otherwise snap or need a
  hand-rolled FLIP.
- **Animate transform and opacity only.** Transitions on width,
  height, top, left, margin, or padding force layout per frame
  (`layout-transition`). If a size must change, transform a wrapper
  or accept the snap.
- **Pointer input goes through rAF.** A `pointermove` handler that
  writes styles directly (`pointer-no-raf`) thrashes layout; batch
  writes into `requestAnimationFrame`, or use CSS where the platform
  already tracks the pointer.

## Controls and states

- **Anchor positioning + popover.** Menus and dialogs use
  the native `popover` attribute and `anchor()` positioning instead
  of hand-rolled absolute placement with magic z-indexes.
- **Every control has eight states.** Default, hover, focus-visible,
  active, disabled, plus loading and error states where the
  control does work. The detector checks the static floor
  (`no-hover-feedback`, `no-focus-visible`, `no-disabled-state`);
  the liveness audit clicks disclosure triggers and tabs through the
  page to prove the states are real, not declared.
- **Focus rings appear instantly.** Never transition the property
  that draws the focus ring; a ring that fades in is invisible for
  the first frames of keyboard navigation.
- **Text measure and wrapping.** `text-wrap: balance` on headings,
  `text-wrap: pretty` on body copy, measure capped near 65-75ch
  (`line-length` flags wider). Tracking belongs to labels, never to
  paragraphs (`wide-tracking-body`); caps belong to short labels,
  never to body text (`all-caps-body`).

## Verification

- Motion is measured, not assumed: `motion_qa.mjs` scrolls the page
  under 4x CPU throttling and reports long tasks, frame rate,
  console errors, and sound that starts without a gesture.
- The render must keep the spec: `promise_check.py` measures the
  screenshot's lightness and dominant surface against the DESIGN.md
  ground and accent tokens. A spec that promises dark and ships
  light is drift, whatever the token audit says.
