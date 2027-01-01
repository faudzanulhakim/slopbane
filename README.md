# slopbane

**Version 2.3.0** · MIT · An anti-template skill for AI coding agents.

slopbane keeps generated interfaces, source code, and product copy from reading as AI templates. It settles a product-specific direction before building, holds every visual and structural choice to a purpose test, verifies the result with two deterministic scanners, and closes with a PASS/FAIL gate report backed by evidence.

Everything runs offline. No API key, no network, no dependencies: Python 3 standard library for the scripts, plus prebuilt Rust and Go detector binaries for speed (all builds produce identical findings, parity-tested).

## Install (one command)

```bash
git clone https://github.com/faudzanulhakim/slopbane.git
cd slopbane
python3 install.py
```

That is the whole install. With no flags the installer auto-detects your agents (Antigravity, Codex, and Claude when none are detected), installs globally, registers all thirteen entries (`/slopbane`, `/slopbane-start`, ..., `/slopbane-lite`), writes the Antigravity discovery manifest, and verifies completeness before reporting success. An incomplete install exits non-zero and names what is missing. Explicit form, same result:

```bash
python3 install.py --agent antigravity,codex,claude --scope global --force
```

Do not copy `skills/slopbane/` by hand and do not use a generic skill installer for this repo: a bare folder copy surfaces only `/slopbane` and none of the mode entries. No selftest run is needed to install; the installer verifies itself. Start a new agent session afterwards so the skills load. Other agents, project scope, plugin doors, and removal: see [Install routes](#install-routes) below.

## What it does

- **Direction before building.** A one-line Design Read (surface, audience, visual language, ENERGY/RHYTHM/MOTION dials, visitor mode), an anti-convergence round that excludes the category default and its predictable opposite, and `PRODUCT.md` + `DESIGN.md` written into the project from templates.
- **A session flow with choices.** Five phases (START, DIRECTION, BUILD, VERIFY, STOP) holding 31 modes. Every mode ends at a choice point with numbered options; picks are recorded in `<project>/.slopbane/session.json` so any agent can resume the session. Every mode has a character: a behavioral contract for voice, signature move, and hard refusals.
- **Two deterministic scanners.** A 157-rule line detector (Rust, Go, and Python builds, identical findings including baseline keys) covering UI tells, code shape, and copy. A deep scanner measuring design-token discipline, page-skeleton match against canonical templates, copy genericness, code AST shape, and screenshot palette.
- **Looseness calibration (2026-12-06).** The detector measures instead of raising bars: copy rules fire only on visible copy, counting rules need absolute count AND density, copy purpose rules are purpose only above a measured dose bar (advisory below), and hard/UI rules scope to real content (decorative images, internal inputs, attributed quotes, statistics eyebrows are not flagged as the things they are not). Gate bars stay 10/25/40. On the frozen production snapshots the detector goes tailwindcss.com 62 -> 7 and stripe.com 57 -> 9 while slop fixtures stay 100/FAIL. Deep scan is a separate, not-yet-calibrated slice.
- **Copy-lint gate.** Four copy rules in the detector (`slop-word`, `stock-phrase`, `copy-residue`, `copy-brand-word`) plus `scripts/copy_lint.py`, which runs the copy catalog and its budgeted devices (two-fragment headings, number pairs, contrast frames, negation runs, virtue words, `failAt = max × 2 + 1`) as ship-gate step 5c2b in the full gate. English catalog only in v1.
- **Starter frame + sections library (Persuade, v1.5.0).** `starter/starter.html` + `starter/starter.css` is a structural frame, not a look (placeholder tokens that fail spec compliance if shipped); `kickoff.py` copies it onto landing/commerce projects and scaffolds a `## Starter` section plan in DESIGN.md. `sections/sections-library.md` holds 20 section recipes + 5 page plans, chosen from the Job + direction with a one-line reason — never dealt. The ship gate runs the layout check as step 2d (full gate only, starter projects only): screen discipline, grid edges, hero fold, nav overflow, section repetition, plan conformance, and a hero headline stress test across 7 widths.
- **A fix loop to zero.** Every rule has a concrete fix recipe. The `zero` mode loops scan, fix, rescan until there are 0 blocking findings and the deep vibe score is under threshold (max 5 rounds; suppression comments never count as a fix).
- **Redesign of finished projects.** Inventory first, preserve-or-replace stated in one line, migration in per-commit slices with rollback, baseline gating so legacy findings outside the slice do not block it, and a regression pass before reporting.
- **Interaction effects with a budget.** Ten framework-agnostic recipes (magnetic button, spotlight card, tilt card, scroll reveal, sticky header, hover feedback, dropdown menu, custom cursor, smooth scrolling, back to top) in `skills/slopbane/references/interaction-effects.md`: at most one signature pointer effect per surface, keyboard/touch/reduced-motion contracts, transform/opacity and one-rAF discipline.
- **Commerce patterns with a budget.** Seven framework-agnostic recipes (liquid glass price box, shimmer button, fly to cart, image hover swap, promo marquee, quick view, sticky add to cart) in `skills/slopbane/references/commerce-patterns.md`: at most one signature commerce pattern per page, real price and promo data only, keyboard/touch/reduced-motion contracts, transform/opacity discipline.
- **Three.js 3D with a budget.** One scene per page with a named job (product viewer, spatial data, one physical hero object) in `skills/slopbane/references/threejs-3d.md`: decorative particles, globes, and blobs refused, lazy load, pixelRatio cap, pause offscreen and on hidden tab, dispose on teardown, scroll never trapped, poster and reduced-motion fallbacks, React Three Fiber only on existing React stacks.
- **Dashboard charts with honest data.** Recharts on React stacks, equivalent library elsewhere, in `skills/slopbane/references/dashboard-charts.md`: chart type chosen by the question, one dominant chart and a compact metric line instead of KPI card grids, honest axes and units, real data with source and time range, token colors in dark and light, accessible data table beside every chart.
- **Critique loop and rendered probe.** Before any UI is called done, `skills/slopbane/references/visual-critique-loop.md` requires written findings on desktop and mobile screenshots, a fix pass, and a re-screenshot, two rounds maximum before the owner's verdict; dashboards and tools also run `skills/slopbane/scripts/rendered_probe.mjs`, a WARN-only box-density probe that measures geometry and computed styles, never class names.
- **States, scale, and motion budgets.** `skills/slopbane/references/component-states.md` designs every component state (loading through selected) or marks it not applicable, `skills/slopbane/references/type-spacing-scale.md` fixes one type ladder and one spacing scale as tokens, and `skills/slopbane/references/motion-budget.md` fixes duration and easing numbers per kind with at most 3 simultaneous animations per viewport and one signature motion per page.
- **Reference dataset and fresh-account test.** `skills/slopbane/references/reference-dataset.md` keeps reference research as recorded, expiring evidence instead of a moodboard, and `skills/slopbane/references/fresh-account-test.md` proves a release on a fresh account: clean one-command install, all 13 entries verified, a standard landing plus dashboard brief with no coaching, and the owner's benchmark-class judgment as the pass criterion.
- **Universal stack.** Direction, tokens, component contracts, and interaction behavior are framework-independent (`skills/slopbane/references/universal-stack.md`): HTML/CSS/JS, React, Vue, Svelte, Angular, PHP/Laravel/WordPress, Django/Flask, Go templates, Rails, Razor/Blazor, Spring/Thymeleaf, and static sites. The existing project stack wins; no migration for design, no assumed React/Next/Tailwind default.
- **Honesty rules.** No invented statistics, testimonials, customers, or proof. Stand-ins are labeled in code and in the report. No check is claimed unless it ran.

## Install routes

The one command at the top is the official route. Pick one route per agent. The full install matrix, plugin doors, and trust notes live in `skills/slopbane/references/agents.md`.

### Route 1: folder installer (all agents)

```bash
python3 install.py                                   # one-shot global, auto-detect
python3 install.py --agent <agent> --scope project   # or --scope global
python3 install.py --list                            # show supported agents
python3 install.py --agent opencode --scope global --dry-run
```

Supported agents: `claude`, `codex`, `antigravity`, `opencode`, `cursor`, `cline`, `amp`, `gemini`, `hermes`, `copilot`, `kimi`, `deepseek`, `muse`, `kilo`, `qoder`, `pi`, `qwen`. The installer copies the skill folder, generates every mode entry, writes pointer files where an agent expects them, warns on name collisions, verifies all thirteen entries (and the Antigravity discovery manifest on global installs), and can remove everything again with `--remove --agent <agent>`. If verification fails on an older manual install, re-run with `--force`.

### Route 2: plugin manifests (native doors)

This repo ships plugin manifests for Claude Code (`.claude-plugin/`), Codex (`.codex-plugin/`), Cursor (`.cursor-plugin/`), Kimi (`.kimi-plugin/`), Qoder (`.qoder-plugin/`), Cline (`.cline-plugin/` plus `package.json` fields), Oh My Pi (`.omp-plugin/`), Pi (`package.json`), and Muse (`plugin.json`). Point the agent's plugin or marketplace command at this repo folder or its git URL.

### Not a route: manual copy

Copying `skills/slopbane/` into a skills directory by hand, or letting a generic skill installer copy it, is not a complete install: only `/slopbane` surfaces, the twelve mode entries and the Antigravity discovery manifest never land. Always run `install.py`.

### Verify the install

Nothing extra to run: the installer prints `install verification: PASS - 13 entries ...` and exits non-zero if anything is missing. The full selftest (`python3 skills/slopbane/scripts/selftest.py`, about 390 checks) is a development check for contributors, not an install step.

## Usage

Start a session in any project:

```bash
python3 skills/slopbane/scripts/mode.py init <project>
python3 skills/slopbane/scripts/mode.py menu <project>
python3 skills/slopbane/scripts/mode.py set <project> --mode seed
```

Then invoke the skill in your agent (for example `/slopbane` or by asking for anti-template work) and follow the mode flow. The agent announces the active phase and mode, presents numbered options at each choice point, and records every pick before acting. Answering `gas`, `lanjut`, or `terserah` delegates to the recommended option. Mandatory points (project kind, direction pick, spend approval, preserve or replace, ship or fix) are never auto-picked without you or an explicit delegation.

### Slash commands

Every mode is manually invocable from the slash menu. `install.py` generates the command files in each agent's own format (Claude Code and OpenCode markdown, Cursor/Kilo/Qoder markdown, Gemini CLI TOML, Qwen Code markdown, Copilot `.prompt.md`, Pi prompt templates) at project and global scope; the plugin route ships the same files in `commands/`. Antigravity gets one sibling skill per mode plus a discovery manifest at `~/.gemini/config/skills.json` and copies under `~/.agents/skills/`, so a single global install surfaces all thirteen skills in the slash menu. Cline and Kimi expose skills by name and need no file: `/slopbane` resolves from the skill name. Codex uses `$slopbane` or the `/skills` picker. Amp, DeepSeek and Hermes load the skill by description match.

| Command | What it runs |
| --- | --- |
| `/slopbane` | Main entry. First word picks the mode, no mode means `start`. |
| `/slopbane-start` | Full flow on a new surface: reference research, direction round, build spec, build, gates. |
| `/slopbane-direction` | Direction round only: research, seed roll, direction cards, user picks, decision recorded. |
| `/slopbane-build` | Build from an already recorded direction and build spec in DESIGN.md. |
| `/slopbane-redesign` | Existing project: inventory first, then redesign slice by slice with the preservation list. |
| `/slopbane-unslop` | Audit an existing UI/code/copy surface and fix findings in tier order. |
| `/slopbane-code` | Code fingerprint pass only (detector code rules + code-slop reference). |
| `/slopbane-copy` | Copy pass only (ai_text_scan + copy-slop reference). |
| `/slopbane-bolder` | Raise the energy of an existing surface without changing its direction. |
| `/slopbane-quieter` | Lower the energy of an existing surface without changing its direction. |
| `/slopbane-overdrive` | Maximum-energy pass without changing direction. |
| `/slopbane-gate` | Run the full gate stack on the target and report PASS/FAIL with evidence. |
| `/slopbane-lite` | Token-light entry: reads only `references/lite.md`, 3 research sources, max 2 references, one screenshot pass, gate once, no full selftest. Same quality bar. |

Run the scanners directly at any time:

```bash
skills/slopbane/scripts-rust/bin/slopbane <changed paths>        # fastest detector (Rust)
skills/slopbane/scripts-go/bin/slopbane <changed paths>          # fast detector (Go)
python3 skills/slopbane/scripts/slopbane.py <changed paths>      # same detector (Python)
python3 skills/slopbane/scripts/deep_scan.py <project>           # system-level scan
python3 skills/slopbane/scripts/deep_scan.py <project> --shot screenshot.png
```

Exit codes: 0 clean, 2 findings over threshold, 1 error. Detector options: `--json`, `--sarif`, `--list-rules`, `--baseline <file>`, `--fail-over <score>`, `--cache <file>`, `--jobs <n>`. Deep scan options: `--json`, `--score-only`, `--fail-over <score>` (default 40), `--shot <png>`.

## Scripts

| Script | Purpose |
|---|---|
| `scripts-rust/bin/slopbane` | Fastest detector (Rust), 157 rules, parallel scan, cache, SARIF. Identical findings to the Go and Python builds (parity-tested), about 4x faster than Go locally. Prebuilt for linux/amd64; source in `scripts-rust/src/main.rs`, rebuild with `scripts-rust/build.sh`. |
| `scripts-rust/wasm/slopbane.wasm` + `slopbane.js` | The same detector compiled to WebAssembly for the browser. `loadSlopbane(url)` then `scan(name, text)` returns the CLI `--json` shape (parity-tested). Rebuild with `scripts-rust/build-wasm.sh`. |
| `scripts-rust-deep/bin/slopbane-deep` | Rust port of the deep scan: tokens, structure, copy and JS code subscores identical to `deep_scan.py`, about 3-4x faster. Python-AST code analysis and `--shot` PNG analysis stay in `deep_scan.py`. Source in `scripts-rust-deep/src/main.rs`, rebuild with `scripts-rust-deep/build.sh`. |
| `scripts-go/bin/slopbane` | Fast detector, 157 rules, parallel scan, cache, SARIF. Prebuilt for linux/amd64, windows/amd64, darwin arm64/amd64. Source in `scripts-go/main.go`, rebuild with `scripts-go/build.sh`. |
| `scripts/slopbane.py` | The same 157-rule detector in Python 3 stdlib, for machines without a matching binary. |
| `scripts/deep_scan.py` | System-level scan: token discipline, skeleton fingerprint, copy genericness index, Python AST and JS/TS code analysis, screenshot palette. Prints a vibe score with subscores. |
| `scripts/mode.py` | Session state: `init`, `menu`, `set`, `choose`, `next`, `status`, `stop`, `resume`. Prints the mode character and entry line. `stop` runs the full gate and records the verdict, refusing to stop while the gate FAILs. |
| `scripts/gate_state.py` | Stop-hook gate state: change-counted rounds, waivers, anti-trap valves, session budget. Shared by `ship_gate.py` and `hooks/hook_stop_gate.py`. |
| `scripts/concept_seed.py` | Anti-convergence direction assignment from a 52-world catalog, taste-profile aware. `--reroll`, `--register safer\|bolder`, `--json`. |
| `scripts/project_audit.py` | Existing-project inventory: stack, pages, components, fonts, colors, detector score per file. |
| `scripts/install.py` | Multi-agent folder installer. No flags = one-shot global install with auto-detect and completeness verification. `--agent`, `--scope project\|global`, `--dry-run`, `--remove`. |
| `scripts/selftest.py` | Development selftest, about 390 checks. Not an install step. |
| `scripts/kickoff.py` | One-command build start: rolls the seed, prints the reference hunt plan, scaffolds DESIGN.md, runs the strict design gate. |
| `scripts/ship_gate.py` | The single hard exit: design_gate --strict + detector (score <= 10, zero hard/purpose) + mandatory rendered-DOM gate (detector and deep_scan on the rendered DOM, render_check geometry) + liveliness dials (ENERGY/RHYTHM/MOTION declared in DESIGN.md, measured on the build; skipped when no dials are declared; `Lever:` lines add self-chosen strictness, and three declared-and-PASSed dials may serve as the alternative leg for the evidence-mass requirement in counterweight 5b1) + stop hook gate (fast subset on stop, 3 change-counted rounds, waivers in `.slopbane/waivers.json`, `--done` to close on the user's words) + design_check + deep_scan with mandatory-screenshot centroid audit (vibe <= 25, genericness <= 40, rigidity < 3) + data_realism + taste-conflict check + reference clone distance + skeleton band/clone + rendered tidiness. A build is not done until this passes. |
| `scripts/dial_check.py` | Liveliness dials: measures ENERGY/RHYTHM/MOTION declared in DESIGN.md against the build (section variety plus spacing/layout variety, shipped motion via dial_motion.mjs including sticky pins, animation-name variety and scroll-snap, type hierarchy steps, focal singleness and hue discipline from the rendered styles), plus `Lever:` lines (focal/accent FAIL, whitespace/hierarchy warn, motif never measured). Exit 0 pass/skip, 2 mismatch, 1 infra error. |
| `scripts/builder_brief.py` | Turns a filled DESIGN.md into a compact paste-ready BUILD SPEC block for builders and other agents. |
| `scripts/design_gate.py` | 30 checks. Fails a build whose DESIGN.md lacks researched shipped references, synthesis and upgrade thesis, physical continuity past the hero, real evidence assets, section rhythm variation, palette source, screenshot critique, visual traits, material system, valid token frontmatter, known gaps, or a recorded direction decision. `--strict` also requires captured reference screenshots. |
| `scripts/design_check.py` | Measurable design rules on the built surface: spacing scale, type hierarchy, contrast (incl. APCA), touch targets, rhythm. |
| `scripts/skeleton_gate.py` | Page-skeleton similarity against previously shipped builds; fails near-clones. |
| `scripts/divergence.py` | Distance of a build from the slop corpus; fails template-close results. |
| `scripts/comp_spec.py` + `capture_spec.mjs` + `comp_gate.py` + `build_phase.py` | Comp-led path: measure a supplied example (image or live page), build in gated phases, verify with SSIM + masked mismatch + region veto. |
| `scripts/render_check.mjs` | Rendered-truth geometry checks in a real browser engine (contrast, padding, orphan lines). |
| `scripts/taste_profile.py` | Records accepted/rejected direction families per user; the seed roll warns on conflicts. |
| `scripts/finish_review.py` | Cold finish-review ledger: ship / fix / rebuild verdicts with fix items carried forward. |
| `scripts/repo_check.py` + `ignore_audit.py` + `wiring.py` | Repo self-lint: version lockstep, stale suppression (waiver rot) audit, lost-connection detection after edits. |

## Examples

| Fixture | Line detector | Deep vibe score |
|---|---|---|
| `examples/slop-sample.html` (deliberate slop) | 100/100, 31 findings | 0 (no token or copy system to measure) |
| `examples/vibe-sample.html` (stock Tailwind/shadcn landing) | 100/100, 25 findings | 43 (tokens 55, structure 55, copy 50) |
| `examples/vibe-fixed.html` (the same product after the zero loop) | 0/100, 0 findings | 5 |
| `examples/clean-sample.html` | 0/100 | 0 |

The skill also scans itself: this repo gates on `.slopbane-baseline.json`, so CI fails only on findings that are new against the baseline. The recorded baseline covers intentional fixtures and docs that must name the banned words they hunt; every suppression carries a one-line justification, and `ignore_audit.py` flags suppressions that no longer match anything.

## Before / after

Same product, built twice. The test webs live in [docs/showcase/](docs/showcase/) - open them in a browser. **Before** was built the default way, with no slopbane rules applied: a straightforward first pass, exactly what an unguided model ships. **After** is the same product built under the full slopbane flow - reference screenshots viewed and measured, DESIGN.md gate passed, material system committed.

### Pair 1: Panggung, an event ticketing platform

Before (100/100, 21 findings):

![before: Panggung built the default way - purple gradient hero, emoji icons, countdown, strikethrough prices](docs/img/before-ticketing.png)

After (23/100: 2 false positives on embedded poster data, 3 advisories, 0 purpose or quality findings):

![after: Panggung rebuilt from viewed DICE/Eventbrite/Songkick references - pure black, one accent with two jobs, square posters, price last](docs/img/after-ticketing.png)

### Pair 2: Ruma Node, a local smart home hub

Before (88/100, 15 findings): [docs/showcase/before-ruma-node.html](docs/showcase/before-ruma-node.html)

The default way: sidebar, purple gradient hero, emoji stat cards, one chart, a device table. It could be any product.

![before: Ruma Node built the default way - sidebar, purple gradient hero, emoji stat cards, one chart](docs/img/before-ruma-node.png)

After (7/100, 3 style advisories, 0 hard or purpose findings): [docs/showcase/ruma-node.html](docs/showcase/ruma-node.html)

![after: Ruma Node as a living floor plan - rooms glow by light state, one amber accent, calm dark warm ground](docs/img/after-ruma-node.png)

The direction was derived from researched references instead of an embedded template list. The floor plan as interface came from a viewed [Home Assistant wall dashboard](https://silenthetaeron.com/home-assistant-dashboard-pt-1/), color as code with one loud accent from [Teenage Engineering OP-1 field](https://teenage.engineering/products/op-1), and the object that disappears into the home from IKEA DIRIGERA. The result is a living top-down floor plan that glows by each room's real light state. Clicking a room opens its dimmer, AC, and lock controls. Mode Malam dims the house room by room and locks the front door on the plan. The energy total answers every touch. Calm dark warm ground, one amber accent, asymmetric radii, spring press feedback. The repo owner approved this build on sight, then asked for one softening pass because it still felt slightly stiff. Both verdicts are part of the evidence.

## Repository layout

```text
skills/slopbane/        the skill (SKILL.md, references/, scripts/, scripts-go/, scripts-rust/, scripts-rust-deep/, templates/, examples/, commands/)
commands/               slash command files for the plugin route (main entry + per-mode)
docs/                   showcase builds (before/after test webs) and the WASM demo
cli/                    npm bin entry for the plugin shell
hooks/                  post-edit advisory hook + Stop hook gate (Claude Code plugin route)
install.py              multi-agent folder installer
plugin.json             Muse plugin manifest
package.json            Pi / Cline package fields
.claude-plugin/         Claude Code plugin + marketplace manifests
.codex-plugin/          Codex plugin manifest
.cursor-plugin/         Cursor plugin + marketplace manifests
.kimi-plugin/           Kimi plugin manifest
.qoder-plugin/          Qoder plugin manifest
.cline-plugin/          Cline plugin entry
.omp-plugin/            Oh My Pi marketplace manifest
.agents/plugins/        generic agents marketplace manifest
```

## Requirements

- Python 3.9 or newer (standard library only) for the scripts.
- The prebuilt detector binary for your platform, or Go 1.23+ to rebuild it with `scripts-go/build.sh`, or a Rust toolchain to rebuild the fastest detector with `scripts-rust/build.sh`. The Python detector covers machines without a matching binary.
- No network access and no API key for the core skill. Image generation, if used, happens only inside a confirmed asset plan with tools you already connected.

## License and attribution

MIT. See `LICENSE`.

`skills/slopbane/references/benchmark.md` compares capabilities honestly against comparable open skills, including where they are stronger.
