# Motion scroll: smooth scroll doctrine

Scroll feel is a material decision. It gets recorded in DESIGN.md
with a reason, the same as a color. Native scroll is the default.
Smooth scroll has to earn its place on the surface.

The reference implementation is Lenis by Darkroom Engineering
(lenis.dev, MIT). It runs on top of native scroll, so sticky
positioning keeps working. Anchor links keep working. Find in
page keeps working. It smooths wheel input and exposes one scroll
value per frame that other animation can read.

## When smooth scroll earns its place

Persuade surfaces. A landing page whose sections arrive as a
sequence can carry a smoothed scroll. The smoothing binds the
sequence into one gesture instead of a series of jumps.

Scroll driven work. Parallax layers need a stable scroll value
every frame. A WebGL scene synced to scroll needs the same.
GSAP ScrollTrigger timelines scrub cleaner against a smoothed
value than against raw wheel steps.

One hero motion per screen still applies. Smooth scroll is the
stage, not the performance. If the page already has a signature
interaction, the scroll feel supports it quietly.

## When native scroll is correct

Operate surfaces. Dashboards answer to scanning speed. Smoothing
adds lag between the wheel and the data, and lag on a tool reads
as slowness, not polish.

Dense tools. Data tables, log views, admin lists. The user is
hunting a row. Native scroll stops where the hand stops.

Short pages. A page that barely scrolls gains nothing. The
library weight is small, but the behavior change is not free.

## The recipe

Import the stylesheet. Always. Skipping `lenis/dist/lenis.css`
is the most common cause of broken behavior. The sheet sets the
height rules and the overscroll containment the library expects.

```js
import Lenis from 'lenis'
import 'lenis/dist/lenis.css'

const lenis = new Lenis({ autoRaf: true })
```

One frame driver only. Pick exactly one: `autoRaf: true`, your
own requestAnimationFrame loop calling `lenis.raf(time)`, or the
GSAP ticker. Two drivers advance the scroll twice per frame. The
result jumps, and the jump gets blamed on the library.

With GSAP on the page, GSAP drives:

```js
const lenis = new Lenis()
lenis.on('scroll', ScrollTrigger.update)
gsap.ticker.add((time) => {
  lenis.raf(time * 1000)
})
gsap.ticker.lagSmoothing(0)
```

The lag smoothing line matters. Without it GSAP tries to catch
up after a long frame and the scrub stutters.

## Feel ranges

Lerp is the feel knob. It sets how fast the page catches up to
the wheel. Default is 0.1.

Calm surfaces sit at 0.08 to 0.1. The page glides and settles.
This is the landing page range.

Snappy surfaces sit at 0.12 to 0.15. The catch up is quicker.
Use it when the page is long or the content is reference like.

Below 0.06 the page floats. The hand stops and the page keeps
drifting. That drift is the scroll hijack feeling users complain
about. It fails the quiet motion test in clean-modern.md.

Duration and easing only apply when lerp is unset. Pick one
model. Mixing both in a config means one of them is dead code.

## Touch stays native

`syncTouch` stays off by default. Phones already have momentum
scroll tuned by the platform. Smoothing touch input fights that
tuning and the page feels like it is dragging through syrup.

Turn it on only when a scroll driven scene must behave the same
under a finger as under a wheel. Record that reason in DESIGN.md.

## Anchors and sticky nav

Anchor jumps go through `lenis.scrollTo(target, options)`. The
`offset` option works like scroll padding. Set it to the sticky
nav height so section titles land below the bar, not under it.

The `anchors: true` option wires plain anchor links for you.
Pass it an options object when the offset needs a value.

## Modals and nested scroll

A modal over a smoothed page needs `data-lenis-prevent` on the
scrollable element inside it. Without it the wheel keeps moving
the page behind the dialog.

The `allowNestedScroll` option detects nested scrollers for you.
It checks the DOM tree on scroll events, so it can cost frames
on heavy pages. The attribute is the cheaper tool. Reach for the
option only when nested regions are generated and unmarked.

Stop the instance while a modal is open when the page behind
must not move at all. `lenis.stop()` and `lenis.start()` are the
pair. Restarting is the step people forget.

## Reduced motion is mandatory

Lenis honors `prefers-reduced-motion` by default. Smoothing
turns off. Programmatic scrolls jump straight to the target.
Keep that behavior. Never override it for effect.

Scroll driven reveals follow the same rule. Under reduced
motion they become fades or they appear. The content never
waits on a scroll position to exist.

## Limitations to record

CSS scroll snap does not combine with Lenis. The snap package
(`lenis/snap`) is the supported route when sections must align.

Safari caps the frame rate below the display rate on some
hardware. A scrub tuned on a 120Hz screen can feel steppy there.
Check the feel on that hardware before shipping.

Wheel events over an iframe do not reach the page. Embedded
frames keep their own scroll. Design around it instead of
fighting it.

## Anti patterns

Scroll hijack. The page moves at a speed the hand did not ask
for. Low lerp values cause it. So does forcing syncTouch.

Floaty lag. The content trails the wheel by a visible beat.
Elegance is not delay. Raise the lerp or drop the library.

Double driver. autoRaf plus a ticker call. The scroll advances
twice per frame and every scrub downstream inherits the jitter.

Smooth on a dashboard. The one place lag is never forgiven.
Operate surfaces keep native scroll.

Reveal everything plus smooth. Every section fading up while
the scroll glides is wallpaper in motion. The entrance belongs
to the one element that benefits. The rest is already there.

## Signature interaction record

When scroll feel is part of the signature, DESIGN.md names it
with numbers. A vague record fails the design gate.

```md
Signature interaction: smoothed scroll at lerp 0.09 drives the
hero cover parallax. The cover image translates at 0.85 of
scroll speed while the headline holds. Reduced motion removes
both the smoothing and the parallax.
```

The record names the element. It names the movement. It names
the lerp value and the reduced motion behavior. That is a
decision another builder can reproduce.

## Performance budget (field lesson 2026-12-25)

Heavy scroll is a defect the owner feels before any visual merit.
Native scroll is the default. Phone scroll stays native always.
Smoothed scroll is a desktop Persuade exception only. No backdrop
blur over large areas. One parallax layer maximum, transform only.
No scroll listener doing layout reads per frame. Lazy load images
below the hero. Reveal once, transform and opacity only. When
scroll feels heavy, remove smoothing first, then blur, then
parallax. Polish never outranks scroll weight.
