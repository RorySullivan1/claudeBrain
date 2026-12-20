# power-platform

Power Apps canvas apps (pa-yaml, Power Fx, controls, design), SharePoint lists, Power BI DAX, Power Query M and Graph API, with developer and pre-paste review agents.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install power-platform@claudebrain
```

**Always-on context cost:** ~876 tokens per session (`claude plugin details power-platform@claudebrain`). Skills and agents add more only when they fire.

`references/air-gap.md` is the one-way clipboard model behind every canvas workflow, and
`references/powerapps-docs-source.md` is the grounding source for control semantics.

## Skills

- `graph-api-integration` — Microsoft Graph for SharePoint and M365: app registration, permissions, MSAL tokens, site and list ids, paging, throttling
- `power-apps-components` — Reusable canvas components: component libraries, custom properties, responsive containers, themes, HtmlText
- `power-apps-editable-table` — Editable, spreadsheet-style grid in a canvas app: a collection-backed gallery with add, delete and bulk save
- `power-apps-svg` — Dynamic SVG drawn in Power Fx: progress rings, gauges, sparklines, badges, charts without Power BI
- `power-bi-dax` — DAX for Power BI: measures, CALCULATE and filter context, time intelligence
- `power-fx-development` — Write and debug Power Fx over SharePoint, delegation first: Patch, Filter, collections, variables
- `power-fx-review` — Review canvas-app Power Fx for delegation, performance and correctness
- `power-query-m` — Power Query M: shape, clean and combine data before the model, query folding, SharePoint sources
- `powerapp-canvas-controls` — Grounded catalogue of canvas YAML controls: real Control tokens, variants and outputs. Use before writing any control, or on "which control should I use"
- `powerapp-canvas-design` — Canvas screen layout: placement, size, overlap, scrolling, modals, layouts that survive a paste
- `powerapp-canvas-development` — Author canvas-app source in pa-yaml v3.0 and its Power Fx
- `powerapp-canvas-project-management` — Run a canvas-app project as a repo: source control, provisioning, build book, hand-off
- `sharepoint-column-formatting` — SharePoint column and view formatting JSON: status pills, data bars, conditional colours, Flow buttons
- `sharepoint-list-architecture` — Design SharePoint lists as an app backend: schema, column types, indexes, lookups, 5000-item threshold
- `studio-transfer` — Move canvas-app source between Power Apps Studio and git across a clipboard air gap

## Agents

- `power-platform:powerapp-canvas-developer` (model: `sonnet`) — Builds and changes a canvas app in its offline `.pa.yaml` source: grounds every control token, computes layout collisions, validates, and returns landed-ready…
- `power-platform:pre-paste-review` (model: `haiku`) — Read-only last gate before canvas-app YAML is pasted into Power Apps Studio: audits the authored Power Fx against the schema snapshot and delegation rules and…

## Workflows (prose, run by name)

- `workflows/change-end-to-end.md`
- `workflows/control-grounding.md`
- `workflows/screen-build.md`

## References

- `references/air-gap.md`
- `references/powerapps-docs-source.md`

## Evals

`evals/triggers.jsonl` holds 27 trigger cases: prompts that should, or should not, load this plugin's skills and agents. `evals/agents/` holds 2 planted-defect case(s): `canvas-developer-date-picker` (powerapp-canvas-developer), `pre-paste-review-schema-delegation` (pre-paste-review). asset-forge's `/test-assets` command runs them; its `guides/testing.md` describes the method.

## Claim ledger

`reviews/ledger.jsonl` holds 17 recorded judgment(s) about this plugin's factual claims (schema: claudebrain's `claim-grounding` skill).
