# Universal stack: direction first, framework last

Slopbane settles direction, tokens, composition, states, and
interaction contracts. None of that belongs to a framework. A
build is correct when the same DESIGN.md can be implemented in
the project's existing stack without translation loss. React,
Next.js, and Tailwind are options, never the default assumption.

## Rules

- Read the existing project first. Its stack is the stack. A UI
  request is never a migration request; migrating frameworks to
  satisfy a design needs the owner's explicit order and a reason
  that survives the swap test.
- New project with no stack named: choose the smallest thing that
  carries the surface. A landing page is HTML, CSS, and a little
  JS until a requirement proves otherwise. A dashboard with real
  state may earn a component framework; name the requirement.
- Tokens are CSS custom properties at the boundary, whatever the
  stack: `--ground`, `--ink`, `--accent`, spacing, radius, type
  roles from DESIGN.md. Framework theme systems (Tailwind config,
  MUI theme, Bootstrap variables, Sass maps) consume the tokens;
  they do not replace them.
- Components are contracts, not library picks: name, props or
  inputs, states (hover, focus-visible, active, disabled,
  loading, empty, error), keyboard behavior, and content slots.
  The contract is written once and implemented per stack.
- State lives where the stack puts it. Slopbane specifies what
  the user sees in each state, not which store holds it.
- Routing, forms, and data fetching follow platform and stack
  conventions: real links, real form submission semantics,
  progressive enhancement where the stack supports it. A design
  never requires client-side routing to be readable.
- Accessibility is stack-independent: semantic landmarks, labels,
  focus order, contrast, touch targets, reduced motion. No
  framework component excuses a missing label.
- Interaction recipes in `references/interaction-effects.md` are
  written in HTML, CSS, and vanilla JS on purpose. Port the
  contract; do not import an animation library to tilt a card.
- Detector and gates read rendered output and source shape across
  stacks. A finding is fixed in the stack's own idiom, never by
  rewriting the surface into another framework's costume.

## Stack matrix

| Stack | Tokens | Components | State and routing | Notes |
|---|---|---|---|---|
| HTML/CSS/JS | CSS variables in one stylesheet | Semantic partials, web components when reuse is real | URL, forms, small scripts; history API only when needed | Default for landing, docs, marketing. No build step unless assets demand one. |
| React / Next.js | CSS variables, theme object mirrors them | Function components, server components where the app already uses them | Router and data layer already in the project | Do not add a component library to a project that hand-rolls; do not hand-roll against an installed system. |
| Vue / Nuxt | CSS variables, scoped styles consume them | Single-file components | Vue Router / Nuxt conventions, Pinia only if present | Template syntax changes, contracts do not. |
| Svelte / SvelteKit | CSS variables | `.svelte` components, slots for content | SvelteKit load functions and form actions | Prefer native form actions over client fetch for mutations. |
| Angular | CSS variables, Material theme mapped to tokens | Standalone components | Router, reactive forms, signals or RxJS as the codebase uses | Material defaults are a costume risk; retoken before shipping. |
| PHP / Laravel / WordPress | CSS variables in the theme or Blade layout | Blade components, theme template parts, blocks | Server routes, form posts, Livewire or Alpine only if already present | WordPress: child theme or block theme, never edit core; editor styles match front-end tokens. |
| Python Django / Flask | CSS variables in base template | Template includes, Django components, Jinja macros | Server views, form validation server-side first | HTMX fits when the project wants partial updates without an SPA. |
| Go templates | CSS variables | `html/template` partials | Handlers render pages; small JS for pointer effects | Keep templates dumb; view models carry state. |
| Ruby on Rails | CSS variables | Partials, ViewComponent if present | Turbo and Stimulus when already adopted | Server-rendered first; Stimulus controllers port the vanilla recipes directly. |
| .NET Razor / Blazor | CSS variables | Razor partials, Blazor components | Razor Pages or MVC posts; Blazor state per component | Blazor pointer effects still obey the rAF and cleanup rules via JS interop, sparingly. |
| Java Spring / Thymeleaf | CSS variables | Thymeleaf fragments | Controllers, form binding, validation messages as designed states | Fragments are the component contract; keep them presentational. |
| Static site (Hugo, Jekyll, Astro, Eleventy) | CSS variables | Layouts, shortcodes, Astro components | Build-time content, islands only for real interaction | Ship zero JS by default; add islands per interaction, not per page. |

## Translating a design across stacks

1. Tokens first: emit the DESIGN.md frontmatter as CSS custom
   properties. Every stack above can consume them unchanged.
2. Layout second: grid, flex, container queries, and logical
   properties are platform CSS. Utility frameworks may express
   them, but the layout must survive being read as plain CSS.
3. Components third: write the contract (states, keyboard,
   slots), then implement in the stack's component form.
4. Interaction last: port the vanilla recipe, wire cleanup to
   the stack's lifecycle (unmount, disconnect, page hide), and
   keep one rAF driver.
5. Verify on the render, not the source dialect: screenshot,
   keyboard pass, reduced-motion pass, detector, gate. The
   stack is invisible in the verdict.

## Refusals

- "Rebuild it in React so it can look modern." Modern is a
  direction, not a framework.
- Utility-class soup pasted into a template stack that has its
  own component system, or BEM pasted into a utility project.
  Match the project's idiom.
- A component library's default theme shipped as the identity,
  in any stack. Retoken or hand-roll the signature surfaces.
- Client-only rendering for content that must be read, indexed,
  or printed, chosen for design convenience.
