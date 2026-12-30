# Interaction effects: ten recipes, one budget

Pointer effects are seasoning, not structure. Each recipe below is
framework-agnostic: semantic HTML, CSS custom properties for tokens,
and vanilla JS only where the platform cannot do it alone. Translate
the same contract into React, Vue, Svelte, Angular, Blade, Django
templates, Go templates, Rails, Razor, Thymeleaf, or a static page
without changing the behavior (see `references/universal-stack.md`).

## Anti-slop budget (hard)

- One signature pointer effect per surface. Magnetic, spotlight,
  tilt, and custom cursor are signatures; pick at most one.
- Scroll reveal, sticky header, hover feedback, dropdown, smooth
  scrolling, and back-to-top are infrastructure. They stay quiet.
- Never stack magnetic + tilt + spotlight + custom cursor on one
  page. That stack is a demo reel, not a product.
- Every effect names its job in DESIGN.md: what the user gains.
  "Feels premium" is not a job. No job, no effect.
- Pointer effects are desktop garnish. Touch, keyboard, and
  reduced-motion users get the complete interface without them.
- Animate `transform` and `opacity` only. No width, height, top,
  left, margin, or box-shadow animation in pointer handlers.
- One `requestAnimationFrame` driver per page for pointer work.
  Listeners are passive where possible, removed on teardown, and
  pointer math is batched into the frame, never per-event layout.
- Gate every pointer effect behind
  `@media (hover: hover) and (pointer: fine)` in CSS and the same
  check in JS. Coarse pointers never pay for hover code.
- `prefers-reduced-motion: reduce` disables magnetic pull, tilt,
  spotlight tracking, reveal travel, smooth scrolling, and cursor
  lag. State changes become instant, content stays visible.

Shared guard used by the JS recipes:

```js
const fine = matchMedia('(hover: hover) and (pointer: fine)');
const calm = matchMedia('(prefers-reduced-motion: reduce)');
const motionOK = () => fine.matches && !calm.matches;
```

## 1. Magnetic button

Use: one primary call to action on a Persuade surface, where the
pull reinforces the single next step. Reject: toolbars, tables,
forms, destructive actions, more than one magnetic element per
view, any Operate surface. The button must remain a real
`<button>` or `<a>`; magnetism never moves the focus ring away
from the element keyboard users see.

Safe parameters: pull strength 0.25-0.35 of pointer offset, max
translation 6-10px, return spring 180-260ms, inner label moves
at half strength. The hit area never shrinks.

```css
.magnetic { transition: transform .22s cubic-bezier(.2,.8,.2,1); }
.magnetic > span { display: inline-block; transition: transform .22s; }
@media (prefers-reduced-motion: reduce) {
  .magnetic, .magnetic > span { transition: none; }
}
```

```js
document.querySelectorAll('[data-magnetic]').forEach((el) => {
  const label = el.firstElementChild;
  let frame = 0;
  el.addEventListener('pointermove', (e) => {
    if (!motionOK()) return;
    const r = el.getBoundingClientRect();
    const x = (e.clientX - r.left - r.width / 2) * 0.3;
    const y = (e.clientY - r.top - r.height / 2) * 0.3;
    cancelAnimationFrame(frame);
    frame = requestAnimationFrame(() => {
      el.style.transform = `translate(${x}px, ${y}px)`;
      if (label) label.style.transform = `translate(${x / 2}px, ${y / 2}px)`;
    });
  });
  el.addEventListener('pointerleave', () => {
    cancelAnimationFrame(frame);
    el.style.transform = '';
    if (label) label.style.transform = '';
  });
});
```

Cleanup in component frameworks: remove both listeners and cancel
the frame on unmount. Focus-visible styling is untouched.

## 2. Spotlight card

Use: a small set of feature or pricing surfaces where light helps
scan one card at a time. Reject: dense dashboards, long lists,
cards that are already separated boxes everywhere (fix the layout
first), text-heavy reading surfaces. The spotlight is a radial
highlight under the content, never a glow border on every card.

Safe parameters: radius 240-420px, highlight alpha 0.06-0.12 of
the accent or ink, fade in/out 160-240ms, no scale, no shadow
animation. Text contrast is measured with the highlight on.

```css
.spotlight { position: relative; overflow: hidden; }
.spotlight::before {
  content: ""; position: absolute; inset: 0; pointer-events: none;
  background: radial-gradient(320px circle at var(--mx, 50%) var(--my, 50%),
    color-mix(in oklch, var(--accent) 10%, transparent), transparent 65%);
  opacity: 0; transition: opacity .2s;
}
.spotlight:hover::before, .spotlight:focus-within::before { opacity: 1; }
```

```js
document.querySelectorAll('[data-spotlight]').forEach((el) => {
  el.addEventListener('pointermove', (e) => {
    if (!motionOK()) return;
    const r = el.getBoundingClientRect();
    el.style.setProperty('--mx', `${e.clientX - r.left}px`);
    el.style.setProperty('--my', `${e.clientY - r.top}px`);
  }, { passive: true });
});
```

Keyboard users get the same highlight through `:focus-within`.
Touch users simply never see it; nothing depends on it.

## 3. Tilt card

Use: one hero object, product shot, or cover where depth is the
signature. Reject: grids of tilting cards, data cards, anything
with small text or controls inside, checkout and settings. Tilt
plus magnetic on the same element is forbidden.

Safe parameters: max rotation 4-7deg, perspective 800-1200px,
scale at most 1.02, return 240-320ms. Inner glare, if any, is
one soft layer at alpha under 0.08.

```css
.tilt { transform-style: preserve-3d; transition: transform .28s; }
@media (prefers-reduced-motion: reduce) { .tilt { transition: none; } }
```

```js
document.querySelectorAll('[data-tilt]').forEach((el) => {
  let frame = 0;
  el.addEventListener('pointermove', (e) => {
    if (!motionOK()) return;
    const r = el.getBoundingClientRect();
    const px = (e.clientX - r.left) / r.width - 0.5;
    const py = (e.clientY - r.top) / r.height - 0.5;
    cancelAnimationFrame(frame);
    frame = requestAnimationFrame(() => {
      el.style.transform =
        `perspective(1000px) rotateX(${(-py * 6).toFixed(2)}deg)` +
        ` rotateY(${(px * 6).toFixed(2)}deg)`;
    });
  });
  el.addEventListener('pointerleave', () => {
    cancelAnimationFrame(frame);
    el.style.transform = '';
  });
});
```

Links inside a tilting card stay clickable at every angle; if the
rotation makes targets hard to hit, the effect is too strong.

## 4. Scroll reveal

Use: long Persuade pages where sections arrive as a sequence.
Reject: dashboards, docs, search results, anything the user scans
for a known item, content above the fold. Reveal never hides
content from no-JS, print, or reduced-motion rendering: the
hidden state is added by JS, not shipped in HTML.

Safe parameters: travel 12-24px, opacity 0 to 1, duration
400-700ms, stagger at most 60ms per sibling and 5 siblings,
trigger once at 15-25% visibility. No blur-in, no scale-in on
text, no replay on scroll up.

```css
[data-reveal] { transition: opacity .55s ease, transform .55s ease; }
.js [data-reveal]:not(.is-in) { opacity: 0; transform: translateY(16px); }
@media (prefers-reduced-motion: reduce) {
  [data-reveal] { transition: none; }
  .js [data-reveal]:not(.is-in) { opacity: 1; transform: none; }
}
```

```js
document.documentElement.classList.add('js');
const io = new IntersectionObserver((entries) => {
  for (const entry of entries) {
    if (!entry.isIntersecting) continue;
    entry.target.classList.add('is-in');
    io.unobserve(entry.target);
  }
}, { threshold: 0.2 });
document.querySelectorAll('[data-reveal]').forEach((el) => io.observe(el));
```

Prefer CSS scroll-driven animations (`animation-timeline: view()`)
where support allows, with the observer as fallback. Either way,
content is readable if the script never runs.

## 5. Sticky header

Use: long pages and apps where navigation or the primary action
must stay reachable. Reject: short pages, modal flows, headers
that grow back on scroll up and jitter. Shrinking is a state
change, not a scroll-linked resize: toggle a class past a
threshold, animate padding and background once.

Safe parameters: shrink threshold 24-80px, height change at most
40%, transition 180-240ms, backdrop blur only over busy imagery
and never as the default glass costume. Anchor targets need
`scroll-margin-top` equal to the stuck height.

```css
.site-header {
  position: sticky; top: 0; z-index: 50;
  padding-block: 20px; transition: padding .2s, background-color .2s;
}
.site-header.is-stuck {
  padding-block: 10px;
  background: color-mix(in oklch, var(--ground) 92%, transparent);
}
section[id] { scroll-margin-top: 88px; }
```

```js
const header = document.querySelector('.site-header');
const onScroll = () => header.classList.toggle('is-stuck', scrollY > 48);
addEventListener('scroll', onScroll, { passive: true });
onScroll();
```

Keyboard focus inside the header is never clipped by the shrink;
test tab order at both heights.

## 6. Hover feedback

Use: every interactive element, always. This is the one effect
with no budget debate: controls answer the pointer, the press,
and the keyboard. Reject: hover-only disclosure of essential
actions, color-only change with no shape or underline cue,
layout-shifting hovers.

Safe parameters: 120-200ms transitions, press scale 0.97-0.99 or
translateY(1px), focus ring instant and 2px minimum, disabled
state with no hover response. Hover, focus-visible, active, and
disabled are four designed states, not one.

```css
.btn {
  transition: background-color .16s, transform .16s, box-shadow .16s;
}
@media (hover: hover) and (pointer: fine) {
  .btn:hover { background: var(--accent-hover); }
}
.btn:active { transform: translateY(1px) scale(.985); }
.btn:focus-visible { outline: 2px solid var(--focus); outline-offset: 2px; }
.btn:disabled { opacity: .55; pointer-events: none; }
@media (prefers-reduced-motion: reduce) {
  .btn { transition: none; }
  .btn:active { transform: none; }
}
```

Rows and links follow the same rule: background or underline
shift on hover, identical treatment on focus-visible.

## 7. Dropdown menu

Use: secondary actions grouped under one labeled trigger.
Reject: primary navigation hidden behind a dropdown on desktop,
hover-only menus, menus with one item, select replacements that
break native form behavior. Prefer the native popover API; fall
back to a button plus absolutely positioned list.

Contract: trigger is a `<button aria-haspopup="menu"
aria-expanded>`, items are real links or buttons, Escape closes
and returns focus, arrow keys move, Tab closes, outside click
closes, focus is visible on the active item. Opening animation
is opacity plus 4-8px travel, 140-200ms; reduced motion opens
instantly.

```html
<button aria-haspopup="menu" aria-expanded="false" data-menu-btn>Actions</button>
<div role="menu" hidden data-menu>
  <a role="menuitem" href="/edit">Edit</a>
  <button role="menuitem" type="button">Duplicate</button>
</div>
```

```js
const btn = document.querySelector('[data-menu-btn]');
const menu = document.querySelector('[data-menu]');
const items = () => [...menu.querySelectorAll('[role="menuitem"]')];
function setOpen(open) {
  menu.hidden = !open;
  btn.setAttribute('aria-expanded', String(open));
  if (open) items()[0]?.focus();
}
btn.addEventListener('click', () => setOpen(menu.hidden));
menu.addEventListener('keydown', (e) => {
  const list = items(); const i = list.indexOf(document.activeElement);
  if (e.key === 'Escape') { setOpen(false); btn.focus(); }
  if (e.key === 'ArrowDown') list[(i + 1) % list.length].focus();
  if (e.key === 'ArrowUp') list[(i - 1 + list.length) % list.length].focus();
});
document.addEventListener('click', (e) => {
  if (!menu.hidden && !menu.contains(e.target) && e.target !== btn) setOpen(false);
});
```

In component frameworks the same contract maps to local state;
the aria wiring and keyboard behavior do not change.

## 8. Custom cursor

Use: almost never. A portfolio or game surface whose identity is
the cursor itself, with the native cursor still visible as a
small dot. Reject: products, dashboards, commerce, forms, any
surface where precision matters, hiding the native cursor
entirely, cursor trails and blend-mode blobs. This is the
signature effect most likely to read as generated costume.

If it earns its place: a ring that lerps behind the pointer at
0.15-0.25, grows on interactive hover, never intercepts clicks
(`pointer-events: none`), disappears on coarse pointers and
reduced motion, and the native cursor stays on.

```css
.cursor-ring {
  position: fixed; width: 28px; height: 28px; border-radius: 50%;
  border: 1.5px solid var(--accent); pointer-events: none;
  translate: -50% -50%; z-index: 100; opacity: 0;
}
@media (hover: none), (pointer: coarse),
       (prefers-reduced-motion: reduce) {
  .cursor-ring { display: none; }
}
```

```js
const ring = document.querySelector('.cursor-ring');
let x = -100, y = -100, rx = x, ry = y, frame = 0;
addEventListener('pointermove', (e) => {
  if (!motionOK()) return;
  x = e.clientX; y = e.clientY; ring.style.opacity = '1';
  if (!frame) frame = requestAnimationFrame(tick);
}, { passive: true });
function tick() {
  rx += (x - rx) * 0.2; ry += (y - ry) * 0.2;
  ring.style.transform = `translate(${rx}px, ${ry}px)`;
  frame = Math.abs(x - rx) > 0.1 ? requestAnimationFrame(tick) : 0;
}
```

One rAF loop, stops when settled. Text inputs keep the native
I-beam; the ring fades out over form fields.

## 9. Smooth scrolling

Use: anchor jumps everywhere via CSS; smoothed wheel scroll only
on Persuade surfaces with scroll-driven work. Reject: Operate
surfaces, dense tools, short pages, any scroll-jacking that
changes distance or direction. Full doctrine, library recipe,
and feel ranges live in `references/motion-scroll.md`.

Baseline that is always safe:

```css
@media (prefers-reduced-motion: no-preference) {
  html { scroll-behavior: smooth; }
}
```

Anchor targets carry `scroll-margin-top` for the sticky header.
Programmatic scrolls pass `behavior: calm.matches ? 'auto' :
'smooth'`. Touch scrolling stays native, always.

## 10. Back to top button

Use: pages longer than about four viewports with no sticky
navigation back to the top. Reject: short pages, apps with a
persistent sidebar, buttons that cover content or chat widgets
on mobile. It is a real button with an accessible name, appears
after one viewport, and returns focus sensibly.

Safe parameters: show after 600-1000px or one viewport, fade
160-220ms, 44px minimum target, safe-area inset respected,
hidden from tab order while invisible.

```css
.to-top {
  position: fixed; right: 20px;
  bottom: calc(20px + env(safe-area-inset-bottom));
  width: 44px; height: 44px; opacity: 0; pointer-events: none;
  transition: opacity .2s, transform .2s; transform: translateY(6px);
}
.to-top.is-on { opacity: 1; pointer-events: auto; transform: none; }
@media (prefers-reduced-motion: reduce) { .to-top { transition: none; } }
```

```js
const toTop = document.querySelector('.to-top');
addEventListener('scroll', () => {
  toTop.classList.toggle('is-on', scrollY > innerHeight);
}, { passive: true });
toTop.addEventListener('click', () => {
  scrollTo({ top: 0, behavior: calm.matches ? 'auto' : 'smooth' });
});
```

## Verification

- Keyboard-only pass: every effect's control reachable, focus
  visible, dropdown contract holds, no hover-only actions.
- Touch pass: no stuck hover states, targets 44px, nothing
  essential behind pointer movement.
- Reduced-motion pass: content visible, no travel, no lag,
  instant state changes.
- Performance pass: pointer handlers write transform, opacity,
  or custom properties only; one rAF driver; listeners cleaned
  up on unmount or page hide.
- Budget pass: at most one signature effect named in DESIGN.md
  with its job; infrastructure effects quiet.
