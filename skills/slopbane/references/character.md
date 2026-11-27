# Character: the personality every decision answers to

Freshness gives a page an identity layer. Character gives it a
personality: a temperament that decides the hundred small choices the
spec does not cover. Generated UI has no character because every
decision regressed to the mean. Hand-made UI has character because
one person kept making the same kind of choice.

## The character sheet

Generate it at direction time (`scripts/character_sheet.py --project
<name> --kind <kind> --world <world>`), record it in DESIGN.md, and
check the finished page against it at visual verify. Five fields:

1. **Temperament** — one word plus its behavior: precise (says little,
   means all of it), blunt, warm, austere, wry, urgent, quiet, bold,
   crafted, playful. Temperament decides copy voice, density and what
   gets deleted.
2. **Material** — what the page is made of, with a reason: paper and
   ink, brushed metal, graphite and chalk, ledger and stamp, canvas
   and thread, concrete and paint, wood and brass. Material decides
   surfaces, borders, shadows and texture. "Dark because dashboards
   are dark" is not a material decision.
3. **Motion temperament** — how things move: mechanical (slide, tick,
   settle), paper (lift, flip, stack), fluid (one line draws), still
   (instant and honest), springy (overshoot on direct manipulation
   only). One temperament everywhere; mixed motion reads as assembled.
4. **Signature move** — the one recurring decision a visitor could
   describe afterward: status carried as a word in a solid tab,
   numbers larger than their labels, marginalia in an editor's voice,
   timestamps as typography. This is the freshness signature, named
   as behavior.
5. **Forbidden moves** — the character's refusals, written down:
   gradients as decoration, neon, glass stacks, centered hero,
   uniform card rows, emoji icons, stock pairings, pill everything,
   fade-up everywhere, generic labels. A character is defined as
   much by what it refuses.

## The character test (visual verify)

- Cover the logo: could this page belong to anyone else?
- Read three labels aloud: do they sound like this temperament?
- Squint: does the signature move dominate the texture?
- Find one deliberate asymmetry: character or accident? Hand-made
  pages carry one or two deliberate irregularities (a wider gutter
  where the eye rests, a number that breaks the grid on purpose).
  Generated pages are metronome-regular; deep_scan flags uniform
  section rhythm and radius monoculture.
- Check one error state: character holds under stress or it was a
  costume.

A character FAIL is P1. The fix is a stronger temperament decision
applied everywhere, never more decoration.

## Hand-coded signals

Things a person writing by hand does that generators skip:

- Optical alignment over mathematical alignment (icons nudged 1px,
  punctuation hanging outside the measure).
- A designed focus ring, selection color and scrollbar.
- Honest states: empty states written as sentences, loading that
  admits waiting, errors that name the recovery.
- One-off details: a 404 with a voice, a footer that says something
  true, a comment in the source explaining a why.
- Slight rhythm variance: sections breathe differently because their
  content differs, not one padding value pasted everywhere.

See `references/modern-ui.md` for the technique layer.
