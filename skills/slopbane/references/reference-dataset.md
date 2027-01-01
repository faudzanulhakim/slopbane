# Reference dataset: recorded evidence, not a moodboard

The dataset is the durable record behind reference research (see
`references/reference-research.md`). A reference that lives only in
one build's DESIGN.md dies with that build; the next builder
re-researches from zero and converges on the same defaults. This
file fixes the entry format so entries accumulate, stay comparable,
and can be audited: every trait traces to a page someone actually
opened or to build notes someone actually wrote. An entry with an
invented URL, a remembered screenshot, or generic traits ("clean,
modern, spacious") is worse than no entry, because later builders
will cite it as evidence.

## Entry format (every field required; "not recorded" is a value)

```markdown
### <name>
- Surface category: landing | commerce | dashboard/console |
  tool/app | docs | game | other (name it)
- Source: live URL, or "internal build" for our own shipped work
- Host: registrable domain of the URL, or "internal"
- Date recorded: YYYY-MM-DD the page was opened and read
- Composition traits: skeleton order, dominant element, density
  (panels/items per screen), where the eye lands first
- Imagery traits: photo-led / illustration / data / none; image
  role (evidence, product, atmosphere); aspect and crop behavior
- Type traits: type class (grotesque, serif, mono accents), size
  ladder observed, weight behavior, case behavior
- Spacing traits: gutter and section rhythm, card padding class,
  whitespace behavior (where it is spent, where it is refused)
- Skeleton: the layout in one line, e.g. "rail nav, metric strip,
  one dominant table, detail drawer"
- Taken: grammar or mechanisms worth reusing, named specifically
- Refused: brand clothes, clichés, or traits rejected, with why
- Screenshot license: stored / not stored + basis (see rules)
- Owner verdict: approved | approved then softened | rejected |
  benchmark only | pending, plus the owner's words if given
- Review by: YYYY-MM-DD, after which traits must be re-checked
```

Rules for filling it in:

- Traits are observations, not adjectives. "Price sits on the
  photo, bottom-left, on a translucent panel" is a trait. "Premium
  feel" is not. If a trait was not observed, write "not recorded";
  never backfill from memory of a similar site.
- Taken and refused are both mandatory. An entry with only praise
  teaches copying; the refused column is what keeps the next build
  from cloning the reference's clothes.
- The owner verdict is recorded verbatim in substance, including
  rejections. A rejected entry stays in the dataset as a negative
  example (see below); deleting it guarantees the same build is
  proposed again next quarter.
- Dates are the date the page was opened, not the date the entry
  was typed up from notes. Internal entries whose build date is
  not in the notes say "not recorded", not a guessed date.

## Seed entries: internal benchmarks

These four are our own builds that the owner judged. They are
recorded from build notes only: **no URL and no screenshot is
recorded in this dataset for any of them, and none should be
claimed.** Traits below are only what the build notes establish;
anything else is marked not recorded. They anchor quality and
structure judgments; they do not replace live research for a new
surface, and a direction still needs real external hosts (see
procedure).

### Ruma Node
- Surface category: landing (property)
- Source: internal build; URL not recorded in this dataset
- Host: internal
- Date recorded: not recorded (traits from build notes)
- Composition traits: a living floor plan is the page structure,
  not an illustration inside a generic hero; rooms carry the
  navigation logic of the page
- Imagery traits: real photos of the property; photo-led, images
  as evidence of the rooms the plan names
- Type traits: not recorded
- Spacing traits: not recorded beyond a later softening pass
  (below)
- Skeleton: floor plan as the dominant structural element, room
  content hung off the plan, photography proving each space
- Taken: one physical artifact of the domain (the plan) as the
  layout skeleton itself; real photography instead of rendered
  stand-ins
- Refused: generic property-landing hero with the plan demoted to
  a gallery thumbnail; stiffness in the first approved pass
- Screenshot license: not stored; no screenshot claimed
- Owner verdict: approved ("this is what I want" in substance),
  then judged still slightly stiff, so a softening polish pass
  followed; treat as approved-then-softened, not as a frozen
  template
- Review by: when the build is next opened; re-record traits from
  the live page then, with date

### Dapur Pagi (UMKM bakery)
- Surface category: landing (small-business bakery)
- Source: internal build; URL not recorded in this dataset
- Host: internal
- Date recorded: not recorded (traits from build notes)
- Composition traits: the page is built as a physical bakery
  storefront; approval came only after a total rebuild on that
  structure, not after polishing the earlier generic version
- Imagery traits: storefront, chalkboard menu, and receipt as the
  organizing physical objects; imagery serves those objects
- Type traits: not recorded
- Spacing traits: not recorded
- Skeleton: shopfront framing, chalkboard carrying the menu,
  receipt carrying the order/price summary
- Taken: the shop's real physical objects as structure; a
  small-business page that reads as the place itself
- Refused: the pre-rebuild generic landing (the owner rejected it
  in substance before the rebuild); costume details that do not
  carry menu, price, or order information
- Screenshot license: not stored; no screenshot claimed
- Owner verdict: approved after the storefront rebuild
- Review by: when the build is next opened; re-record from the
  live page then, with date

### Mahjong
- Surface category: game (solitaire, web-first)
- Source: internal build; URL not recorded in this dataset
- Host: internal
- Date recorded: not recorded (traits from build notes)
- Composition traits: neatness is the recorded trait: orderly
  board, calm alignment, nothing competing with the tiles
- Imagery traits: not recorded beyond the game board itself
- Type traits: not recorded
- Spacing traits: even, disciplined spacing is the point of the
  benchmark; exact values not recorded
- Skeleton: single game surface, board dominant, controls quiet
- Taken: the neatness standard itself: alignment, spacing
  discipline, and restraint are what later builds are compared
  against when the owner asks for "as neat as" this build; the
  theme is never the lesson
- Refused: importing the mahjong theme into unrelated surfaces;
  decoration that competes with the primary task surface
- Screenshot license: not stored; no screenshot claimed
- Owner verdict: benchmark only (neatness reference)
- Review by: when the build is next opened; re-record from the
  live page then, with date

### Fictional slot demo
- Surface category: game (fictional demo)
- Source: internal build; URL not recorded in this dataset
- Host: internal
- Date recorded: not recorded (traits from build notes)
- Composition traits: a brown-and-gold lounge cabinet as the
  physical object structuring the page
- Imagery traits: cabinet/lounge material treatment; the demo is
  explicitly fictional and labeled DEMO, with no real-money
  framing
- Type traits: not recorded
- Spacing traits: not recorded
- Skeleton: cabinet as the dominant object, game surface inside
  the cabinet, demo labeling unambiguous
- Taken: one physical object carrying the whole composition;
  material and color drawn from the place (lounge, cabinet), not
  from the product category's default palette
- Refused: any real-gambling framing, invented payouts or
  urgency, and category-default neon casino styling
- Screenshot license: not stored; no screenshot claimed
- Owner verdict: benchmark only (quality reference)
- Review by: when the build is next opened; re-record from the
  live page then, with date

## Adding an entry from real research

1. **Open the actual site.** Search snippets, gallery thumbnails,
   and articles about the product are not the product. Record the
   URL you opened, in the form
   `https://example.invalid/path` replaced by the real address
   copied from the browser, never typed from memory.
2. **One entry per host.** Two pages on the same host are one
   reference with two observations, not two references. A
   direction needs **at least two distinct hosts** before it can
   be proposed, and three to five for a surface with real
   competitors; two entries that turn out to share a host do not
   satisfy the minimum.
3. **Date it.** Date recorded is the day the page was opened.
   Set Review by at most 12 months out for product UI, 6 months
   for fast-moving commerce and dashboards.
4. **Traits specific or absent.** Each trait names something a
   second person could verify on the page: counts, positions,
   ratios, behaviors. If you cannot point at it, it is not a
   trait; write "not recorded" and move on.
5. **Taken and refused, both.** Name the mechanism taken and the
   clothes refused. "Took the filter rail behavior; refused the
   brand palette, badge spam, and countdown banner" is an entry.
   "Inspired by" is not.
6. **Screenshot license, decided before saving.** Default: store
   the URL and traits only, no screenshot. Store a screenshot
   only when the basis is clear: our own build, a license that
   permits it, or internal-use-only storage that never ships in a
   public repo or deliverable. When in doubt, do not store it;
   the URL plus traits is the durable part anyway. Record which
   basis applies in the entry; "probably fine" is not a basis.
7. **Negative examples are entries too.** When the owner rejects
   a direction or a reference, record it with verdict rejected
   and the reason in the owner's terms. Negative entries are
   checked before proposing a direction: a proposal that matches
   a rejected entry's skeleton or costume needs an explicit
   reason it will land differently this time.

## Expiry and review

- An entry past its Review by date is stale: its traits may still
  be cited as history, but not as current evidence for a
  direction. Re-open the page, update traits and dates, or mark
  the entry retired with the reason (site gone, redesigned,
  category moved on).
- Retired entries are kept, marked retired, never silently
  deleted; the record of what the category used to look like is
  part of the dataset's value.
- Review the whole dataset when a surface category is researched
  again: check that category's entries for staleness first, then
  add fresh hosts. Research that ignores existing entries and
  starts from zero is the failure this file exists to prevent.
- Internal benchmark entries get real URLs, dates, and full
  traits only when someone opens the build and records them;
  until then their "not recorded" fields stand as the honest
  state of the record.

## Verification

- Every entry has all fields; unknowns say "not recorded", never
  a guessed value, date, or URL.
- No URL in the dataset was typed from memory; each was copied
  from an opened page, and hosts are distinct where a direction
  claims two or more references.
- Screenshot fields state stored/not stored plus the basis;
  internal seed entries claim no screenshot.
- Rejected directions exist as negative entries with the owner's
  reason, and stale entries are marked or re-checked, not cited
  as current.
