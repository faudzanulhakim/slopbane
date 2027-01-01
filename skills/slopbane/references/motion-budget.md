# Motion budget: numbers first, signature last

Motion is a budget, not a garnish. Every animation on a page
spends from the same account: the reader's attention and the
frame budget. This file fixes the numbers so a builder never
invents a duration mid-component. Choreography per surface
lives in `references/motion-playbooks.md`; pointer recipes live
in `references/interaction-effects.md`; transaction patterns
live in `references/commerce-patterns.md`. This file is the
ceiling all three spend under.

## Anti-slop budget (hard)

- One signature motion per page. The signature is the one
  movement a visitor could describe afterwards: a hero object
  settling into place, a cart flight, a section reveal with a
  shape of its own. Name it and its job in DESIGN.md. "Feels
  alive" is not a job. No job, no signature.
- The signature budget is shared, never stacked. A signature
  pointer effect from `references/interaction-effects.md` or a
  signature commerce pattern from
  `references/commerce-patterns.md` spends this budget too.
  Magnetic button plus fly to cart plus a choreographed hero
  reveal is three signatures wearing one label. Pick one; the
  rest go quiet or go away.
- Everything that is not the signature is infrastructure:
  hover, press, focus, open, close, state change. Infrastructure
  motion is fast, predictable, and identical in feel across the
  page. It confirms an action; it never performs.
- No decorative loop runs forever. A pulsing badge, a floating
  card, a shimmering button on a timer, a gradient drifting
  behind text: each one taxes attention for the whole visit and
  says nothing after the first second. The one exception is a
  live status indicator (recording, connected, alerting) where
  the loop itself is the information, and even there it stops
  when the status stops.
- Animate `transform` and `opacity` only. No width, height,
  top, left, margin, padding, or box-shadow animation. Layout
  properties force reflow per frame; shadow animation forces
  repaint. Both read as jank on mid-range hardware, and jank
  reads as generated.
- `prefers-reduced-motion: reduce` turns off everything
  non-essential: reveals, flights, loops, parallax, smooth
  scrolling, the signature itself. What remains is instant
  state change with the same information: the dialog still
  opens, the count still updates and is announced, focus still
  lands where it should. Reduced motion is a complete
  interface, not a degraded one.
- Motion pauses offscreen and on a hidden tab. Scroll reveals
  fire once when their element enters, never re-arm on scroll
  up. Canvas, marquee, and rAF drivers stop under
  `IntersectionObserver` exit and `visibilitychange` hidden,
  and resume only if their job is still live.

## Durations (pick from the table, not from taste)

| Kind | Duration | Notes |
|---|---|---|
| Hover, press, focus feedback | 80-120ms | The control answers the pointer; slower feels broken, instant feels dead |
| Dropdown, tooltip, popover, menu | 120-180ms | Small surface, short travel; exits at the fast end |
| Dialog, drawer, sheet | 180-260ms | Larger surface, backdrop fades inside the same window |
| Page or section reveal | 300-500ms | Entrance choreography only; content is readable before it finishes |
| Signature motion | up to 800ms | One per page; longer than 800ms is a scene, not a signature |

Rules around the table:

- Exits run faster than entrances, roughly two thirds of the
  entrance duration. Leaving should feel decisive; a dialog
  that drifts away makes the next action wait.
- A duration outside its row needs a recorded reason in
  DESIGN.md, naming the element and why the row failed it.
  "Looked better at 450ms" on a dropdown is not a reason.
- Nothing interactive waits for an animation to finish before
  accepting input. The buy button, the close button, and the
  next field work mid-flight; animation is never a lock.
- Loading motion is exempt from the table but not from honesty:
  a spinner or skeleton appears only while real work runs, and
  disappears the moment data lands. A minimum display time
  added to make loading "feel considered" is invented delay.

## Easing (pick by direction, never by habit)

- Entering elements ease out: fast start, gentle settle. The
  element arrives early and the last pixels are quiet.
- Leaving elements ease in: slow start, fast exit. The element
  commits to going and does not linger.
- Moving between two on-screen states (tab indicator, toggle,
  reorder) eases in-out: neither end snaps.
- State feedback on the same element (hover shade, press
  scale) uses a plain ease-out at the short end of its row.
- Linear is for progress only: a determinate progress bar, a
  scrubber, a marquee at constant speed. Linear on an entrance
  reads as a machine sliding a panel, because it is.
- No bounce, elastic, or overshoot easing by default. Overshoot
  is a playful register; it belongs only where the product
  voice is playful on purpose, recorded in DESIGN.md, and
  never on dashboards, tools, checkout, or error paths. A
  bouncing dialog on a billing page is a costume.
- One easing family per page. Mixing three curves for the same
  kind of movement makes identical actions feel like different
  products. The tokens below carry the family; components
  reference tokens, never raw curves.

## Simultaneity and stagger

- At most 3 animations run at once in one viewport, counting
  the signature. A hero reveal, a pulsing badge, and a marquee
  already spend the whole account; the cards below wait for
  scroll like everyone else.
- Stagger is capped: at most 6 children, 30-50ms apart, total
  stagger span under 300ms. Staggering twenty cards means the
  last card arrives a second after the reader did, and the
  grid reads as a slot machine. Past 6 children the group
  fades as one block or not at all.
- Stagger order follows reading order. Random or center-out
  staggers on a data grid fight the eye that is scanning it.
- Reveal-on-scroll fires per section, not per element. One
  section, one entrance. Per-paragraph fade-ups down a whole
  page are the single most copied generated motion pattern;
  refusing it costs nothing.
- Hover motion never triggers layout motion elsewhere. A card
  that grows and pushes its siblings is a layout shift wearing
  a transition.

## Loops, ambient motion, and status

- Decorative infinite loops are refused: floating, pulsing,
  drifting, breathing, shimmering on a timer. If it moves
  forever and carries no information, it is deleted, not
  slowed down.
- Live status is the exception, with limits: one indicator per
  status, opacity or a small scale pulse only, pauses when
  the tab is hidden, stops the moment the status clears, and
  never pulses under reduced motion (a static dot plus text
  carries the same fact).
- Alerts pulse at most twice, then hold static. An alert that
  pulses forever trains the reader to ignore it.
- Marquee is a commerce signature, not ambient filler: one
  line, real content, paused on hover and focus, static under
  reduced motion (see `references/commerce-patterns.md`).

## Performance discipline

- `transform` and `opacity` only, as above. `will-change` is
  applied to the signature element and removed after it
  settles; blanket `will-change` on a grid is memory spent to
  look fast.
- One `requestAnimationFrame` driver per page for pointer,
  flight, and scroll-linked work. Listeners passive where
  possible, removed on teardown, observers disconnected,
  clones cleaned up after use.
- Scroll-linked motion uses scroll-driven animations or one
  rAF-throttled reader, never a scroll listener per component.
  Native scroll stays native; smoothed scroll is a recorded
  Persuade-surface decision with its own budget (see
  `references/motion-scroll.md`).
- Measure before claiming smooth: the motion QA pass runs
  under CPU throttling, and a signature that drops frames on a
  mid-range phone gets shortened or cut, not defended.

## Tokens (copy, then rename values only with a recorded reason)

```css
:root {
  --motion-feedback: 100ms;
  --motion-menu: 150ms;
  --motion-dialog: 220ms;
  --motion-reveal: 400ms;
  --motion-signature: 700ms;
  --ease-enter: cubic-bezier(.16, 1, .3, 1);
  --ease-exit: cubic-bezier(.5, 0, .75, 0);
  --ease-move: cubic-bezier(.65, 0, .35, 1);
  --ease-feedback: cubic-bezier(.25, 1, .5, 1);
}
@media (prefers-reduced-motion: reduce) {
  :root {
    --motion-feedback: 0ms;
    --motion-menu: 0ms;
    --motion-dialog: 0ms;
    --motion-reveal: 0ms;
    --motion-signature: 0ms;
  }
}
```

Components reference the token for their kind. A raw duration
or curve inside a component is a finding: it means the budget
was bypassed at the exact point it exists to govern. In a
framework stack the same tokens live wherever that stack keeps
design tokens (see `references/universal-stack.md`); the
numbers do not change with the framework.

## Verification (before calling motion done)

- Every duration and curve on the page traces to a token; grep
  for raw `ms`, `s`, and `cubic-bezier` outside the token
  block and justify each hit in writing.
- Count simultaneous animations in the first viewport: 3 or
  fewer, signature included, stagger inside its cap.
- Reduced motion emulated: no reveal, loop, flight, or smooth
  scroll remains; every state change still completes and
  announces.
- Tab hidden and element scrolled away: drivers pause; scroll
  back does not replay entrances.
- The signature is named in DESIGN.md with its job, and no
  second signature from the interaction or commerce budget is
  running beside it.
- Keyboard and touch paths complete every action the motion
  decorates, at the same speed, with visible focus throughout.

A page inside this budget can still read as generated; motion
discipline removes one family of tells, it does not settle the
verdict. The owner's eye on the render settles it (see
`references/visual-critique-loop.md`).
