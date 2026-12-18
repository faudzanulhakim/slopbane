# Fix recipes: how every finding gets to zero

A finding is not done when it is understood. It is done when the code changed or a one line justification exists in the gate report. This file gives the concrete repair for every detector rule and every deep_scan subscore, so the `zero` mode loop always has a next action. Work rule by rule, rerun the detector after each batch, and never suppress a rule to reach zero.

## Layers: what kind of evidence is this?

Every finding carries a layer, derived from its severity. The layer never changes a score or a gate bar; it says what to do first.
- **delivery** (hard + purpose): evidence the page was AI-delivered - a stock template, a generated cluster, a placeholder, a fake state. These block the gate; fix or justify each one before anything else. The human report lists them first under "Delivery artifacts".
- **style** (quality + advisory): reads as generated or needs a reason (sprawl, a stock pairing, one familiar palette leg). Advisory by itself; fix in the zero loop, justify, or leave. The human report lists them under "Style warnings".

## UI surface

- **ai-gradient**: replace the blue-purple gradient with the brand color as a flat surface, or a gradient built from two brand hues with a reason (depth, state, image blend). If the gradient carries no information, delete it.
- **gradient-text**: set the text in a solid ink color; create emphasis with weight, size or a single accent word in the brand color.
- **glass-overuse**: keep backdrop blur on at most two surfaces that genuinely float over content (a sticky bar, a modal scrim). Everything else gets a solid surface from the palette. Density gate (2026-12-06): fires only above 2 blur surfaces AND >=1 per 100 opening tags.
- **glow-shadow**: replace zero-offset glow with a directional shadow that matches one light source, or a border. Glow is only for an actual light-emitting element.
- **pill-everything**: give each element the radius its role needs: buttons from the button token, cards from the card token, inputs from the input token. Full pill is for tags and toggles only. Density gate (2026-12-06): fires only at >=6 pills AND >=3 per 100 opening tags.
- **side-tab**: remove the colored stripe. If the row needs state, use a full-surface tint, an icon, or a label.
- **eyebrow-chip**: delete the pill above the headline or fold its text into the headline. A kicker earns its place only when it carries category information the headline cannot. An eyebrow that carries content (numbers, %, units, a statistic) is advisory, not purpose; a generic label ("AI Powered Beta", "New", "Introducing") stays purpose.
- **numbered-sections**: remove decorative numbers, or make the numbers real (steps the reader must follow in order). Date strings ("03/28") are not section numbering.
- **hero-metric**: source the number in the file (a comment with the source, or the real data file), replace it with a verifiable fact, or delete the stat block.
- **identical-cards**: vary the composition: different card sizes, one featured card, a list instead of a grid, or content-shaped layouts per item. If the items are truly peers, differentiate by content weight, not by stamping the same box. Repeated cards that carry distinct content per card (different text, images, or media) are one component rendered with different data, not identical cards, and are not flagged.
- **nested-cards**: flatten. The inner card becomes a section with spacing and a divider, not another bordered box. Only real card-in-card component nesting counts (two card-component elements adjacent on one line); BEM sub-elements (`card__text`, `card-header`) and class names that merely contain "card" do not.
- **sparkle-icon**: replace the generic glyph with an icon that depicts the actual feature, a small diagram, or no icon at all.
- **emoji-icon**: replace emoji with a real icon from the project icon set, or with text. Emoji in product UI reads as placeholder.
- **bounce-easing**: use a standard ease-out curve. Bounce is for playful consumer moments only, never for tools.
- **fade-up-everywhere**: keep entrance motion on the one element that benefits, or remove it. Repeated fade-up is wallpaper.
- **marquee**: stop the strip or make it user-controlled. A marquee of logos is an admission the logos do not matter.
- **pulsing-dot**: remove the pulse. A status dot may be static; motion must mean a live state change.
- **mono-costume**: set headings in the display face. Monospace is for code, data and tabular numbers.
- **overused-font**: pick the brand face from DESIGN.md, or write the one line reason this stack is the brand choice. Defaulting to Inter with no reason is the tell.
- **tiny-text**: raise to at least 12px, and check the hierarchy: tiny text usually means the layout has too much in it.
- **wide-tracking-caps**: reduce tracking to the label token (usually 0.05 to 0.1em). Extreme tracking is decoration pretending to be structure.
- **grid-background**: remove the pattern, or derive it from the product (a real chart grid, a map, a blueprint the product actually uses).
- **dead-control**: wire the control to its action, or remove it. A link to `#` is a lie in the interface.
- **clickable-div**: use a `button` for actions and an `a` for navigation. Keyboard and screen reader support come free.
- **img-no-alt**: write alt text that carries the information of the image, or `alt=""` when purely decorative. Marked decorative images (`aria-hidden="true"`, `role="presentation"`, deliberate empty alt) and images inside a demo/comparison widget (before/after slider) are not flagged; a content image without alt stays hard.
- **img-no-size**: add width and height or an aspect-ratio so the layout does not shift. Sizing via CSS classes (`h-… w-…`, `aspect-…`) or a demo container counts as sized; decorative images (`alt=""` and/or `aria-hidden`) are not flagged.
- **outline-none**: restore a visible focus indicator, styled from the palette (a ring token), never removed.
- **gray-on-color**: put text in the on-color token for that surface, or move the text off the colored surface.
- **tailwind-defaults**: define the brand palette as tokens (CSS variables or a Tailwind theme extension) and replace stock color utilities with token classes. Grays and blues from the default scale are the single loudest generated-UI fingerprint. The rule fires only when the count is high AND the density is high (>=8 utilities and >=40 per 100 opening tags); a large page reusing its own system sparsely is not flagged.
- **shadcn-defaults**: restyle the tokens: change the radius scale, the primary hue, the font, and at least the surface colors so the result is not the stock theme. Keeping shadcn components is fine; shipping their default skin is the tell.
- **lucide-stock**: replace the stock icon parade with icons that depict this product's objects, custom marks, or typographic markers. Four or more of Sparkles/Zap/Shield/Rocket/Star in one surface means the icons are decoration. A name counts only in icon-component context (`<Name`, `NameIcon`, an import, `data-icon`, `<svg>`); the same English word in plain copy is not an icon.
- **gradient-border**: use a real border in a palette color, or a shadow. The 1px gradient wrapper is a generated-UI signature.
- **stock-photo**: replace stock-service URLs with product-specific imagery (real screenshots, commissioned photos, generated assets from the confirmed asset plan). Stock URLs also break and leak.
- **centered-hero**: compose the hero for this product: left-aligned with a real artifact on the right, a full-bleed image with anchored text, a demo embedded in the hero. Centered headline plus two centered buttons is the default every generator emits. The rule checks locality: the centering must be on the `<h1>` itself or an ancestor within 2 levels; the same classes scattered elsewhere in the file do not count.
- **no-imagery**: give the surface one real visual actor: a product screenshot, a directed photo, a chart, a map, or a drawn diagram in the product's own vocabulary. A headline plus CTAs with zero imagery reads as a wireframe no generator finished.
- **stock-section-order**: reorder sections by the product's own argument. Features, testimonials, pricing, FAQ in that exact order is the template's table of contents; put the live object or the price table where the template puts testimonials.
- **radius-sprawl**: collapse to a radius scale of at most 4 steps (e.g. 8/12/16/pill) as tokens; every component picks a step, none invents its own.
- **shadow-sprawl**: collapse to an elevation scale of at most 3 shadows (resting, raised, overlay) as tokens; hover states reuse the next step up, not a new shadow.
- **font-size-sprawl**: collapse to a type scale of at most 7 steps with real ratio contrast; sizes that differ by 1px are the same step typed twice.
- **stock-font-pair**: replace one side of the pairing with a face chosen for this product's world (a schedule face for a schedule, a ledger face for a ledger), and create real scale contrast between display and body type. Swapping one stock grotesque for another is not a fix. A name counts only with word boundaries inside font-loading context (`font-family`, `@font-face`, a font link); the same letters inside an ordinary word ("Sorani", "internationally") are not a font.
- **familiar-palette**: re-derive the palette from objects in the audience world (the bench, the ledger, the label, the board), name each color's job, and keep the accent to one moment per screen. Paper cream + ink + single red and purple-blue gradients are templates now, however disciplined the tokens look.
- **dark-instrument**: break the cluster, not one leg: give the dark surface its own identity (a signature move, one dominant element, real density contrast) or leave dark entirely; mono becomes one voice in the type system, not the whole system; caps stay on short labels, not every heading; panels gain varied radii and elevation instead of identical hairlines. Removing any two of the five signals clears the finding, but swapping the amber accent for another accent is a retint, not a fix.
- **gradient-hue-range**: the purple-blue band written in oklch or hsl is the same generated gradient with modern spelling. Rebuild the gradient from two brand hues outside 250-290 degrees, or drop it for a flat surface.
- **scroll-listener**: delete the scroll handler. Reveal-on-scroll becomes IntersectionObserver; scroll-linked motion becomes a scroll-driven animation (`animation-timeline: scroll()`); a header that changes state becomes an observer on a sentinel element.
- **autoplay-audio**: remove autoplay. Sound starts from a click or keypress the user chose; if the product is a player, the play button is the interface.
- **video-no-poster**: add a poster frame that shows the actual subject, or replace the video with an image until the user asks to play. A black box is not a first impression.
- **autoplay-video**: add `muted` and `playsinline` for ambient loops, or wait for a gesture. Autoplaying sound is hostile and browsers block it anyway.
- **repeating-stripes**: replace the stripe pattern with a surface from the material system, or derive the pattern from the product (a real chart grid, a ticket stub, a ledger rule).
- **radial-halo**: remove the halo, or put something on the stage it lights: the product object, a photo, a diagram. A spotlight over empty space is decoration confessing it has no content.
- **oversized-h1**: bring the headline back into the type scale and let hierarchy come from weight, spacing, and one accent. If the poster scale is the direction, record it in DESIGN.md as a signature decision.
- **wide-tracking-body**: remove letter-spacing from paragraphs; set tracking only on the label token. Body text at reading size needs default spacing to stay legible.
- **all-caps-body**: sentence case for body text. Caps stay on short labels, buttons, and table headers where they aid scanning.
- **line-length**: cap the measure near 65-75ch. If the layout needs the width, split into columns or pair the text with a visual actor.
- **blinking-cursor**: remove the blink. If the surface is genuinely a terminal, the cursor belongs to a real input; otherwise it is a costume.
- **image-hover-transform**: stop moving content on hover. Hover feedback belongs to controls; if the image is a link, change the frame or the caption, not the pixels.
- **layout-transition**: animate `transform` and `opacity` instead. For size changes, transform a wrapper (scale) or let the state snap; layout properties cost a reflow per frame.
- **float-layout**: rebuild the columns with grid or flex. Floats remain correct for wrapping text around an image or figure.
- **webgl-no-reduced-motion**: gate the render loop on `matchMedia('(prefers-reduced-motion: reduce)')`: render one static frame, or stop the loop entirely, for users who asked for stillness.
- **fake-form-thanks**: wire the form to its real endpoint, or label the demo honestly in the UI. A thanks message with no network call behind it is a lie the interface tells.
- **serif-terracotta**: break the cluster: change one leg of the trio (a grotesk display face, a non-terracotta accent, or a ground that is not cream) and re-derive the palette from the audience world.
- **saas-2026-cluster**: break the cluster, not one leg: the rule only fires on the full palette core (cream + terracotta + serif) with 2+ stock signals, so removing any core leg clears it - but a retint that keeps the core and swaps one signal for another is not a fix. Give the page its own identity: a display face chosen for this product's world, an accent with a named job, a hero composed around a real artifact instead of the centered stack, and sections shaped by the content instead of the bento grid. A deliberate cream background with its own serif and no stock signals never trips this rule; keep it that way.
- **no-focus-visible**: add a `:focus-visible` style from the palette (a ring token at 3:1 contrast or better, drawn instantly, never transitioned). Hover without focus leaves keyboard users blind.
- **no-disabled-state**: style `:disabled` (and `[disabled]`) so the state reads as intentional: reduced contrast, no hover response, cursor unchanged. A disabled control that looks enabled is a trap.
- **monotonous-spacing**: vary section padding by content weight: hero and closing sections breathe, dense sections tighten. One value everywhere is rhythm replaced by repetition.
- **pointer-no-raf**: batch pointer-driven style writes into `requestAnimationFrame`, or move the effect to CSS. Direct style writes on every pointermove thrash layout.
- **eyebrow-density**: delete the label over most headings. Keep an eyebrow only where it carries category information the heading cannot. Structure comes from heading size and spacing, not a stamp repeated down the page.
- **radius-monotony**: give each element role its radius from the token scale: small controls small, cards the card radius, sheets the largest. One value everywhere means radius stopped carrying hierarchy.
- **centered-everything**: commit to an edge. Body copy, lists and data align left; centering stays for the one hero moment that earns it.
- **middle-dot-meta**: build the meta line from type hierarchy instead of separators: label and value pairs, a table row, or one sentence. Dots repeated down the page are structure faked with punctuation.

## Copy

- **em-dash**: replace with a period, comma, colon or parentheses, whichever the sentence actually needs.
- **buzzword**: replace each buzzword with the specific claim it was hiding (a number, a mechanism, a named outcome), or delete the word. Dose (2026-12-06): purpose only at >=5 distinct visible forms or density >=10 per 1,000 visible words; below that it is advisory, still recorded. One buzzword on a long page is a note, not a verdict.
- **generic-cta**: name the action and its object: "Import your ledger", "See the March report". A CTA that fits any product fits no product. Dose (2026-12-06): purpose only at >=2 distinct forms; one form repeated is advisory.
- **why-us-heading**: "Why choose us" / "Kenapa kami" fits every business on earth. Name the brand and the specific reason: "Kenapa NaikSos" backed by checkable facts (no password, refill guarantee), or drop the section and let the product prove it.
- **fake-strikethrough**: a crossed-out was-price invents a discount that never existed. Show the computed price only; if there is a real tier or promo, compute it from the price function and label the math ("Hemat 10% untuk 10.000+"), never a decorative strikethrough.
- **generic-section-heading**: "Our Features", "Frequently Asked Questions", "Fitur Kami" are template furniture. Name the section after what is actually in it: "Katalog layanan", "Cara pesan", "Yang sering ditanyakan soal refill". If the heading fits any product, the section probably does too.
- **fake-proof**: produce the evidence (certificate, benchmark, source) or remove the claim. Compliance and speed claims without proof are fabrication. A claim inside a fully-attributed quote (named author + role/company in the same card) is the customer's words, not the site's claim, and is not flagged; the same claim in the site's own voice stays hard.
- **lorem**: write the real copy, or label the stand-in in code and in the report. Lorem in a shipped surface is unfinished work wearing a costume.
- **aphoristic-cadence**: rewrite as a plain statement of what the thing does. That construction is a cadence, not an argument.
- **ai-opener**: delete the opener sentence and start with the product's actual fact. The opener exists to fill space before the point.
- **triad-copy**: keep the one adjective that is true and provable, delete the other two, or replace the triad with a concrete detail. Only triads whose three items are all adjectives count, and three such triads are needed; a product or navigation list is not a triad.
- **slop-word**: replace the word with the fact it stands in for (the step count, the figure, the material, the place), or delete it. Literal uses (a climbing harness, bespoke tailoring, an elevated terrace, intricate lace) are excepted by the detector; if it still fires, the use is not the literal one. Dose (2026-12-06): purpose only at >=2 distinct visible forms or density >=3 per 1,000 visible words; below that it is advisory. The finding names the first form in visible copy, never a form that exists only in a script payload.
- **stock-phrase**: delete the phrase and write the product's own fact in its place. "Join thousands of happy customers" becomes the real number with its source, or nothing. Dose (2026-12-06): purpose only at >=2 distinct patterns or density >=3 per 1,000 visible words; below that it is advisory.
- **copy-residue**: delete the leftover: fill the template token, fill the [NEED], remove the chatbot greeting. A token on the page is a delivery failure, not a style nit.
- **copy-brand-word**: rename the brand, or keep the name only when the brief gave it. A brand that holds a listed slop word reads as generated from the first sight.

## Code shape

- **banner-comment**: delete the banner. A file that needs a banner needs a better name or a split.
- **step-narration**: delete narration comments; keep only comments that explain why, a constraint, or a non-obvious behavior.
- **empty-label-comment**: delete the label, or replace it with the actual constraint the next reader needs.
- **vague-todo**: write the task (what, where, done when) or delete the TODO. A TODO with no task is a shrug committed to the repo.
- **console-log**: remove debug output, or route it through the project's logger at debug level.
- **empty-catch**: handle the error (recover, report, or rethrow with context). An empty catch hides the exact failures the user will hit. A deliberate-ignore `catch (_)` in shipped or feature-detection code is not flagged: it is the idiom for an expected, benign failure (for example probing `localStorage` or `navigator.platform`), not a swallowed error in authored code.
- **any-type**: type the value properly. If the shape is genuinely unknown, use `unknown` and narrow it.
- **generic-name**: rename from the domain (the invoice, the ledger entry, the retry budget). Generic names mean the code does not know what it is about.
- **mock-in-prod**: wire the real data source, or gate the mock behind an explicit dev flag and label it in the report.
- **patch-script**: replace string patching with a real edit (a parser, a template, a config value). String replacement on files breaks silently.
- **duplicate-block**: extract the shared logic into one function or component and call it from both places.
- **long-file**: split by responsibility. A 600+ line file is usually several modules wearing one name.
- **comment-density**: delete narration; the code should read without a comment per line. Keep the why-comments.
- **index-key**: key list items by a stable id from the data. Index keys break state when the list reorders.
- **useeffect-fetch**: add an AbortController (or the framework's data layer) so the fetch cancels on unmount and does not race itself.
- **div-soup**: use semantic elements: header, nav, main, section, article, ul/li, button. Divs are for grouping when no element fits, not for everything.
- **inline-style**: move repeated styles into classes or tokens. Inline objects are for genuinely dynamic values only.
- **gradient-blob**: delete the blob. If the hero needs atmosphere, use the product's own material (a real screenshot, a drawn artifact, one flat brand surface) at full commitment.
- **tilted-mockup**: show the product flat and straight-on, cropped like a real screenshot. Perspective is a render, not evidence.
- **trusted-by**: name real customers with permission and what they bought, or cut the strip. Logos without permission are borrowed credibility. The "backed by" branch needs a brand/company/number object ("backed by Google", "backed by 10,000"); "backed by a framework" is not a trust claim.
- **count-up-stats**: print the number with its source and date. If the number cannot be sourced, it does not ship, animated or not. A bare `data-target=` attribute (scroll-snap, not a count-up) is not flagged; a real count-up needs a numeric target or count-up semantics.
- **placeholder-avatar**: use real photos with permission, initials from the actual name in the product's own type, or no avatar. Generated faces are fake people.
- **ai-comment**: delete the narration. If the line needs a comment, state the why in one sentence a teammate would write (constraint, workaround, non-obvious invariant), never the what.
- **commented-code**: delete it. Version control is the archive; commented code rots and lies about what runs.
- **emoji-comment**: remove the emoji. A comment earns its place with a reason, not decoration.
- **placeholder-identity**: replace with the real name, company and domain from PRODUCT.md, or label the data as sample where users can see it. Placeholder people ship nowhere. Instructional phrases ("Start your company", "Enter your company website") are not placeholders; a standalone "Your Company" is.
- **stock-icon-lib**: draw one icon family for this product (24x24 grid, one stroke weight, objects from the product world, per `references/assets.md`). A library may stay only as an internal-tool exception, subset and restyled, never as the identity.
- **no-hover-feedback**: give every control a hover, focus-visible and active treatment in the material system's own language (surface shift, shadow press, ring), recorded in DESIGN.md with the tokens. Controls that never answer the pointer read as rigid no matter how good the static screenshot looks.
- **no-motion**: add transitions from `references/motion-playbooks.md` to the state changes the JS already makes (drawer slide, number tick, panel fade), with the reduced-motion guard. Motion answers what changed and where it came from; if nothing in the product changes state, the finding is a justification candidate, written in the gate report.
- **buzzword-comment**: rewrite the comment to name the concrete constraint or behavior. Words like leverage, robust, seamless, utilize and streamline in a comment say nothing a teammate can act on.
- **print-banner**: delete the decorative print banner. Startup output states the version, the port and the ready state in plain lines, or goes through the project logger.
- **stub-implementation**: implement the function, or delete it and its callers. A body that only returns null, raises NotImplemented or prints TODO is a promise the code does not keep; if the work is genuinely deferred, track it as a task outside the shipped code.

## Deep scan subscores

- **tokens high**: the palette, spacing or type has no system. Extract tokens from DESIGN.md into variables, replace stock utilities and one-off values, and rerun deep_scan until unique colors drop under ~12 and spacing sits on the scale.
- **structure high**: the page skeleton matches a template. Recompose from the content: order sections by the reader's job, break the card grid, and change the hero composition. Rerun and watch the skeleton match percentage fall.
- **copy high**: rewrite with specifics: numbers with sources, named customers or mechanisms, sentences of varied length. Cut buzzwords until density is under 1.5%.
- **code high**: rename from the domain, delete dead defs, extract duplicated bodies, type the anys. Rerun deep_scan; the AST findings name the exact functions.
- **shot high**: the render is washed out or noisy. Commit to a dominant surface color and a real accent; check the screenshot palette again after the change.

## The zero loop

1. Run the line detector and deep_scan. Record both scores.
2. Run `scripts/autofix.py --write <paths>` first: it applies the mechanical fixes (em-dash, throat-clearing, arrow-link, emoji-bullet, tiny-text) and reports each one. Then fix the remaining findings in severity order (hard, purpose, quality, advisory), batching by rule using the recipes above.
3. Rerun both scanners. A round is done when the scores move; if a round does not move them, the fix was cosmetic, revisit the recipe.
4. Stop at detector 0 blocking findings and deep vibe score at or under the gate threshold (default 40, or the project threshold in DESIGN.md), or after 5 rounds with the remaining findings justified one by one in the gate report.
5. Never reach zero by suppression comments, baseline edits or deleting the check. Suppression is for a justified exception with a written reason, and it is reported.

### scaffold-title

Write the product's real title and meta description. This is the first line a source view shows; "Vite + React" announces nobody finished the job.

### scaffold-favicon

Ship the product's own mark (assets.md icon system). A framework bolt in the tab is a leftover, not a logo.

### missing-og-image

Add an og:image (1200x630) from the product's own visuals. Blank link previews read as unfinished.

### secret-in-client

Rotate the key first (it is public the moment it ships), then move the call server-side or behind a proxy. Never suppress this one.

### empty-test

Write the assertion the test name promises, or delete the test. Coverage costume is worse than no test: it lies.

### numbered-name

Rename by intent: `data2` becomes the thing it holds. If two values need numbers, the code wants a list or a clearer split.

### serif-accent-word

Either commit to a serif display face for the whole headline (with a written reason, typography.md) or drop the italic accent word. One borrowed italic in a sans page is the current generated hero move.

### gradient-avatar

Use real photos of real people, or no testimonials. Gradient initials are invented people with generated faces.

### throat-clearing

Delete the announcement, keep the point. "Here's the thing: the cache is stale" becomes "The cache is stale." The opener adds no fact.

### binary-contrast

State the second half only. "It isn't the deploy. It's the cache" becomes "The cache is the problem." The negation is manufactured drama. Colloquial denial ("not exactly X, but [instruction]") is not the formula; it needs "not X, but Y" with Y a claim.

### neon-color

Replace the neon hex with a color that has a job: derive from the world palette (palette.py), keep saturation for one small signal at most. Neon reads as generated before any layout does.

### emoji-bullet

Use real list structure and let typography mark the items. An emoji bullet is decoration doing structure's job.

### arrow-link

Remove the arrow; make the link text say where it goes. "Read the pricing" beats "Learn more →" twice over.

### transition-all

Name the properties: `transition: opacity .15s, transform .15s`. `all` animates layout properties you never meant to move and hides which change the motion belongs to.

### no-zoom

Remove `user-scalable=no` and any `maximum-scale` below 2 from the viewport meta. If the layout breaks when zoomed, fix the layout; locking zoom locks out low-vision readers.

### question-headline

Answer the question in the headline instead of asking it. "Ready to ship faster?" becomes the claim with its evidence: what ships, how much faster, for whom.

### double-hyphen

Set real punctuation: a comma, a colon, parentheses, or two sentences. `--` is typewriter residue in set type.

### dark-inversion

Design the dark palette as its own system: surfaces, ink, and accent chosen for dark, verified in dark. `filter: invert(1)` inverts photos, shadows, and brand colors into accidents.

### cursor-none

Restore the native cursor. A custom cursor is a second pointer fighting the platform's; if the surface needs a special affordance, change the element, not the pointer.

### infinite-animation

Give the motion an end, or a pause control. A loop that never stops stops meaning anything; if it signals a live state, tie it to the state change.

### slow-transition

Bring interface motion to 150-300ms. Slower is for large, rare scene changes only, and those get named in the motion signature, not sprinkled on hovers.

### typewriter

Set the headline as text. If the product is a terminal, show a real terminal; a typing effect on marketing copy delays the one sentence that matters.

### most-popular

Let the pricing structure come from the offer: how many tiers the product actually has, which one the business wants sold, and why. A ribbon on the middle tier by reflex is pattern, not strategy.

### welcome-hero

Replace the greeting with the product: the actual screen, the actual output, the job done. The first viewport is evidence, not a handshake.

### all-in-one

Name the job, the person, and the outcome: "invoicing for freelancers who bill by the hour" beats any all-in-one claim.

### bento-grid

Use the mosaic only when the items are true peers with genuinely different content shapes. Otherwise compose by importance: one large thing, supporting things, in reading order.

### how-it-works

Name the section after its actual steps ("From upload to invoice in three moves") or fold the steps into the product story. The stock heading promises a template, and the template delivers three numbered circles.

### generic-illustration

Replace library illustrations with product-specific imagery: real screenshots, real photos, a diagram of the actual system, or confident empty space. A borrowed character with no connection to the product is decoration wearing a costume.

### imagine-opener

Describe the real thing. "Imagine if reporting took minutes" becomes "Reports close in four minutes; here is the run log."

### z-index-chaos

Define a layer scale (base, sticky, dropdown, modal, toast) as tokens and use it. A five-digit z-index means two components are fighting and neither knows the stacking order.

### aria-button-div

Use a `button` element. It brings focus, keyboard activation, and the role for free; a div with `role="button"` re-implements all three badly.

### input-zoom-text

Set input font-size to at least 16px. Below that, mobile browsers zoom the page on focus and the form jumps; the fix is one token.

### confetti

Remove the burst. Completion is shown by the result (the order number, the saved state, the next step), not by particles. Celebration effects read as generated delight.

### important-sprawl

Fix the specificity instead: rename, reorder, or scope the rule that loses. Five or more `!important` in one file means the cascade is being fought, and the next fight is already scheduled.

### input-no-label

Give every control a real label: a `<label for>` tied to its id, a wrapping `<label>`, or `aria-label` where a visible label truly cannot exist. Placeholder text disappears on input and was never a label. Non-user-facing inputs (`tabindex="-1"`, inside `aria-hidden`, `type="hidden"`) are not flagged.

### otp-boxes

Use one input with `autocomplete="one-time-code"` and `inputmode="numeric"`. Split digit boxes break paste, password managers, and screen readers for a visual trick.

### no-reduced-motion

Add the `prefers-reduced-motion` path: same state changes, no travel. Every keyframe animation ships with its reduced twin or it does not ship.

### pure-black-white

Pick the pair on purpose: an off-black ink on an off-white ground (or the reverse), from the palette tokens. Pure #000 on pure #fff is the unchosen default and glares at reading sizes. SVG logo fills (`fill="var(--customerLogoColor, #000)"`) are not a chosen surface; a `<style>` block defining the page's own colors is.

### accent-sprawl

Cut to one accent family plus neutrals, or write the system that assigns each family a job. Four rainbow accents means the eye has nowhere to land and every section shouts in a different color. Density gate (2026-12-06): fires only at >=5 accent families AND >=2 per 100 opening tags.

### arbitrary-values

Move the repeated values into the token scale (spacing, size, radius) and reference the tokens. Eight or more one-off pixel values in a file is a scale that exists only by accident. Density gate (2026-12-06): fires only at >=8 values AND >=5 per 100 opening tags.
