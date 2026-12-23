# Material system: texture adapts to the project

Field lesson (2026-11-28): five consecutive builds with different palettes and worlds still read as the same product family, because the surface treatment never changed: flat fills, 2px solid borders, hard offset shadows, monospace micro-labels, dashed separators. Palette is not texture. A builder with one texture kit produces one texture forever, and audiences read that sameness as generated.

## The rule

Every project gets a **material system** derived from its references and its audience, recorded in DESIGN.md before building. The material system answers five questions:

1. **Depth**: how do surfaces separate? (soft layered shadow / hard offset shadow / hairline borders / surface steps with no shadow / glow)
2. **Edge**: what do borders do? (borderless / hairline 1px / solid 2px / dashed-dotted as a motif)
3. **Geometry**: which radius family? (sharp 0-4 / medium 8-12 / round 16-24 / pill)
4. **Surface**: what is the ground made of? (flat matte / subtle grain / glass layers / photographic / gradient field)
5. **Type texture**: how does type feel? (grotesque neutral / serif editorial / mono technical / display expressive; mono micro-labels are a choice, not a default)

Two projects in a row must not share the same answers to 4+ of the 5. `scripts/convergence.py` fingerprints material traits (shadow style, radius family, mono usage, dashed separators, border density) alongside palette/type/skeleton and warns on texture convergence too.

## Material vocabulary (names for describing what references do)

These names are vocabulary for recording a material system after it was derived from shipped references. They are not a menu to pick a design from, and no tool renders them. A direction starts from internet research on real products; the family name, if one fits, is written down afterwards as shorthand for the five answers. Choosing a name first and building to it is how every product ends up looking the same.

- **Soft elevation**: borderless cards, layered soft shadows (blur 24-48, low opacity), radius 16-24, generous whitespace. Fits: consumer commerce, wellness, fintech calm. References: Apple Store, Allbirds.
- **Hairline minimal**: 1px borders, no shadow, sharp-to-medium radius, dense type. Fits: docs, data tools, editorial commerce. References: Stripe docs, Linear.
- **Hard offset**: 2px borders, zero-blur offset shadows, sharp radius, mono labels. Fits: playful DTC, print-inspired brands, youth products. One project in a row, never the house default.
- **Glass layers**: translucent panels over imagery or gradient fields, backdrop blur, radius 16+. Fits: media, music, immersive product pages. Watch contrast.
- **Print/grain**: paper ground, ink type, rules and folios, texture from print artifacts. Fits: editorial, cultural, food. Easy to overuse into costume; keep one print device, not five.
- **Dark instrument**: dark ground, surface steps instead of shadows, tabular numerals, status color discipline. Fits: consoles, monitoring, pro tools.
- **Clay/soft 3D**: inflated shapes, inner shadows, pastel depth. Fits: kids, casual games, friendly onboarding.
- **Brutalist raw**: exposed grid, default fonts used deliberately, thick rules, no radius. Fits: portfolios, experimental brands. Deliberate only.
- **Vivid pop**: flat saturated color fields meeting edge to edge, chunky type, prices and numbers oversized, no shadow. Fits: youth commerce, events, food, games. Color blocks must sort or rank something real.
- **App-native**: mobile app grammar on any viewport: greeting by name, named pockets or cards with saturated fills, pill actions, shortcut grids, amounts with eye toggles. Fits: fintech, consumer tools, anything phone-first. One badge maximum.

Anti-default warning: soft elevation, hairline minimal, and print/grain are the three vocabularies agents reach for first, and this skill's older examples skew toward them. Landing on one of the three requires reference evidence that it fits this product better than the alternatives the research surfaced. "It looked clean" is not evidence.

## Derivation procedure

1. From the reference research (see `references/reference-research.md`), note each reference's answers to the five questions.
2. Derive the five answers from what the researched references actually do, then shift at least two answers toward this project's character (audience, brand voice, seed world surface language). Name a family from the vocabulary above only if it honestly describes the derived answers.
3. Record the five answers in DESIGN.md under "Material system", with the reference each answer came from and one line on why it fits this project.
4. Build to the record. At verify, run the texture test (visual-verify): cover the logo and palette; could this surface treatment belong to the last project? If yes, FAIL.

## Anti-defaults

- Hard offset shadow + 2px border + mono labels is a family (hard offset), not a universal kit. Using it three builds in a row is texture convergence.
- Mono micro-labels everywhere is a texture decision. Most consumer products do not use them.
- Dashed/dotted separators are a motif, not a neutral choice.
- Radius monoculture (everything 8px, everything pill) reads generated; derive the material answers from researched references and vary radius by element role with intent.
