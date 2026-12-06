<!-- slopbane-disable buzzword: this file catalogs the banned words and cadences by name -->
<!-- slopbane-disable ai-opener: this file catalogs the banned words and cadences by name -->
<!-- slopbane-disable aphoristic-cadence: this file catalogs the banned words and cadences by name -->
<!-- slopbane-disable throat-clearing: this file catalogs the banned openers by name -->
<!-- slopbane-disable binary-contrast: this file catalogs the banned formulas by name -->
<!-- slopbane-disable slop-word: this file catalogs the banned words by name -->
<!-- slopbane-disable stock-phrase: this file catalogs the banned phrases by name -->
<!-- slopbane-disable copy-residue: this file catalogs the residue patterns by name -->
<!-- slopbane-disable copy-brand-word: this file catalogs the brand-word cases by name -->
<!-- slopbane-disable trusted-by: this file catalogs the "trusted by" stock phrase by name -->
# Copy slop: words that sound generated, and the fix

Copywriting rules and pattern list, plus clarify and craft-floor copy checks. Detector ids in backticks map to `scripts/slopbane.py`. Page copy stays in the page language. Reports and questions stay in the user language.

## Hard rules

- No em dash in agent-written copy (`em-dash`). Use a comma, period, colon or parentheses. A user writing sample that uses em dashes goes through the conflict protocol in direction.md, never silent keep or silent cut.
- No invented proof (`fake-proof`, `hero-metric`): no statistics without a source, no fictional testimonials, names, job titles or avatars, no compliance or performance claims without evidence. No real data means no numbers shown. Empty beats deceptive.
- No fabricated content that looks realistic. Placeholders read as placeholders: `[REAL DATA]`, Coming soon.
- Controls name their action. Errors name the problem and the recovery. A button says what happens when pressed.

## Buzzwords and empty claims (`buzzword`)

Cut or replace with a specific, checkable claim: AI Powered, Next Generation, Revolutionary, Seamless, Cutting Edge, Game Changer, Supercharge, Unlock, Elevate, Empower, Effortless, Ultimate, Powerful, Intelligent, Delve, Leverage, Robust, Streamline, In today's fast-paced world, Welcome to the future.

Before: Seamless, revolutionary platform to supercharge your workflow.
After: Invoices go out in one click, and late ones remind themselves after 3 days.

The test: could a competitor paste this sentence onto their page unchanged? If yes, rewrite it with a fact only this product can claim.

## Model-written words (`slop-word`) and stock phrases (`stock-phrase`)

These words and phrases are the model's defaults, not the product's voice. Replace each with the fact it stands in for: the step count, the figure, the material, the place.

**Dose, not one occurrence (2026-12-06).** The four copy purpose
rules (`buzzword`, `slop-word`, `generic-cta`, `stock-phrase`) are
purpose only above a dose bar measured on **visible copy** (matches
inside `<script>`, `<style>`, `<svg>`, `<template>`, `<noscript>`,
`<code>`, `<pre>` do not count). Below the bar they are advisory:
still recorded and visible in the report, no longer blocking the
gate alone. Bars (measured 2026-12-06 on the frozen corpus; each
sits in the gap between production pages and slop fixtures):

| rule | purpose iff | production (measured) | slop (measured) |
| --- | --- | --- | --- |
| `buzzword` | >=5 distinct forms OR density >=10 / 1,000 visible words | 2-4 forms, 2.5-2.8 / 1,000 | 5-8 forms, 43-147 / 1,000 |
| `slop-word` | >=2 distinct forms OR density >=3 / 1,000 words | 1 form, 0.5-0.9 / 1,000 | 2 forms, 8.4 / 1,000 |
| `generic-cta` | >=2 distinct forms (not raw count) | 1 form | 2 forms |
| `stock-phrase` | >=2 distinct patterns OR density >=3 / 1,000 words | 0 | 1 pattern, 4.4 / 1,000 |

Clusters, not isolated tells: one buzzword on a long page is a
note, not a verdict. The trade-off is explicit -- a large page
spreading buzzwords thinly (below the bar) reads advisory. The
`slop-word` finding names the first form in **visible** copy; a
form that exists only in a script/i18n payload never names it.

- Slop words (`slop-word`, purpose above the dose bar, 45 forms not covered by `buzzword`): delves, tapestry, testament to, realm, embark, beacon, multifaceted, paradigm, myriad, plethora, meticulous, meticulously, intricate, interplay, garner, elevates, elevated, elevating, unlocks, unleash, unleashes, empowers, empowering, harness, supercharged, turbocharge, revolutionize, revolutionise, transformative, holistic, next-level, world-class, best-in-class, game-changing, state-of-the-art, bespoke, synergy, reimagine, reimagined, reimagining, nestled, boasts, unparalleled, unrivaled, unrivalled. The 18 forms already in `buzzword` (delve, elevate, seamless, effortlessly, cutting-edge, revolutionary, game-changer, supercharge, unlock, empower, next-generation, next-gen, powerful, leverage, robust) stay with `buzzword`; `slop-word` never fires on them.
- Stock phrases (`stock-phrase`, purpose, 19 patterns): in today's digital / modern / ever-changing / busy world; unlock the potential; harness the power; the future of X is here / now; join thousands / millions / hundreds of; trusted by teams / businesses / companies / brands / people worldwide / everywhere / around the world; ready to transform / take your / elevate / level up; ever-evolving; one-stop shop; take it / your X / things to the next level; it's / this is / we're / we are not just a / an / another; not only ... but also; let's dive in; it's important / worth to note / noting; in / with just a few clicks; we've got you covered; the possibilities are endless; at your fingertips; X made simple / easy.
- Chatbot residue (`copy-residue`, hard): Certainly! I hope this helps, as an AI, [insert ...], [NEED ...], {{token}}, Great question! A template token or a leftover instruction on the page is a delivery failure, not a style nit.
- Brand words (`copy-brand-word`, advisory): the brand name itself holds a listed slop word (for example a studio called Elevate Pilates). One finding per brand, read as the name, not the copy. A name the brief gives stays; a coined name gets another name.

Literal uses are not slop. The detector excepts them (whole-file context, not a per-line guess): a climbing harness; bespoke tailoring; a seamless knit; an elevated terrace; a powerful 2,000 W motor; leverage up to 1:30; intricate lace; robust steel; tapestry weaving; unlock the door; realm and beacon on a page that declares itself gaming. "Intricate lacework" is NOT excepted: the exception is the word "lace" with a word boundary, and "lacework" has none.

Known v1 overlaps, documented not fixed: `stock-phrase` double-fires with `trusted-by` ("trusted by teams worldwide"), `ai-opener` ("take it to the next level"), `aphoristic-cadence` ("it's not just a tool"), `binary-contrast` ("not only ... but also"). `buzzword` still fires on five literal uses it cannot except (a powerful 2,000 W motor, leverage up to 1:30, seamless knit, robust steel, unlock the door) and on a brand name that holds a listed word; those are known false positives, waived per file with the reason named.

## Budgeted devices (`copy_lint.py`, gate step 5c2b)

One device becoming a tic is a FAIL. The budget formula is `failAt = max x 2 + 1`. WARN never blocks; INFO is a note.

| Device | max | FAIL at | Notes |
| --- | --- | --- | --- |
| Two-fragment headings ("Fast. Reliable.") | 1 | 3 | Headings only |
| Number-pair headings ("Four tools, one platform") | 1 | 3 | Headings only |
| Contrast frames ("X, not Y", isn't, rather than, instead of, without the) | 2 | 5 | All forms counted together |
| Negation runs ("No X, no Y") | 1 | 3 | |
| Virtue words (honest, calm, quiet, actually, simply, steady, ...) | 2 | 5 | Literal trade uses excepted (a quiet room, calm water) |
| -ing riders (", ensuring...", ", allowing...") | 1 | WARN-only | Never FAILs |
| "since [year]" | 1 | WARN-only | Never FAILs |
| Response-time promises ("within 2 days") | 1 | WARN-only | Never FAILs |
| Puffery ("serves as", "pivotal", "in the heart of") | 0 | WARN-only | Never FAILs |
| Staged reveals ("The secret?", "One thing to know:") | 0 | WARN-only | Never FAILs |

Structural checks in the same script: proof figures, exclamation lines, stat strips (short number lines; prices, timetables and single-unit columns excepted), numbered steps, eyebrow counts, default-cast names (Priya, Marcus, ...), coined brand names (Kestrel, Halcyon, Lumen, Nimbus FAIL as the page's own brand; Fieldnote WARNs at most), footer sign-offs, stale copyright years, sentence rhythm, lists of three, quoted testimonials, markdown leaked into the page (`**bold**`, `## heading`).

Gate step 5c2b runs `copy_lint.py` on the source HTML in the full gate only (not the fast gate). Exit 2 (a FAIL) fails the step; exit 0 passes; exit 1 is an infra error. The step waiver slug is `copy_lint`. Per-finding waivers for `copy_lint.py` findings do not exist in v1; waive the whole step with the brief as the reason.

## Not tells (leave alone)

Perfect grammar. Plain "is" / "has". "In order to". One "no card needed" when it is true. A narrow superlative the brief can prove. A refrain repeated on purpose. A list of three when there really are three things (INFO only). Copy the client wrote themselves: when `copy_lint.py` FAILs on the client's own words, the gate takes a step waiver with the brief as the reason. Persuasion on a sales page is the genre, not an exception: the rules still fire on its words, and the test is the fact behind the claim (`fake-proof` enforces that).

## Indonesian copy (v1 limitation)

The catalog is English only. Indonesian copy passes the English word/phrase rules by default, not because it is clean but because the catalog does not read Indonesian. The budgeted devices whose patterns are English ("No X, no Y", "isn't", "rather than", "since [year]", response-time phrases) stay silent on Indonesian copy; the structural checks (stat strips, stale year, footer sign-off) likewise. An Indonesian catalog is a separate slice with its own corpus and calibration; no Indonesian word enters a catalog without passing that procedure.

## Generic calls to action (`generic-cta`)

Get Started, Learn More, Try Now, Explore, Discover, Click Here and Submit say nothing. Name the actual next step and its cost: Start free trial, Watch the 2 minute demo, Create free account, See this month menu, Book a table for Friday.

## Sentence tells

- Aphoristic cadence (`aphoristic-cadence`): Not just X, but Y. More than just a tool. It is not about X, it is about Y. This is where X meets Y. Cut the frame, state the fact.
- Triad stacking: three adjectives or three clauses in every sentence. Vary sentence length on purpose. Short sentences are allowed.
- Line-per-sentence posts: every line its own paragraph for drama. Group related lines.
- Deferred subject: There is a way to... It is important to note that... Start with the subject doing the verb.
- Hedge fog: may, might, could potentially, in order to, due to the fact that. Say it or cut it.
- Emoji bullet lists and ALL CAPS hype lines in launch posts. Plain sentences carry more trust.
- Markdown hygiene in UI copy: no stray asterisks, backticks or heading markers rendered as text.

## Headlines and structure

- The headline carries its own weight. No eyebrow pill above it repeating its category.
- One idea per section, section exists because content needs it. FAQ only with real questions users of this product actually ask. A generic FAQ damages trust more than no FAQ.
- Testimonials only from real people with permission. Otherwise use verifiable proof: real screenshots, real numbers with sources, real logos with permission, or nothing.
- Pricing copy states the real structure. Three tiers only when pricing really has three tiers.

## Voice

- Write in the product own language: the words its users use for its objects and actions.
- Specific beats clever. A concrete noun and a number with a source beat any adjective.
- Read it aloud in your head. If it sounds like a press release for a company that does not exist, rewrite it as a person explaining the thing to a customer.

## Prose discipline (long-form text)

Page copy rules above; this section governs prose: articles, docs, READMEs, release notes, emails.

- **Cut throat-clearing** (`throat-clearing`): "Here's the thing", "The truth is", "Let me be clear", "It turns out" announce the point instead of making it. State the point.
- **Cut emphasis crutches**: "Full stop.", "Let that sink in", "Make no mistake", "This matters because". Delete; the sentence carries itself or it does not.
- **Break binary contrasts** (`binary-contrast`): "not X, it's Y", "X isn't the problem. Y is.", "not just X but also Y" manufacture drama. State Y directly.
- **No negative listing**: "Not a X. Not a Y. A Z." is a rhetorical striptease. State Z.
- **No dramatic fragmentation**: "X. And Y. And Z." performs profundity. Complete sentences.
- **No false agency**: inanimate things do not "emerge", "become" or "live or die". Name the person who acts. Active voice, human subject.
- **Kill adverbs**: softeners and intensifiers (really, just, simply, seamlessly, incredibly) pad prose where facts belong. Deep scan measures adverb density.
- **Jargon to plain language**: navigate challenges → handle; unpack → explain; lean into → accept; landscape → situation; game-changer → significant; deep dive → analysis; moving forward → next; circle back → return to.
- **Vary rhythm**: mix sentence lengths, two items beat three, end paragraphs differently. Three consecutive same-length sentences is a metronome tell.
- **Score before shipping** (1-10 each): Directness (statements or announcements?), Rhythm (varied or metronomic?), Trust (respects reader intelligence?), Authenticity (sounds human?), Density (anything cuttable?). Below 35/50: revise.
