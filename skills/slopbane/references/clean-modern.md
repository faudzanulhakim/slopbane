# Clean modern: the positive craft layer (v2.0.0)

Field lesson 2026-12-17: the owner asked for UI that stays far from
generated slop, never generic, attractive and clean and modern. The
detector already names what to refuse. Refusal alone leaves a timid
page. This document is the positive half: the decisions that make a
clean modern interface read as designed by someone, drawn from
shipped products whose density survived real content. Every rule
below is a decision with a reason. None of it is a trend list. A
trend expires. A reason keeps working after the trend is gone.

## Why generated UI converges

Generated output fills every open decision with the statistical
average of its training data. The first wave averaged to violet
gradients and glass. The second wave averages to a cream ground, a
serif display face, a terracotta accent, an eyebrow label over every
heading, numbered markers on content that is not a sequence, and one
accented word inside every headline. The costume changed. The
mechanism did not. Clean modern work is what happens when each open
decision gets closed on purpose, with the product as the reason.

## 1. Calm density

Information carries roughly eighty percent of the screen. Chrome
stays quiet around it. Hierarchy comes from type size and spacing
before it comes from boxes. A screen that needs a bordered card
around every fact has not decided what matters yet.

- Three or four type sizes per surface. Two weights. A third weight
  needs a named job.
- One spacing scale, used with contrast: tight inside a group,
  generous between groups. Equal gaps everywhere read as no grouping
  at all.
- Alignment is a small set of shared edges. The eye trusts a page
  whose left edges agree.
- Density varies by content job. A data table earns tight rows. A
  reading column earns air. Uniform density is the average talking.

## 2. Type discipline

- The display face carries character. The body face carries reading.
  Picking both from the same stock pairing closes no decision.
- Numbers that align in columns use tabular figures. Prices, counts
  and durations line up digit under digit or they look pasted in.
- Optical sizing where the face supports it: display sizes get the
  display cut, caption sizes get the text cut.
- Measure stays between 65 and 75 characters for prose. Wider is a
  layout that ran out of ideas.
- Emphasis comes from weight or size. One italic serif word inside a
  sans headline is a costume, not emphasis.

## 3. Color ratio

Sixty percent ground and surface. Thirty percent ink and secondary
surfaces. Ten percent accent, spent where action or state lives. An
accent spread over every icon and badge stops meaning anything. The
accent color comes from the product world, recorded in DESIGN.md
with its reason. A default indigo button closes no decision; it
reports that nobody chose.

- Secondary text is tinted from the surface hue. Neutral gray on a
  warm ground reads as a different product pasted on top.
- Status colors mean status. Green decorates nothing.
- Dark surfaces are designed, not inverted. Elevation in dark mode
  comes from lighter surfaces, not from shadows that vanish.

## 4. Radius and elevation semantics

Radius varies by element role. Small controls take a small radius.
Cards take the card radius. Sheets and modals take the largest
radius on the surface. One radius value stamped on every element is
monotony, and the detector now names it. Radius sprawl is the
opposite failure: values with no scale behind them.

Elevation has named tiers: resting, raised, overlay, modal. Each
tier has one shadow recipe or one border recipe, never both at full
strength. A hairline border under a wide soft shadow is two answers
to one question. Shadows carry an offset and a warm tint taken from
the ground. Zero-offset colored glow is decoration.

## 5. States are designed, not discovered

Every interactive element ships five states: rest, hover, active,
focus-visible, disabled. Hover without a focus style locks keyboard
users out of the feedback everyone else gets. The focus ring is
drawn from the palette and appears instantly, never animated in.

Every primary surface records its data states in DESIGN.md before
build: empty, loading, error, success. Each state names what the
user sees and what they can do next. A state that cannot occur
records why it cannot occur. The design gate holds this record.
Happy-path-only screens are unfinished, however clean the happy path
looks.

- Empty states teach the first action with real product words. A
  generic illustration over "nothing here yet" teaches nothing.
- Loading states keep the layout stable. Skeleton shapes match the
  content that replaces them.
- Error states name the failed thing and the recovery. A red banner
  with no next step is a dead end with color.
- Success states confirm the specific outcome. Thanks with no
  network behind it is a fake state.

## 6. Quiet signature motion

One hero motion per screen, driven by the brand or the product
ritual. Everything else moves quietly or not at all.

- State changes run 100 to 200 milliseconds. View transitions run
  200 to 400 milliseconds. Slower reads as lag, not elegance.
- The same fade-up entrance on every section is wallpaper. Entrance
  motion belongs to the one element that benefits.
- Reduced motion replaces transforms with fades. It never removes
  feedback entirely; a user who asked for less motion still needs to
  see that the button answered.
- Motion names its properties. Transitioning everything animates
  layout by accident.
- DESIGN.md records the signature interaction by name: the element,
  the trigger, the movement, the duration. The design gate fails a
  vague record. "Smooth animations" decides nothing.
- Scroll feel follows `references/motion-scroll.md`. Smoothed
  scroll is quiet stage work on Persuade surfaces. Operate
  surfaces keep native scroll. The lerp value goes in DESIGN.md
  beside the signature interaction it supports.

## 7. Material honesty

Surfaces look like what they are. Hairlines separate. Warm shadows
lift. A subtle grain can keep a flat ground from reading as a
screenshot of nothing. Glass and glow are accents with a budget,
spent on surfaces that genuinely float. A material decision is
recorded in DESIGN.md with its reason, the same as a color.

## 8. Data visualization craft

The chart form follows the data shape. A trend over time earns a
line. A part-to-whole earns a stacked bar or a single proportion.
A comparison across categories earns sorted bars. The default bar
chart for every dataset is the average talking again.

- Axes carry units. Values that matter are labeled on the chart, not
  hidden behind hover.
- Color in a chart encodes a variable or it encodes nothing. Rainbow
  series with no mapping are decoration wearing data clothes.
- Small multiples beat one overloaded chart when the reader compares
  shapes across groups.

## 9. Imagery direction

Imagery shows the actual subject: the product surface, the object
the ritual handles, the place the work happens. Directed crops beat
centered stock. One strong image with a job beats a row of
decorative thumbnails. Icons depict this product's objects, drawn in
one family with one stroke weight, or the design uses text. An icon
inside a colored circle on every feature card is a stamp, not a
system.

## 10. The second-wave centroid

Beside the washed centroid and the glow centroid there is now a
third: the editorial centroid. Cream ground, serif display,
terracotta accent, eyebrow over every heading, numbered markers,
hairlines everywhere, middle-dot meta lines, an arrow after every
link. Each element is defensible alone. Together they report that
the average chose. The detector carries the mechanical half:
serif-terracotta and saas-2026-cluster for the palette core,
eyebrow-density for the label over every heading, radius-monotony
for one radius everywhere, centered-everything for a page that never
commits to an edge, middle-dot-meta for meta lines built from
separators. Landing on this centroid without a product reason is a
direction failure, the same as the other two.

## Verify

- Detector clean is the floor. The render is the evidence.
- Screenshot desktop and phone. Score hierarchy, rhythm, palette,
  affordances against this document.
- Click every control. Tab through every control. Read the empty,
  loading and error states on screen, not in the record alone.
- Gate result and visual judgment stay separate in the report. The
  owner's eye closes the build.


## Clean is a floor, not a finish

A clean page can still be a section tour. Identity comes from
researching shipped references, combining what each does best,
and upgrading past each one, with the activity, place or
transaction ritual as the layout. See
`references/anti-stiffness.md`.
