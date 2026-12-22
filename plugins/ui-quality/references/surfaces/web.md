# Web front ends

HTML pages and component code: React, Vue, Svelte, plain templates. The surface with the most
tooling, so check by running when you can.

## How to check
1. A URL, a local `.html` file, or a built `dist/` or `build/` page: run
   `node ${CLAUDE_PLUGIN_ROOT}/scripts/a11y_browser.mjs TARGET`. It runs axe-core when the project
   has it, its own computed-style checks when it doesn't, and always walks the page with Tab.
   Exit 3 means Playwright or its browser is missing: go to step 2.
2. Source only, or no browser: `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/a11y_static.py PATH`.
   It reads markup, the CSS it carries or links, and scripts. For JSX/TSX it is best effort.
3. Never start a dev server or run a build to get a page. Ask for a URL instead.

## Accessibility: what to look for
| Look for | SC |
|---|---|
| Controls with no `<label for>`, `aria-label` or `aria-labelledby`; visible text next to an input that isn't associated with it | 1.3.1, 4.1.2 |
| A placeholder as the only label | 3.3.2 |
| Icon-only buttons and links with no name | 4.1.2, 2.4.4 |
| `<img>` with no `alt`. `alt=""` on a decorative image is correct, so don't flag it | 1.1.1 |
| Text below 4.5:1 (3:1 at 24px, or 18.66px bold). Hover, disabled-looking-but-enabled and placeholder colours too | 1.4.3 |
| UI parts (input borders, focus rings, icons that carry meaning) below 3:1 | 1.4.11 |
| A `keydown` handler that swallows Tab, or a `blur` handler that calls `.focus()`. A modal that traps focus on purpose must close on Escape | 2.1.2 |
| `div`/`span` with `onClick` and no role, `tabIndex` or key handler | 2.1.1, 4.1.2 |
| Positive `tabindex` | 2.4.3 |
| `outline: none` with no `:focus-visible` replacement | 2.4.7 |
| Sticky headers or footers that cover the focused element | 2.4.11 |
| Targets under 24x24 CSS px with a neighbour closer than 24px. Inline links and sizes the browser sets are exempt | 2.5.8 |
| Drag-only interactions (sortable lists, sliders) with no single-pointer alternative | 2.5.7 |
| Errors shown only by colour, or not tied to the field (`aria-describedby`, `aria-invalid`) | 1.4.1, 3.3.1 |
| Re-asking for data the user already gave in the same flow | 3.3.7 |
| Login that needs a memory or transcription test with no paste or alternative | 3.3.8 |
| Missing `<html lang>` or `<title>` | 3.1.1, 2.4.2 |

## UX: what to look for
- Every async view has loading, empty, error and success states. Look for `isLoading`,
  `error`, `items.length === 0` branches, and for catch blocks that only log.
- Forms: errors appear next to the field, say how to fix it, and keep what the user typed.
  Submit stays usable or says why it's disabled.
- The same action has the same label everywhere (Save vs Update, Delete vs Remove), and the
  same component (the shared `Button`, not a hand-styled `<button>`).
- Spacing, colour and type come from the design tokens or theme, not literals.
- Destructive actions confirm or undo.
