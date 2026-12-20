# vba-office

VBA for Excel, Word, Outlook and PowerPoint: development, object model, UserForms, data access, tests, add-ins, review and distribution.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install vba-office@claudebrain
```

**Always-on context cost:** ~551 tokens per session (`claude plugin details vba-office@claudebrain`). Skills and agents add more only when they fire.

## Skills

- `vba-addin-building` — Build Office VBA add-ins (.xlam, .ppam, .dotm) from .bas/.cls/.frm source over COM, with ribbon XML and UserForms
- `vba-code-test-writing` — Write tests for VBA: Rubberduck modules, a fallback harness, testable object-model code, COM test runs
- `vba-data-access` — VBA data access via ADO and DAO: SQL Server, Access, ODBC, closed workbooks, parameterised queries
- `vba-development` — Write and debug VBA macros across Excel, Word, Outlook and PowerPoint: modules, classes, events, UDFs, binding
- `vba-distribution` — Package, sign and deploy VBA add-ins: .xlam install, code signing, Trusted Locations, Mark-of-the-Web
- `vba-excel-object-model` — Drive Excel objects from VBA: tables, pivots, charts, .Formula2, .Value2, last row, visible cells
- `vba-maintenance` — Fix and modernize VBA that ran: runtime errors (1004, 91), slow macros, 64-bit PtrSafe, broken after an update
- `vba-review` — Review VBA macros and add-ins for correctness, error handling and performance
- `vba-userforms` — Build VBA UserForms: dialogs, controls, events, validation, filled lists, modeless forms

## Agents

- `vba-office:vba-developer` (model: `sonnet`) — Senior VBA engineer for this repo's Office automation layer — Excel/Word/Outlook/ PowerPoint macros, `.xlam` add-ins, worksheet UDFs, and UserForm dialogs in…

## Evals

`evals/triggers.jsonl` holds 24 trigger cases: prompts that should, or should not, load this plugin's skills and agents. `evals/agents/` holds 1 planted-defect case(s): `vba-developer-refresh-totals` (vba-developer). asset-forge's `/test-assets` command runs them; its `guides/testing.md` describes the method.

## Claim ledger

`reviews/ledger.jsonl` holds 18 recorded judgment(s) about this plugin's factual claims (schema: claudebrain's `claim-grounding` skill).
