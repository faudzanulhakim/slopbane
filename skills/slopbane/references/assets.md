# Assets: pictures drawn for this product, not borrowed parts

Covers the provider registry, asset plan, cost ledger and style approval, generalized so no single vendor is required.

## Why assets decide originality

Screens look alike mostly because their parts are borrowed: same icon library, gradient hero, empty empty-states, identical stat cards. Products people remember have their own pictures: real objects instead of symbols, scenes in empty states, quiet chrome around them. Tidying spacing cannot fix borrowed parts.

## Provider registry (pick per asset, with a fallback chain)

- P1 Custom drawing provider: any image or illustration MCP or API the user already connected. Best for hero scenes, empty states, spot illustrations, icon sheets in one style.
- P2 Direction and taste layer: DESIGN.md plus the direction round in direction.md. Governs palette, type, layout and the finish gate for every asset.
- P3 Real icon library: the set the project already uses. Interface glyphs only, one consistent stroke and weight. Never add a new icon dependency without asking.
- P4 Free local fallback: hand-authored SVG geometry (shapes, diagrams, linework a session can specify exactly) and CSS. Crisp vector geometry is first-class. SVG imitating a shaded picture reads amateur, use P1 or no picture instead.
- P5 Image generation slot: any other generator the user already connected, for photographic or textured needs. Never connect a new provider without asking.
- P6 References: the user own reference first, then component.gallery for component patterns, then any reference tool the user connected. References give approach (section order, spacing rhythm, framing), never screens, copy, logos, illustrations or signature effects to copy.

## Asset plan (before anything is drawn or spent)

One line per asset: what it shows (a real object or scene from the insight), which provider draws it, its fallback chain with the cost of each hop, and its cost. Add a line for every paid processing call (splitting a sheet, removing a background). Icon sheet and hero go first.

- The user confirms the plan and its total before any credit is spent. Just do it never waives spending: paid calls need a confirmed total or a credit cap the user stated up front. With neither, only free providers run.
- Approve the icon sheet and the hero before drawing the rest, so a wrong style costs 2 images, not 12.
- Say the running total as you go. Reconcile against the provider balance after each batch.
- Any regeneration, fix outside the plan, or paid fallback hop needs its own yes. A fix is a budget addition, never a silent retry.
- Unattended runs spend only inside a pre-stated cap, take only free fallback hops, and list drifted or failed slots in the report.

## Style family

All custom assets share one style family decided in the direction: palette pulled from the hero, one drawing treatment, consistent stroke, consistent light. Neutrals in the UI tint toward the asset palette. One accent in the chrome. If an asset drifts from the family, regenerate it or drop it, never ship a mixed set silently.

## What to draw first (highest originality per asset)

1. Hero or banner scene: the product world in one picture, headline on its empty side.
2. Icon sheet: the objects from the insight, drawn as objects, not abstract glyphs.
3. Empty states: a scene, not a grey box with text.
4. Spot illustrations for the one or two sections that carry the story.
5. Error and loading states in the same family.

## Where icons come from (two routes, in order)

1. **Draw your own family** — the default for interface glyphs and the product's own objects. Hand-authored SVG on the icon system below: one grid, one stroke, objects from the product world, one signature glyph at the identity points. The agent draws these itself; no dependency, no licence question, and the set is the product's fingerprint.
2. **Fetch real brand marks** — only when a page names a real tool (a file card that says Google Docs carries the Google Docs icon). Never draw a look-alike, never a letter in a circle where a real mark exists. `scripts/icon_fetch.py --out <dir> <slugs>` pulls from pinned, openly licensed sources (full-colour logos and one-colour simple-icons, both CC0), writes the SVGs into the project and maintains `icons-credits.json`. Marks remain their owners' trademarks: nominative use only, name tools the product really works with, never imply endorsement, and carry the footer line "Product names and logos are trademarks of their owners". A brand in no permitted source gets named in type, never a drawn imitation.

Forbidden routes: hotlinking random web images, scraping icon sites without a licence, AI-generated raster icons (blurry at 16px, inconsistent stroke), and mixing a stock library into a drawn family.

## Icon system (interface glyphs)

Icons are the asset users see most; a mixed or stock set dates a product faster than any color choice.

- One grid, one stroke: 24x24 viewBox, 20x20 live area (2px padding for optical overshoot), stroke-width 2 (1.5 for a lighter set), round caps and joins, `stroke="currentColor"`, `fill="none"`. Never mix stroke weights inside one set; compensate optically with size and position, not stroke.
- Keylines: circle 20px diameter, square 18px (circles read smaller than squares at equal size). Optical corrections: right-pointing triangles shift ~1px right of mathematical center; dense icons get more internal whitespace, not thinner strokes.
- Sizes drawn per grid: 16px inline (1.5px stroke), 20px compact UI, 24px standard, 32px nav/feature. Scaling a 24px icon to 16px via CSS blurs the stroke; draw or use the 16px variant.
- Icon + text: `inline-flex`, `align-items: center`, gap 6-8px, icon height 1.25em. Icon-only buttons get `aria-label`; decorative icons get `aria-hidden="true"`.
- Forbidden as interface assets: emoji as icons, letter-in-rounded-box logos, mixed icon libraries, generic stock glyphs where the product has its own objects (draw the object: a server rack, a container box, a bell - specific, not abstract).
- Status is a 6px dot plus text, not a colored badge farm. One accent color carries selection and primary actions; status colors mean status only.

## The icon library diet

Stock icon libraries (the big five everyone reaches for) are the
fastest way to look generated: the glyphs are recognizable on
sight and they belong to no product. The detector flags them
(`lucide-stock`, `stock-icon-lib`).

- **Default: draw the family.** 8-20 glyphs cover most products.
  Draw them from the product's own objects (the actual machine,
  document, vehicle, tool) on the grid above. A drawn family is
  a signature asset: it cannot be mistaken for another product.
- **One signature glyph.** Every product gets one custom mark
  used at the identity points (logo lockup, empty states, loading
  moment). It comes from the concept-seed world, drawn once,
  reused everywhere. This is the icon users remember.
- **Library exception, narrow:** an internal tool with no public
  surface may keep a library if (a) only the used glyphs ship,
  (b) stroke weight and grid are restyled to the product's set,
  and (c) the signature glyph is still custom. The exception is
  recorded in DESIGN.md; "we used Lucide because it was there"
  is not a reason.
- **Never mix libraries**, never use a library glyph next to a
  drawn one at the same size, and never let a library's default
  stroke (2px round) become the product's only visual decision.
- **Advanced craft, when the product earns it:** duotone only
  where the second tone carries meaning (state, depth), animated
  glyphs only for live states (a pulse that is the actual
  heartbeat of the data), and filled variants reserved for the
  selected state of the same glyph: one family, state variants,
  never a second set.

## Honesty

- Never draw a look-alike of a real logo. Never use a photo of another business room, product or people as the client own.
- Never generate a logo, avatar or person image as if final without explicit instructions. Use a text wordmark, initials or a geometric placeholder, labeled as such.
- Credit every icon set with source and license in the report.
- Record what is still generic and why: provider missing, balance short, user declined, style drifted.
