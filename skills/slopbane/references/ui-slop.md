# UI slop: tells, why they read as generated, what to do instead

Sources synthesized here: anti-slop core rules R-01 to R-40 and its UI, human and mobile sub-skills, upstream B craft-floor and detector rule names, upstream C borrowed-parts audit. Detector ids in backticks map to `scripts/slopbane.py`. Run the detector, then judge purpose: a finding means justify it in one line or change it.

## Three tiers

- Hard gate: absolute. Honesty, function, accessibility. Any failure blocks delivery.
- Purpose gate: technique allowed, reason required in writing. Fails only as an unjustified default.
- Quality lock: consistency requirement.

## Hard gate (UI)

- No dead controls (`dead-control`). Every button, link, dropdown and form does something real, or it is removed. A placeholder needs a visible label such as Coming soon plus a TODO in code.
- No nav to nowhere. Every nav item reaches a real section or page.
- Contrast at least 4.5:1 for normal text, 3:1 for large text, checked across the whole area the text crosses, not one point. Never gray text on a colored surface (`gray-on-color`), tint secondary text from the surface hue or the foreground.
- Keyboard works: Tab order follows visual order, Enter and Space activate, Escape closes dialogs, focus indicator visible (`outline-none` is a finding). Actions are buttons, navigation is links, never clickable divs (`clickable-div`).
- Accessible names everywhere: icon buttons get a label, images get alt (`img-no-alt`), fields get visible labels, hover, active and disabled states differ by more than color.
- Three data states minimum: empty, loading, error. A happy-path-only screen is unfinished.
- Mobile is part of the design: no horizontal overflow, no clipped cards, tap targets at least 44px, text never escapes its container. Verify at the narrowest target width.
- Every shipped theme works. If a toggle exists, both modes pass contrast and layout checks.
- Verify before delivery: run or build it, check the console, click every control, record the click-through element by element. Never claim a check you did not run.
- No feature by patch script. Build features in source where they belong, never by an external script doing string replacement on CSS or code (`patch-script`).

## Purpose gate (UI)

- Gradients (`ai-gradient`, `gradient-text`). Blue-purple family as the primary treatment is the single most recognizable AI tell. Keep a gradient only as a hierarchy function or brand identity, with the reason written. Emphasis comes from weight or size, not gradient text.
- Glass (`glass-overuse`). Blur is an accent on at most 1 to 2 surfaces. Navbar plus cards plus modal plus sidebar all frosted flattens hierarchy to nothing.
- Glow (`glow-shadow`). At most 1 to 2 focus elements. Zero-offset colored halos are decoration, shadows carry an offset and a soft blur or they are not shadows.
- Icons (`sparkle-icon`, `emoji-icon`). Sparkle, star, magic wand, lightning, diamond, robot and orb as feature icons say nothing about the content. Icons must be relevant to what they label, drawn from one consistent set or authored SVG, never emoji or unicode glyphs. If no relevant icon exists, use none.
- Cards (`identical-cards`, `nested-cards`). Same-size icon plus heading plus text cards as page structure is the lazy container. Nested cards are always wrong. Vary composition with content hierarchy, and not every feature needs a card.
- Badges and kickers (`eyebrow-chip`). A pill above the H1 holding a label the headline already says is deleted, not softened. Badges only for real status. Never the full capsule plus thin border plus glow plus dot plus uppercase stack.
- Side stripes (`side-tab`). A colored bar down one side of a rounded box is decoration. Use a full border, a tint, or a leading label instead.
- Typography (`overused-font`, `mono-costume`, `wide-tracking-caps`, `tiny-text`). Pick type for brand character and write the reason. Inter, Geist and Space Grotesk are valid only with that reason. Monospace is for code and data, not a technical costume. Body measure 65 to 75ch, display at most 6rem, tracking floor -0.04em, text under 12px fails.
- Backgrounds (`grid-background`). Grid squares, blueprint lines and dot patterns need a real canvas, map or measuring tool under them, or a written identity reason.
- Motion (`bounce-easing`, `fade-up-everywhere`, `marquee`, `pulsing-dot`). One authored moment beats scattered effects and beats one identical entrance on every section. Motion matches the declared MOTION dial, starts from an already visible default, eases out exponentially, and stops under prefers-reduced-motion. Anything moving over 5 seconds gets a pause control.
- Radius and elevation (`pill-everything`). Set a small radius scale and use it as hierarchy. Pills are for small controls. Declare elevation once, border or shadow: a 1px border under a wide soft shadow is the ghost card. Card radii stay near 12 to 16px unless the world chose otherwise.
- Imagery. Real screenshots, real photos of the actual subject, or custom drawings for this product. Never Undraw, Storyset, 3D blob characters, skeleton bars as a product shot, or a fake terminal window as the hero visual. A geometric mask approximating a photo edge reads worse than omitting it: derive a real cut-out or skip the effect.
- Arrows on buttons. An arrow on almost every CTA is decoration. Keep it only where it carries direction meaning, sized proportionally.

## Quality locks (UI)

- Palette: at most 2 to 3 core colors plus 1 accent. Neutrals do not count.
- Structure follows content, not the template order Hero, Features, Testimonials, FAQ, CTA, Footer. Remove sections that only fill a template. No automatic 3-step How It Works, no automatic 3 pricing tiers with the middle highlighted, no Trusted By bar by default, no 4-column template footer by default.
- Section rhythm matches the RHYTHM dial. If RHYTHM is 3, sections visibly vary. If RHYTHM is 1, uniformity is a recorded choice.
- Spacing is a scale, not a feeling: 4, 8, 12, 16, 24, 32, 48, 64px. Tight groups, generous separation.
- Media carries dimensions (`img-no-size`): width and height or aspect ratio on every img, video and iframe, space reserved for late content, hero image never lazy, fetchpriority high, no render-blocking third-party script in head.
- Numbered section markers (`numbered-sections`) only when the sequence itself carries information the reader needs.
- Hero metric template (`hero-metric`): big number, small label, supporting stats, accent. Only with real sourced numbers.

## Mobile reflow (separate pass, not a squeeze)

- Recompose, do not shrink. A desktop dashboard squeezed onto a phone with a wide table is a failure even when nothing overflows.
- Wide tables become stacked rows, cards or a scroll container with a visible affordance, chosen per content.
- Fixed-width children get min-width 0 and wrap. Overflow hidden that clips content is hiding a failure.
- Check 360px, 768px and desktop, plus landscape phone for Operate surfaces.

## Borrowed-parts audit (from upstream C)

List every part that could belong to any product: stock icon set, gradient hero, empty empty-state, copy-paste stat cards, generic illustration, template footer. For each, record what replaces it with something from this product world, or why it stays. Walk the list again after the rebuild.
