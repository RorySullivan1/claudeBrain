# power-platform

Power Apps canvas apps (pa-yaml, Power Fx, controls, design), SharePoint lists, Power BI DAX, Power Query M and Graph API, with developer and pre-paste review agents.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install power-platform@claudebrain
```

**Always-on context cost:** ~2,311 tokens per session (`claude plugin details power-platform@claudebrain`). Skills and agents add more only when they fire.

`references/air-gap.md` is the one-way clipboard model behind every canvas workflow, and
`references/powerapps-docs-source.md` is the grounding source for control semantics.

## Skills

- `graph-api-integration` — Microsoft Graph API for SharePoint and Microsoft 365: Entra ID app registration, delegated vs application permissions, MSAL tokens (client credentials, on-be…
- `power-apps-components` — Reusable Power Apps canvas components and UI: component libraries, custom Input/Output/Behavior properties, responsive containers, themes, and rich content v…
- `power-apps-editable-table` — Editable, spreadsheet-style grid in a canvas Power App: a collection-backed gallery with per-row inputs, add/insert/delete rows and one bulk save
- `power-apps-svg` — Dynamic SVG in a canvas Power App, drawn with Power Fx into an Image control's data URI: progress rings, gauges, donuts, sparklines, badges, colour-by-value…
- `power-bi-dax` — DAX for Power BI: measures, CALCULATE and filter context, time intelligence and model calculations over a star schema
- `power-fx-development` — Write, architect and debug Power Fx in canvas apps backed by SharePoint, delegation above all
- `power-fx-review` — Review Power Fx in canvas apps for delegation, performance and correctness
- `power-query-m` — Power Query and M: shaping, cleaning and combining data before it reaches the Power BI or Excel model
- `powerapp-canvas-controls` — Grounded catalogue of canvas-app YAML controls: which `Control:` tokens, `Variant:` values, enum members and output properties really exist
- `powerapp-canvas-design` — Screen layout, geometry and interaction design for canvas apps: where controls go, their size and overlap, and layouts that survive a paste
- `powerapp-canvas-development` — Author canvas-app source in pa-yaml v3.0: the file structure and the Power Fx inside it
- `powerapp-canvas-project-management` — Run a canvas-app project as a repo: source control, provisioning, hand-off discipline and the records that make a one-way gap survivable
- `sharepoint-column-formatting` — SharePoint column and view formatting: the declarative JSON (elmType, txtContent, style, expressions) that styles list cells and rows without code
- `sharepoint-list-architecture` — Design SharePoint lists as an app backend: schema, column types, indexing and relationships behind a Power App or flow, correct and fast at scale
- `studio-transfer` — Move canvas-app source between Power Apps Studio on a locked-down machine and a git repo across a manual clipboard air gap: the authored → audited → landed l…

## Agents

- `power-platform:powerapp-canvas-developer` (model: `sonnet`) — End-to-end canvas-app developer for a repo that authors canvas-app source offline — designs, authors and validates `.pa.yaml` source, then hands it over the …
- `power-platform:pre-paste-review` (model: `haiku`) — Pre-paste auditor for authored canvas-app Power Fx — the last gate before a human pastes YAML into Power Apps Studio across the air gap

## Workflows (prose, run by name)

- `workflows/change-end-to-end.md`
- `workflows/control-grounding.md`
- `workflows/screen-build.md`

## References

- `references/air-gap.md`
- `references/powerapps-docs-source.md`

## Claim ledger

`reviews/ledger.jsonl` holds 17 recorded judgment(s) about this plugin's factual claims (schema: claudebrain's `claim-grounding` skill).
