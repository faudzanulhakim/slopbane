# Palette: color fitted to the project, not the category

## The rule

Color comes from the audience world's objects, never from the category default. A repair bench has solder green, copper, flux amber. A night market has lantern amber on indigo. A seed packet has leaf green on packet cream. If the palette could be pasted onto any other business unchanged, it is slop, however disciplined the tokens look.

## The procedure

1. Profile the project first (`scripts/project_profile.py`): surface kind, existing colors and fonts, mood keywords. Existing brand colors are constraints, not suggestions.
2. Run the direction round (`scripts/concept_seed.py --surface <surface>`) and take the assigned world.
3. Generate the palette from the world: `scripts/palette.py --world <world-id> --seed "<project>" --surface <surface>`. It returns role-based colors with WCAG contrast pairs and rejects familiar stock combos.
4. Record the palette in DESIGN.md with one job per color. A color without a job gets removed.
5. Re-run palette.py with a different seed only to change the accent variant; the world stays unless the direction round is re-run.

## Roles

- **ground**: the page field. Comes from the world's largest surface (bench grey, chart buff, dome black).
- **surface**: cards, tickets, panels. Usually the world's paper or label stock.
- **ink**: body text on surface. Must pass 4.5:1 on surface.
- **text_on_ground**: text directly on the ground. Its own role, because a dark ground with light tickets needs chalk text, not ink.
- **muted**: secondary text. 3:1 minimum on ground, never for body copy.
- **line**: rules, borders, perforations. The world's wiring (copper, carbon, pencil).
- **accent**: once per screen, at the key action. If it is everywhere it means nothing.
- **ok / warn / critical** (Operate surfaces only): status semantics, used for status and nothing else. Amber that decorates is a lie.

## Contrast discipline

- Body text pairs pass 4.5:1. Large display type passes 3:1.
- The accent is usually a fill: put ink or surface text on it. Accent-colored text on the ground fails more often than it passes; palette.py warns when so.
- Adjust by darkening or lightening the text color in steps, never by shrinking the text or hoping.

## Familiar palettes (reject on sight)

- Paper cream + ink black + single red: the stock anti-slop look.
- Purple-to-blue gradient family: the stock SaaS look.
- Dark background + neon accent + mono labels: the stock dev-tool look.
- Flat white + gray borders + one blue: the sterile default.
- Any palette whose accent is the category's default blue with no world reason.

palette.py flags the first combo automatically; the rest are judged in visual verify.

## Contrast hierarchy (not flat, not template)

Accessibility contrast (4.5:1 body, 3:1 large/UI) is the floor, not the design. Flat contrast - everything at the same emphasis - is its own template tell. Build three deliberate levels:

- **High**: the one dominant element per view (verdict, price, headline). Brightest text on darkest ground or the reverse; accent fill allowed here only.
- **Medium**: working content (body text, table values, panel titles). Full text color on surface.
- **Low**: metadata, captions, units, timestamps. Muted color, smaller size, never below 4.5:1 for anything the user must read to act.
- Status colors sit outside the hierarchy: they mean state, never emphasis. An accent used for decoration at three levels is noise.
- Check the render in grayscale: if the hierarchy survives without color, the contrast system works. If everything merges, the levels are flat.

## Fitting color to the project

- Mood keywords from the profile bend the world choice, not the hex values: a calm product in a loud world takes the register down (safer), it does not recolor the world grey.
- Existing brand colors outrank the world palette: keep the brand hex, take roles and neutrals from the world.
- One world per project. Mixing two worlds is done with `concept_seed.py --mix` (form from one, material from the other), and the palette follows the material world.
- Consecutive projects must not reuse a world: register each pick (`--register-used`) and deal with `--avoid-used` so the portfolio does not converge on one look.
