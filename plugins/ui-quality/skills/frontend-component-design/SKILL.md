---
name: frontend-component-design
description: >-
  Load before writing or refactoring a UI component (React, Vue, Svelte): its props API, where
  state lives, composition, design tokens, accessible defaults.
---

# Front-end component design

How to shape a component so it is easy to use correctly, hard to use wrongly, and accessible
without the caller remembering to make it so. The examples are React and TypeScript. The rules
hold for Vue, Svelte and web components.

**Not here:** colours, type and brand (brand-publishing), framework tutorials, auditing a
finished UI (ui-quality's `accessibility-auditor` and `ux-reviewer` agents), and building a
whole feature in its own context (ui-quality's `frontend-developer` agent). Python UIs and
back-end code are python-dev's `python-development`.

## 1. Start from the call site
Write the line the caller will write before the component:

```tsx
<QuantityStepper value={qty} min={1} max={99} onChange={setQty} label="Quantity" />
```

If that line needs a comment to be understood, the API is wrong. Then:
- **Name props for what they mean, not how they look:** `variant="danger"`, not `red`;
  `size="sm"`, not `small={true}`.
- **One way to do each thing.** Avoid both `disabled` and `isDisabled`, or both `onChange`
  and `onValueChange`. Follow the platform's names (`value`, `onChange`, `disabled`, `checked`)
  so the component reads like a native element.
- **Booleans default to false**, so a prop's absence means "off": `disabled`, `loading`.
  `showIcon={false}` as the usual case means the default is backwards.
- **Unions over flags.** `variant: "primary" | "secondary" | "ghost"`, not three booleans that
  can all be true.
- **Spread the rest onto the root element** (`...rest`, typed as the element's own props) so
  `id`, `aria-*`, `data-*` and handlers work without new props. Forward `ref` to the element
  that takes focus.
- **Required means required.** Make a prop optional only when a sensible default exists.

## 2. Decide where state lives
Ask who needs to know the value:

| Who needs it | Where it lives |
|---|---|
| Only this component (open/closed, hover) | Local state |
| The parent, to read or reset it | Controlled: `value` + `onChange` from the parent |
| Both, depending on the caller | Controlled when `value` is passed, uncontrolled with `defaultValue`, never both at once |
| Siblings or distant parts of the page | Lift it to the nearest common parent, or a context scoped to that subtree |
| The server | A data-fetching layer (query cache, loader), not copied into component state |
| The URL (filters, tabs, pagination) | The router's search params |

- **Derive, don't sync.** Compute values from props and state during render. A `useEffect` that
  copies a prop into state is a bug waiting for the prop to change.
- **One owner per value.** If two components each hold a copy, one of them will be stale.
- **Clamp and validate at the edge** where input enters (`min`/`max`, parsing), so the rest of
  the component can trust its state.

## 3. Compose, don't configure
When props multiply (`headerText`, `headerIcon`, `showFooter`, `footerButtons`, ...), the component
wants children instead:

```tsx
<Card>
  <Card.Header>Billing</Card.Header>
  <Card.Body>...</Card.Body>
</Card>
```

- Prefer `children` and named slots (compound components, or render props for data the child
  needs) over a growing config object.
- Keep layout out of leaf components. A `Button` doesn't set its own margin, and the parent
  spaces its children.
- Split a component when it does two jobs: fetching and showing, or a list and its row.
  Presentational parts with plain props are the ones worth testing in isolation.

## 4. Use the design tokens
- Colour, spacing, radius, type size and shadow come from the project's tokens: a theme object,
  CSS custom properties, or the Tailwind config. Find them before writing styles.
- No literal `#0d4a70` or `padding: 6px 14px` in a component when a token exists. If no token
  fits, add one in the token file and say so. Don't hide a one-off in the component.
- Reuse the shared primitives (`Button`, `Field`, `Dialog`) before writing a new one. A second
  hand-styled button is how a UI drifts.

## 5. Accessible by construction
Build these in, so callers get them for free. They are what ui-quality's `accessibility-auditor`
checks (WCAG 2.2 AA):
- **Native elements first:** `<button>` for actions, `<a href>` for navigation, `<input>`,
  `<select>`, `<dialog>`. A clickable `<div>` needs a role, `tabIndex` and key handlers, and still
  falls short (2.1.1, 4.1.2).
- **Every control has a name.** A `label` prop the component wires to `<label htmlFor>` with a
  generated id (`useId`). Icon-only buttons take a required `aria-label` (4.1.2). A placeholder
  is not a label (3.3.2).
- **Errors are tied to the field:** `aria-invalid`, plus `aria-describedby` pointing at the
  message, and the message is text, not only a red border (1.4.1, 3.3.1).
- **Focus:** keep the visible focus ring (`:focus-visible`, 3:1 against its background; 2.4.7,
  1.4.11). Dialogs move focus in on open, return it on close, and close on Escape (2.1.2).
  Never use a positive `tabIndex` (2.4.3).
- **Targets** at least 24x24 CSS px, or spaced so a 24px circle on each touches no other (2.5.8).
- **State changes announce themselves:** `role="status"` for "Saved", `role="alert"` for errors
  (4.1.3). Disabled buttons say why, nearby.
- **Contrast** comes from the tokens, so check a token pair once rather than every use (1.4.3).

## 6. Every data-backed component has four states
Loading, empty, error (with a way to retry) and success. Design all four at the API level, with
props or slots for each, so callers can't forget one. A `catch` that only logs is a missing error state.

## 7. Test behaviour, not structure
- Query by role and name, as a user finds things: `getByRole("button", { name: "Increase quantity" })`.
  A test that needs a `data-testid` often marks a missing accessible name.
- Drive with user events (click, type, keyboard), and assert on what the user sees and on the
  callbacks the parent gets.
- Cover the edges the API promises: `min`/`max` clamping, disabled, the error state, keyboard use.
- Don't snapshot whole trees. They break on every style change and catch nothing.

## Checklist
- [ ] The call site reads clearly with no comment, and props use platform names and unions.
- [ ] State has one owner. Nothing syncs props into state with an effect.
- [ ] Children and slots instead of growing config props, and no layout in leaves.
- [ ] Styles come from tokens, and shared primitives are reused.
- [ ] Native elements, named controls, field-tied errors, visible focus, 24px targets, announced status.
- [ ] Loading, empty, error and success are all reachable.
- [ ] Tests find elements by role and name and drive them as a user would.
