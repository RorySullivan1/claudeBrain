# power-platform

Power Apps canvas apps (pa-yaml, Power Fx, controls, design), SharePoint lists, Power BI DAX, Power Query M and Graph API, with developer and pre-paste review agents.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install power-platform@claudebrain
```

**Always-on context cost:** ~7,233 tokens per session (`claude plugin details power-platform@claudebrain`). Skills and agents add more only when they fire.

`references/air-gap.md` is the one-way clipboard model behind every canvas workflow, and
`references/powerapps-docs-source.md` is the grounding source for control semantics.

## Skills

- `graph-api-integration` — Expert at Microsoft Graph API integration for SharePoint and Microsoft 365 — authenticating an app and driving the site-id → list-id → item request chain ove…
- `power-apps-components` — Expert at building reusable Power Apps canvas components and UI elements — the control/layout/rich-content layer of a canvas app
- `power-apps-editable-table` — Expert at building an editable table / spreadsheet-style grid in a canvas Power App — a collection-backed gallery with per-row inputs, add/insert/delete rows…
- `power-apps-svg` — Expert at rendering dynamic SVG inside a canvas Power App — vector charts, KPI rings, gauges, progress bars, sparklines, badges, and custom icons drawn with …
- `power-bi-dax` — Expert at DAX for Power BI — measures, evaluation context, and model calculations over a star-schema semantic model
- `power-fx-development` — Expert Power Fx developer for writing, architecting, and debugging formulas in canvas Power Apps backed by a SharePoint list
- `power-fx-review` — Expert Power Fx code reviewer for Power Apps canvas apps — delegation, performance, and correctness
- `power-query-m` — Expert at Power Query and the M language — the ETL layer that shapes, cleans, and combines data before it lands in the Power BI (or Excel) model
- `powerapp-canvas-controls` — The grounded control catalogue for canvas-app YAML — which `Control:` tokens, `Variant:` values, enum members and OUTPUT properties actually exist, and which…
- `powerapp-canvas-design` — Screen layout, geometry and interaction design for canvas apps — where controls go, how big they are, what overlaps what, and which layouts survive a paste
- `powerapp-canvas-development` — Authoring canvas-app source in pa-yaml v3.0 — the file structure itself and the Power Fx that lives inside it
- `powerapp-canvas-project-management` — Running a canvas-app project as a repo — source control, provisioning, hand-off discipline and the records that make a one-way gap survivable
- `sharepoint-column-formatting` — Expert at SharePoint column and view formatting — the declarative JSON that styles list cells and rows without code, using a restricted "HTML-in-JSON" elemen…
- `sharepoint-list-architecture` — Expert at designing SharePoint lists as an application backend — the schema, column types, indexing, and relationship model behind a Power App or Power Autom…
- `studio-transfer` — Expert at moving canvas Power App source between Power Apps Studio (on a locked-down work machine) and a git repo across a manual clipboard air gap — the aut…

## Agents

- `power-platform:powerapp-canvas-developer` — End-to-end canvas-app developer for a repo that authors canvas-app source offline — designs, authors and validates `.pa.yaml` source, then hands it over the …
- `power-platform:pre-paste-review` — Pre-paste auditor for authored canvas-app Power Fx — the last gate before a human pastes YAML into Power Apps Studio across the air gap

## Workflows (prose, run by name)

- `workflows/change-end-to-end.md`
- `workflows/control-grounding.md`
- `workflows/screen-build.md`

## References

- `references/air-gap.md`
- `references/powerapps-docs-source.md`

## Claim ledger

`reviews/ledger.jsonl` holds 17 recorded judgment(s) about this plugin's factual claims (schema: claudebrain's `claim-grounding` skill).
