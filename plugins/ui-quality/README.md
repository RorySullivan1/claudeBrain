# ui-quality

Accessibility audits to WCAG 2.2 AA and UX reviews for web, Power Apps, HTML email, PDF and deck surfaces, plus front-end component design and a React developer agent.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install ui-quality@claudebrain
```

**Always-on context cost:** ~290 tokens per session (`claude plugin details ui-quality@claudebrain`), and 159 characters of skill listing. Skills and agents add more only when they fire.

## Skills

- `frontend-component-design` — Props API from the call site, where state lives, composition over configuration, design tokens, the accessibility hooks the auditor checks, the four data states, and behaviour-first tests

## Agents

- `ui-quality:accessibility-auditor` (model: `haiku`) — Read-only WCAG 2.2 AA audit of a web page, component, Power Apps screen, HTML email, PDF or deck, with the success criterion and `file:line` for each finding
- `ui-quality:ux-reviewer` (model: `haiku`) — Read-only review of screens and flows: missing loading, empty and error states, inconsistent labels and components, off-token styles, copy and navigation, ranked
- `ui-quality:frontend-developer` (model: `sonnet`) — TypeScript and React writer: orients on the project's toolchain, follows `frontend-component-design`, runs the tests and type check, and reports failures that were already there

## The checkers

The reviewers don't depend on one stack. Each reads the note for the surface in front of it in
`references/surfaces/` (web, Power Apps, HTML email, PDF, decks, Office task panes), and the
accessibility auditor runs two scripts that install nothing:

| Script | Needs | What it does |
|---|---|---|
| `scripts/a11y_browser.mjs TARGET` | node, Playwright and a browser | Runs axe-core when the project has it, else built-in computed-style checks. Always walks the page with Tab, which axe cannot, to catch keyboard traps (2.1.2) and invisible focus (2.4.7). `--screenshot FILE` gives the UX reviewer a picture. Exit 3 when Playwright is missing. |
| `scripts/a11y_static.py PATH` | Python 3, stdlib only | The fallback: labels, alt text, contrast from inline and simple-selector CSS, positive tabindex, removed focus outlines, small targets, and scripts that swallow Tab or pull focus back. Gives `file:line`. |

`python3 plugins/ui-quality/scripts/probes/probe_a11y.py` checks every rule, a clean page, the
eval fixture, the run with no node on PATH, and the browser script where Playwright is
installed. CI runs it on every pull request.

## Evals

`evals/triggers.jsonl` holds 14 trigger cases, including negatives against brand-publishing's `branding`, python-dev's `python-development` and `python-developer`, and the accessibility auditor against the UX reviewer. `evals/agents/` holds 3 planted-defect case(s): `accessibility-auditor-signup-page` (accessibility-auditor), `ux-reviewer-settings-forms` (ux-reviewer), `frontend-developer-quantity-stepper` (frontend-developer). The developer case's `setup.py` runs `npm ci` on a committed lockfile, so it needs npm and network or a warm npm cache. asset-forge's `/test-assets` command runs them; its `guides/testing.md` describes the method.

## Claim ledger

`reviews/ledger.jsonl` holds 3 recorded judgment(s) about this plugin's factual claims (schema: claudebrain's `claim-grounding` skill).
