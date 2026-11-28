# Audit pack: the checks beyond the detector

The line detector finds tells in code. These audits find the tells
that live between code, render and history. Run them at visual
verify; severities noted per check.

- **Rendered contrast** (`scripts/browser_gate.mjs`): every text
  node measured against its effective background from computed
  styles; under 4.5:1 (3:1 for large text) is P0. Catches the pale
  gray text that passes every code-level check.
- **Motion audit** (`scripts/motion_audit.py`): layout-property
  animation, missing `prefers-reduced-motion`, keyframe sprawl
  (over 6), infinite decoration outside loaders. P1.
- **Token drift** (`scripts/token_drift.py`): hex colors and font
  sizes in code that are not in the DESIGN.md token table. Either
  the table grows a row with a reason or the code comes back
  on-token. P1.
- **Perceptual hash** (`scripts/phash.py`): dHash of the screenshot
  against a registry of known template renders; Hamming distance
  10 or less means the layout reads as that template. Change the
  skeleton, not the paint. P1.
- **Layout skeleton** (`scripts/skeleton.py`): the block sequence
  matched against catalogued template skeletons (saas-landing,
  agency-onepager, dashboard-shell...); 75% or more is a template
  wearing new paint. P1.
- **Icon consistency** (`scripts/icon_check.py`): inline SVGs must
  share one viewBox grid, one stroke width, one style. Drift is
  P1; fetched brand marks are exempt by being files, not inline.
- **State coverage** (`scripts/state_check.py`): files that fetch
  data must carry loading, empty and error states. Happy-path-only
  is unfinished. P1.
- **Copy voice drift** (`scripts/voice_drift.py`): candidate copy
  profiled against the project's baseline voice (sentence length,
  buzzword density, formal register, exclamation rate). Drift means
  rewrite in-voice. P2.

Together with the browser gate, shot regression, component lint
and convergence registry, these make "looks fine" insufficient:
the page must render clean, behave, stay on-token, stay in-voice,
and not resemble the last template or the last project.
