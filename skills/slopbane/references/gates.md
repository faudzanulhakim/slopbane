# Gates: the delivery contract

Delivery Gate and tiers, critique and audit scoring, gates A to G and the report format. A deliverable without this report is unfinished.

## Modes

- During: apply the rules while building, close with the Delivery Gate. Default for new work.
- After: audit what exists. Numbered findings first, the user approves which numbers to fix, then fix and re-report. Never edit in After mode before approval.
- Audit only: findings and scores, no edits, when the user asks for review only.

Resolve the mode from the user words in this session first, then a saved preference, then ask once. Announce the active mode and its source once.

## Gate 1: Direction

- Design Read written (direction.md), dials set, mode named.
- DESIGN.md and PRODUCT.md exist, or the output is labeled draft without direction with dials ENERGY 1 / RHYTHM 1 / MOTION 1.
- Every major decision has a one-line reason: color, layout, type, spacing, cards, imagery, naming, structure. A decision with no writable reason is revisited.

## Gate 2: Hard gate (all must pass)

UI: no dead controls, no nav to nowhere, contrast AA, keyboard and visible focus, accessible names and labels, empty loading and error states, mobile without overflow at 44px targets, every shipped theme works, no patch-script features.

Copy: no em dash in agent copy, no invented stats, testimonials, claims or proof, placeholders labeled.

Code: no empty catch, no fake success or mock wired as real, no secrets in code, build and tests actually run.

Assets: nothing spent outside a confirmed total or stated cap, no provider connected without asking, no copied reference assets.

## Gate 3: Purpose gate

Run `scripts/slopbane.py` on the changed files. For every purpose or quality finding, either fix it or record a one-line justification naming the hierarchy, identity or readability goal it serves. Advisory findings are recorded, not blocking. A detector pass with no justifications recorded is not a pass.

Then run the visual verify from `references/visual-verify.md`: screenshot every shipped surface at desktop and phone width, score the render with the Judge rubric, and fix or justify every P0 and P1 before the gate verdict. A clean detector score with no render look is not a PASS; the report names the screenshots, the P0/P1 list, and the familiar-look check in one line.

## Gate 4: Craft check (batched, on the render)

Look at the rendered result once, at the sizes it ships at, and check together: contrast, spacing rhythm, type measure and overflow with real copy, one authored motion moment, all states, browser surfaces themed (selection, caret, scrollbar, focus), copy naming actions and recoveries, every brief requirement findable within seconds. Fix what one look shows before looking again. At most three check renders per pass.

## Rendered-DOM gate (mandatory, inside ship_gate.py)

The source is not the product; the render is. `ship_gate.py` step 2b runs the detector and deep_scan on the DOM the browser actually built, with the same bars as the source (detector score <= 10, zero hard/purpose, no no-imagery; deep_scan vibe <= 25, genericness <= 40), plus `render_check.mjs` geometry (widow lines, unbalanced headings, heading rhythm, over-long rendered lines, first viewport with no visible action). `render_dump.mjs` captures that DOM (scripts run, classes applied, content injected) and a computed-style inventory as plain text, so stylesheet-only patterns and JS-injected sections are scanned like source. A build clean on disk that injects slop at runtime fails here; the gate names the render-only rules in the failure line.

The screenshot for the deep_scan centroid audit is mandatory too: without a render there is no centroid audit, and a gate that never looked at the render must not pass. Liveness, motion QA, visual fingerprint, layout grammar, and tidiness are render checks as well; a missing browser or node fails them with install instructions, never a silent skip.

Toolchain: a headless browser (Playwright Chromium, chrome-headless-shell, or a system Chromium) plus node. Install with `npx @puppeteer/browsers install chrome-headless-shell`, or set `CHROME_BIN` to a Chromium binary; the Playwright cache is found automatically. The only escape hatch is an explicit recorded waiver: `--skip-render --render-waiver <reason>`, printed on the PASS line and stored in ship-record.json. `--max-score`/`--max-vibe`/`--max-generic` are capped at their defaults (10/25/40) and can only make the gate stricter. Never lower a threshold to pass; fix the direction or the build.

## Liveliness dials gate (inside ship_gate.py, step 2c)

Direction is recorded as three dials in DESIGN.md: `Dial: ENERGY n / RHYTHM n / MOTION n`, each 1-3, any order or case, partial allowed. The gate measures the build against what was declared, per dial, and fails the build on a mismatch. Since 2026-12-06 the dials are also the gate's character side: they are the counterweight to the detector's prohibitions: a build whose three dials are declared AND all PASS may use that as an alternative leg for the evidence-mass requirement in counterweight 5b1 (see below). No detector, deep_scan, divergence or evidence-mass bar moves for it.

- RHYTHM: section variety, measured from the rendered (or source) HTML with the deep_scan structure signals (distinct section kinds plus four uniformity findings) and, on the rendered path, from the motion probe's section summary: padding buckets (distinct padding-top values across sections), display mix (distinct display values), full-bleed sections. RHYTHM 3 fails on any uniformity finding, or when the build has 2 or fewer distinct kinds AND 2 or fewer padding buckets; RHYTHM 2 fails only when metronome sections and flat background appear together, and warns when there is 1 or fewer padding buckets; RHYTHM 1 warns when the build has 6 or more distinct kinds with no uniformity findings; RHYTHM 3 warns when the layout uses one display mode with no full-bleed section. Without a render the spacing signals are unavailable and the old bar (kinds <= 2) applies.
- MOTION: shipped motion, measured by the dial_motion.mjs probe on the rendered page (animated elements, CSS animations, scroll-driven animations, sticky pins, scroll-snap containers, distinct animation names, and scroll-linked elements). MOTION 3 fails when no scroll-driven animation and fewer than 5 animations ship; MOTION 2 fails when nothing is animated at all; MOTION 1 fails when a scroll-driven animation ships. Sticky pins are counted as pins and as scroll-linked, but never as scroll-driven; a pinned header is not choreography. MOTION 3 warns when 3 or more animations share one @keyframes name, and when 5 or more animations ship with nothing scroll-linked.
- ENERGY: type hierarchy and deliberate accent, measured from the rendered-styles inventory as a composite: the ratio of the largest to the modal font size, hierarchy steps (distinct sizes above the modal size), focal singleness (how many elements sit at the largest size), and accent discipline (saturated accent colors, counted in 30-degree hue bins). ENERGY 3 fails when the ratio is under 2.5; ENERGY 2 warns when it is under 1.8; ENERGY 1 warns when it is 3.0 or over. ENERGY 3 also warns when the build has fewer than 2 hierarchy steps, or when it has no accent hue or 3 or more. ENERGY is a proxy measurement, not energy itself, so it fails only on a flat ratio and otherwise warns.

Levers are self-chosen strictness on the same signals, declared as `Lever:` lines in DESIGN.md (`Lever: focal`, `Lever: accent`, `Lever: whitespace`, `Lever: hierarchy`, `Lever: motif`; full phrases like "one focal point per screen" work too; unknown lever names are recorded, never failed). Focal FAILs when more than one element sits at the largest size; accent FAILs when the build has no accent hue or 3 or more; whitespace warns when sections share 1 or fewer padding buckets; hierarchy warns when the layout uses one display mode. Motif is a text direction only: it is never measured and never failed. A lever FAIL fails the dial step like a dial FAIL and is waivable by its id (`LEVER-FOCAL`, `LEVER-ACCENT`).

No Dial line means the step is skipped with a note, never defaulted. A build with no declared dials is not silently given one. A render waiver leaves only RHYTHM (source-only); MOTION and ENERGY are skipped with a note, since they need the render. Declared dials, measured values per dial, and lever statuses are recorded in ship-record.json (`dials`, `dials_measured`, `levers`); the step detail line prints the measured values so the builder sees why a dial warned, with the measured values attached. The counterweight leg used (if any) is recorded as `counterweight_leg`.

Counterweight 5b1, dial leg (2026-12-06): when the detector score is 5 or under and the distance from slop is 0.60 or over, the evidence-mass requirement (mass >= 0.50) may be satisfied either by the mass itself (`counterweight_leg: "evidence-mass"`) or by the dials (`counterweight_leg: "dials"`); all three dials declared AND all PASS, with no lever FAIL. The mass leg is recorded first when both hold. A build with no dials, a SKIPped dial, or a lever FAIL cannot claim the dial leg, and no bar moves: a score above 5, a distance under 0.60, or a failing detector still fails the gate.

Calibration (measured 2026-12-05, 15 fixtures on the rendered path; bars sit in the gaps between the groups):

| dial | FAIL side (measured) | PASS side (measured) | bar |
| RHYTHM 3 | uniform 2 kinds / 4 findings; every other fixture 0-2 kinds | varied 5/0, saas-2026 3/0, vibe-fixed 4/0, midband 6/0 | any uniformity finding, or kinds <= 2 |
| MOTION 3 | static 0/0/0, clean-modern 8/0/0, modern-popular 7/0/0 | rich 9/7/2 | scroll 0 and animations < 5 |
| ENERGY 3 | flat 1.50, clean-modern 2.27, uniform 2.00, tidiness-messy 1.00 | rich 2.50, vibe-fixed 2.59, saas-2026 3.25, bold 3.50 | ratio < 2.5 |

vibe-sample could not be rendered (Tailwind CDN stall, known flake); its RHYTHM was measured source-only (6 kinds, 0 uniformity). What the dials do not measure: parallax or pinned sections driven by JS scroll listeners, and visual character the computed-style inventory cannot see. Those are not checked, and no claim is made about them.

Calibration 2026-12-06 (dials as counterweight; 35-file corpus, render path, dials declared 3/3/3 on every fixture; new signals start WARN-only and promote to FAIL only on a clean measured gap):

| signal | WARN / FAIL side (measured) | PASS side (measured) | decision |
| ENERGY steps WARN (steps < 2) | one-step: steps 1, ratio 4.0 | bold/scale/vibe-fixed/saas-2026/midband: steps 2-4 | stays WARN-only: the WARN side rests on one fixture |
| ENERGY hues WARN (hues 0 or >= 3) | sprawl 4 hues; rich/agency-dark/copy-lint-sample 0 | nine fixtures at 1-2 hues | stays WARN-only |
| accent lever FAIL (hues 0 or >= 3) | 0-side: rich, agency-dark, copy-lint-sample; >= 3-side: sprawl (4 hues) | nine fixtures at 1-2 hues; no fixture at 3 | kept as FAIL |
| RHYTHM 3 refined bar (kinds <= 2 AND paddingBuckets <= 2) | two-kinds-flat: kinds 2, pb 1; every other kinds <= 2 fixture pb 0-2 | two-kinds: kinds 2, pb 4 | kept: the discriminating pair, gap pb 2-4 |
| MOTION variety WARN (animations >= 3, one name) | rich: 7 animations, 1 name | varied: 5 animations, 5 names | stays WARN-only |
| MOTION scroll-link WARN (animations >= 5, scrollLinked 0) | no corpus fixture triggers it | rich (scrollLinked 2), varied (scrollLinked 1) | stays WARN-only, untriggered |
| MOTION sticky pins | sticky fixture: pins 2, scrollDriven 0, scrollLinked 2; MOTION 3 still FAILs | none | pins counted, never scroll-driven |

deep_scan on the corpus is unchanged by this slice: the planned padding-bucket addition to the render_dump styles inventory was reverted: the new lines moved deep_scan scores on 3/26 corpus files (SPACING_RX matches "padding-top: 24px"). The spacing signal comes entirely from the motion probe's section summary.

## Layout check gate (inside ship_gate.py, step 2d)

Structure, not skin: `scripts/layout_check.mjs` measures the built page in a real Chromium across a width sweep — screen discipline, grid edges, hero fold, nav overflow, section repetition, plan conformance, and a hero headline stress test. It runs in the **full gate only, starter projects only**: a project is a starter project when its DESIGN.md declares `Starter:` or its HTML links `starter.css`. Anything else SKIPs the step with a note (non-starter is not a failure, it is out of scope); a render waiver SKIPs it too (without a render nothing can be measured). The fast gate never runs it, and the fast-gate log must not mention 2d at all. Sweep for starter projects: 1440 / 1024 / 820 / 768 / 700 / 390 / 320 (seven widths, no 641-699 gap; 700px is the nav-collapse breakpoint and is checked explicitly). Cap: 8 findings per width, FAIL first. Exit 0 clean (WARN-only findings do not fail), 2 FAIL findings, 1 infra error — the repo convention (render_check.mjs, dial_check.py); the design doc §6.1 lists 1=findings, 2=infra, which is inverted against that convention.

| id | bar | level v1 |
|---|---|---|
| `section-untagged` | a top-level section without `data-section` in a starter project | FAIL |
| `edge-left` / `edge-right` | a block starts/ends 2-24px outside the grid lines (`.wrap` 1120px, gutters 64px >=1024px, 32px at 700-1023px, 24px below 700px) | FAIL |
| `layout-bleed` | a block reaches exactly one viewport edge, not declared full-bleed (`.full-bleed` / `data-bleed`) | FAIL |
| `layout-spill` | a block overhangs >24px past a grid line without reaching the viewport edge | FAIL |
| `screen-short` | a section shorter than one screen at >=1024px (viewport minus sticky nav height) | FAIL |
| `screen-height` | a section taller than two screens (all widths) | FAIL |
| `hero-fold` | hero does not start below the nav, ends above/below the fold, or the next section shows in the first viewport (>=1024px only) | FAIL |
| `nav-overflow` | nav `scrollWidth > clientWidth` at <=700px (the mining-v1 defect: links cut off in a scrollable strip) | FAIL |
| `section-repeat` | neighbouring sections share a recipe, or a card layout (2x2/bento) is used more than 2x per page | FAIL |
| `plan-mismatch` | the built `data-section` sequence differs from the plan in DESIGN.md `## Starter` | FAIL |
| `hero-maxchars` | stress test: the h1 lengthened to the hero recipe's maxChars (words from the page's own lead) pushes the hero past the fold, or the page sideways, at 1440 or 390 | FAIL |
| `hero-lines` | stress test: the h1 wraps past the recipe's max lines at maxChars | FAIL |
| `section-sparse` | content fills <50% of the section (bounding box of content descendants over section area; empty starter slots are not measured) | WARN-only v1 |

Hero limits (measured 2026-12-07, calibration below): hero-split 60 chars / 3 lines, hero-product 48 chars / 2 lines, hero-statement 40 chars / 2 lines. The same numbers live in `sections/sections-library.md`; a selftest consistency probe compares the two and fails on drift.

Deviations from the design doc, recorded so they are not mistaken for drift: D-0 exit codes 0/2/1 (above); D-2 `section-repeat` exempts neighbouring `product-dossier` sections only when the plan names a different product for each (page plan (b) needs three consecutive dossiers — without the carve-out the plan could never pass its own gate); D-3 `hero-fold` is checked only at >=1024px (the one-screen discipline and the starter CSS min-height apply only there; below it a content-height hero necessarily shows the next section in the first viewport, so enforcing it there would fail the starter page itself and every real phone hero — the stress test still runs at 1440 and 390); D-4 imageless-adjacency (§3.4 prose) is not enforced in v1 — it has no row in the §6.2 rule table, and page plan (a) puts features-steps next to close-statement, both imageless by construction; D-5 `section-sparse` skips empty sections; D-6 `position:fixed` elements are excluded from edge checks (chrome, not grid content); D-7 waiver step is the step number `2d`, per the existing convention in ship_gate.py (not the slug `layout_check`).

Waivers: id = the rule id (`edge-left`, `nav-overflow`, `section-repeat`, `plan-mismatch`, ...), step `2d`, one waiver = one finding on one target, max 5 waivers per project (the existing rule). What cannot be waived is anything that guards the gate itself (editing the baseline/detector/gate scripts, disabling a check, faking a ship record).

Operational note — the 3-project check (§4 point 6): after **3 starter-built projects** are registered (skeleton_gate `--register`, whose fingerprint now carries the `data-section` sequence alongside the region skeleton), measure their pairwise convergence (skeleton similarity and recipe-sequence similarity, same 0.7 bar). If any pair is above 0.7, the library needs new recipes or the starter needs a variant — and that is reported as a finding, not covered up. The starter becoming the new default template is the known risk of this slice; the check is the guard, and it is mandatory, not aspirational.

Calibration (measured 2026-12-07, design §8.2; fixtures in `~/workspace/slopbane-verify/calib/`, probe `~/workspace/slopbane-verify/probe-maxchars.mjs`): every bar below sits in a measured gap — nothing here is a proposal awal anymore.

| Bar | Proposal | Measurement | Gap |
| --- | --- | --- | --- |
| `.wrap` max-width / gutters | 1120px / 64px (24px <700px) | clean-modern 1080px / 24px uniform; starter + all 15 recipe fixtures 1120px / 64px desktop, 32px mid, 24px phone; sections pass the layout check at all 7 widths with no edge finding, copy columns keep their intended widths | 1120 sits between clean-modern's 1080 (cramped below it: the hero-split copy column drops under 520px) and 1200+ (loose: the content stretches past the grid at 1440) |
| Edge tolerance | 2px | Block offset left of the grid line: 0/1/2px PASS (0 FAIL); 3/5/24px `edge-left` FAIL; 25/30px `layout-spill` FAIL | Clean: PASS→FAIL between 2 and 3px, edge→spill between 24 and 25px |
| `screen-short` / `screen-height` | <1 / >2 screens (≥1024px) | Sections 418px (0.5 screen) → `screen-short` FAIL; 836/1254/1672px (1/1.5/2 screens) → no finding; 2090px (2.5 screens) → `screen-height` FAIL (threshold is 2× viewport height = 1800px at a 900px viewport) | Clean: short→pass between 418 and 836px, pass→tall between 1672 and 2090px |
| `section-sparse` | <50% | Content blocks (SVG, the only counted media): intended 30% → measured 30% WARN; intended 50% → no WARN; intended 58% → no WARN. A 70% fill does not fit in one screen with the wrap padding (practical ceiling ~58% for a single content block) | Clean: WARN→no-WARN between 30% and 50%. Stays WARN-only in v1 (a single threshold on a box metric, not a FAIL bar) |
| `hero-maxchars` hero-split | 60 chars / 3 lines | h1 lengthened with the page's own words: 40–70 chars → 2–3 lines, hero bottom at the fold (1440) / 753px (390); 75 chars → 4 lines at 1440 | Clean: 60 passes, 75 fails (4 lines) — 15 chars of headroom |
| `hero-maxchars` hero-product | 48 chars / 2 lines | 40–55 chars → 1 line at 1440; 60 chars → 2 lines (at max); hero bottom at the fold (1440) / 563px (390) | Clean: 48 passes at 1 line, 2 lines only at 60 |
| `hero-maxchars` hero-statement | 40 chars / 2 lines | 30 chars → 1 line at 390; 40–55 chars → 2 lines at 390 (at max), 1 line at 1440; hero bottom at the fold (1440) / 298px (390) | Clean: 40 passes at max lines, stays 2 lines to 55 chars |
| Sweep widths | 7 | Full 7-width sweep on a starter-built page: 11.9s (well under the 25s bar) | Keep 7 widths; no cut needed |

## Copy-lint gate (inside ship_gate.py, step 5c2b)

Copy is checked twice: the detector's four copy rules (`slop-word`, `stock-phrase`, `copy-residue`, `copy-brand-word`, one finding per hit line; see `references/copy-slop.md`) run in steps 2/2b, and `copy_lint.py` runs here on the source HTML in the **full gate only** (never the fast gate; the hook's tripwire does not run it). One device becoming a tic is a FAIL; the budget formula is `failAt = max x 2 + 1`. WARN never blocks; INFO is a note.

| Device | max | FAIL at |
| --- | --- | --- |
| Two-fragment headings ("Fast. Reliable.") | 1 | 3 |
| Number-pair headings ("Four tools, one platform") | 1 | 3 |
| Contrast frames ("X, not Y", isn't, rather than, instead of, without the) | 2 | 5 |
| Negation runs ("No X, no Y") | 1 | 3 |
| Virtue words (honest, calm, quiet, actually, simply, steady, ...) | 2 | 5 |
| -ing riders (", ensuring...", ", allowing...") | 1 | WARN-only |
| "since [year]" | 1 | WARN-only |
| Response-time promises ("within 2 days") | 1 | WARN-only |
| Puffery ("serves as", "pivotal", "in the heart of") | 0 | WARN-only |
| Staged reveals ("The secret?", "One thing to know:") | 0 | WARN-only |

The script also checks proof figures, exclamation lines, stat strips (prices, timetables and single-unit columns excepted), numbered steps, eyebrow counts, default-cast names, coined brand names (Kestrel, Halcyon, Lumen, Nimbus FAIL as the page's own brand; Fieldnote WARNs at most), footer sign-offs, stale copyright years, sentence rhythm, lists of three, quoted testimonials, and markdown leaked into the page. Exit 2 (a FAIL) fails the step; exit 0 passes; exit 1 is an infra error and fails the step as `copy_lint infra error`. The step waiver slug is `copy_lint` (one waiver covers the whole step; per-finding waivers for `copy_lint.py` findings do not exist in v1).

Calibration (measured 2026-12-05, `scripts/copy_lint.py` over the frozen fixture corpus + the two live snapshots, log `~/workspace/slopbane-verify/copy-lint-calibration-before.txt`):

| fixture | FAIL | WARN | exit | note |
| --- | --- | --- | --- | --- |
| clean-modern | 0 | 0 | 0 | |
| clean-sample | 0 | 0 | 0 | |
| copy-lint-clean | 0 | 0 | 0 | 2 INFO (one two-fragment heading, one contrast frame) |
| copy-lint-sample | 7 | 15 | 2 | all budgeted devices at or over failAt |
| slop-sample | 0 | 1 | 0 | its FAILs come from the detector rules (score 100), not the script |
| vibe-sample | 0 | 2 | 0 | same: detector score 100 |
| saas-2026-sample | 0 | 1 | 0 | WARN cast-company Fieldnote |
| tailwindcss.com (snapshot) | 0 | 1 | 0 | reported only, never tuned |
| stripe.com (snapshot) | 0 | 2 | 0 | reported only, never tuned |

Detector totals on the same corpus before and after the four new rules: 105 → 136 findings (examples/); tailwindcss.com 57 → 62, stripe.com 52 → 57 (reported only). The double-brace token placeholder stays a FAIL pattern: zero false positives on the frozen framework snapshots. The catalog is English only; Indonesian copy passes the English word/phrase rules by default. That pass says nothing about the copy's cleanliness, since the catalog does not read Indonesian.

## Looseness calibration (detector, 2026-12-06)

The gate bars are **10 / 25 / 40 and do not change**. What changed in
2026-12-06 is how the detector measures, so real production pages stop
failing on misfires while slop still fails. Every change below is a
rule/measurement fix justified by a measured misfire on the frozen
snapshots (tailwindcss.com, stripe.com, 2026-12-04); no bar was raised
and no score was normalized by page size. The full calibration log
(with measured gaps, BEFORE/AFTER tables and deviations) lives in
`~/workspace/slopbane-verify/loose-calibration-2026-12-06.md`.

- **Visible copy only (M2).** Copy rules (`buzzword`, `slop-word`,
  `em-dash`, `binary-contrast`, `aphoristic-cadence`, `ai-opener`,
  `triad-copy`, `stock-phrase`, `copy-residue`, `generic-cta`,
  `fake-proof`, `placeholder-identity`, `trusted-by`) fire only on
  matches whose start lies outside `<script>`, `<style>`, `<svg>`,
  `<template>`, `<noscript>`, `<code>` and `<pre>` spans. Source line
  numbers are preserved (matches are skipped, never re-extracted).
  `slop-word` names the first form in **visible** copy, not the first
  form in the raw file (a form that exists only in an i18n payload
  no longer names the finding). File-level counts use the same spans.
  JS-injected copy is the rendered-DOM gate's job (step 2b), not a
  hole here: a page clean on disk that injects slop at runtime still
  fails on the render.
- **Density gates for counting rules (M3).** `tailwind-defaults`,
  `pill-everything`, `arbitrary-values`, `glass-overuse`,
  `accent-sprawl` fire only when the absolute count reaches the old
  threshold **and** the density reaches the bar (markup-only count
  per 100 opening tags, whole text). Bars (measured 2026-12-06, in
  the gaps): tailwind-defaults 40, pill-everything 3,
  arbitrary-values 5, glass-overuse 1, accent-sprawl 2. A large page
  that reuses a design system densely is not slop; a small dense
  page still fires.
- **Locality for file-level conjunctions (M4).** `centered-hero`
  (and similar conjunctions) checks co-location: the centering
  signal must be on the `<h1>` itself or an ancestor within 2
  levels, not scattered anywhere in the file.
- **Dose logic for copy purpose rules (M5).** `buzzword`,
  `slop-word`, `generic-cta`, `stock-phrase` are purpose only above
  the dose bar, advisory below (still recorded and visible, no
  longer blocking alone). Dose is measured on visible copy. Bars
  (measured 2026-12-06, in the gaps): `buzzword` purpose iff >=5
  distinct forms OR density >=10 per 1,000 visible words;
  `slop-word` purpose iff >=2 distinct forms OR density >=3 per
  1,000 words; `generic-cta` purpose iff >=2 distinct forms;
  `stock-phrase` purpose iff >=2 distinct patterns OR density >=3
  per 1,000 words. The trade-off is explicit: a large page spreading
  buzzwords thinly (below the bar) reads advisory, not purpose. The
  gate measures slop density, not the existence of one word.
- **Context scoping (M6).** `img-no-alt` (hard) skips marked
  decorative images (`aria-hidden="true"`, `role="presentation"`,
  deliberate empty alt) and images inside a demo/comparison
  (before/after slider with clear demo context); content images
  without alt stay hard. `input-no-label` (hard) skips non-user-facing
  inputs (`tabindex="-1"`, inside `aria-hidden`, `type="hidden"`);
  real form inputs without labels stay hard. `fake-proof` (hard)
  skips claims inside a fully-attributed quote (`<q>`/`<blockquote>`
  + author name + role/company in the same card); claims in the
  site's own voice stay hard. A polished fake testimonial with a
  complete fake attribution passes this rule; that is a recorded
  limitation, not a hidden one. `img-no-size` skips decorative
  images and images whose sizing comes from CSS classes
  (`h-… w-…`, `aspect-…`) or a demo container. `eyebrow-chip`
  is advisory when the eyebrow carries content (numbers, %, units,
  statistics keywords) and purpose only for a generic label
  ("AI Powered Beta", "New", "Introducing").
- **Misfiring patterns fixed (M1).** `count-up-stats` needs count-up
  semantics (bare `data-target=` no longer matches; word boundary
  so "count-up" cannot match inside "account-updater").
  `binary-contrast` needs the "not X, but Y" formula with Y a claim,
  not colloquial denial. `placeholder-identity` fires on standalone
  placeholders only, not instructional phrases ("Start your company").
  `lucide-stock` needs icon-component context (`<Name`, `NameIcon`,
  import, `data-icon`, `<svg>`). `stock-font-pair` needs word
  boundaries plus font-loading context (`font-family`, `@font-face`,
  font link). `pure-black-white` excludes svg logo fills and
  `fill=` values; a `<style>` block defining the page's own colors
  IS content-surface context. `triad-copy` counts only triads whose
  three items are all adjectives. `nested-cards` needs real
  card-in-card component nesting, not the substring "card" in class
  names. `numbered-sections` needs section-numbering context, not
  date strings ("03/28"). `trusted-by`'s "backed by" branch needs a
  brand/company/number object. `img-no-size` recognises CSS-class
  sizing.

Result on the frozen snapshots (detector): tailwindcss.com 62 -> 7,
stripe.com 57 -> 9 (0 hard, 0 purpose, detector PASS). Slop-sample
and vibe-sample stay 100/FAIL; all clean fixtures stay 0. Deep scan
is NOT calibrated in this slice (tailwind vibe 31, stripe vibe 40,
stripe genericness 43 -- still FAIL), so `ship_gate` on the two
snapshots still FAILs; that is a separate slice, reported honestly,
not hidden behind a raised bar.

## Stop hook gate (inside ship_gate.py + hooks/hook_stop_gate.py)

The ship gate also runs as a tripwire when the agent stops, so a build cannot end a session without the gate ever speaking. Two routes share one engine (`ship_gate.py` + `scripts/gate_state.py`):

- **Plugin route (mechanical):** the Claude Code plugin's Stop hook (`hooks/hooks.json` → `hooks/hook_stop_gate.py`) runs the fast gate and blocks the stop with JSON `{"decision": "block", "reason": "..."}` while findings remain. Allowing a stop means printing nothing and exiting 0.
- **Muse route (checkpoint, not mechanical):** Muse has no Stop-hook mechanism, so the same engine is enforced as a stop-phase checkpoint: `mode.py stop` runs the full gate and records the verdict in `.slopbane/session.json`. It refuses to mark the session stopped while the gate FAILs. Nothing intercepts an agent that never runs `mode.py stop`; the docs never claim otherwise.

**Fast gate vs full gate.** The hook runs only the fast subset: detector on source, detector on the rendered DOM, `render_check.mjs` geometry, and the dials. It never runs the full gate (60–110 s): the harness kills slow steps at 120 s, and a killed gate leaves an orphaned Chrome behind. A fast-gate PASS is a tripwire pass, never a ship pass: the full gate still has to run before ship, and the fast record says so (`tripwire_only: true`). The full gate remains the only exit.

**Rounds.** Max 3, counted from changes, not from runs. `round_key` is the SHA-1 of the project file hash (DESIGN.md + every .html/.css/.js under the project, except `.slopbane/`, `node_modules/`, `.git/`) + the waiver hash + the gate options (bars + fast/full mode). A new key means a new round. A stop on an unchanged build is a free stop once, then at most two blocks, then it burns a round. The 4th round closes the build as **OPEN**: open fails and waivers in force go into the final report, and OPEN is never written as PASS. `--max-rounds` clamps to 1–10.

**Waivers.** `<project>/.slopbane/waivers.json`, one entry per finding (`{step, finding, target, reason}`), max 5, reason 12+ characters. A waiver covers a finding id on one target file; the same id on another target still fails. Detector and render findings waive by rule id, geometry by its id (`low-contrast`, `cramped-padding`, `widow-line`, `unbalanced-heading`, `long-line`, `heading-rhythm`, `no-action-above-fold`), dials by dial id (`MOTION-3`, `RHYTHM-3`, `ENERGY-3`, `MOTION-1`) or lever id (`LEVER-FOCAL`, `LEVER-ACCENT`); any other step waives by its step slug (`deep_scan`, `liveness_check`, `tidiness_check`, ...). Only checks that guard the gate itself cannot be waived (editing the baseline, the detector or the gate scripts, disabling a check, faking a ship record). Changing a waiver is a new round. `--skip-render --render-waiver <reason>` stays as the CLI shortcut for the render step and counts as one of the five entries.

**Held warning.** Exactly one warning is held as a FAIL: dial **MOTION 1 WARN** (declared hover-only, nothing transitions). No other warning is held; the second slot is deliberately empty (there is no hero-entrance check in `liveness_check.mjs` to hold).

**Anti-trap valves.** The hook allows the stop when: blocks reach max rounds + 4, or 30 blocks in 6 hours, or the build sat idle over 24 hours, or another session holds it, or the 570 s session hook budget is used up. Any infrastructure failure (no payload, no build, no browser, a timeout, corrupt state, a crashed gate) means allow, exit 0, silence. A broken gate must never hold a session hostage. All Chrome runs through `chrome_spawn.mjs` with process-group kill.

**Closing a build.** Only three ways: PASS (full gate, or fast gate for the hook's tripwire), OPEN (rounds used up), or `--done "<the user's own words>"` (12+ characters; the agent may not close a build on its own judgment that the page is "good enough"). State lives in `<project>/.slopbane/gate-state.json` (`status` armed/pass/open/done, round, hashes, blocks, budget, open fails). `ship-record.json` stays the PASS record, now also carrying `rounds_used`, `waivers`, and `gate` (`"stop-hook"` or `"manual"`).

Calibration (measured 2026-12-05, fast-gate timing run over the fixture corpus, log `~/workspace/slopbane-verify/fast-gate-calibration-2026-12-05.log`; every project is the fixture as `index.html` with a minimal DESIGN.md, no dials declared): the fast gate runs 7-8 s per stop, 19 s worst case (vibe-sample, Tailwind CDN stall), far under the 60 s floor that would have forced a subset cut. Timeouts derive from that measurement: subprocess 60 s (max 19 s x 3, floor 60 s), hook 120 s (subprocess + 60 s margin so the hook can kill the gate's process group and report).

| fixture | fast gate (s) | verdict |
|---|---|---|
| clean-modern | 8.0 | FAST GATE PASS |
| clean-sample | 7.2 | FAST GATE PASS |
| vibe-fixed | 7.8 | SHIP GATE FAIL |
| slop-sample | 7.3 | SHIP GATE FAIL |
| saas-2026-sample | 7.3 | SHIP GATE FAIL |
| modern-popular | 7.7 | SHIP GATE FAIL |
| zero-tell-midband | 7.5 | SHIP GATE FAIL |
| tidiness-messy | 7.2 | SHIP GATE FAIL |
| render-only-slop | 7.4 | SHIP GATE FAIL |
| dial-motion-static | 7.4 | SHIP GATE FAIL |
| dial-motion-rich | 7.8 | SHIP GATE FAIL |
| dial-rhythm-uniform | 7.2 | SHIP GATE FAIL |
| dial-rhythm-varied | 7.1 | SHIP GATE FAIL |
| dial-energy-flat | 7.0 | SHIP GATE FAIL |
| dial-energy-bold | 7.3 | SHIP GATE FAIL |
| vibe-sample | 19.0 | SHIP GATE FAIL |

## Gate 5: Critique score (for reviews and major redesigns)

- Cognitive load checklist, 8 items: single focus, chunking at most 4 per group, grouping, clear hierarchy, one thing at a time, at most 4 visible options per decision, no working-memory bridge across screens, progressive disclosure. 0 to 1 failures is low, 2 to 3 moderate, 4 or more critical.
- Nielsen heuristics, each 0 to 4, scored honestly: visibility of status, match with the real world, user control, consistency, error prevention, recognition over recall, flexibility, aesthetic minimalism, error recovery, help.
- Rank findings P0 blocking to P3 polish. P0 and P1 block delivery in During mode.

## Gate 6: Code check

- Detector code rules reviewed (code-slop.md): comments earn their place, names are domain words, no duplicate blocks, no dead code, no debug output, no any where a type is knowable.
- Swap test: with domain nouns swapped, the file would not read as written for another product.
- Neighbor consistency: new code matches the idioms, naming and structure already in the repo.

## Report format (every run, in the user language)

1. Gate line first: `GATE: PASS` or `GATE: FAIL` with the failing items, or `GATE: MANUAL` with why a gate could not run. Never claim a check that did not run. Two more lines the stop hook adds: `GATE: OPEN <n> (rounds used up)` with the open fails and the waivers in force (never written as PASS), and `GATE: DONE "<the user's words>"` when the build closed on the user's words.
2. Design Read and chosen direction, two lines.
3. Detector result: score, findings by severity and by layer (delivery first, then style), each purpose finding with its fix or one-line justification.
4. What replaced each borrowed part, one line each.
5. Assets drawn: what, where it went, provider and fallback hop, cost. Full cost ledger when anything was spent: balance at start, planned total and its approval, processing lines, running total, fixes with their approvals, balance left.
6. Click-through evidence, element by element, plus themes and breakpoints exercised.
7. Content picks and sources: who picked, from which reference, where the real content came from. Assumed facts and stand-ins listed, marked in code.
8. Code changes: files touched, what changed in shape or naming, build and test output summary.
9. What is still generic and why, what could not be checked, mock-up status when the result is not in the project stack.
10. Next ideas with their cost, only when they remove real work for the user.

## Detector in CI

- Install the gate into a project with `scripts/gate_install.py <project> [--baseline]`: it copies the GitHub Actions workflow (`templates/github-actions/slopbane.yml`: detector with SARIF upload to code scanning, then deep scan at `--fail-over 40`) and the pre-commit hook (`templates/githooks/pre-commit`, staged files only; framework users take `templates/pre-commit/.pre-commit-hooks.yaml`). Activate hooks with `git config core.hooksPath .githooks`. On legacy projects `--baseline` snapshots current findings so only new ones fail; uncomment `BASELINE` in the workflow.
- Prefer the Go binary (`scripts-go/bin/slopbane`) in CI and pre-commit hooks. It runs the same 153 rules as `scripts/slopbane.py` with identical findings, scans files in parallel, and with `--cache <file>` skips unchanged files on rescans.
- Pair it with `scripts/deep_scan.py <project> --fail-over 40` in CI for the system-level fingerprints the line rules cannot see: token discipline, skeleton match, copy genericness, code AST, screenshot palette. The `zero` mode loop in `references/fixes.md` is the procedure when either gate fails.
- Use `--sarif` output for GitHub code scanning or any SARIF consumer, `--baseline <file>` on legacy projects so only new findings gate, and `--fail-over <score>` as the CI threshold.
- Rebuild binaries from source with `scripts-go/build.sh` (Go 1.23+, no dependencies).
