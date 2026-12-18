# vba-office

VBA for Excel, Word, Outlook and PowerPoint: development, object model, UserForms, data access, tests, add-ins, review and distribution.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install vba-office@claudebrain
```

**Always-on context cost:** ~1,511 tokens per session (`claude plugin details vba-office@claudebrain`). Skills and agents add more only when they fire.

## Skills

- `vba-addin-building` — Build distributable Office VBA add-ins (.xlam, .ppam, .otm, Word .dotm) from plain-text .bas/.cls/.frm source by COM-driving Office: import modules, inject d…
- `vba-code-test-writing` — Write tests for VBA macros and add-ins, where the runner lives inside the host Office app and there is no headless CI: Rubberduck test modules (annotations,…
- `vba-data-access` — Get data into and out of external stores from VBA (SQL Server, Access/ACE, ODBC, other workbooks) via ADO and DAO: connection strings, Recordset and Command,…
- `vba-development` — Write, architect and debug VBA macros and add-ins across Excel, Word, Outlook and PowerPoint: standard and class modules, UserForms, worksheet UDFs, event ha…
- `vba-distribution` — Package, sign and deploy VBA macros and add-ins onto end-user machines: `.xlsm` vs `.xlam` vs exported `.bas`, installing an add-in, code-signing a VBAProjec…
- `vba-excel-object-model` — Drive Excel's own objects from VBA: Tables/ListObjects (append rows, columns by name, structured references), PivotTables (PivotCaches.Create, fields, refres…
- `vba-maintenance` — Maintain, debug and modernize VBA that already runs (or used to): runtime errors (1004, 91, 13, 438), compile errors, macros broken by an Office update or fi…
- `vba-review` — Review VBA macros and add-ins (Excel, Word, Outlook, PowerPoint)
- `vba-userforms` — Build VBA UserForms, the dialog layer of Office macros: settings, input and wizard dialogs; TextBox, ComboBox, ListBox, Frame, MultiPage and other controls;…

## Agents

- `vba-office:vba-developer` — Senior VBA engineer for this repo's Office automation layer — Excel/Word/Outlook/ PowerPoint macros, `.xlam` add-ins, worksheet UDFs, and UserForm dialogs in…

## Claim ledger

`reviews/ledger.jsonl` holds 18 recorded judgment(s) about this plugin's factual claims (schema: claudebrain's `claim-grounding` skill).
