# Reference research: learn from the real internet, then develop

Field lesson (2026-11-28): builds that skip internet research converge on the builder's own comfort zone. Four consecutive builds came out as the same warm paper-craft costume (cutting mat, receipt, corkboard, dockyard manifest) because the direction came from a metaphor list, not from the category's real products. A metaphor is not research. This procedure is mandatory before the direction round on every surface with a real-world category.

## The rule

**References lead, the seed follows.** The category's real products set the grammar: layout skeleton, density, imagery role, type class, motion budget, component anatomy. The concept_seed world then supplies surface language only (naming, one accent, microcopy voice, a signature mechanism). A world that turns the product into a material costume (a shop that looks like a paper receipt, a help desk that looks like a corkboard) fails unless the user explicitly asked for that costume. Commerce is photo-led because real commerce is photo-led; no seed world overrides that.

## Procedure (run `scripts/reference_hunt.py <surface> --project "<name>"` first)

1. **Name the surface and the audience's real alternatives.** A shopping app competes with Tokopedia, Shopee, Amazon, and modern DTC stores, not with other generated demos. Write the 3-5 products the audience already uses into DESIGN.md.
2. **Search the internet.** At least three query angles: (a) category leaders and their current UI, (b) best-in-class/award examples ("best <category> website design <year>", Awwwards/CSSDA category pages), (c) teardowns and UX research (Baymard for commerce, NN/g, design-system blogs). Open the actual pages; snippets are not research.
3. **Look at the actual product, not articles about it (field lesson, 2026-11-28).** Principles extracted from blog posts still produce the builder's own default look: a monitoring dashboard built from five good articles came out as the generic AI dashboard (neat tiles, one chart, one table) because no real product was ever seen. Before direction, view at least two real product screenshots or live demos (image search, product sites, demo instances) and record **visual traits** per reference in DESIGN.md: information density (panels per screen, type sizes), chart/gauge styles, how color is actually used (Netdata: saturated chart layers + colored dimension chips on near-black chrome; Grafana: tiny centered panel titles, legends under charts), shell anatomy (tab bars, status pills, side rails), and what the product looks like at a glance. If you cannot describe the reference's screen from memory, you have not researched it.
4. **Extract grammar per reference**, in writing, in DESIGN.md under "Reference grammar": layout skeleton, density, imagery role (photo-led? illustration? data?), type class and scale, color behavior (how many hues, where saturation lives), motion (what moves and why), component anatomy (cards, filters, cart, tables), microcopy voice, and the one mechanism that makes it fast or delightful.
5. **Find the category's shared grammar vs each product's identity.** Shared grammar is the floor (users expect it). Identity is what each product does differently. Your build keeps the shared grammar and invents its own identity: own palette, own type voice, own signature mechanism. Never clone one reference's look; never average all references into mush either.
6. **Develop, don't copy.** Take one mechanism from the research and push it further than the references do (a better filter, a smarter cart, a signature data treatment). Record in DESIGN.md: "taken" (grammar), "developed" (your push), "refused" (their brand clothes, their clichés).
7. **Reference-distance check at verify.** Screenshot next to the references: (a) could it be mistaken for one reference? Fail. (b) Does it read as a material costume of the category instead of a real product? Fail. (c) Would the category's users operate it in five seconds? If not, fail. (d) Is there one thing it does better than every reference? If not, the development step was skipped.

## Per-surface starting queries

- **commerce**: "best ecommerce website design <year>", "Baymard product list UX", "<market leader> product page", Awwwards e-commerce winners. Extract: grid density, card anatomy (image ratio, price treatment, badges), filter/sort placement, cart pattern (drawer vs page), promo mechanics, checkout steps.
- **dashboard/console**: "<category> dashboard design best practices", leading tools' docs and engineering blogs. Extract: shell anatomy, density dial, chart types per data shape, status semantics.
- **landing**: Awwwards/CSSDA category, "<industry> landing page examples". Extract: hero mechanism, proof placement, CTA rhythm, imagery role.
- **tool/app**: "<task> app UI", component.gallery for component behavior. Extract: core task flow, empty states, keyboard model.
- **docs**: leading docs sites (Stripe, MDN, framework docs). Extract: nav/search/code-block grammar.

## Named gallery sources (checked 2026-11-28)

- **devault.design** - library of complete published DESIGN.md documents with token sets (palette hex + CSS vars, WCAG contrast tables, type scale, spacing, components, do/don't, signature element, layout notes), across web and mobile designs incl. commerce. Use: extract grammar and token candidates for the token table. Never adopt one wholesale: a published design system copied intact is convergence with extra steps, and the skeleton gate cannot see token-level cloning. Record what was taken/developed/refused like any reference.
- **inspora.design** - curated archive of recent visual design (best design posts from X, refreshed daily), filtered by discipline (web, branding, product, motion, 3D, print) plus a Websites section with category/theme/color filters. Use: visual range on Persuade surfaces and direction-card material. It is a moodboard feed, not product grammar: entries are shots, so pair it with live-product references for Operate surfaces.
- **saaspo.com** - hand-curated SaaS website gallery filtered by page type (landing, pricing, product, integrations, changelog...), industry (~80 verticals) and stack. Use: survey how many products solve one page type before designing it (pricing pages especially). Screenshots only - no tokens, fonts or code - and Cloudflare challenges automated fetching, so browse it in the browser and record structure notes by eye; do not scrape it.

## What counts as done

DESIGN.md contains: the 3-5 references with URLs, the visual traits from actually viewed screenshots/demos, the extracted grammar per reference, the shared-grammar list, your identity decisions (palette/type/signature) with the seed world as surface language only, and the taken/developed/refused record. No URLs in DESIGN.md = research was not done = direction round incomplete. The gate report names the references and the reference-distance result.
