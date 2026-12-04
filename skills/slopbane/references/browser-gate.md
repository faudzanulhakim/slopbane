# Browser gate: the render is checked, not admired

The line detector reads code. The browser gate reads the rendered
page in headless Chromium, at four widths (1440/1024/768/390), and
fails on what a screenshot hides.

## What it checks (`scripts/browser_gate.mjs`)

- **Console errors**: `console.error`, uncaught exceptions, failed
  resource loads. A page that errors in the console is not finished,
  however it photographs.
- **Horizontal overflow** per width, with the offending elements
  named. Overflow at 390px is the most common generated-page defect.
- **Broken images**: `complete && naturalWidth === 0`.
- **Dead links**: `href="#"`, empty, `javascript:void(0)`.

Exit 0 clean, 2 findings, 1 infra error. Chromium discovery:
`$CHROME_BIN`, puppeteer/playwright caches, system paths. Install
with `npx @puppeteer/browsers install chrome-headless-shell`. When
no Chromium exists the gate says so and exits 1; it never fakes a
pass.

## Screenshot regression (`scripts/shot_diff.py`)

Capture with `browser_gate.mjs --shots <dir>`, approve the set as
the baseline, and diff later captures pixel by pixel. Default
threshold 0.5% of pixels changed (per-channel tolerance 8). A
layout shift, a font swap, a spacing regression all move pixels;
the diff catches what a green detector cannot.

## Screenshot palette audit (deep_scan --shot)

From the rendered pixels, not the code: dominant surface share,
near-gray share (the washed-out generated look), color-bucket
noise, and **neon share** (pixels with saturation over 0.85 at
mid-high lightness). Neon in the render fails even when the CSS
hexes looked tame, because gradients and images render too.

## Rendered-DOM dump (`scripts/render_dump.mjs`)

The line detector reads code; the dump reads what the browser built.
`render_dump.mjs <page> --out rendered.html --styles-out rendered-styles.txt`
loads the page in headless Chromium, waits for the DOM to settle
(scripts run, classes applied, content injected), then writes the
rendered `outerHTML` and a computed-style inventory as plain text
(font families, colors, radii, shadows with element counts). The
ship gate runs the detector and deep_scan on that render with the
same bars as the source, so JS-injected sections and stylesheet-only
patterns fail there even when the source is clean. Exit 0 dumped,
1 infra error. A page with a slow render-blocking script in `<head>`
has no body yet while the parser stalls there; the dump waits for a
body (same guard as `grammar_check.mjs`) instead of probing null.

## Chrome lifecycle (`scripts/chrome_spawn.mjs`)

Every script that spawns Chrome goes through `chrome_spawn.mjs`:
Chrome runs detached in its own process group, and cleanup kills
the whole group (SIGTERM, short grace, SIGKILL). Never spawn Chrome
directly with `proc.kill()`: that kills the main process only and
leaves the renderer/GPU children orphaned (PPID 1, holding the
debug port; ~250 orphans after one long verification session in
Dec 2026). `process.exit()` inside a try block also skips finally
blocks, so the module installs a synchronous `exit` backstop and
SIGTERM/SIGINT handlers. `ship_gate.py` runs each step in its own
session and kills the whole group on timeout. Regression check:
`python3 scripts/chrome_leak_check.py` (also a selftest probe).

## Where it runs

Visual verify, after the static scans and before the gate report:
detector, deep_scan, browser gate, shot diff against the approved
baseline when one exists. A browser-gate FAIL is P0 (the page is
broken, not ugly). A shot-diff regression is P1 until a human
approves the new baseline.

The rendered-DOM gate runs inside `ship_gate.py` (step 2b) and is
mandatory: no browser or no node fails the gate with install
instructions, it never passes a build it did not render. The only
escape hatch is an explicit recorded waiver (`--skip-render
--render-waiver <reason>`). See `references/gates.md` (Rendered-DOM
gate) for the full contract.
