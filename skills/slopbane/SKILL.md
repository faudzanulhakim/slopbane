---
name: slopbane
description: "Use when building, redesigning, auditing or polishing any interface, source code or product copy so it does not read as an AI template: websites, landing pages, dashboards, components, forms, empty states, existing projects that need a new UI, and the code behind them. Settles direction first (Design Read, dials, anti-convergence round with concept_seed.py, PRODUCT.md and DESIGN.md), inventories existing projects with project_audit.py, applies hard, purpose and quality gates to UI, code shape and copy, draws product-specific assets under a confirmed plan, verifies with a deterministic detector script and a rendered click-through, and closes with a PASS/FAIL gate report. Installable across Claude Code, Codex, Antigravity, Muse, OpenCode, Hermes and other agents via scripts/install.py or the repo plugin manifests. Not for backend-only tasks with no user-facing surface or code-quality concern."
version: "1.1.0"
license: MIT
metadata:
---

# slopbane

Generated work betrays itself three ways: the interface uses the category default, the code uses the statistical average shape, and the copy uses the average sentence. This skill treats all three with one mechanism: settle direction first, hold every choice to a purpose test, verify with a deterministic detector and a real render, and report through a gate.

It is a filter plus a direction engine. The filter rejects technique without purpose. The direction engine stops the sterile default that a filter alone leaves behind.

## Prime directive

The point of this skill is one test: **an audience looking at the result must not guess an AI made it.** Anti-slop, anti-template, anti-mainstream. Build as modern, as good, and as creative as possible without reading as AI-made. Everything else in this skill is a heuristic in service of that test, not a law.

- Rules are tells, not bans. Gradient, glass, rounded corners, pills, glow, dark mode: none of these is slop by itself. Each is slop only when it arrives as the default costume, unchosen and unfinished. A deliberate, well-executed choice in any of these directions beats a flat, timid page that obeys every ban and still reads generated.
- Flat is also slop. Restraint without identity (no material decision, no signature move, no imagery, no depth) produces the washed-out look audiences also recognize as AI. If the result looks boring, it failed the test even at detector 0.
- Rigid is also slop (see `references/liveness.md`). A build can pass every gate and still feel stiff: controls that never answer the pointer, state changes that snap, one spacing value marched down every section, nothing breaking the grid, everything near one size. Liveness is a gate: feedback language in the material system, a motion signature with the reduced-motion guard, one named breakout per view, density that varies by content, one dominant element. The detector carries the mechanical half (`no-hover-feedback`, `no-motion`), design_check carries `hover-feedback-missing` and `rhythm-flat`, deep_scan reports rigidity flags, and the visual verify runs the five-point rigidity test beside the centroid test. Three or more rigidity failures means fix the direction, not the pixels.
- The record is enforced by machines, not intentions (2026-11-28 expansion): `scripts/design_gate.py` fails the gate when DESIGN.md lacks reference URLs, a Visual traits section, a Material system section, or the taken/developed/refused record; `scripts/reference_analyze.py` measures saved reference screenshots in `.slopbane/refs/` (palette, density, token candidates with WCAG, phash clone distance to the build shot); deep_scan's shot audit auto-detects the glow and washed centroids; `scripts/data_realism.py` flags placeholder demo data (lorem, John Doe, round-number clusters in visible copy); `scripts/direction_cards.py` renders the same mini surface in four material families so the user picks direction before a full build instead of rejecting six. Run design_gate + reference_analyze + data_realism at VERIFY alongside the detector.
- The skill learns the user's eye (2026-11-28 competitive round): `scripts/taste_profile.py` records every accepted/rejected direction in ~/.slopbane/taste-profile.json; load `taste_profile.py show` at DIRECTION and never propose a REJECTED-BEFORE family without naming the conflict. Contrast is judged by WCAG *and* APCA Lc (reference_analyze + design_check; Lc >= 75 body, >= 45 UI - WCAG passes saturated traps APCA catches). Motion is emitted, not improvised: `scripts/motion_recipes.py` + `references/motion-playbooks.md` (easing canon, duration scale, per-surface choreography, reduced-motion guard always). Domain playbooks (`references/domain-playbooks.md`, 8 industries) add trust signals and domain cliches to refuse at DIRECTION. `scripts/token_export.py` generates CSS/Tailwind/W3C-JSON/Figma tokens from DESIGN.md so record and code cannot drift. All gates are also MCP tools via `scripts/mcp_server.py` (stdio JSON-RPC, 9 tools).
- Native binaries carry the checks too (2026-11-28 Rust/Go round): the Rust detector binary has `apca`, `design-check` and `design-gate` subcommands (parity-verified against the Python tools), the Go binary has `apca`, and Rust deep now runs `--shot` itself (PNG decode + centroid detection, parity-verified). `scripts/fuzz_parity.py` differential-fuzzes all four detector implementations (Python/Rust/Go/WASM) on mutated inputs; parity claims must survive it. A WASM demo lives at docs/demo/ in the repo; release binaries for 4 platforms build via .github/workflows/release-binaries.yml on tag push.
- The user's eye outranks every score. When the user calls a result slop, flat, or mainstream, that verdict is data: ask what direction they want (or take their reference) instead of defending with numbers or rebuilding the same direction harder.
- Modern means current platform craft (OKLCH, fluid type, container queries, native dialog, view transitions) AND current visual energy when the audience expects it (rich imagery, color blocking, depth, motion with meaning). Pick per audience, record the pick in DESIGN.md, execute it fully.

## Setup (once per session)

1. Start or resume the session. The skill runs five phases, START to STOP, each holding modes with choice points (full catalog in `references/modes.md`). Run `python3 scripts/mode.py init <project>` once, then move with `mode.py set`, present numbered options at each choice point, and record every pick with `mode.py choose` before acting. `gas`, `lanjut` or `terserah` means take the recommended option and record it as delegated. Announce `slopbane active: <phase>/<mode>.` once. Session styles inside BUILD: `during` (build with the rules, close with the gate) and `after` (numbered audit first, edit only approved numbers).
2. Read `references/direction.md`. Recognize the surface kind (landing, dashboard, commerce, docs, tool) and research its category references per `references/category-references.md` before the direction round: for Operate and Read surfaces collect 3-5 real references and record the extracted grammar in DESIGN.md; category grammar leads layout, density and status semantics there, anti-convergence leads on Persuade surfaces. Write the Design Read. Load or create `PRODUCT.md` and `DESIGN.md` in the project (templates in `templates/`). When no direction exists, profile the project with `python3 scripts/project_profile.py <project>` (surface kind, existing colors/fonts, mood), run `python3 scripts/concept_seed.py --mode <mode> --seed "<project>" --surface <surface>` (add `--mix` to fuse two worlds, `--avoid-used` + `--register-used` so consecutive projects do not converge), generate color from the assigned world with `python3 scripts/palette.py --world <world> --seed "<project>" --surface <surface>` per `references/palette.md` (on Operate surfaces add `--category-first`: the category visual profile owns theme/density/type class, the world supplies only the accent), and follow its procedure. A direction the user pins whole beats the roll.
3. For an existing project, read `references/redesign.md` and run `python3 scripts/project_audit.py <project>` before any edit. State preserve or replace in one line, screenshot before, and write `REDESIGN-PLAN.md` from the template.
4. Before any UI edit read `references/ui-slop.md`. Before any code edit read `references/code-slop.md`. Before copy read `references/copy-slop.md`. Before assets read `references/assets.md`.
5. After edits run the detector: prefer the Rust binary `scripts-rust/bin/slopbane <changed paths>` (fastest), else the Go binary `scripts-go/bin/slopbane` (on Windows `slopbane.exe`), else `python3 scripts/slopbane.py <changed paths>` (paths relative to this skill folder). All three run the same 89 rules with identical findings and exit codes (parity-tested). Exit 2 means findings need a fix or a one-line justification. Then run `python3 scripts/deep_scan.py <project>` for the system-level fingerprints (tokens, skeleton, copy genericness, code AST, screenshot palette with `--shot`), and in `zero` mode loop both scanners with the recipes in `references/fixes.md` until 0 blocking findings and the deep vibe score is at or under 40 (max 5 rounds, suppression never counts as a fix). On legacy projects use `--baseline <file>` so only new findings gate the slice, `--fail-over <score>` for a CI threshold, `--cache <file>` for incremental rescans, and `--sarif` for GitHub code scanning.
6. Run the visual verify from `references/visual-verify.md` before any gate PASS: screenshot every shipped surface at desktop and phone width, score the render with the Judge rubric (typography, hierarchy, rhythm, placement, palette, artifacts, affordances, mobile composition), and fix or justify every P0 and P1 in writing. A clean detector score never substitutes for looking at the render.
7. Close with the report format in `references/gates.md`.

One-prompt default: when the user asks for a finished result in one prompt, run the whole flow without stopping between phases (intake from the prompt plus `project_audit.py` facts, direction round seeded with the project name, audience and stack, build, verify including the visual verify, gate). Treat the explicit one-prompt request as delegation for the direction pick and record it as delegated; spend approval and preserve-or-replace on a live project still need the user. Draw palette and type candidates from the objects in the audience world recorded in PRODUCT.md, and reject any candidate matching a stock font pairing or familiar palette from `references/vibe-tells.md` before building.

## Modes (name one, or describe the outcome)

Session control: `menu` (modes of the current phase), `status`, `resume`, `stop`. Full catalog with choice points in `references/modes.md`. State lives in `<project>/.slopbane/session.json` via `scripts/mode.py`. Every mode has a character in `references/characters.md` (name, voice, signature move, refusals, entry and exit lines): speak in character while the mode is active, say the entry line once per mode switch in the user language, honor the refusals as hard stops, and never let character override the gates or a pinned brief. Character is behavior, not costume: no mascots, no emoji, no catchphrases.

START: `start` The Doorman (new / redesign / audit / resume choice), `intake` The Interviewer (PRODUCT.md facts, content ask-gate).

DIRECTION: `direction` The Cartographer (Design Read, dial presets), `seed` The Gambler (concept_seed round: assigned, challengers, reroll, register, pin own), `assets-plan` The Treasurer (approve total, reduce, free fallback, none).

BUILD: `build` The Builder, `redesign` The Surgeon (preserve or replace, per-slice apply/skip/rollback), `unslop` The Archaeologist, `code` The Smith, `copy` The Editor, `bolder` The Amplifier, `quieter` The Muter, `distill` The Reducer, `layout` The Architect, `typeset` The Typesetter, `colorize` The Colorist, `animate` The Choreographer, `delight` The Jeweler, `overdrive` The Maximalist, `polish` The Finisher, `harden` The Stress Tester, and `fix [numbers]` (approved audit numbers only, then re-run detector and gate).

VERIFY: `audit` The Inspector (numbered findings, no edits), `critique` The Judge (cognitive load, Nielsen, P0 to P3), `detector` The Scanner, `deep` The Analyst (deep_scan.py subscores: tokens, structure, copy, code, shot), `zero` The Purist (fix loop to 0 blocking findings and deep score under threshold, recipes in `references/fixes.md`), `clickthrough` The Walker, `a11y` The Advocate.

STOP: `gate` The Gatekeeper (PASS/FAIL report, then ship / fix / baseline / stop choice), `handoff` The Archivist, `stop` The Closer. Session control speaks as The Navigator.

## Non-negotiables

- A pinned brief beats every warning here. Redirecting a clear brief toward your taste is failure.
- Never invent stats, testimonials, prices, capabilities or proof. Label stand-ins.
- Never spend on assets outside a confirmed total or a user-stated cap. Never connect a provider or add a dependency without asking.
- Never claim a check that did not run. A gate that could not run is reported as not run.
- Comments-only passes never touch executable code.
- Reports, questions and plans go in the user language. Page copy stays in the page language. Rule ids, file names and gate tokens stay verbatim.

## References

- `references/modes.md` five phases START to STOP, mode catalog, choice protocol, session state
- `references/characters.md` one character per mode: voice, signature move, refusals, entry and exit lines
- `references/direction.md` Design Read, dials, anti-convergence round, content ask-gate, liveliness levers
- `references/redesign.md` existing projects: preserve versus replace, inventory, migration slices, regression, rollback, severity tiers, and the rescue flow for finished-but-slop projects (audit, classify, research the category flow online, replace the whole visual system, anti-imitation check)
- `references/ui-slop.md` UI tells by tier, mobile reflow, borrowed-parts audit
- `references/code-slop.md` comments, naming, structure, error honesty, swap test, AI-text removal pass (narration comments, commented-out code, emoji, placeholder identities, AI-voiced strings)
- `references/copy-slop.md` buzzwords, CTAs, sentence tells, voice
- `references/assets.md` provider registry P1 to P6, asset plan, cost ledger, style family
- `references/gates.md` modes, six gates, critique scoring, report format
- `references/agents.md` install matrix and plugin doors for Claude Code, Codex, Antigravity, Muse, OpenCode, Hermes and others
- `references/fixes.md` per-rule fix recipes for all 89 rules plus deep_scan subscores, and the zero loop procedure
- `references/vibe-tells.md` vibe-coding fingerprint catalog per stack (Tailwind, shadcn, lucide, copy, React/TS, any language)
- `references/visual-verify.md` mandatory render check before gate PASS: screenshot procedure, Judge rubric, familiar-look catalog
- `references/category-references.md` recognize the surface kind and research 3-5 category references before the direction round; category grammar leads on Operate/Read surfaces
- `references/palette.md` color fitted to the project world: role-based palette generation, WCAG contrast discipline, familiar-palette rejection
- `references/modern-polish.md` the layer between correct and current: spacing scale, layered surfaces, type scale, chart craft, specific microcopy, the dated look
- `references/build-spec.md` spec-first building: shell map, 24-column grid positions, density dial, token table, copy deck, chart per data shape, required states
- `references/typography.md` type choice without stock pairings, scale ladder, text placement on the grid, no filler microcopy
- `references/benchmark.md` honest capability comparison against comparable open skills
- `references/taste.md` the frontend judgment layer: one memorable decision, deletions as design, one dominant element, density contrast, type with a voice; five-question taste audit at visual verify (FAIL = P1 even with green scores)
- `references/component-gallery.md` component-level grammar from component.gallery first (free, no account): extract behavior, never pixels, record borrowings in DESIGN.md; optional reference MCP as supplement only, anti-imitation rule
- `references/fingerprint.md` the AI fingerprint catalog by layer (production leftovers, type, color incl. second-wave palettes, layout, motion, copy, code voice) with the de-fingerprint pass order and deploy checklist
- `references/freshness.md` the identity layer above category grammar: signature data treatment, material decision, motion signature, anti-convergence vs the category flagship, freshness audit (FAIL = P1)
- `references/character.md` the character sheet: temperament, material, motion temperament, signature move, forbidden moves; character test at visual verify (FAIL = P1)
- `references/modern-ui.md` modern as technique not costume: OKLCH, fluid type, container queries, native dialog/popover, view transitions, designed focus/selection/scrollbar, hand-coded checklist
- `scripts/ai_text_scan.py` AI-text-in-code removal worklist (report only): narration comments, commented-out code, emoji comments, placeholder identities, AI-voiced strings, banner comments, each with file, line and suggested action
- `scripts/fingerprint_scan.py` one ranked AI-fingerprint report merging detector, deep scan and the AI-text worklist, sorted by visibility tier (production leftovers first)
- `scripts-rust/wasm/slopbane.wasm` + `slopbane.js` the detector in the browser: `loadSlopbane(url)` then `scan(name, text)` returns the CLI `--json` shape (parity-tested)
- `scripts-rust-deep/bin/slopbane-deep` Rust port of the deep scan (tokens, structure, copy, JS code at identical subscores, ~3-4x faster; Python-AST and `--shot` stay in `deep_scan.py`)
- `scripts-go/bin/slopbane` fast detector (Go, stdlib only, source in `scripts-go/main.go`, rebuild with `scripts-go/build.sh`): same 89 rules, parallel scan, `--json`, `--sarif`, `--list-rules`, `--baseline`, `--fail-over`, `--cache`, `--jobs`, exit 0 clean, 2 findings, 1 error. Prebuilt binaries for linux/amd64, windows/amd64, darwin arm64 and amd64.
- `scripts-rust/bin/slopbane` fastest detector (Rust, source in `scripts-rust/src/main.rs`, rebuild with `scripts-rust/build.sh`): identical rules, findings, flags and exit codes as the Go build (parity-tested on fixtures and a generated corpus), roughly 4x faster than Go in local benchmarks, smaller binary. Prebuilt for linux/amd64; other platforms build from source with a Rust toolchain.
- `scripts/slopbane.py` the same detector in Python 3 stdlib, for machines without a matching binary
- `scripts/selftest.py` install verification: binaries, three-way detector parity, WASM parity, deep parity, known scores, deep_scan discrimination, mode lifecycle, seed determinism (49 checks)
- `scripts/catalog_search.py` searchable design catalog: style, palette and type candidates per project kind (`--kind`, `--mood`, `--search`); query before the direction round
- `scripts/character_sheet.py` deterministic character sheet per project (temperament, material, motion, signature, forbidden moves); record in DESIGN.md
- `scripts/icon_fetch.py` real brand marks from pinned CC0 sources (full-colour logos, simple-icons) with `icons-credits.json`; nominative use only
- `scripts/gate_install.py` installs the CI + pre-commit gate into a project (`templates/github-actions/`, `templates/pre-commit/`, `templates/githooks/`); `--baseline` for legacy projects
- `scripts/autofix.py` mechanical auto-fixes for the zero loop (em-dash, throat-clearing, arrow-link, emoji-bullet, tiny-text, side-tab, gradient-text, pill-everything; buzzword report-only); dry-run by default, `--write` applies
- `scripts/browser_gate.mjs` real-browser gate (headless Chromium, 4 widths: console errors, overflow, broken images, dead links; `--shots` capture) + `scripts/shot_diff.py` screenshot regression + deep_scan `--shot` rendered-palette audit (neon share)
- `scripts/component_lint.py` component behavior checks (Escape, aria, labels, real buttons); `scripts/convergence.py` cross-project fingerprint registry; `mode.py init` scaffolds DESIGN.md
- audit pack: `motion_audit.py`, `token_drift.py`, `phash.py`, `skeleton.py`, `icon_check.py`, `state_check.py`, `voice_drift.py` (see references/audits.md); browser gate also measures rendered text contrast
- `scripts/design_check.py` + `references/design-rules.md`: measurable execution rules (4px spacing scale, type ladder/line-height/tracking, WCAG contrast, heading hierarchy, button touch targets, layout grid)
- `scripts/deep_scan.py` system-level scan: design-token discipline, page-skeleton fingerprint vs canonical templates, copy genericness index, Python AST + JS/TS code analysis, screenshot palette via `--shot` (stdlib PNG decode). Prints a vibe score with subscores; `--json`, `--fail-over`, `--score-only`
- `scripts/mode.py` session state: init, menu, set, choose, next, status, stop, resume (prints the mode character and entry line)
- `scripts/concept_seed.py` anti-convergence direction assignment, 36-world catalog, `--reroll`, `--register safer|bolder`, `--surface`, `--mix`, `--avoid-used`, `--register-used`
- `scripts/palette.py` project-fitted palette from the assigned world: role colors, WCAG contrast pairs, familiar-combo rejection, CSS variables; `--category-first` lets the category visual profile own the palette on Operate surfaces
- `scripts/project_profile.py` project recognition: surface kind, existing colors/fonts, mood keywords, next commands
- `scripts/project_audit.py` existing-project inventory: stack, pages, components, fonts, colors, detector score per file
- `scripts/install.py` multi-agent folder installer, `--agent`, `--scope project|global`, `--dry-run`, `--remove`
