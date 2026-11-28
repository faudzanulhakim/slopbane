# Motion playbooks: choreography by surface job

motion_audit.py checks motion after the fact. This file decides it
before: every animation answers "what changed, and where did it go?"
Motion that answers neither is decoration, and decoration is where AI
slop hides (bounce everywhere, fade on everything, 300ms linear).

Emit recipes with `scripts/motion_recipes.py` instead of improvising
keyframes per project.

## The canon

Easing (pick by job, never by habit):
- **Entrances** (element arrives): `cubic-bezier(.16,1,.3,1)` out-expo. Fast start, long settle.
- **General state change**: `cubic-bezier(.25,1,.5,1)` out-quart.
- **Moves between two states** (tab indicator, layout shift): `cubic-bezier(.65,0,.35,1)` in-out.
- **Playful pop** (consumer surfaces only, never dashboards/tools): `cubic-bezier(.34,1.56,.64,1)`.
- **Linear**: only for continuous loops (marquee, shimmer, progress). Linear on an entrance reads as a robot.

Duration scale: 120ms micro (press, hover), 200ms small (chip, tooltip),
320ms panel (drawer, modal, card entrance), 500ms page-level. Anything
over 600ms must be a loop or a chart draw. Exits run ~30% faster than
entrances (200ms in -> 140ms out): leaving should feel decisive.

Distance: entrances move 6-12px, not 40px. Big travel + fade on every
section is the generated-site tell. One signature move per page, the
rest quiet.

## Per surface

**Commerce**: product image hover = scale 1.03 over 200ms out-quart
(no shadow bloom). Cart drawer = drawer-in 320ms + backdrop fade 200ms.
Add-to-cart = pop on the button, then the cart count ticks. Price
filter changes = fade-up stagger 40ms steps, max 6 children staggered.

**Dashboard / monitoring**: numbers tick (color flash 600ms), never
count-up tween on live data (it lies about the value mid-flight).
Charts draw once on load (chart-draw 900ms), then update without
re-animation. New log rows fade in 120ms; no slide. Alerts pulse
opacity only, max 2 pulses, then static. No spring easing anywhere.

**Landing / marketing**: one orchestrated hero entrance (stagger,
40-60ms steps), scroll reveals limited to 2-3 moments, marquee for
logo strips at 28s linear. Parallax only if the brand earns it;
default no.

**Tools / forms**: focus rings transition 120ms. Validation errors
shake once (translateX keyframes 3 steps, 180ms total) or nothing -
never a looping shake. Success = check draw or pop, not confetti.

**Docs**: almost none. Anchor scroll smooth, code-copy button pop.
Motion in docs is friction.

## Hard rules

- `prefers-reduced-motion` guard ships with every recipe (the emitter
  adds it). No guard = gate failure.
- Animate `transform` and `opacity` only. Animating width/height/top
  causes layout jank; motion_audit flags it.
- Infinite animations: marquee, shimmer, live-dot pulse. Nothing else
  loops. A looping gradient on a hero is a centroid marker.
- Stagger cap: 6 children, 40ms steps. Staggering 20 cards reads as
  a slot machine.
- If removing the animation loses no information, remove it.
