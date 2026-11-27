# Benchmark: slopbane against the field

An honest capability comparison against the three sources this skill synthesizes. Claims here are limited to what was observed in those repos on 2026-11-27 and what slopbane ships and tests locally. Where another skill is stronger, this file says so.

## The field

- **anti-slop** (upstream A, MIT): 40 rules in three tiers, Design Read, ENERGY/RHYTHM/MOTION dials, Delivery Gate, six skills. Its code skill covers comments only. No local detector binary; detection is model judgment against the rule text.
- **upstream B** (upstream B, Apache-2.0): 24 commands, four visitor modes, PRODUCT.md and DESIGN.md, craft-floor bans, anti-convergence concept seeds, critique rubric, and a deterministic detector (README states 62 rules; the repo registry contains about 72 rule ids including test packs). Detector runs via npx. UI-focused; no code-shape AST analysis, no token-discipline scoring, no copy genericness index.
- **upstream C** (upstream C, MIT): picture-first unslop with a provider registry, content ask-gate, eight-step workflow and gates A to G. No detector; judgment-based.

## Capability table

| Capability | anti-slop | upstream B | upstream C | slopbane |
|---|---|---|---|---|
| Direction round before building | Design Read + dials | Modes + PRODUCT/DESIGN | Product insight + ask-gate | All three combined, plus concept seeds |
| Anti-convergence assignment | No | Yes (concept seed) | No | Yes, original 24-world catalog, deterministic |
| Deterministic detector | No | Yes, via npx | No | Yes, offline Go binary + Python fallback |
| Detector rules | 40 (judgment) | 62 stated / ~72 ids | None | 61 line rules + deep_scan analyzers |
| UI tells | Yes | Yes | Yes | Yes |
| Code-shape tells (naming, structure, errors, mocks, dead code) | Comments only | No | Partial (workflow) | Yes, rules + AST analysis |
| Design-token discipline scoring | No | No | No | Yes (deep_scan tokens) |
| Page-skeleton template matching | No | No | No | Yes (deep_scan structure) |
| Copy genericness index | Rule-level | Rule-level | Ask-gate | Measured: density, specificity, cadence |
| Screenshot palette analysis | No | No | Picture-first judgment | Yes, stdlib PNG decode |
| Per-rule fix recipes | Partial | Partial | No | Yes, every rule (references/fixes.md) |
| Fix-until-zero loop with thresholds | Delivery Gate | Critique + polish | Gates A-G | Yes (zero mode, 5-round cap, no suppression) |
| Redesign of finished projects | Partial | Partial | No | Yes: inventory, slices, rollback, baseline gating |
| Session modes start to stop with choices | during/after | 24 commands | 8 steps | 32 modes, 5 phases, recorded choices |
| Mode characters (behavioral contracts) | No | No | No | Yes, 32 characters |
| Multi-agent installer | Yes | Yes | No | Yes, 17 agents + plugin manifests |
| Runs offline, no API key | Yes | Detector needs npx | Yes | Yes, stdlib only |
| Speed on 2,000 files | n/a | n/a | n/a | 0.61s parallel, 0.09s cached (measured on a ~1.5 CPU VM) |

## Where slopbane is not the strongest

- upstream B's detector covers more pure-UI micro-rules in raw count (62 stated vs 61 line rules here). slopbane compensates with deep_scan's system-level analyzers, but a user who wants the largest UI rule catalog should know the count.
- upstream B's critique rubric (Nielsen heuristics, cognitive-load checklist) is more developed as a human-judgment framework. slopbane's critique mode borrows the idea but leans on measured scores.
- anti-slop's tier language (Hard Gate / Purpose-Gate / Quality Locks) is the clearest naming in the field; slopbane keeps its own severity names (hard / purpose / quality / advisory) mapped to the same idea.

## What slopbane adds that none of the three has

1. **Code-shape enforcement with AST evidence**: generic-name ratios, duplicate function bodies by normalized AST hash, dead defs, measured per file, not judged.
2. **Token discipline as a number**: palette size, default-palette share, spacing scale adherence, radius/shadow sprawl.
3. **Skeleton fingerprinting**: section-order match against canonical templates plus a stable DOM fingerprint for tracking a page across redesigns.
4. **A copy genericness index**: buzzword density, specificity ratio, AI openers, triads, sentence-length variance, combined into a subscore.
5. **Screenshot palette from the render**: dominant color share and gray-share from a PNG, stdlib only.
6. **A closed loop to zero**: every rule has a fix recipe, the zero mode iterates detector plus deep_scan to thresholds, and suppression never counts as a fix.
7. **Session state with characters**: 32 modes across five phases, each with a behavioral contract, choices recorded in `<project>/.slopbane/session.json`, resumable across agents.

## Honesty notes

- Detector and deep_scan scores are heuristics. They measure fingerprints, not quality. A page can score 0 and still be dull; a page can score high and be right for its brief. The gate report requires a justification line either way.
- "More advanced" here means broader measured coverage and a closed fix loop, verified by parity tests between the Go and Python detectors (identical findings on samples and generated corpora). It does not mean the other skills are weak; slopbane is built on them and says so in its attribution.
