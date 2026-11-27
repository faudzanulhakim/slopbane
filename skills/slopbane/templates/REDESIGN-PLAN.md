# REDESIGN-PLAN.md

Fill this in before the first edit of a redesign. One git commit per slice is the default rollback.

## Mode

- Preserve (refinement) or Replace (redesign), and the one-line reason:
- Surfaces in scope:
- Surfaces deliberately untouched:

## Product truth that must survive

- Features and flows:
- Content, prices, real data:
- Routes, SEO, analytics hooks:
- Stack constraints, libraries, performance budget:

## Inventory (from project_audit.py + before screenshots)

- Stack and key dependencies:
- Pages and components:
- Fonts and colors currently in use:
- Total detector score and worst files:
- Before screenshot per surface (1440px and phone):

## Borrowed parts (working list)

| Part | Location | Detector rule | Replacement from this product's world | Slice |
|---|---|---|---|---|
|  |  |  |  |  |

## Replacement direction (Replace mode only)

- Design Read:
- Chosen world and concept_seed result (assigned, challengers, verdict, raises):
- Ruts avoided, including the old look:
- DESIGN.md and PRODUCT.md updated: yes/no

## Migration slices

| Slice | Files touched | Borrowed part removed | States and breakpoints rechecked | Rollback |
|---|---|---|---|---|
| 1. Tokens + browser surfaces |  |  |  | commit |
| 2. Shared chrome (nav, button, card, form) |  |  |  | commit |
| 3. One representative surface end to end |  |  |  | commit |
| 4. Remaining surfaces, one by one |  |  |  | commit |
| 5. Copy |  |  |  | commit |
| 6. Code-shape cleanup in touched files |  |  |  | commit |

## Regression checklist

- Click-through of every control on changed surfaces, all themes and breakpoints:
- Build, linter, tests before vs after:
- Keyboard focus, alt text, headings, form labels, empty/error states, 360px overflow, reduced motion:
- Borrowed-parts list rechecked; what is still generic and why:

## Result

- Local before/after compare page: path
- Overall rollback point (commit/branch):
- What is still generic and why:
