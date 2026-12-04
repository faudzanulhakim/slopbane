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

Direction is recorded as three dials in DESIGN.md: `Dial: ENERGY n / RHYTHM n / MOTION n`, each 1-3, any order or case, partial allowed. The gate measures the build against what was declared, per dial, and fails the build on a mismatch:

- RHYTHM: section variety, measured from the rendered (or source) HTML with the deep_scan structure signals: distinct section kinds plus four uniformity findings (metronome sections, uniform section rhythm, stamped section headers, flat background). RHYTHM 3 fails when the build has 2 or fewer distinct kinds or any uniformity finding; RHYTHM 2 fails only when metronome sections and flat background appear together; RHYTHM 1 warns when the build has 6 or more distinct kinds with no uniformity findings.
- MOTION: shipped motion, measured by the dial_motion.mjs probe on the rendered page (animated elements, CSS animations, scroll-driven animations). MOTION 3 fails when no scroll-driven animation and fewer than 5 animations ship; MOTION 2 fails when nothing is animated at all; MOTION 1 fails when a scroll-driven animation ships.
- ENERGY: type hierarchy and deliberate accent, measured from the rendered-styles inventory: the ratio of the largest to the modal font size, focal singleness (how many elements sit at the largest size), and a saturated accent used on 1-5 elements. ENERGY 3 fails when the ratio is under 2.5; ENERGY 2 warns when it is under 1.8; ENERGY 1 warns when it is 3.0 or over. ENERGY is a proxy measurement, not energy itself, so it fails only on a flat ratio and otherwise warns.

No Dial line means the step is skipped with a note, never defaulted. A build with no declared dials is not silently given one. A render waiver leaves only RHYTHM (source-only); MOTION and ENERGY are skipped with a note, since they need the render. Declared dials are recorded in ship-record.json.

Calibration (measured 2026-12-05, 15 fixtures on the rendered path; bars sit in the gaps between the groups):

| dial | FAIL side (measured) | PASS side (measured) | bar |
| RHYTHM 3 | uniform 2 kinds / 4 findings; every other fixture 0-2 kinds | varied 5/0, saas-2026 3/0, vibe-fixed 4/0, midband 6/0 | any uniformity finding, or kinds <= 2 |
| MOTION 3 | static 0/0/0, clean-modern 8/0/0, modern-popular 7/0/0 | rich 9/7/2 | scroll 0 and animations < 5 |
| ENERGY 3 | flat 1.50, clean-modern 2.27, uniform 2.00, tidiness-messy 1.00 | rich 2.50, vibe-fixed 2.59, saas-2026 3.25, bold 3.50 | ratio < 2.5 |

vibe-sample could not be rendered (Tailwind CDN stall, known flake); its RHYTHM was measured source-only (6 kinds, 0 uniformity). What the dials do not measure: parallax or pinned sections driven by JS scroll listeners, and visual character the computed-style inventory cannot see. Those are not checked, and no claim is made about them.

## Gate 5: Critique score (for reviews and major redesigns)

- Cognitive load checklist, 8 items: single focus, chunking at most 4 per group, grouping, clear hierarchy, one thing at a time, at most 4 visible options per decision, no working-memory bridge across screens, progressive disclosure. 0 to 1 failures is low, 2 to 3 moderate, 4 or more critical.
- Nielsen heuristics, each 0 to 4, scored honestly: visibility of status, match with the real world, user control, consistency, error prevention, recognition over recall, flexibility, aesthetic minimalism, error recovery, help.
- Rank findings P0 blocking to P3 polish. P0 and P1 block delivery in During mode.

## Gate 6: Code check

- Detector code rules reviewed (code-slop.md): comments earn their place, names are domain words, no duplicate blocks, no dead code, no debug output, no any where a type is knowable.
- Swap test: with domain nouns swapped, the file would not read as written for another product.
- Neighbor consistency: new code matches the idioms, naming and structure already in the repo.

## Report format (every run, in the user language)

1. Gate line first: `GATE: PASS` or `GATE: FAIL` with the failing items, or `GATE: MANUAL` with why a gate could not run. Never claim a check that did not run.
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
- Prefer the Go binary (`scripts-go/bin/slopbane`) in CI and pre-commit hooks. It runs the same 149 rules as `scripts/slopbane.py` with identical findings, scans files in parallel, and with `--cache <file>` skips unchanged files on rescans.
- Pair it with `scripts/deep_scan.py <project> --fail-over 40` in CI for the system-level fingerprints the line rules cannot see: token discipline, skeleton match, copy genericness, code AST, screenshot palette. The `zero` mode loop in `references/fixes.md` is the procedure when either gate fails.
- Use `--sarif` output for GitHub code scanning or any SARIF consumer, `--baseline <file>` on legacy projects so only new findings gate, and `--fail-over <score>` as the CI threshold.
- Rebuild binaries from source with `scripts-go/build.sh` (Go 1.23+, no dependencies).
