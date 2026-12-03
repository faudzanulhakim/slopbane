<!-- slopbane-disable buzzword: this file catalogs the fingerprints by name, examples included -->
<!-- slopbane-disable placeholder-identity: this file catalogs the fingerprints by name, examples included -->
<!-- slopbane-disable trusted-by: this file catalogs the fingerprints by name, examples included -->
# The AI fingerprint: how generated web work gets detected, and how to erase it

People detect AI-built websites the way they detect AI prose: not
by one smoking gun, but by a cluster of defaults nobody chose.
Adrian Krebs scored 1,590 Show HN landing pages against 16 DOM/CSS
patterns and found 22% triggered four or more (heavy), 32% two or
three (mild). The mechanism has a name in Anthropic's own writing:
distributional convergence. Asked for "a modern landing page" with
no direction, a model emits the statistical centre of every
landing page it has seen. Every decision the brief leaves open
gets made the same way, every time.

Two tiers, per the anti-ai-tell research catalog:

- **Tier 1, surface tells**: swappable tokens (a font, a hex, a
  radius). Mechanical to detect, mechanical to fix, and swapping
  them alone does not fix the problem. Recolor the purple to
  green and the page still reads generated.
- **Tier 2, deep tells**: absence of decisions. No hierarchy, no
  point of view, structure that does not follow from content,
  polish with no purpose. No linter catches these; the taste
  audit in `references/taste.md` does.

Erase Tier 1 with the scanners. Erase Tier 2 with direction:
a world, a signature, a hierarchy somebody chose. Both, or the
fingerprint survives.

## The catalog, by layer

### Production leftovers (the fastest tells, from CheckVibe's field guide)

- Default `<title>` ("Vite + React", "Create Next App", "My App")
  and scaffold meta descriptions. Rule: `scaffold-title`.
- Framework favicon (Vite bolt, React atom, Next triangle).
  Rule: `scaffold-favicon`.
- No `og:image`: link previews render as blank cards.
  Rule: `missing-og-image`.
- Default platform subdomain (`*.lovable.app`, `*.vercel.app`,
  `*.netlify.app`) never moved to a real domain. Deploy
  checklist below; no code rule can see your DNS.
- Missing security headers, secrets in the client bundle
  (`sk_live_`, `service_role`, API keys). Rule:
  `secret-in-client`. Rotate first, argue later.
- The pattern underneath all of these: polished surface, zero
  production hardening. Reviewers read that gap as vibe-coded
  even when the code is fine.

### Type

- Inter (or Geist, Space Grotesk, Roboto, DM Sans) for every
  word, especially the centered hero headline. Rules:
  `overused-font`, `stock-font-pair`.
- The same combos on loop: Space Grotesk + Inter, Instrument
  Serif italic accent word in an otherwise sans page. Rule:
  `serif-accent-word`.
- One polite grotesque at several safe sizes, no scale contrast.
  Deep scan: type scale checks; fix in `references/typography.md`.

### Color

- "VibeCode Purple": indigo-500 `#6366f1`, violet-600 `#7c3aed`,
  purple-500, the indigo-to-purple gradient (the Tailwind
  founder's own example button, propagated into every generated
  UI on Earth). Rules: `ai-gradient`, `gradient-text`,
  `tailwind-defaults`; deep scan familiar-palette.
- Permanent dark mode with medium-grey body text, barely-passing
  contrast, all-caps section labels. Deep scan tokens + the
  contrast hierarchy in `references/palette.md`.
- **Wave 2** (what agents produce when told to avoid wave 1,
  named in Anthropic's September 2026 frontend-design update):
  warm cream + terracotta near `#D97757`, near-black + one
  acid-green highlight. Deep scan: familiar palette (wave 2).
  Banning wave 1 without giving a direction just moves the
  fingerprint; the palette must come from the product world.
- The dark instrument kit: near-black ground (`#101418` family),
  IBM Plex Mono on every number and label, identical hairline
  panels, letterspaced all-caps headings, one amber accent.
  No single leg proves it; the cluster does. Rule:
  `dark-instrument`.

### Layout and components

- The stock page order: centered hero, pill badge, two buttons,
  logo strip, three feature cards, testimonials, three-column
  pricing, gradient CTA banner. Deep scan skeleton match;
  rules: `centered-hero`, `eyebrow-chip`, `trusted-by`.
- The card kit: everything in `rounded-2xl` with the same soft
  shadow, cards nested in cards, identical icon-topped feature
  cards. Rules: `identical-cards`, `nested-cards`,
  `pill-everything`; deep scan card reflex + uniform panel grid.
- The metronome panel grid: every panel the same flat box, the
  same 1px hairline, the same radius, the same gap, with a large
  empty void below the chart and no dominant element. Rule:
  `dark-instrument`; deep scan uniform panel grid.
- Gradient-letter testimonial avatars for people who do not
  exist. Rules: `gradient-avatar`, `placeholder-avatar`,
  `fake-proof`.
- Reflexive glass: backdrop-blur panels and colored glows with
  nothing behind them. Rules: `glass-overuse`, `glow-shadow`,
  `gradient-blob`.

### Motion

- The same fade-and-slide entrance on every section
  (`whileInView`, `data-aos`, one reveal class everywhere).
  Rule: `fade-up-everywhere`.
- Bounce easing, pulsing dots, marquees as decoration. Rules:
  `bounce-easing`, `pulsing-dot`, `marquee`.
- Motion with no reason is a tell; one orchestrated moment
  beats twelve hovers (see `references/taste.md`).

### Copy

- Buzzword fog ("unlock", "seamless", "supercharge", "elevate"),
  AI openers, adjective triads, metronome sentence lengths.
  Rules: `buzzword`, `ai-opener`, `triad-copy`; deep scan copy
  subscore.
- Invented proof: round numbers without sources, quotes from
  nobody, "trusted by" strips. Rules: `hero-metric`,
  `trusted-by`, `fake-proof`, `count-up-stats`.

### Code

From practitioners who rescue AI-built codebases for a living:
humans are inconsistent in small ways but consistent in approach;
AI is the opposite, uniform line by line and reinvented per
session. The tells:

- Comments that explain the obvious, uniformly, on every file.
  Rules: `ai-comment`, `comment-density`, `banner-comment`,
  `step-narration`. Removal pass: `references/code-slop.md`.
- Dictionary-length identifiers (`total_user_input_character_
  count`) next to numbered generics (`data2`, `result_final`).
  Deep scan verbose-name ratio; rule: `numbered-name`.
- The same job solved five ways: two HTTP clients, three date
  libraries, four validation patterns. Deep scan: same-job
  library check.
- Defensive boilerplate: try/except on every helper, validation
  for inputs that cannot occur. Deep scan: try density.
- Tests that assert nothing. Rule: `empty-test`.
- Dead code that looks load-bearing: whole components wired to
  nothing. Deep scan: dead defs.
- Placeholder and hallucinated leftovers: `your_api_key_here`,
  TODO blocks in production. Rules: `placeholder-identity`,
  `vague-todo`, `mock-in-prod`.
- Git history made of boulders: giant single commits with
  generated messages. Not a code rule; see the deploy checklist.

## The de-fingerprint pass

Run `scripts/fingerprint_scan.py <project>` for one ranked
report across all three scanners (detector, deep scan, AI-text
worklist). Then fix in visibility order:

1. **Production leftovers first** (title, favicon, og:image,
   secrets): minutes of work, the first things any reviewer
   checks.
2. **Surface tells by cluster**: type, color, card kit, motion.
   Fix the system (tokens, type pairing, radius/shadow scale),
   not one instance at a time.
3. **Copy**: rewrite with specifics or delete. Unsourced numbers
   and invented people go first.
4. **Code voice**: the removal pass in `references/code-slop.md`,
   then naming, then dead code and duplicate libraries.
5. **Deep tells last, and they matter most**: run the taste
   audit. If the page could still be any product in the
   category, the fingerprint is intact no matter what the
   scanners say. Direction work (`references/direction.md`)
   is the only fix.

Rescan after each layer. The pass is done when the fingerprint
report is empty of blocking findings AND the taste audit passes
on the screenshot. One without the other is half-erased.

## Deploy checklist (outside the code, inside the fingerprint)

- Custom domain; no builder subdomain in public links.
- Written title, meta description and a real og:image.
- Security headers set (CSP, HSTS, X-Content-Type-Options).
- No secrets in the client bundle; service keys server-side.
- Git history a human would make: scoped commits, messages that
  say why. Squash the boulders before the repo goes public.
- README written for this product, not the scaffold's.

## Sources

- Adrian Krebs, Show HN AI-design-pattern audit (1,590 pages,
  16 patterns) and the slop-detect 27-rule reproduction.
- Anthropic, frontend design guidance (distributional
  convergence; September 2026 second-wave tells).
- CheckVibe, "How to Tell If a Website Is Vibe Coded" (production
  fingerprints: hosting, scaffold metadata, bundle signals).
- anti-ai-tell research catalog (two-tier tell model, ~90 sourced
  patterns).
- Codebase-rescue practitioners (uniform comments, five-way
  problem solving, dependency bloat, empty tests, dead code,
  boulder commits).
