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

## Where it runs

Visual verify, after the static scans and before the gate report:
detector, deep_scan, browser gate, shot diff against the approved
baseline when one exists. A browser-gate FAIL is P0 (the page is
broken, not ugly). A shot-diff regression is P1 until a human
approves the new baseline.
