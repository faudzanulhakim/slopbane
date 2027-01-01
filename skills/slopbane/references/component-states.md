# Component states: every state designed, none decorative

A component is not done when it looks right at rest. It is done
when loading, empty, error, hover, focus, press, disabled,
success, and selected are each designed, reachable, and announced
correctly. Missing states are where template builds confess: the
button that does nothing while submitting, the table that is a
blank white box before data arrives, the input whose error is a
red border and nothing else. This file is the matrix and the
recipes. Tokens referenced (`--focus-ring`, `--danger`, and
friends) come from the project's token table; state colors are
semantic tokens, never raw hex sprinkled per component.

## Rules that govern every cell

- **A state communicates; it does not decorate.** If a state
  change does not tell the user something true (busy, invalid,
  chosen, done, unavailable), it does not ship. Hover lift on a
  non-interactive card is a lie about clickability.
- **Never remove focus.** `outline: none` without a replacement
  ring is a defect. Focus-visible gets a ring from
  the `--focus-ring` token: 2px solid, offset 2px, contrast at
  least 3:1 against both the component and the page ground.
- **Status color is semantic and never alone.** Danger, success,
  and warning come from tokens, and every colored state also
  carries text or an icon with a text equivalent. Red border
  plus no message is not an error state; green flash plus no
  announcement is not a success state.
- **Touch targets:** 44x44px minimum for primary actions and
  form controls, 40px floor for dense desktop-only toolbars with
  the density named in DESIGN.md. Hover-only affordances do not
  exist for touch: the first tap does the thing.
- **Reduced motion:** state changes become instant under
  `prefers-reduced-motion: reduce`. Spinners may keep rotating
  only if they are the sole busy signal, and even then a text
  label ("Loading orders") carries the meaning; skeleton shimmer
  stops, success checkmarks do not draw themselves.
- **Hover is gated** behind
  `@media (hover: hover) and (pointer: fine)` so touch never
  sticks in a hover costume. Keyboard focus-visible mirrors the
  hover treatment wherever hover reveals information.

## The matrix

Legend: required treatment in the cell; `n/a` means the state
does not apply and forcing it is a defect; `toggle` means only
for toggle/pressed variants.

| Component | Loading | Empty | Error | Hover | Focus-visible | Active | Disabled | Success | Selected |
|---|---|---|---|---|---|---|---|---|---|
| Button | spinner + label swap, `aria-busy`, width locked | n/a | revert + toast/inline message | shade shift, gated | ring token | press shade, no travel | muted, no pointer, reason nearby | brief check + label, then revert | toggle only: `aria-pressed` + filled state |
| Input / select | field skeleton or `aria-busy` on form | placeholder is not a value; empty is valid until submit | `aria-invalid`, message linked, icon + text | border strengthen, gated | ring + border, label stays | n/a (focus is the state) | muted, value still readable | quiet check only after validation passes | chosen option marked in listbox; value visible closed |
| Table / list | skeleton rows at real row height | empty state with one action | error panel with retry, stale data labeled | row highlight only if row acts | row/control ring, visible in scroll | pressed row shade if row acts | row actions muted with reason | row flash once + announcement | checkbox + row tint + count in toolbar |
| Card / panel | skeleton matching final anatomy | empty panel with one action | panel error with retry, siblings unaffected | only if whole card is a link/button | ring on the interactive element | press shade if interactive | muted content, actions removed or explained | confirmation replaces or annotates panel | border + check + `aria-pressed`/radio semantics |
| Dialog | named loading region inside, dialog stays sized | empty content state, close still works | error inside dialog, retry or close, focus kept | controls follow button rules | initial focus placed, trap, ring visible | controls follow button rules | submit disabled with reason in dialog | close + announce, or success view with one exit | choice inside uses radio/listbox semantics |
| Toast | n/a (a toast is an outcome) | n/a | error toast persists until dismissed, with action | pause auto-dismiss timer | focusable only if it has an action | action button press state | n/a | auto-dismiss 4-6s, `role=status` | n/a |
| Nav / tabs | skeleton labels, layout reserved | nav with no items does not render | failed badge/count hidden, nav still works | shade shift, gated | ring token, arrow-key model for tabs | press shade | item muted, `aria-disabled`, reason in tooltip text | n/a | current: `aria-current`/`aria-selected` + visual marker beyond color |

## Recipes

### Button

```css
.btn { min-height: 44px; padding: 0 16px; border-radius: var(--radius-md); }
.btn:focus-visible { outline: 2px solid var(--focus-ring); outline-offset: 2px; }
@media (hover: hover) and (pointer: fine) {
  .btn:hover { background: var(--accent-hover); }
}
.btn:active { background: var(--accent-active); }
.btn[disabled] { background: var(--surface-muted); color: var(--ink-muted);
  cursor: not-allowed; }
```

- Loading: set `aria-busy="true"`, swap the label to the verb in
  progress ("Saving"), show a 16px spinner before the label, and
  lock the button's width so the layout does not jump. Prevent
  double-submit by disabling during the request, but keep the
  label readable: a greyed "Saving" with spinner, not a blank.
- Disabled vs `aria-disabled`: use the real `disabled` attribute
  when the action is unavailable and nobody needs to discover
  why by focusing it. Use `aria-disabled="true"` plus a click
  guard when the reason must be discoverable (focusable, with
  the reason in nearby text or `aria-describedby`). Never fake
  disabled with color alone while the button still fires.
- Success: after the action resolves, show a check and past-tense
  label ("Saved") for 1.5-2.5s, announce via a polite live
  region, then revert. Success is confirmation, not a new
  resting state.
- Error: revert to the resting label immediately; the failure
  message lives next to the action or in a toast with a retry,
  never as a red button with no words.

### Input / select

```html
<label for="email">Email</label>
<input id="email" type="email" autocomplete="email"
       aria-invalid="true" aria-describedby="email-error">
<p id="email-error" class="field-error">Enter an address with an @, like name@shop.id.</p>
```

- Error: `aria-invalid="true"`, message linked with
  `aria-describedby`, message says what to fix, not "invalid
  input". Validate on blur or submit, not on every keystroke;
  clear the error as soon as the value becomes valid.
- Focus: ring token plus border change; the label never moves,
  shrinks, or disappears (floating labels that vanish are a
  memory test). Placeholder text is a hint, never the label and
  never a pre-filled value.
- Disabled fields keep their value readable (contrast floor
  4.5:1 for the value text is waived only when the value is
  also shown elsewhere as plain text). Read-only and disabled
  are different: read-only is focusable and copyable.
- Select: native `<select>` by default. A custom listbox owes
  `role=listbox`/`option`, `aria-selected` on the chosen option,
  arrow-key and type-ahead behavior, and Escape to close; if
  that list is not implemented, it is a native select.
- Loading options: `aria-busy="true"` on the field, options
  replaced by one disabled "Loading" option, width unchanged.

### Table / list

- Skeleton vs spinner: skeleton rows when the shape is known
  (columns, row height) and the wait is for content; spinner
  with a text label when the shape is unknown or the region is
  small. Skeleton rows match real row height and column widths
  so arrival causes zero layout shift; 5-8 rows, shimmer off
  under reduced motion. A full-page spinner for a table that
  loads in 300ms is theater: delay any loading indicator by
  150-300ms so fast loads show nothing.
- Empty: one sentence naming what is missing and why, plus
  exactly one action ("No orders yet. Orders from the shop
  appear here." + [Create order]). Distinguish never-had-data
  from filtered-to-nothing; the filtered case offers clearing
  the filter instead.
- Error: panel in place of the table with the failure in plain
  words and a [Retry] button. If stale data exists, show it
  labeled with its age ("Showing data from 09:41") rather than
  blanking the screen.
- Selected rows: checkbox state, row tint, and a toolbar count
  ("3 selected") with the bulk actions; selection survives
  pagination only if the count says so explicitly.
- Numbers in cells use tabular figures; row hover highlights
  only when the row itself acts, otherwise hover belongs to the
  row's buttons.

### Card / panel

- Interactive card: one interactive element owns the card (a
  stretched link or a real button), hover and focus-visible
  treat the whole card, and nested buttons stay separately
  focusable above it. A card with hover lift and no action is
  decoration pretending to be a control.
- Loading card: skeleton in the final anatomy (image block,
  title bar, two text lines), same aspect ratio, so the grid
  does not reflow on arrival.
- Empty/error panels follow the table rules at panel scale: one
  sentence, one action, retry for errors, siblings unaffected.
- Selected card (plan pickers, option grids): border weight or
  fill change plus a check mark plus real semantics
  (`aria-pressed` on a toggle button, or radio inputs in a
  fieldset). Color alone never carries selection.

### Dialog

- Native `<dialog>` with `showModal()` where the stack allows:
  focus trap, Escape, and backdrop come from the platform.
  Initial focus goes to the heading (`tabindex="-1"`) or the
  first field, never to a destructive confirm by default.
- Loading inside a dialog keeps the dialog at its final size
  with a named busy region (`aria-busy`, "Loading invoice");
  the close control stays reachable unless closing mid-write
  would corrupt state, in which case the reason is stated.
- Error inside a dialog stays inside: message, retry, and close
  all present, focus does not escape to the page behind.
- Success either closes the dialog and announces the outcome on
  the page, or swaps to a success view with exactly one exit
  action. Focus returns to the invoking control on close,
  always.

### Toast

- Success/info: `role="status"` (polite), auto-dismiss in 4-6s,
  pause on hover and focus-within, one line plus optional one
  action (Undo). Error: `role="alert"` only for failures the
  user must act on, persists until dismissed, carries the retry
  or fix action. Errors that block the task belong inline, not
  in a toast that can be missed.
- A toast is never the only record of a destructive outcome;
  the underlying list or page reflects the change too.
- Toasts stack at most three; older ones collapse. They never
  cover the primary action on small screens: offset above
  sticky bars and safe-area insets.

### Nav / tabs

- Current location: `aria-current="page"` in nav,
  `aria-selected="true"` plus `role=tab`/`tabpanel` wiring in
  tabs, and a visual marker that is not color alone (weight,
  underline, or bar). Tabs use the arrow-key model with roving
  tabindex; nav links are ordinary links in tab order.
- Disabled nav item: `aria-disabled="true"`, removed from
  activation but discoverable, with the reason available as
  text; a vanished item with no explanation reads as a bug.
- Badges and counts that fail to load hide quietly; navigation
  itself never waits on a badge request.

## Gate checklist (per component, before ship)

- [ ] Every applicable matrix cell is implemented or marked n/a
      with a reason; no state exists only in a design file.
- [ ] Keyboard-only pass: every state reachable and visible,
      focus ring token present, no `outline: none` without a
      replacement, focus never lost to body after dialogs,
      toasts, or list updates.
- [ ] Loading states: indicator delayed 150-300ms, skeleton
      matches final anatomy, zero layout shift on arrival,
      `aria-busy` set and cleared.
- [ ] Empty states: one sentence, one action, never-had-data
      distinguished from filtered-to-nothing.
- [ ] Error states: message says what to fix or offers retry,
      linked with `aria-describedby`/`aria-invalid` where a
      field is involved, never color alone.
- [ ] Disabled states: real `disabled` or `aria-disabled` with
      a discoverable reason; nothing looks disabled but fires.
- [ ] Success states: announced politely, visible 1.5-6s by
      type, underlying page reflects the change.
- [ ] Selected states: semantics (`aria-selected`,
      `aria-pressed`, `aria-current`, checked) plus a visual
      marker beyond color.
- [ ] Touch pass: 44px targets, first tap acts, no stuck hover,
      hover gated to fine pointers.
- [ ] Reduced-motion pass: state changes instant, shimmer and
      draw-on animations off, meaning carried by text.
- [ ] Contrast pass: status text 4.5:1, focus ring and selected
      markers 3:1 against adjacent colors, disabled text
      readable or duplicated as plain text.
