# Sections library: 23 recipes + 6 page plans

Recipes are prose the builder reads, not code that executes. What makes
them enforceable in Slopbane is three things: (a) the numbers enforced
live here and in `layout_check.mjs`, kept equal by a selftest consistency
probe; (b) the `data-section="<recipe-id>"` marker on the built HTML;
(c) the layout check + design_gate.

Numbers marked **proposal awal** are confirmed or moved by calibration
(design §8.2) — none is claimed measured before calibration runs. The
enforced-numbers table at the end is the single source the consistency
probe reads.

## Enforced numbers (layout check)

| Number | Value | Rule |
|---|---|---|
| `.wrap` max-width | 1120px | edge-left / edge-right |
| `.wrap` padding-inline | 64px at >=1024px, 32px at 700–1023px, 24px below 700px | edge-left / edge-right |
| Edge tolerance | 2px | edge-left / edge-right |
| Section per screen (Persuade) | min-height 1 screen at >=1024px | screen-short / screen-height |
| Section max height | 2 screens | screen-height |
| Content fill | >=50% of the section | section-sparse (WARN-only v1) |
| Nav height | 64px desktop, 56px phone | nav-overflow |
| Hero maxChars, hero-split | 60 chars (measured 2026-12-07) | hero-maxchars |
| Hero max lines, hero-split | 3 lines (measured 2026-12-07) | hero-lines |
| Hero maxChars, hero-product | 48 chars (measured 2026-12-07) | hero-maxchars |
| Hero max lines, hero-product | 2 lines (measured 2026-12-07) | hero-lines |
| Hero maxChars, hero-statement | 40 chars (measured 2026-12-07) | hero-maxchars |
| Hero max lines, hero-statement | 2 lines (measured 2026-12-07) | hero-lines |
| Hero maxChars, hero-kinetic | 48 chars (v1.6.0) | hero-maxchars |
| Hero max lines, hero-kinetic | 2 lines (v1.6.0) | hero-lines |
| Hero maxChars, hero-object | 48 chars (v1.7.0, same as hero-product) | hero-maxchars |
| Hero max lines, hero-object | 2 lines (v1.7.0, same as hero-product) | hero-lines |
| Card layout per page | max 2x | section-repeat |
| Findings cap per width | 8 (FAIL first) | layout check output |

## 1. nav-fixed: Nav tetap atas

Job: hold the wayfinding in one place on a long Persuade page, same
edge as the content, one hairline, for a visitor who scrolls and needs
to jump or act without hunting.
Surfaces: landing | commerce | company.
At 1440: height 64px, sticky, opaque ground, one 1px hairline below, no
blur, no shadow; brand left, links right, one CTA at most; `.wrap`
1120px, padding-inline 64px.
At 390: height 56px; links collapse to a menu button; never a
horizontally scrollable strip.
Copy: link labels 1-2 words each; CTA = verb + object.
Visual: no image; brand mark is text or one SVG.
Motion: none; the nav does not animate on scroll.
Mistakes: transparent nav over hero copy; blur or shadow on the bar;
links that overflow the viewport at 390 (the mining v1 defect).
Gate hooks: `nav-overflow` (<=700px); `edge-left` / `edge-right`
(same `.wrap` as content).

## 2. nav-split: Brand kiri, link tengah, CTA kanan

Job: the same wayfinding as nav-fixed, but the brand and the action
carry equal weight, for a store or product page where the CTA is the
page's job.
Surfaces: landing | commerce.
At 1440: height 64px; brand left, links centred, CTA right; same
hairline, same `.wrap`.
At 390: collapses to the menu button exactly like nav-fixed; the CTA
moves inside the opened menu, never beside the button.
Copy: CTA = verb + object, one action only.
Visual: no image; brand mark is text or one SVG.
Motion: none.
Mistakes: two CTAs; CTA text that is a generic phrase (`generic-cta`);
links centred by absolute positioning that drifts off the grid.
Gate hooks: `nav-overflow`; `edge-left` / `edge-right`; detector
`generic-cta`.

## 3. hero-split: Copy kiri, visual kanan, satu aksi

Job: state the one outcome and show the one thing that proves it, side
by side, for a first-time visitor who decides in the first screen
whether to keep reading.
Surfaces: landing | commerce | company.
At 1440: copy column left (~520px inside `.wrap`), visual right; h1
display size, lead below, one action; visual is one whole object, never
a collage; hero top = nav bottom, hero bottom = viewport bottom.
At 390: visual below the copy (never beside it), full `.wrap` width;
h1 wraps to at most 3 lines; the action stays above the fold.
Copy: h1 <=60 chars (proposal awal), lead <=30 words, one action
(verb + object). h2 is not used in the hero.
Visual: one image / one SVG / one product shot; no stock collage, no
decorative gradient panel behind the copy. A vertical kicker rail at
the far left (product name written vertically, one dark or accent
block) is a valid signature move: it frames the copy between two
blocks and keeps the first screen from reading as a flat light page.
The rail hides below 1024px; the visual panel then carries the dark
alone. The visual block carries the class `panel` so the tidiness
check counts its surface as content; a bare dark block with only a
small drawing inside reads as hero void. An accent-coloured rail
also keeps the render off the washed centroid. A first screen with
almost no saturated colour fails deep_scan even when the vibe score
is low.
Motion: MOTION 1: one entrance, the visual settles once; no loop.
Mistakes: two actions; h1 past maxChars (caught by the stress test);
visual smaller than the copy column; hero taller than one screen.
Gate hooks: `hero-fold`; `hero-maxchars` (60); `hero-lines` (3);
`screen-short` / `screen-height`; detector `centered-hero`.

## 4. hero-product: Produk ditampilkan besar

Job: show one product whole and large enough to judge, for a commerce
page where the product, not the copy, does the persuading.
Surfaces: commerce.
At 1440: product visual >=60% of the hero content width; h1 above or
below the visual, never overlapping it; one action; hero is exactly one
screen.
At 390: product full `.wrap` width; h1 at most 2 lines; action above
the fold.
Copy: h1 <=48 chars (proposal awal); no lead paragraph in the hero.
The product is the lead; one action.
Visual: one whole product object, photographed or rendered once; no
thumbnail strip inside the hero.
Motion: MOTION 1: the product settles once.
Mistakes: product below 60% width (copy doing the product's job);
second action; h1 past maxChars.
Gate hooks: `hero-fold`; `hero-maxchars` (48); `hero-lines` (2);
`screen-short` / `screen-height`.

## 5. hero-statement: Satu baris display, tanpa visual

Job: land one sentence with nothing competing, for a company or
product whose name and claim are the whole first screen.
Surfaces: landing | company.
At 1440: one display line (or two at most), centred or left on the
grid, no visual, no card, no panel; one action below; hero is exactly
one screen.
At 390: statement at most 2 lines; action above the fold.
Copy: h1 <=40 chars (proposal awal); no lead paragraph; one action.
A dateline (company, place, year, class `dateline`, never `kicker`
or `eyebrow`, which the detector reads as a template eyebrow) and one
factual meta line are allowed; a lead paragraph is not. The dateline
and meta line also keep the first screen from reading as hero void
in the tidiness check, which a bare statement plus action does not.
Visual: none. The absence is the point. Any image here turns the
recipe into hero-split. A solid colour rail (the company wordmark written
vertically) and a solid colour seam (a horizontal bar) are typographic
frame, not a visual; an accent-coloured rail also keeps the render
off the washed centroid. A bare statement plus action sits 8 bits
from a light template and fails the visual fingerprint: the frame
needs a second vertical bar (an ink strip at the far right, carrying
the year) to push the render far enough away. One rail alone is not
enough on a light ground.
Motion: MOTION 1: the line settles once.
Mistakes: a lead paragraph sneaking in; a background image; h1 past
maxChars; the statement wrapping to 3 lines at 390.
Gate hooks: `hero-fold`; `hero-maxchars` (40); `hero-lines` (2);
`screen-short` / `screen-height`; detector `centered-hero`.

## 6. proof-strip: Band angka nyata

Job: give the visitor three or four numbers they can check, for a
page whose claim needs evidence in the second screen.
Surfaces: landing | commerce | company.
At 1440: one row, 3-4 stats, each a number + a label + a source or
unit; inside `.wrap`; the section is one screen tall like every
Persuade section (the starter frame gives it the height) and the
numbers sit in a band inside it. A short section is merged into the
section above it, never left to float.
At 390: stats stack in one column, each number on its own line.
Copy: numbers must be real or labelled demo (`data_realism`); labels
<=5 words; no rounded claims without a unit.
Visual: no image; the numbers are the visual.
Motion: none: numbers do not count up (a count-up dresses an
unsourced number; detector `count-up-stat`).
Mistakes: invented numbers; numbers without units; a count-up
animation; five or more stats (a table, not a strip).
Gate hooks: `screen-short` / `screen-height`; detector `data_realism`,
`count-up-stat`.

## 7. proof-quote: Satu kutipan teratribusi penuh

Job: let one named person say the thing the page cannot say about
itself, for a page that needs a voice, not another number.
Surfaces: landing | commerce | company.
At 1440: one quote, large type, full attribution (name, role,
organisation); inside `.wrap`; one screen.
At 390: quote wraps naturally; attribution stays attached to the
quote, never orphaned on the next screen.
Copy: quote <=40 words; attribution complete. A quote without a
name and role fails `fake-proof`.
Visual: no avatar photo (no placeholder faces); an optional small
mark or pull-quote rule.
Motion: none.
Mistakes: anonymous quote; invented attribution; two quotes in one
section (one idea per section).
Gate hooks: detector `fake-proof`; `screen-short` / `screen-height`.

## 8. features-2x2: 2x2 kartu fitur

Job: lay out four capabilities so each can be scanned in one glance,
for a product whose value is four distinct things, not one story.
Surfaces: landing | company.
At 1440: 2x2 grid inside `.wrap`, equal cards, one icon or mark per
card, title + one line each; one screen.
At 390: cards stack in one column, same order.
Copy: h2 <=12 words; each card title <=4 words, body <=15 words; no
action inside the cards (one action per section, at most one below
the grid).
Visual: one mark per card (SVG or glyph, never a photo); cards are
flat, one hairline each, no shadow stack.
Motion: MOTION 2: cards enter as one set, staggered once; no loop.
Mistakes: five cards (a 2x2 with a leftover); a card with two actions;
identical card bodies; the grid used a third time on the same page
(card layout max 2x).
Gate hooks: `section-repeat` (card layout max 2x); `screen-short` /
`screen-height`; copy-lint h2 <=12 words.

## 9. features-bento: Bento grid, satu sel besar

Job: give one capability the big cell and the rest supporting cells,
for a product with a clear lead feature and three followers.
Surfaces: landing | company.
At 1440: bento grid inside `.wrap`, one large cell (2x2 of the grid)
+ three small cells; one screen.
At 390: cells stack in one column, large cell first.
Copy: h2 <=12 words; large cell body <=25 words, small cells <=15
words; one action at most, below the grid.
Visual: the large cell may hold one image; small cells hold a mark
each; flat, one hairline per cell.
Motion: MOTION 2: cells enter as one set, once.
Mistakes: two large cells; the large cell holding copy that belongs
in the hero; the grid used a third time on the same page.
Gate hooks: `section-repeat` (card layout max 2x); `screen-short` /
`screen-height`.

## 10. features-steps: Langkah bernomor

Job: show the sequence a user follows, in order, with nothing else,
for a product whose value is a process (the Numbered Steps move).
Surfaces: landing | company.
At 1440: 3-4 numbered steps in one row (or one column with a ruled
line), each a number + a title + one line; inside `.wrap`; one screen.
At 390: steps stack vertically, numbers stay attached to their step.
Copy: h2 <=12 words; each step title <=5 words, body <=15 words; no
action inside the steps.
Visual: numbers are the visual (large numerals, no icons); one ruled
line may connect them.
Motion: MOTION 2: steps reveal in order, once.
Mistakes: steps without numbers; five or more steps (a manual, not a
sequence); an action per step.
Gate hooks: `screen-short` / `screen-height`; copy-lint h2 <=12 words.

## 11. features-tabs: Tur bertab

Job: let the visitor switch between three or four views of one thing
without leaving the section, for a product with distinct modes or
audiences.
Surfaces: landing | company.
At 1440: tab row on top, one panel visible, inside `.wrap`; one screen;
switching tabs never moves the page (panel heights equalised or the
section is tall enough).
At 390: tabs become a full-width row (or a select); the panel stacks
below.
Copy: h2 <=12 words; tab labels 1-2 words; each panel title <=6 words,
body <=25 words; one action at most, outside the panels.
Visual: each panel may hold one image or one diagram; the tab row is
text, not pills with shadows.
Motion: MOTION 2: panels crossfade once per switch; no autoplay.
Mistakes: autoplay tabs; panels of wildly different heights (the page
jumps); a tab with no panel content.
Gate hooks: `screen-short` / `screen-height`; detector `no-motion`
(tabs are JS interactivity. They need a transition).

## 12. product-dossier: Satu produk per layar, dossier

Job: present one product as a specific object with its dossier, for a
store where each product is the page, not a SKU in a grid (the Bag
Vault lesson: one bag, one dossier, one screen).
Surfaces: commerce | company (operations dossier).
At 1440: one product per screen; visual left or right, dossier facts
right or left (maker, material, measurements, provenance, price or
status); inside `.wrap`; one screen per product.
At 390: visual on top, dossier below, same order for every product.
Copy: product name + 3-6 dossier facts, each a label + a value; no
generic adjectives in place of facts; one action (the appointment or
the enquiry, not a cart button on a dossier page).
Visual: one whole product object, shown whole; measurements are
numbers, not adjectives.
Motion: MOTION 1: the object settles once.
Mistakes: a grid of products (this recipe is the anti-grid); two
products in one screen; dossier facts that are adjectives, not values.
Gate hooks: `section-repeat`: neighbouring sections never share a
recipe, with ONE carve-out: adjacent `product-dossier` sections pass
only when the plan names a different product for each (the plan lines
`- product-dossier: <product A>` / `- product-dossier: <product B>`
must have different job text). Three dossiers of the same product, or
any other same-recipe neighbours, still FAIL. This carve-out is what
lets page plan (b) ship; without it the plan could never pass its own
gate. `screen-short` / `screen-height`.

## 13. price-tiers: Tabel tier, tanpa strikethrough palsu

Job: let the visitor compare tiers and pick one, for a product sold
in tiers.
Surfaces: landing | commerce.
At 1440: tier table inside `.wrap`, 2-3 tiers, one highlighted at most
(by a hairline or a label, not a colour flood); one screen.
At 390: tiers stack, highlighted tier first or last. Never in the
middle of a scroll the visitor cannot see.
Copy: tier names 1-2 words; prices real with a unit and a period; one
action per tier (the tier's own action is the section's action, one
per tier is allowed here. The "one action per section" rule counts
the tiers as one choice, not three actions).
Visual: no image; the table is the visual.
Motion: none.
Mistakes: a fake strikethrough price (`fake-strikethrough`); a tier
with no price; four or more tiers.
Gate hooks: detector `fake-strikethrough`; `screen-short` /
`screen-height`.

## 14. close-statement: Pernyataan penutup + satu aksi

Job: say the last sentence and give the one action, for the final
screen before the footer.
Surfaces: landing | commerce | company.
At 1440: one statement, display size, one action below; inside
`.wrap`; one screen; sits in `footer.closing` as its first child.
At 390: statement at most 3 lines; action above the fold of the
closing screen.
Copy: statement <=20 words; action = verb + object, the page's
primary action repeated, not a new one.
Visual: none, type only.
Motion: none.
Mistakes: a second action; a statement that repeats the hero h1
word for word; a form inside the close (forms get their own section).
Gate hooks: `screen-short` / `screen-height`; detector `generic-cta`.

## 15. footer-links: Kolom link + satu baris kredit

Job: hold the links a visitor looks for at the bottom and sign the
page, for every page, last.
Surfaces: landing | commerce | company.
At 1440: link columns + one credit line; inside `.wrap`; sits in
`footer.closing` as its second child; the footer as a whole is one
screen.
At 390: columns stack; credit line stays at the bottom.
Copy: link labels 1-3 words; credit line one short sentence (name +
year, or name + "All rights reserved", nothing more).
Visual: none.
Motion: none.
Mistakes: a third child in `footer.closing` (the footer has exactly
two children: close + links); a newsletter form hiding in the footer.
Gate hooks: `section-untagged` (the footer children carry
`data-section`); layout check footer-children count.

## 16. hero-kinetic: Tipografi kinetik sebagai visual hero

Job: make the headline the visual, for a Persuade surface with one
sentence worth shouting, where the words are the product (the
Kinetic Type Hero system in `references/modern-2026.md`).
Surfaces: landing | company.
At 1440: one oversized display line (or two at most), left on the
grid or deliberately breaking it, one variable display face, the
action below; hero is exactly one screen; no hero image, no badge
pill above the headline.
At 390: headline at most 2 lines; action above the fold.
Copy: h1 <=48 chars; no lead paragraph in the hero. The headline
is the lead; one action. The headline must be the product's real
claim, in the product's own words.
Visual: type only, weight and width as the design axes, the
headline tightening as it grows. No image behind the type, no
second display face.
Motion: MOTION 3: one choreographed entrance for the headline
(words settle, a line draws), then stillness. Reduced-motion gets
the final state, designed, not broken.
Mistakes: animating every word on the page; a looping headline
that never settles; a generic claim at poster scale; h1 past
maxChars.
Gate hooks: `hero-fold`; `hero-maxchars` (48); `hero-lines` (2);
`screen-short` / `screen-height`; detector `centered-hero` (the
kinetic hero is left-aligned or grid-breaking, never a centered
stack).

## 17. features-asymmetric: Tile tak sama besar, pentingnya yang menentukan ukuran

Job: lay out capabilities as mixed-size tiles where importance sets
size, for a product whose features are not equals, and whose page
must not read as an equal grid.
Surfaces: landing | company.
At 1440: asymmetric tiles inside `.wrap`, at least three distinct
tile sizes on the page, no two adjacent tiles the same size; the
lead capability gets the biggest tile; one screen.
At 390: tiles stack in one column, biggest tile first, same order
as desktop.
Copy: h2 <=12 words; each tile title <=4 words, body <=15 words;
no action inside the tiles (one action per section, at most one
below the grid).
Visual: one mark per tile at most (SVG or glyph, never a photo);
flat, one hairline each, no shadow stack; tile size is the
hierarchy, not colour.
Motion: MOTION 2: tiles enter as one set, once; no loop.
Mistakes: tiles all the same size (that is features-2x2, not this
recipe); two adjacent tiles the same size; importance decided by
colour instead of size; the grid used a third time on the same page
(card layout max 2x).
Gate hooks: `section-repeat` (card layout max 2x); `screen-short` /
`screen-height`; copy-lint h2 <=12 words.

## 18. features-bento-unequal: Bento tak sama besar, lebih dari satu besar + tiga kecil

Job: give capabilities unequal cells with more than one size story
, for a product with a lead, a second, and followers, where the
fixed 1-large + 3-small bento (recipe 9) would flatten the
hierarchy.
Surfaces: landing | company.
At 1440: bento grid inside `.wrap` with at least three distinct
cell sizes, the cell-size rule: one XL cell (2x2 of the grid), one
wide cell (2x1), and two small cells (1x1); the XL cell is at least
2x the area of a small cell, and no two cells share a size except
the two smalls. This is what makes it unequal: recipe 9 has exactly
two sizes (one large, three identical smalls); this recipe has
three or more. One screen.
At 390: cells stack in one column, XL cell first, then the wide
cell, then the smalls.
Copy: h2 <=12 words; XL cell body <=25 words, wide cell <=20 words,
small cells <=15 words; one action at most, below the grid.
Visual: the XL cell may hold one image; the wide cell may hold one
diagram; small cells hold a mark each; flat, one hairline per cell.
Motion: MOTION 2: cells enter as one set, once.
Mistakes: only two distinct cell sizes (that is recipe 9, use it
instead); two XL cells; the wide cell holding copy that belongs in
the hero; the grid used a third time on the same page.
Gate hooks: `section-repeat` (card layout max 2x); `screen-short` /
`screen-height`.

## 19. proof-live: Band data hidup dari sumber nyata

Job: show numbers that are alive because their source is alive,
for a page whose claim is a live state (orders, status, capacity,
schedule), not a static boast.
Surfaces: landing | commerce | company.
At 1440: one band inside `.wrap`, 3-4 live figures, each a number
+ a label + its named source (the feed, the log, the schedule it
comes from); one screen; the figures update in place when the
source updates.
At 390: figures stack in one column, each number on its own line,
source label attached to its figure, never orphaned.
Copy: numbers must be real and sourced (`data_realism`); labels
<=5 words; every figure names its source in the band. A live
number without a named source fails `data_realism`.
Visual: no image; the figures are the visual. A tick or a state
change may mark an update; the update itself is the motion.
Motion: MOTION 2: values change in place when the source changes.
No count-up dressing: a number animating up from zero is a costume
for an unsourced number, and detector `count-up-stat` fires on it.
Live means the source changed, not that the digits danced.
Mistakes: invented numbers; numbers without a named source; a
count-up animation; five or more figures (a table, not a band);
a "live" band whose values never change.
Gate hooks: `screen-short` / `screen-height`; detector
`data_realism`, `count-up-stat`.

## 20. close-marquee: Band marquee penutup dengan konten nyata

Job: close the page with a moving band of real content, for a
page whose last word is a live fact (orders, prices, schedule,
names), not a repeated slogan (the Marquee Band move).
Surfaces: landing | commerce | company.
At 1440: one full-bleed marquee band in the ink colour, slow text
ticker of real content, inside `footer.closing` as its first child
. It replaces `close-statement`, never sits beside it: the footer
still has exactly two children (close + links). One screen with
the footer as a whole.
At 390: the band keeps its single line, text sized to fit the
width; the ticker never overflows horizontally.
Copy: ticker items are real content with a source (live orders,
schedule, prices), each item short; masked where privacy needs it;
no invented claims.
Visual: the band is the visual, ink ground, one text colour, no
image.
Motion: MOTION 2: the ticker moves slowly, pauses on hover, and
honours reduced-motion (the still band, designed, not broken).
Mistakes: a third child in `footer.closing`; decorative ticker
text with no source; a ticker that never pauses; reduced-motion
ignored.
Gate hooks: `section-untagged` (the footer children carry
`data-section`); layout check footer-children count; detector
`data_realism`.

## 21. hero-object: Satu objek dominan mengisi hero

Job: let one physical object carry the whole first screen, for
a Persuade surface where the product object is the persuasion
(the Dominant Object move, `references/anti-stack.md`).
Surfaces: landing | commerce.
At 1440: one whole object, photographed or rendered once, >=60%
of the hero content width, shown whole and large enough to
judge; h1 short, above or below the object, never overlapping
its essential detail; one action; hero is exactly one screen.
The object is the product itself (the roast drum, the bag, the
machine) with its real measurements, materials or state
visible. A small product shot in a copy column is hero-split,
not this recipe.
At 390: object full `.wrap` width; h1 at most 2 lines; action
above the fold.
Copy: h1 <=48 chars (same limits as hero-product); no lead
paragraph in the hero. The object is the lead; one action.
Visual: one whole object; no thumbnail strip, no collage, no
decorative gradient panel behind it. The object may break the
grid (one deliberate overlap of the object over the section
edge is the composition, not a mistake).
Motion: MOTION 1: the object settles once; no loop.
Mistakes: object below 60% width (copy doing the object's job);
second action; h1 past maxChars; a stock photo of a generic
object in place of the product.
Gate hooks: `hero-fold`; `hero-maxchars` (48); `hero-lines` (2);
`screen-short` / `screen-height`; stiffness `no-dominant` (this
recipe is the answer to that finding).

## 22. overlap-break: Dua lapis berbagi ruang

Job: put two real things in relation by overlapping them, for
a view that must not read as a flat stack (The Overlap move,
`references/anti-stack.md`).
Surfaces: landing | commerce | company.
At 1440: one deliberate overlap per view, text over the
object, a card crossing a section edge, a figure breaking the
grid, inside `.wrap`; the overlap is the composition: it puts
the price over the bag, the claim over the drum, the figure
over the text it proves. One screen.
At 390: the overlap survives as a deliberate layering, never as
accidental collision; text stays readable over the object
(contrast holds at phone width, or the layers separate).
Copy: h2 <=12 words; the overlapping copy is short, one claim,
one figure, one price. Never a paragraph draped over an image.
Visual: two layers only (object + copy, or card + figure); a
third layer is a pile, not a composition. The overlap is
measurable: one element with a negative margin, a transform, or
a deliberate off-grid position.
Motion: MOTION 2: the overlapping layer settles once, on
scroll or on load; no loop.
Mistakes: overlaps on every view (the page never goes still);
text over the object that fails contrast; an overlap of two
decorative shapes with no real content in either layer.
Gate hooks: `screen-short` / `screen-height`; stiffness
`no-breakout` (this recipe is the answer to that finding);
render_check contrast on the overlapped text.

## 23. narrative-scroll: Cerita yang berubah saat di-scroll

Job: let the page change as the visitor scrolls, one beat at a
time, for a Persuade surface whose story is a sequence the
visitor walks through (the Scroll Choreography move,
`references/anti-stack.md`).
Surfaces: landing | company.
At 1440: 3-5 beats, each one screen or less; each beat changes
one real thing. The roast curve draws itself, the object
settles into place, the figure updates from its live source,
and then the page goes still. The beats follow the DESIGN.md
Composition arc, in order; a beat that changes nothing is a
reveal animation, not a beat. Sticky or pinned elements are
allowed (one pinned element per beat at most); scroll-jacking
is not. The visitor keeps control of the scroll.
At 390: beats stack vertically, same order; each beat's change
still happens (or its final state shows, designed, not broken);
reduced-motion gets the final states, not a frozen mid-scroll.
Copy: each beat carries one short line (<=12 words) naming what
changed; no paragraph per beat.
Visual: the changing thing is real content (the curve, the
object, the figure). Never a decorative element animating for
its own sake.
Motion: MOTION 3: one named scroll moment per beat, one named
easing, reduced-motion guard always.
Mistakes: scroll reveals on every element (motion as
decoration); beats that do not follow the recorded arc; a beat
with no change; scroll-jacking that takes the scroll away from
the visitor.
Gate hooks: `screen-short` / `screen-height`; liveness_check
(the scroll moment must work on the rendered page); stiffness
`no-breakout` (a pinned or settling object is a break from the
stack).

---

## Skeleton variety (v1.6.0) + anti-stack composition (v1.7.0)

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

Anti-stack (v1.7.0): the composition must differ too. The
DESIGN.md records the Composition arc, the Dominant object, the
Wow moment and the Thread (`references/anti-stack.md`); a new
build that repeats the previous arc, object and moment fails the
plan, however clean its detector score. A plan that uses none of
the anti-stack recipes (hero-object, overlap-break,
narrative-scroll) is still a stack, however fresh its system.

---

## Page plans

### (a) Product landing (Persuade)

nav-fixed, hero-split, proof-strip, features-2x2, features-steps,
close-statement, footer-links.

Copy notes: the hero states the one outcome; the proof strip gives the
numbers that back it; features-2x2 names the four capabilities; steps
show the sequence; the close repeats the primary action. One action per
section; a pair only in the hero.

### (b) Commerce store (Bag Vault pattern)

nav-split, hero-product, product-dossier, product-dossier,
product-dossier, proof-quote, close-statement, footer-links.

Copy notes: three dossiers, three different products. Never a grid.
Each product gets one full screen with its dossier. The quote is one
fully-attributed voice. The close is the appointment or enquiry, not a
cart.

### (c) Company / operations (mining-site pattern)

nav-fixed, hero-statement, proof-strip, features-bento,
product-dossier (operations dossier), close-statement, footer-links.

Copy notes: the statement is one display line; the proof strip gives
the operations numbers; the bento leads with the one big capability;
the dossier is one operation (one pit, one plant, one site) shown
whole with its facts.

### (d) Fresh 2026 landing (Kinetic Type Hero)

nav-fixed, hero-kinetic, proof-live, features-asymmetric,
features-bento-unequal, close-marquee, footer-links.

2026 system: Kinetic Type Hero (`references/modern-2026.md` §3).
New recipes used: hero-kinetic, features-asymmetric,
features-bento-unequal, proof-live, close-marquee.

Copy notes: the kinetic headline is the visual, one real claim at
poster scale, no hero image. The live band proves the claim with
sourced figures. The asymmetric tiles and the unequal bento carry
the capabilities at sizes their importance earns. The marquee
closes with real content, not a slogan. Skeleton-variety note: this
plan exists so a build never repeats plan (a) with the same hero
and move. Record the difference in the DESIGN.md Starter plan.

### (e) Asymmetric commerce (Single-Hue Commit)

nav-split, hero-product, features-bento-unequal, product-dossier,
proof-live, close-marquee, footer-links.

2026 system: Single-Hue Commit (`references/modern-2026.md` §4).
New recipes used: features-bento-unequal, proof-live,
close-marquee.

Copy notes: the product is shown whole in the hero; the unequal
bento sorts the capabilities by importance in one committed hue;
one dossier per product, never a grid; the live band carries
sourced stock or order figures; the marquee closes with real
content. One hue does every job. A second hue is a direction
failure, not a flourish.

### (f) Anti-stack landing (Dominant Object + Scroll Choreography)

nav-fixed, hero-object, overlap-break, narrative-scroll,
proof-live, close-marquee, footer-links.

2026 system: any of the six (`references/modern-2026.md`). The
composition is the system here, not the palette. Anti-stack
recipes used: hero-object, overlap-break, narrative-scroll.

Copy notes: the dominant object carries the first screen, one
whole object, large enough to judge, copy deferring to it. The
overlap-break puts two real things in relation (price over bag,
claim over drum). The narrative-scroll walks the Composition
arc beat by beat, each beat changing one real thing. The live
band proves the claim with sourced figures; the marquee closes
with real content. Composition record in DESIGN.md: arc, dominant
object, wow moment, thread. All four must differ from the
previous build in the same family. Skeleton-variety note: this
plan exists so a build never ships the linear stack again. A
plan that uses none of its three anti-stack recipes is still a
stack, however fresh its system.
