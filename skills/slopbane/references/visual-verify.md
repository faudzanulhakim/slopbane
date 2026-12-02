# Visual verify: looking at the render before the gate

Critique rubric (Nielsen scoring, cognitive-load checklist), the delivery gate, and field lessons from this skill's own test runs, where a page scanned 0 findings and still read as a template. This file is an original synthesis.

## Why this step exists

The line detector and deep_scan measure fingerprints in code. They cannot see the composed page: whether the type pairing is stock, whether every section has the same rhythm, whether the signature element is a mechanism or a label, whether the palette is the familiar anti-slop look. Those are visible only in the render. A gate PASS without a render look is a claim without evidence.

## The procedure

1. Render every shipped surface at desktop width (1440px) and phone width (390px). Screenshot before judging; judge the screenshots, never the code alone.
2. Score the render with the rubric below. Write findings as P0 (reads as template), P1 (weakens the direction), P2 (polish), P3 (note).
3. Fix every P0 and P1, or justify each in one line in the gate report. P2 and P3 are recorded without blocking.
4. Re-render after fixes, at most three check renders per pass. Then run the detector and deep_scan again; both must still pass.

## The rubric

- **Typography**: is the pairing chosen for this product, or a stock AI duo (see the pairing list in vibe-tells.md)? Is there real scale contrast between display type and schedule/body type, or one polite grotesque at several sizes?
- **Hierarchy**: does one element clearly lead each screen? Can the lead be named in one line? If every section has equal visual weight, there is no lead story.
- **Rhythm**: do sections differ in density and composition, or is it one padding value and one header pattern stamped down the page? Uniform rhythm reads as generated.
- **Placement**: are text and features placed by the product's own logic (a queue, a schedule, a ledger), or by the landing-page default order? Does the signature element do work (shows status, time, price), or is it a decorative label repeated?
- **Palette**: is the palette derived from objects in the audience world, or is it a familiar stock combo (paper cream + ink + single red, purple-blue SaaS gradient, dark neon tech, sterile white + Inter)? Familiar is slop even when every token is disciplined.
- **Artifacts**: is there at least one element only this product could have (its nota, its queue board, its workbench, its real data shape)? If every element could be pasted onto any business unchanged, the page is a template wearing the product's name.
- **Affordances**: does every control look like what it does (buttons look pressable, accordions show an open indicator, links are distinguishable)? Dead-looking controls fail even when they work.
- **Mobile composition**: does the phone layout recompose (gutters intact, header slim, prices aligned), or does it just stack the desktop blocks?
- **Category competence** (Operate and Read surfaces): would a user of this category recognize how to operate it in five seconds? Does the top of the screen answer the surface's main question (healthy or not, what changed, where is the limit)? Are status colors used only as semantics? A beautiful tool that breaks category grammar fails this item as P0.
- **Screenshot similarity** (Operate surfaces): put the screenshot next to the category references from DESIGN.md. Could this page be mistaken for the category's real tools at a glance (theme darkness, density, type class, panel and chart types)? If it reads as a different kind of product wearing the category's data, that is a P0, however clean the detector score. Field lesson: a cream serif monitoring page passed every check except this one.
- **Modern polish** (all surfaces, per `references/modern-polish.md`): one spacing scale applied uniformly, equal-height cards, aligned baselines, layered surfaces with 1px borders and one radius family, type scale with tabular numerals, chart craft (fills, end labels, threshold marks), specific microcopy. Ragged spacing, floating chart lines, generic labels or mixed radii read as dated: P1 each, P0 when three or more stack up. Field lesson: a grammatically correct dark console still read as "jadul" on polish alone.
- **Template smell** (all surfaces): would any AI asked for this page produce this exact layout? Uniform grid of identical boxes, box-everything borders, generic labels (Overview / Details / Status Keseluruhan), centered hero with two buttons, equal-weight sections. Two or more present = P1; the full set = P0. The fix is placement and copy, not color: varied tile sizes by importance, separators over boxes, entity-first labels, one dominant element.
- **Density + chart fit** (Operate surfaces, per `references/build-spec.md`): does the viewport hold cockpit-level information (density dial 8+ for consoles: 4px spacing base, compressed type, small multiples) or gallery spacing with one big chart? Is every chart the right encoding for its data shape, or is it line-chart monoculture? Under-dense or monoculture = P1; both = P0. Compare the render against the build spec's grid positions and copy deck string by string.
- **Tidiness + assets** (all surfaces, per `references/modern-polish.md` and `references/assets.md`): zoom to 200% and scan for ragged gaps, off-grid values, unaligned baselines, mixed icon strokes or sizes, emoji used as icons, letter-in-box logos, badge farms where a status dot belongs. Dense but tidy passes; dense and ragged is P1 per cluster, P0 when the whole view reads messy. Assets must read as one drawn family: one icon grid, one stroke weight, objects from the product world, not borrowed stock glyphs.
- **Interaction depth** (Operate surfaces): exercise the controls during verify instead of only screenshotting them. The command palette opens and runs an action; shortcuts respond (`/`, `r`, `Esc`); a row click opens the detail drawer; chart hover shows the crosshair tooltip; refresh shows its loading state and then a toast; auto-refresh counts down and pauses on demand. Dead controls behind a polished screenshot count as P0 because the page is a mockup rather than a tool.
- **Taste** (all surfaces, per `references/taste.md`): run the five-question taste audit on the screenshot: cover the logo (could this be any product?), squint or blur (exactly one dominant element, and the business still recognizable from the blurred shape?), name the one memorable decision, find one deletable thing, zoom to 200% (details still decided?). A taste FAIL is P1 even with green detector scores: scores measure the absence of tells, taste measures the presence of a point of view.
- **Freshness** (all surfaces, per `references/freshness.md`): category grammar is the floor, not the design. Run the freshness audit: could this screenshot be the category's flagship tool with the logo swapped, can you name the signature data treatment and the material decision in one sentence each, does the signature dominate at squint distance, would an operator recognize it across the room in grayscale? A screenshot mistakable for Grafana/Datadog/Linear/Stripe is a copy, not a design. Freshness FAIL is P1; the fix is a stronger signature decision from the direction round, never more polish.
- **Character** (all surfaces, per `references/character.md`): the character sheet in DESIGN.md (temperament, material, motion temperament, signature move, forbidden moves) is the contract. Run the character test: cover the logo, read three labels aloud against the temperament, squint for the signature move, find one deliberate asymmetry (character or accident?), check one error state for character under stress. Character FAIL is P1; the fix is applying the temperament everywhere, never adding decoration.
- **Hand-coded test** (all surfaces, per `references/modern-ui.md`): would a senior developer's hand-written page look like this? Check the finishing details generators skip: designed focus ring, selection color, scrollbar, optical alignment, baseline rhythm, honest empty/loading/error states, a 404 and footer with a voice, modern platform technique used with restraint (OKLCH, fluid type, container queries, native dialog/popover, one view transition). A page that is merely correct and regular fails here; deep_scan flags metronome sections and radius monoculture.
- **Browser gate** (all surfaces with a render, per `references/browser-gate.md`): run `scripts/browser_gate.mjs` at 1440/1024/768/390: zero console errors, zero horizontal overflow, zero broken images, zero dead links. FAIL is P0. Capture `--shots` and diff against the approved baseline with `scripts/shot_diff.py`; a regression over threshold is P1 until a human approves the new baseline. Deep scan `--shot` adds the rendered-palette audit (dominant share, gray share, neon share).
- **Component behavior** (interactive surfaces): `scripts/component_lint.py` must be clean: dialogs handle Escape and carry aria, drawers are labeled, icon buttons have names, inputs have labels, clickables are buttons. Behavior findings are P1.
- **Convergence check** (new projects): `scripts/convergence.py --check` against the fingerprint registry; over 70% similarity to a shipped project means a signature decision changes before the gate.
- **Icon identity** (all surfaces, per `references/assets.md`): are the icons one drawn family from this product's world, with a signature glyph at the identity points? Recognizable stock-library glyphs as the identity = P1; mixed libraries = P0. The internal-tool exception must be recorded in DESIGN.md to pass.
- **Rescue integrity** (redesigns, per `references/redesign.md`): does the result keep every function, route and content truth from the audit while replacing the visual system whole? Does the flow match the researched category flow map in DESIGN.md? Could the screenshot be mistaken for one of the references (imitation) or for the old template (bones unchanged)? Either = P0.

## Familiar looks (reject on sight, they are templates now)

- Paper cream ground, ink black text, thin rules, one red accent: the stock anti-slop look.
- Purple-to-blue gradient hero, glass cards, Inter: the stock SaaS look.
- Dark background, neon accent, monospace labels everywhere: the stock dev-tool look.
- Flat white, gray borders, centered hero, three icon cards: the sterile default.
- Archivo + IBM Plex Mono (or any pairing in the vibe-tells list) as the whole type system.

## The two centroids (field lesson, 2026-11-28)

Generated UI converges on two poles, and both read as AI-made:

1. **The washed centroid**: flat, timid, editorial restraint with no identity (cream/white ground, hairlines, polite grotesque, no imagery, no depth). Passes every ban, still smells generated.
2. **The glow centroid**: dark ground, violet-to-fuchsia gradient, glass panels, glow orbs, pill CTAs, rounded-3xl everything. This is the single most recognizable AI aesthetic of its era. Building it because the user asked for "modern and vibrant" still fails the prime directive: the audience guesses AI instantly.

Steer between and away from both. The escape is not a third stock style; it is a specific world: a material (paper, enamel, brushed metal, ledger, ticket stock), a type voice chosen for this product, imagery or data treatment only this product could have, and one deliberate asymmetry. Vibrant is fine; vibrant in the centroid's exact vocabulary is not.

**Centroid test (run on the screenshot, before the gate):** count markers: (a) violet/blue/fuchsia gradient as the main color event, (b) glassmorphism panels, (c) glow orbs/blobs, (d) Inter or system grotesque as the whole type system, (e) uniform rounded cards with soft shadows, (f) centered hero with pill CTA pair, (g) emoji or stock glyphs as icons, (h) demo content that could belong to any product. **Three or more markers = FAIL, redesign the direction, do not polish.** The same count on the washed side: cream/white ground, hairline-only separation, no imagery, no depth, one polite typeface, uniform grid. Three or more = FAIL.

Field evidence: a focus-timer app built to the glow centroid (dark, violet-fuchsia gradient ring, glass panels, glow orbs) passed detector 0 and every lint, and the user still read it as AI on sight. Scores measure tells; the centroid test measures the guess.

**The costume trap (field lesson, 2026-11-28):** steering away from both centroids by picking a physical-material metaphor produces a third failure: every product becomes a paper-craft costume (cutting-mat timer, receipt shop, corkboard help desk, dockyard manifest). Same warm palette family, same tactile voice, different product. The escape from the centroids is not a metaphor; it is reference research (see `references/reference-research.md`): the category's real grammar leads, the world supplies surface language only. **Reference-distance test (run with the centroid test):** screenshot next to the DESIGN.md references: mistakable for one reference = FAIL; reads as a material costume of the category = FAIL; category users cannot operate it in five seconds = FAIL; nothing it does better than every reference = the development step was skipped, FAIL.

**Texture test (field lesson, 2026-11-28):** palette changes do not hide texture sameness. Five builds shipped with the same surface kit (flat fills, 2px solid borders, hard offset shadows, monospace micro-labels, dashed separators) under five palettes and five worlds, and the user read them as one family. Run `scripts/convergence.py --check` (it fingerprints material traits now) and ask: cover the logo and ignore color; could this surface treatment belong to the last project? Same depth + edge + geometry answers = FAIL. The fix is a different material system from `references/material-system.md`, derived from this project's references, recorded in DESIGN.md.

## The rigidity test (field lesson, 2026-11-28)

Builds kept passing every gate and still reading stiff: correct, chosen, and lifeless. Rigid is a third failure beside the two centroids, and it hides inside good scores. Run this test on the screenshot and the live page, beside the centroid test (full playbook: `references/liveness.md`):

1. **Squint:** does the page show rhythm variance, or one spacing value marched down every section?
2. **Hover sweep:** does every control visibly answer the pointer and the keyboard (hover, focus ring, active state)?
3. **Motion:** does at least one meaningful thing move (live data, state change, one earned entrance), with the `prefers-reduced-motion` guard present?
4. **Breakout:** does one element break the grid on purpose (overlap, bleed, rotation, offset) and belong to the product world?
5. **Scale:** is one element unmistakably dominant, or is everything near one size?

Three or more failures = rigid. The fix is directional (feedback language in the material system, a motion signature, a named breakout, a density plan per section), never more polish on the same stiff layout. The detector carries the mechanical half (`no-hover-feedback`, `no-motion`), design_check carries `hover-feedback-missing` and `rhythm-flat`, deep_scan reports the rigidity flags; this test carries the judgment half.

## Recording

The gate report names: the screenshots taken (surface, widths), the P0/P1 findings and their fixes or justifications, and the familiar-look check result in one line. "Looked fine" is not evidence.
