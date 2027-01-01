# Commerce patterns: seven recipes, one budget

Commerce patterns sell by removing doubt, not by decorating the
shop. Each recipe below is framework-agnostic: semantic HTML, CSS
custom properties for tokens, and vanilla JS only where the
platform cannot do it alone. Translate the same contract into the
project's existing stack without changing the behavior (see
`references/universal-stack.md`). Pointer garnish follows the
budget in `references/interaction-effects.md`; this file adds the
transaction layer on top of it.

## Anti-slop budget (hard)

- One signature commerce pattern per page. Fly to cart, liquid
  glass, shimmer, and the promo marquee are signatures; pick at
  most one and name its job in DESIGN.md. "Feels premium" is not
  a job. No job, no pattern.
- Image hover swap, quick view, and sticky add to cart are
  infrastructure. They stay quiet, fast, and predictable.
- Never stack glass price boxes + shimmer button + marquee +
  fly to cart on one page. That stack is a demo reel, not a shop.
- Every price, discount, stock count, and promo line is real
  store data. Invented urgency ("only 3 left", a fake countdown,
  a crossed-out price nobody charged) is slop with a receipt.
- Touch, keyboard, and reduced-motion users get the complete
  transaction without any pattern: same price, same buy action,
  same cart confirmation.
- Animate `transform` and `opacity` only. No width, height, top,
  left, margin, or box-shadow animation. One
  `requestAnimationFrame` driver per page for pointer and flight
  work; listeners passive where possible, removed on teardown,
  clones and observers cleaned up after use.
- Gate hover behavior behind
  `@media (hover: hover) and (pointer: fine)` in CSS and the same
  check in JS. Coarse pointers never pay for hover code.
- `prefers-reduced-motion: reduce` stops the marquee, the
  shimmer sweep, and the flight. State changes become instant,
  the cart count still updates and is announced.

Shared guard used by the JS recipes:

```js
const fine = matchMedia('(hover: hover) and (pointer: fine)');
const calm = matchMedia('(prefers-reduced-motion: reduce)');
const motionOK = () => fine.matches && !calm.matches;
```

## 1. Liquid glass price box

Use: one price surface laid over a real product photo, where the
photo stays visible and the price, variant, and buy action sit on
the glass. Reject: glass on every card, glass over a flat color
or generated backdrop (nothing to refract, pure costume), glass
over busy photo areas where the price cannot hold contrast,
checkout and forms. One glass surface per page is the ceiling.

Safe parameters: backdrop blur 12-20px, saturation 1.2-1.6,
surface tint from the ground token at 55-75% opacity, 1px border
at 20-35% ink or white, radius from the token scale. Price text
contrast is measured against the brightest and darkest photo
region behind the box, at rest and on hover: 4.5:1 minimum, or
the tint goes more opaque until it passes. Provide an opaque
fallback where `backdrop-filter` is unsupported.

```css
.price-glass {
  background: color-mix(in oklch, var(--ground) 68%, transparent);
  -webkit-backdrop-filter: blur(16px) saturate(1.4);
  backdrop-filter: blur(16px) saturate(1.4);
  border: 1px solid color-mix(in oklch, var(--ink) 18%, transparent);
  border-radius: var(--radius-lg);
  color: var(--ink);
}
@supports not (backdrop-filter: blur(1px)) {
  .price-glass { background: var(--ground); }
}
@media (prefers-reduced-transparency: reduce) {
  .price-glass {
    background: var(--ground);
    -webkit-backdrop-filter: none;
    backdrop-filter: none;
  }
}
```

The buy button inside stays a real `<button>` with a visible
focus ring that does not depend on the glass. No JS needed; if
the glass tilts or tracks the pointer, that is the page's one
signature pointer effect and spends both budgets at once.

## 2. Shimmer button

Use: the single buy or checkout action on a Persuade surface,
where one light sweep marks the one next step. Reject: every
button shimmering, shimmer on destructive or secondary actions,
an infinite loop sweep, shimmer as the only difference between
primary and secondary. The sweep runs on hover and on
focus-visible, or once when the button first enters the
viewport. Never on a timer.

Safe parameters: sweep 600-900ms, highlight alpha 0.18-0.30 of
white or the accent, band width 30-50% of the button, transform
only. Label contrast is measured with the band centered on the
text.

```css
.btn-shimmer { position: relative; overflow: hidden; }
.btn-shimmer::after {
  content: ""; position: absolute; inset: 0; pointer-events: none;
  background: linear-gradient(105deg, transparent 35%,
    color-mix(in oklch, white 26%, transparent) 50%, transparent 65%);
  transform: translateX(-110%);
}
@media (hover: hover) and (pointer: fine) {
  .btn-shimmer:hover::after { transform: translateX(110%);
    transition: transform .75s ease; }
}
.btn-shimmer:focus-visible::after { transform: translateX(110%);
  transition: transform .75s ease; }
@media (prefers-reduced-motion: reduce) {
  .btn-shimmer::after { display: none; }
}
```

Touch users get the press state from hover feedback instead.
The button keeps its name, focus ring, and disabled state; the
shimmer layer never intercepts clicks.

## 3. Fly to cart

Use: add-to-cart from a grid or quick view, where the flight
answers "did it go in, and where is the cart". Reject: checkout,
quantity changes, remove-from-cart, carts that are not visible
on screen (fly to a visible cart control or skip the flight),
flights longer than the confirmation they decorate. The cart
update is real first: the item is added, then the clone flies.
A failed add never flies.

Safe parameters: flight 550-800ms, clone shrinks to 12-20% of
the product image or to the cart icon size, arc via two nested
transforms (outer X linear, inner Y eased), opacity fades only
in the last third. One flight at a time per cart; rapid clicks
queue at most one more, the rest update the count instantly.

```js
function flyToCart(img, cartBtn, countEl, nextCount) {
  const done = () => {
    countEl.textContent = String(nextCount);
    countEl.setAttribute('aria-label', `${nextCount} items in cart`);
  };
  if (calm.matches || !img || !cartBtn) { done(); return; }
  const from = img.getBoundingClientRect();
  const to = cartBtn.getBoundingClientRect();
  const clone = img.cloneNode();
  clone.setAttribute('aria-hidden', 'true');
  Object.assign(clone.style, {
    position: 'fixed', left: '0', top: '0', margin: '0',
    width: `${from.width}px`, height: `${from.height}px`,
    transform: `translate(${from.left}px, ${from.top}px)`,
    pointerEvents: 'none', zIndex: '90',
  });
  document.body.append(clone);
  const dx = to.left + to.width / 2 - (from.left + from.width / 2);
  const dy = to.top + to.height / 2 - (from.top + from.height / 2);
  const scale = Math.max(0.12, to.width / from.width);
  const flight = clone.animate([
    { transform: `translate(${from.left}px, ${from.top}px) scale(1)`,
      opacity: 1 },
    { transform: `translate(${from.left + dx * 0.55}px, ` +
        `${from.top + dy - 60}px) scale(${(1 + scale) / 2})`,
      opacity: 1, offset: 0.55 },
    { transform: `translate(${from.left + dx}px, ${from.top + dy}px) ` +
        `scale(${scale})`, opacity: 0.25 },
  ], { duration: 680, easing: 'cubic-bezier(.3,.7,.3,1)' });
  flight.onfinish = () => { clone.remove(); done(); };
  flight.oncancel = () => { clone.remove(); done(); };
}
```

The count lives in an `aria-live="polite"` region (or the cart
button's accessible name) so screen-reader and reduced-motion
users get the same confirmation the flight gives sighted users.
The clone is removed on finish, cancel, and page hide; it never
takes focus and never blocks the next click.

## 4. Image hover swap

Use: product grids on desktop, where the second image is a real
closer detail, alternate angle, or in-use shot of the same
product. Reject: a second image that is a different product, a
stock lifestyle filler, or the same photo re-cropped; swap on
touch (the first tap must navigate or buy, never just swap);
swap that hides the only view of a variant or size reference.
Desktop only means `(hover: hover) and (pointer: fine)`; every
other pointer keeps the primary image and loses nothing.

Safe parameters: crossfade 180-280ms opacity only, both images
same aspect ratio and object position, second image lazy-loaded
after the primary and decoded before first hover where possible.
No scale zoom stacked on the swap; pick one.

```html
<a class="product-media" href="/products/field-jacket">
  <img src="jacket-front.jpg" alt="Field jacket, front view">
  <img class="swap" src="jacket-detail.jpg" alt="" aria-hidden="true"
       loading="lazy" decoding="async">
</a>
```

```css
.product-media { position: relative; display: block; }
.product-media img { display: block; width: 100%; aspect-ratio: 4 / 5;
  object-fit: cover; }
.product-media .swap { position: absolute; inset: 0; opacity: 0;
  transition: opacity .22s ease; }
@media (hover: hover) and (pointer: fine) {
  .product-media:hover .swap,
  .product-media:focus-visible .swap { opacity: 1; }
}
@media (prefers-reduced-motion: reduce) {
  .product-media .swap { transition: none; }
}
```

Keyboard focus on the product link shows the same detail image,
so the swap is not hover-only information. The detail image is
decorative for assistive tech (`alt=""`) because the product
name and primary alt already carry the meaning; if the detail
shows information the primary does not (a label, a closure), it
belongs in the gallery, not only in the swap.

## 5. Promo marquee

Use: one announcement line at the very top carrying a real,
current offer or store fact (free shipping threshold, a dated
sale, a pickup option). Reject: generic filler ("best quality,
best price, shop now"), expired promos still running, more than
one marquee, marquee as decoration under a header that already
announces the same thing, text that must be read precisely
(codes, dates) moving too fast to copy. If the promo is not
real this week, the bar does not ship.

Safe parameters: one line, 28-40px tall, speed 40-70px per
second, content duplicated exactly twice for the loop with the
copy `aria-hidden`, pause on hover and on focus-within, a
visible pause control if the line carries a link. Reduced
motion renders the line static and fully readable.

```html
<div class="promo-marquee">
  <div class="promo-track">
    <p>Free shipping over $75 · Returns within 60 days</p>
    <p aria-hidden="true">Free shipping over $75 · Returns within 60 days</p>
  </div>
</div>
```

```css
.promo-marquee { overflow: hidden; }
.promo-track { display: flex; gap: 3rem; width: max-content;
  animation: promo-slide 24s linear infinite; }
.promo-marquee:hover .promo-track,
.promo-marquee:focus-within .promo-track {
  animation-play-state: paused;
}
@keyframes promo-slide { to { transform: translateX(-50%); } }
@media (prefers-reduced-motion: reduce) {
  .promo-track { animation: none; width: auto; }
  .promo-track [aria-hidden="true"] { display: none; }
}
```

Duration is set from measured track width so speed stays in
range at every viewport; a fixed duration that races on wide
screens fails. The marquee never pushes the header on load:
reserve its height in CSS.

## 6. Quick view

Use: grids where shoppers compare variants, price, or stock
before committing to a product page. Reject: quick view that
hides information the product page has (shipping, returns,
sizing) with no link through, quick view as the only path to
buy, auto-opening quick view, nested quick views. The product
page remains the canonical surface; quick view is a shortcut,
and "View full details" is always inside it.

Contract: a native `<dialog>` opened with `showModal()`, so
focus trapping, Escape, and the backdrop come from the
platform. Focus lands on the dialog heading or close button,
returns to the invoking button on close, backdrop click closes,
background scroll is locked while open. Variant and quantity
controls are the same real form controls as the product page;
add to cart inside quick view runs the same cart update (and
the same fly-to-cart or instant confirmation) as anywhere else.

```html
<button type="button" data-quick-view="field-jacket">Quick view</button>
<dialog class="quick-view" aria-labelledby="qv-title">
  <button type="button" data-close aria-label="Close quick view">×</button>
  <h2 id="qv-title" tabindex="-1">Field jacket</h2>
  <!-- price, variant form, add to cart, full-details link -->
</dialog>
```

```js
const dialog = document.querySelector('.quick-view');
let opener = null;
document.querySelectorAll('[data-quick-view]').forEach((btn) => {
  btn.addEventListener('click', () => {
    opener = btn;
    dialog.showModal();
    dialog.querySelector('#qv-title').focus();
  });
});
dialog.querySelector('[data-close]').addEventListener('click',
  () => dialog.close());
dialog.addEventListener('click', (e) => {
  const r = dialog.getBoundingClientRect();
  const inside = e.clientX >= r.left && e.clientX <= r.right &&
    e.clientY >= r.top && e.clientY <= r.bottom;
  if (!inside) dialog.close();
});
dialog.addEventListener('close', () => opener?.focus());
```

Opening animation is opacity plus 8-12px travel, 180-240ms;
reduced motion opens instantly. On small screens the dialog
becomes a bottom sheet or full-screen panel, still one dialog,
still Escape and close reachable. Content loaded lazily shows
a named loading state, never an empty box.

## 7. Sticky add to cart

Use: long product pages where the buy action scrolls away and
the shopper is still deciding. Reject: short product pages
where the main buy button never leaves, sticky bars on grids
or checkout, a bar that duplicates price and variant controls
until the page has two competing forms, bars covering the
footer, chat widget, or cookie notice. The bar appears only
after the primary buy block scrolls out, and leaves before the
footer.

Safe parameters: bar height 56-72px plus
`env(safe-area-inset-bottom)`, product name and price truncated
to one line, one buy button with the same label as the primary.
Page bottom padding equals bar height while the bar is active
so no content hides under it. Show/hide is opacity and
transform, 180-240ms; reduced motion toggles instantly.

```css
.sticky-buy {
  position: fixed; left: 0; right: 0; bottom: 0; z-index: 60;
  padding: 10px 16px calc(10px + env(safe-area-inset-bottom));
  background: color-mix(in oklch, var(--ground) 94%, transparent);
  transform: translateY(110%); opacity: 0; pointer-events: none;
  transition: transform .2s ease, opacity .2s ease;
}
.sticky-buy.is-on { transform: none; opacity: 1;
  pointer-events: auto; }
@media (prefers-reduced-motion: reduce) {
  .sticky-buy { transition: none; }
}
```

```js
const bar = document.querySelector('.sticky-buy');
const buyBlock = document.querySelector('[data-buy-block]');
const footer = document.querySelector('footer');
let buyVisible = true, footerVisible = false;
const sync = () => {
  const on = !buyVisible && !footerVisible;
  bar.classList.toggle('is-on', on);
  bar.inert = !on;
  document.body.style.paddingBottom = on ? `${bar.offsetHeight}px` : '';
};
new IntersectionObserver(([e]) => { buyVisible = e.isIntersecting; sync(); })
  .observe(buyBlock);
new IntersectionObserver(([e]) => { footerVisible = e.isIntersecting; sync(); })
  .observe(footer);
```

While hidden, the bar is `inert` (or `visibility: hidden`) so
keyboard and screen-reader users never tab into an invisible
buy button. The sticky button submits the same form state as
the primary; if variant selection lives only in the primary
block, the bar scrolls back to it or mirrors the selection,
never buys a default variant silently.

## Verification

- Budget pass: at most one signature commerce pattern named in
  DESIGN.md with its job; infrastructure patterns quiet.
- Transaction pass: price, promo, stock, and cart count are
  real store data; a failed add never flies or confirms.
- Keyboard pass: quick view traps and returns focus, Escape
  closes, sticky bar unreachable while hidden, hover swap and
  shimmer answer focus-visible.
- Touch pass: first tap navigates or buys, no stuck hover,
  targets 44px, sticky bar respects the safe area.
- Reduced-motion pass: marquee static, shimmer gone, flight
  instant, cart count still announced via aria-live.
- Contrast pass: glass price and shimmer label measured over
  the real photo and band, 4.5:1 minimum.
- Performance pass: transform/opacity only, one rAF driver,
  clones and observers cleaned up, reserved heights so nothing
  shifts on load.
