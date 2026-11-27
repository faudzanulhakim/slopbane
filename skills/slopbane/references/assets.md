# Assets: pictures drawn for this product, not borrowed parts

Source synthesized here: upstream C provider registry, asset plan, cost ledger and style approval. Generalized so no single vendor is required.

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

## Honesty

- Never draw a look-alike of a real logo. Never use a photo of another business room, product or people as the client own.
- Never generate a logo, avatar or person image as if final without explicit instructions. Use a text wordmark, initials or a geometric placeholder, labeled as such.
- Credit every icon set with source and license in the report.
- Record what is still generic and why: provider missing, balance short, user declined, style drifted.
