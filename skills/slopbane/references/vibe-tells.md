<!-- slopbane-disable buzzword: this file catalogs the fingerprints by name, examples included -->
<!-- slopbane-disable ai-opener: this file catalogs the fingerprints by name, examples included -->
<!-- slopbane-disable hero-metric: this file catalogs the fingerprints by name, examples included -->
# Vibe-coding tells: the fingerprints of generated web work

Vibe-coded output is not bad because a model wrote it. It reads as generated because it repeats the same defaults every generator reaches for. This catalog names those defaults per stack, how slopbane detects each one, and what replaces it. Use it during BUILD (do not produce these) and during VERIFY (hunt them).

## The universal skeleton

The strongest tell is structural, not visual: hero, logo strip, three-column features, testimonials, pricing, FAQ, final CTA, footer, in that order, with a centered hero and two buttons. `deep_scan.py` matches section order against canonical skeletons and reports the match percentage; the `centered-hero` rule flags the hero shape. The fix is composition from content: order by the reader's job, let the product artifact carry the hero, and break at least one grid.

## Tailwind defaults

- **Stock palette**: `bg-blue-600`, `text-gray-500`, `border-gray-200` everywhere. Detected by `tailwind-defaults` (line detector) and the tokens subscore (deep_scan). Fix: brand tokens.
- **Stock radii and shadows**: `rounded-2xl shadow-lg` on every card. Detected by the deep_scan card-reflex check. Fix: a radius and shadow scale from DESIGN.md, used with restraint.
- **The container reflex**: `container mx-auto px-4` on every section. Not a rule by itself; it becomes a tell when every section has identical width, padding and rhythm. Fix: vary measure by content type (prose narrow, data wide, media full-bleed).
- **Gradient text and gradient borders**: `bg-clip-text` headlines, `p-[1px] bg-gradient` wrappers. Rules: `gradient-text`, `gradient-border`. Fix: solid ink, real borders.
- **Inter by default**: rule `overused-font`. Fix: the brand face, or a written reason.

## shadcn defaults

- **Stock tokens**: `--background: 0 0% 100%`, `--primary: 221 83% 53%`, radius 0.5rem, Inter. Rule: `shadcn-defaults`. The components are fine; the unmodified skin is the tell. Fix: restyle tokens (hue, radius, font, surfaces) before shipping.
- **Stock component parade**: Card, Badge, Button, Avatar in their default variants composing the whole page. Fix: at least the primary surfaces (hero, pricing, feature blocks) get product-specific composition.

## Icon defaults

- **Lucide parade**: Sparkles, Zap, Shield, Rocket, Star, Check, ArrowRight as feature icons. Rule: `lucide-stock` (4+ distinct stock icons), plus `sparkle-icon` for the AI glyphs. Fix: icons that depict this product's objects, diagrams, or no icons.
- **Emoji as icons**: rule `emoji-icon`. Fix: real icons or text.

## Imagery defaults

- **Stock-service URLs**: `images.unsplash.com`, `picsum.photos`, `placehold.co` shipped as product imagery. Rule: `stock-photo`. Fix: product-specific assets from the confirmed asset plan.
- **Fake proof**: unsourced hero metrics (10K+ users, 99.9% uptime), invented testimonials, compliance claims. Rules: `hero-metric`, `fake-proof`. Fix: evidence or deletion. This is the honesty line of the whole skill.

## Font and palette defaults

- Stock AI font pairings shipped as the whole type system: Archivo + IBM Plex Mono, Space Grotesk + Inter, Poppins + Inter, Plus Jakarta Sans + Inter, Playfair Display + Inter, Montserrat + Open Sans, Sora + Inter, Manrope + Inter. Each pair is fine alone; as an unexamined default duo it reads generated.
- Familiar palettes: paper cream + ink black + single red (the stock anti-slop look), purple-to-blue SaaS gradient, dark neon dev-tool, sterile white + Inter + gray borders. These pass token discipline and still read as templates, because they are the templates.
- Uniform section rhythm: one padding value and one header pattern (small label + heading + gray sub) stamped down the whole page. Composed pages vary density by section job.

## Copy defaults

- **AI openers**: "In today's fast-paced world", "Whether you're...", "Unlock the power", "Everything you need". Rule: `ai-opener`, plus the deep_scan copy index.
- **Buzzword fog**: seamless, elevate, empower, robust, scalable, intuitive, game-changer. Rule: `buzzword`; deep_scan measures density. Fix: the specific claim under each word.
- **Adjective triads**: "fast, simple, and powerful" on repeat. Rule: `triad-copy`. Fix: one provable adjective or a concrete detail.
- **Generic CTAs**: Get Started, Learn More, Try Now. Rule: `generic-cta`. Fix: verb + object from the product.
- **Metronome cadence**: every sentence the same length. deep_scan copy index (sentence-length variance). Fix: vary sentence length like a person writing.

## Code defaults (React / TypeScript)

- **useEffect fetch with no cleanup**: rule `useeffect-fetch`. Fix: AbortController or the framework data layer.
- **Index keys**: rule `index-key`. Fix: stable ids.
- **any sprawl**: rule `any-type`; deep_scan counts density. Fix: real types or `unknown` + narrowing.
- **Div soup**: rule `div-soup`; deep_scan structure. Fix: semantic elements.
- **Inline style sprawl**: rule `inline-style`. Fix: classes and tokens.
- **console.log leftovers**: rule `console-log`. Fix: remove or logger.
- **Mock data wired as real**: rule `mock-in-prod`. Fix: real source or an explicit dev flag.

## Code defaults (any language)

- **Generic identifiers**: data, item, temp, helper, utils, manager, handler. Rule: `generic-name`; deep_scan AST ratio for Python and identifier analysis for JS/TS. Fix: domain names.
- **Duplicate bodies**: same function shape under different names, copy-pasted blocks. Rule: `duplicate-block`; deep_scan normalized-AST hashing (Python) and token-block hashing (JS/TS). Fix: extract once.
- **Dead defs**: functions nothing calls. deep_scan AST (Python). Fix: delete.
- **Empty catch**: rule `empty-catch`. Fix: handle or rethrow with context.
- **Comment narration**: banner comments, step narration, empty labels, comment-per-line. Rules: `banner-comment`, `step-narration`, `empty-label-comment`, `comment-density`. Fix: why-comments only.
- **Vague TODOs**: rule `vague-todo`. Fix: a real task or deletion.

## Why the defaults win

Slop is not a style the model picks; it is what falls out when
nobody picks. Four mechanisms stack:

- **Framework defaults.** The utility framework ships a palette, a
  radius, a shadow, a font. Unthemed output wears them verbatim,
  and the most common utility values in training data (the indigo
  and violet steps, the slate grays) become the page's identity.
- **Library defaults.** Component kits ship a skin: tokens, radii,
  focus rings, empty states. Keeping the components is fine;
  shipping the skin unchanged means the kit's designer made every
  decision.
- **Underspecified briefs.** Every decision the brief leaves open
  gets filled with the statistically most common answer: centered
  hero, three cards, logo strip, FAQ. Adjectives do not constrain
  this; a filled DESIGN.md does (see `references/build-spec.md`).
- **Regression to the mean.** Even with a brief, sampling pulls
  toward the average of everything the model has seen. That is
  why the same purple gradient, the same icon set, and the same
  section order recur across unrelated products: they are the
  mean, emitted.

The countermeasure is mechanical, not motivational: name the
direction before building, measure the output against tokens and
skeletons after, and treat every remaining default as a decision
that needs its one-line reason.

## What "0% vibe" actually means

Zero is not a vibe score of 0 on every axis; a real product will always carry some defaults. Zero means: no hard or purpose findings open, deep subscores under the gate threshold, every remaining default either replaced or justified in one line in the gate report, and no invented proof anywhere. The `zero` mode loop in `references/fixes.md` is the procedure; the gate report is the evidence.
