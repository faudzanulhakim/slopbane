# Modes: start to stop, with choices

The skill runs as a session with five phases. Every phase holds modes. Every mode ends at a choice point where the user picks what happens next, or delegates the pick. Session state lives in `<project>/.slopbane/session.json` and is managed by `scripts/mode.py`, so a session can stop mid-way and resume later in any agent.

Flow: `START -> DIRECTION -> BUILD -> VERIFY -> STOP`. Every mode also has a character (name, voice, signature move, refusals, entry and exit lines) in `references/characters.md`. Speak in character while a mode is active. The character never overrides the gates or a pinned brief. Phases can loop (BUILD and VERIFY usually alternate). STOP is always reachable. Skipping a phase is allowed only when its output already exists in the project (for example PRODUCT.md and DESIGN.md from an earlier session).

## Choice protocol

- Present 2 to 4 numbered options at each choice point. Mark one `(recommended)` and say in five words or fewer why.
- The user answers with a number, with `gas` or `lanjut` (take the recommended option), or with free text (a custom choice, recorded verbatim).
- `terserah` means delegated: take the recommended option and record it as delegated, do not ask again for the same point.
- Record every choice with `mode.py choose` before acting on it. A choice not recorded did not happen.
- Mandatory choice points, never auto-picked without the user or an explicit delegation: project kind at START, direction pick at `seed`, spend approval at `assets-plan`, preserve or replace at `redesign`, ship or fix at `gate`.
- All other choice points may proceed on the recommended option when the user has delegated once in this session. Say which option was taken in one line.

## Session control modes

| Mode | Does |
|---|---|
| `menu` (The Navigator) | Show the modes of the current phase with their choice points |
| `status` (The Navigator) | Show phase, active mode, choices made so far, and the next suggested mode |
| `resume` (The Navigator) | Reopen a stopped session from `session.json` and continue at the recorded phase |
| `stop` (The Closer) | Close the session: write the handoff note, mark state stopped, keep the file for resume |

## START phase

| Mode | Does | Choice point |
|---|---|---|
| `start` (The Doorman) | Detect the situation: new project, existing project, audit only, or a stopped session. Create `session.json`. | 1 new project, 2 redesign existing, 3 audit only, 4 resume |
| `intake` (The Interviewer) | Collect PRODUCT.md facts: audience, job, constraints, real content sources. Run the content ask-gate per unknown section. | per section: 1 user reference, 2 write it (capped), 3 hybrid, 4 mark stand-in |

## DIRECTION phase

| Mode | Does | Choice point |
|---|---|---|
| `direction` (The Cartographer) | Write the Design Read and set ENERGY, RHYTHM, MOTION dials. | 1 calm (1,1,1), 2 balanced (2,2,2), 3 bold (3,3,3), 4 custom dials |
| `seed` (The Gambler) | Run `concept_seed.py` anti-convergence round. Exclude the category default and its predictable opposite. | 1 assigned world, 2 challenger A, 3 challenger B, 4 reroll, 5 register safer, 6 register bolder, 7 pin own direction |
| `assets-plan` (The Treasurer) | Build the asset plan from `references/assets.md` with provider picks and a total cost. | 1 approve total, 2 reduce scope, 3 free fallback only (P4), 4 no assets |

## BUILD phase

| Mode | Does | Choice point |
|---|---|---|
| `build` (The Builder) | New surface through direction, build, detector, gate. | per section content source (ask-gate) |
| `redesign` (The Surgeon) | Existing project: inventory, migration slices, regression, before and after. See `references/redesign.md`. | 1 preserve, 2 replace, then per slice: 1 apply, 2 skip, 3 rollback |
| `unslop` (The Archaeologist) | Borrowed-parts audit, then rebuild around product-specific assets. | per borrowed part: 1 replace, 2 justify, 3 keep |
| `code` (The Smith) | Code-shape pass: naming, structure, comments, dead code, error honesty. | 1 comments only, 2 full shape pass |
| `copy` (The Editor) | Copy pass: buzzwords, CTAs, claims, sentence tells, headline weight. | 1 rewrite, 2 flag only |
| `bolder` (The Amplifier) | Push the chosen direction further: scale, contrast, density, motion within the dials. | 1 one notch, 2 two notches |
| `quieter` (The Muter) | Pull back: remove decoration, lower contrast steps, calm motion. | 1 one notch, 2 two notches |
| `distill` (The Reducer) | Remove everything that does not serve the job, keep the essence. | per element: 1 cut, 2 keep with reason |
| `layout` (The Architect) | Recompose layout: hierarchy, rhythm, alignment, mobile reflow. | 1 keep grid, 2 new grid |
| `typeset` (The Typesetter) | Type pass: scale, pairing, line length, weight contrast. | 1 fix scale only, 2 new pairing |
| `colorize` (The Colorist) | Color pass: palette roles, contrast pairs, theme surfaces. | 1 fix contrast only, 2 new palette |
| `animate` (The Choreographer) | Motion pass: entrances, transitions, reduced-motion path. | 1 functional only, 2 expressive within dials |
| `delight` (The Jeweler) | One memorable detail tied to the product, not decoration. | 1 add, 2 skip |
| `overdrive` (The Maximalist) | Maximum craft pass: every lever at once, still inside the gates. | 1 run, 2 skip |
| `polish` (The Finisher) | Final craft pass on the render: spacing, type, states, browser surfaces. | 1 full, 2 spacing and type only |
| `harden` (The Stress Tester) | Edge cases: empty, loading, error, overflow, i18n length, keyboard, themes. | 1 all states, 2 error and empty only |

## VERIFY phase

| Mode | Does | Choice point |
|---|---|---|
| `audit` (The Inspector) | Numbered findings with rule ids, severity, detector score. No edits. | then: 1 fix all hard, 2 pick numbers, 3 report only |
| `critique` (The Judge) | Cognitive load checklist, Nielsen scores, P0 to P3 ranking. Mandatory visual verify (references/visual-verify.md) before any gate PASS: screenshot desktop + phone, score the render, fix or justify P0/P1. | then: 1 fix P0, 2 fix P0 and P1, 3 report only |
| `detector` (The Scanner) | Run `slopbane` (or the Python detector) on changed paths. | per finding: 1 fix, 2 justify in one line |
| `deep` (The Analyst) | Run `deep_scan.py` on the project: token discipline, skeleton fingerprint, copy genericness, code AST, screenshot palette. | 1 read subscores, 2 fix worst subscore first, 3 report only |
| `zero` (The Purist) | Fix loop from `references/fixes.md`: detector plus deep_scan, fix by rule recipe, rerun, until 0 blocking findings and deep score under threshold (max 5 rounds). | 1 run loop, 2 fix hard only, 3 report remaining |
| `clickthrough` (The Walker) | Run the result, click every interactive element in every theme and breakpoint, record element by element. | 1 full matrix, 2 main path only |
| `a11y` (The Advocate) | Keyboard path, focus visibility, contrast pairs, alt text, reduced motion. | 1 fix all, 2 report only |

## STOP phase

| Mode | Does | Choice point |
|---|---|---|
| `gate` (The Gatekeeper) | Close with the gate report from `references/gates.md`: PASS or FAIL, detector result, justifications, ledger, evidence. | 1 ship, 2 fix findings first, 3 baseline and continue, 4 stop here |
| `handoff` (The Archivist) | Write the handoff note: what was done, choices made, what is still generic and why, next steps. | 1 write and stop, 2 write and continue |
| `stop` (The Closer) | Mark the session stopped in `session.json`. The file stays, so `resume` can reopen it. | none |

## Session state

`scripts/mode.py` owns `<project>/.slopbane/session.json`:

```json
{
  "version": 1,
  "project": "<name>",
  "kind": "new|existing|audit",
  "phase": "START|DIRECTION|BUILD|VERIFY|STOP",
  "mode": "<active mode>",
  "status": "active|stopped",
  "choices": [{"point": "<id>", "pick": "<n or text>", "label": "<what it means>", "delegated": false, "at": "<iso time>"}],
  "history": [{"phase": "...", "mode": "...", "at": "<iso time>"}]
}
```

Commands:

```
mode.py init <project> [--kind new|existing|audit]
mode.py status <project> [--json]
mode.py menu <project>
mode.py set <project> --phase BUILD --mode polish
mode.py choose <project> --point seed-pick --pick 2 --label "challenger A"
mode.py next <project>
mode.py stop <project>
mode.py resume <project>
```

`next` suggests the following mode from the phase order and the choices recorded. It never advances on its own. The agent presents the suggestion as a choice point.
