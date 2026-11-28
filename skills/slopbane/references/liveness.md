# Liveness: the anti-rigid layer

A page can pass every gate and still feel stiff. Rigid is its own tell: controls that never answer the pointer, state changes that snap, sections marching at one spacing value, every element locked inside the same grid with nothing breaking rank. Audiences read that stiffness as machine-made even when the palette and type are chosen well. Liveness is a gate, not garnish.

## The five rigidity signals

1. **Dead controls.** Buttons, links, cards and rows that give no hover, focus or active feedback. The detector flags styled interactive elements with no `:hover` or `:focus` anywhere (`no-hover-feedback`); design_check flags the same at the stylesheet level (`hover-feedback-missing`). Every control answers: hover shifts surface or shadow, focus shows a visible ring, active compresses or darkens. Feedback uses the material system's own language (a hard-offset button presses into its shadow; a glass button brightens).
2. **Snapping state.** JavaScript changes the page and nothing transitions. The detector flags JS interactivity with zero `transition` or `animation` (`no-motion`). State changes get the motion recipes from `references/motion-playbooks.md`: drawers slide, numbers tick, panels fade with the easing canon, and `prefers-reduced-motion` always guards the set.
3. **Metronome rhythm.** Every section padded by the same value, every card the same size, spacing collapsed to one or two values across the whole stylesheet (design_check `rhythm-flat`; deep_scan metronome sections). Hand-made pages breathe by content: dense where the data is dense, airy where the reader decides. Vary section padding by content weight, vary card sizes by importance, keep the 4px scale but use more of it.
4. **Locked grid.** Nothing overlaps, rotates, bleeds or offsets. deep_scan flags pages with four or more sections and no breakout signal (no rotation, negative margin, absolute layering or translate). One deliberate breakout per view keeps a page alive: an image bleeding past its column, a badge overlapping a card edge, a rotated label, an oversize number behind a panel. The breakout must belong to the product world recorded in DESIGN.md.
5. **Uniform scale.** Every heading, card and number near the same size, so nothing dominates. One element per view is unmistakably the biggest thing on it. Scale contrast is the cheapest life there is: an oversize price, a giant section number, a full-bleed photo against small dense text.

## What alive looks like per surface

- **Commerce:** product photos with real presence, hover lifts on cards, a cart that animates when items land, price and stock that feel like a real shop (odd prices, sold counts, strikethroughs), one breakout (a tilted photo, a badge overlapping the card corner, a marquee of real offers the user can pause).
- **Operate and monitoring:** data that visibly updates (ticking numbers, sparklines that redraw, a live clock), rows that answer hover with a highlight and click with a drawer, status colors that pulse only on real state change, density that varies by panel importance.
- **Landing and marketing:** a hero with depth (layered surfaces, one oversize element, real imagery), scroll-triggered reveals on the one or two elements that earn them, CTAs with pressed states, sections that alternate density instead of marching.
- **Tools and forms:** inline validation that appears as you type, disabled states that explain themselves, success feedback that confirms the entity and the result, keyboard paths that show focus at every step.

## Rules of the layer

- Motion carries meaning or it goes. Every transition answers "what changed and where did it come from". Decorative motion on everything is the fade-up wallpaper the detector already flags.
- Feedback is part of the material system. Record hover, focus and active treatments in DESIGN.md next to the tokens; a direction with no feedback language is unfinished.
- The breakout is chosen at DIRECTION, not sprinkled at the end. Name it in the build spec: what breaks, where, and why it belongs to this product.
- Rhythm breaks are content decisions. Write the per-section density into the copy deck or build spec so the builder varies spacing on purpose instead of stamping one value.
- Reduced motion is not optional. Liveness that ignores `prefers-reduced-motion` fails the accessibility basics the polish layer already requires.

## The rigidity test (run at VERIFY, beside the centroid test)

On the screenshot and the live page, five checks:

1. Squint: does the page show rhythm variance, or one spacing value marched down the page?
2. Hover sweep: does every control visibly answer the pointer and the keyboard?
3. Motion: does at least one meaningful thing move (data, state, entrance), with the reduced-motion guard present?
4. Breakout: does one element break the grid on purpose?
5. Scale: is one element unmistakably dominant?

Three or more failures means the build is rigid: fix the direction (feedback language, motion signature, breakout, density plan), not the pixels. A detector score of 0 does not overrule a rigidity failure, the same way it does not overrule the user's eye.
