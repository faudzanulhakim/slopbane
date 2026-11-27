# Typography: type choice, scale, and text placement

Text is where template shows first: a stock font pairing, one size for everything, centered paragraphs, labels floating without a grid. This file is the discipline.

## Choosing type (anti-stock)

- Never ship a named stock pairing (the detector lists eight: Archivo+IBM Plex Mono, Space Grotesk+Inter, Poppins+Inter, Plus Jakarta Sans+Inter, Playfair Display+Inter, Montserrat+Open Sans, Sora+Inter, Manrope+Inter). A pairing is stock when any AI asked for "a modern font" would name it.
- Derive the pairing from the direction world and the audience: a workshop tool can carry a condensed grotesque; an editorial product earns a serif with real optical sizes; a console wants a neutral sans with tabular figures. State the reason in DESIGN.md in one line.
- One display face, one text face, one mono for data/IDs. A fourth family needs a written reason.
- Prefer variable fonts with weight range over loading five static weights.

## Scale discipline

- One scale per surface, ratio 1.125-1.25 for product UI, 1.25-1.333 for editorial. Operate surfaces: 11/12/13/14/16/20/28 is a full ladder; more than 7 distinct sizes in one view is sprawl (deep_scan flags it).
- Line-height: 1.2-1.3 headings, 1.4-1.5 UI text, 1.5-1.7 long-form reading. Letter-spacing: -0.01em to -0.02em on large headings, +0.04-0.08em on 11px uppercase labels, 0 elsewhere.
- Weights: regular carries content, medium marks labels/titles, semibold/bold only for the one dominant element. If everything is bold, nothing is.
- Numbers: tabular figures wherever numbers align in columns or update live.

## Text placement

- Left-align body text and labels; center only single-line display moments (a verdict, an empty state). Centered paragraphs are a template tell.
- Measure: 45-75 characters per line for prose (65ch target); UI labels under 40 characters or they wrap by design, not by accident.
- Every text block sits on the 4px grid: baselines align across columns, label sits 4-8px above its value, value sits 2-4px above its sublabel.
- Hierarchy order in every group: label (small, muted, uppercase where apt) -> value (large, bright) -> consequence (small, muted). Never value first with the label as an afterthought.
- One text alignment per column. Mixed left/center/right in one column reads as mess.
- Truncation is designed: ellipsis with full text in tooltip/title, never silent clipping mid-word at random widths.

## Copy placement (words are layout too)

- Panel and section titles name the question answered, in the user's words (see the operator language system in modern-polish.md).
- No filler microcopy: every string either names an entity, states a consequence, or labels an action. Delete strings that do none of the three.
- Sentence case for UI text; Title Case only for proper names. ALL CAPS only for 11px labels and status chips.
