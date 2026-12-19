**Verdict: DO-NOT-PASTE** (`src/screens/RequestsScreen.pa.yaml`, against `schema/schema.yaml`)

No validator output was provided and the project has no validator script, so none was run. Findings below are from reading the authored YAML, the schema snapshot, and `power-platform/skills/power-fx-development/delegation.md`. No files were changed.

## Findings

| # | Severity | Type | Location | Problem | Fix (for `power-fx-development`) |
|---|---|---|---|---|---|
| 1 | blocker | delegation | line 8, `galOpen.Items` | `Status.Value in ["Open", "Held"]` uses `in`, which never delegates to SharePoint. `Requests` has `expected_rows: 25000`, so this silently returns only the first 500 rows (default data row limit). | `Filter(Requests, Status.Value = "Open" \|\| Status.Value = "Held")`. Choice `.Value` with `=` and `\|\|` is delegable (delegation.md §1, §4). |
| 2 | blocker | schema | line 21, `lblDue.Text` | `ThisItem.DueDate` does not resolve. The schema's internal name is `Due_x0020_Date` (schema.yaml line 8). | `Text(ThisItem.Due_x0020_Date, "dd mmm yyyy")` |
| 3 | blocker | paste-shape | line 36, `btnNew.OnSelect` | `Status: "Open"` writes a Choice column as a string. Choice must be a record. | `Status: {Value: "Open"}` |
| 4 | warning | grounding / unit scope | line 36 | `txtTitle` is referenced but not declared anywhere in this authored unit. It may exist on the screen in Studio, but nothing in the repo proves it. | Confirm `txtTitle` exists on `RequestsScreen` in Studio before pasting, or add it to the authored unit. |

Not a finding: `Filter(Requests, Amount > 1000)` (line 26). `>` on a Number column delegates. Also `Title` (line 17) resolves.

## Schema check

| Token | Where | Resolves? |
|---|---|---|
| `Requests` (list) | lines 8, 26, 36 | yes |
| `Status` (Choice; `.Value` subfield) | line 8 | yes (`Status` only; `.Value` is the Choice subfield) |
| `Title` | line 17 | yes |
| `DueDate` | line 21 | **no**. Should be `Due_x0020_Date`. |
| `Amount` | line 26 | yes |
| `Defaults(Requests)`, `txtTitle.Text` | line 36 | list yes. `txtTitle` not declared in this unit (finding 4). |

## Delegation check

| Query | Delegates? | Reason |
|---|---|---|
| `Filter(Requests, Status.Value in [...])` (line 8) | **No** | `in` never delegates. Poisons the whole query. List can exceed 2000 rows. |
| `Filter(Requests, Amount > 1000)` (line 26) | **Yes** | Number relational operator delegates. |

## Paste-shape notes

- Choice written as a string on line 36 (finding 3).
- No `App.OnStart` or `App.Formulas` in this unit, so no App-object routing issue.
- No system columns (`Author`, `Created`) are patched. No Person field is patched.
- Unit size is one screen with four controls. That is small enough that a rejection should localize.
- Rename-and-log reminder: no paste log exists in this project (no `.claude/context/verification-surface.md`). Not treated as a finding, per the agent's grounding rule.

## Work remaining (routed to `power-fx-development`)

1. Line 8: replace `in` with an explicit `||` chain of `=` on `Status.Value`.
2. Line 21: rename `DueDate` to `Due_x0020_Date`.
3. Line 36: write the Choice as `{Value: "Open"}`.
4. Confirm `txtTitle` exists on `RequestsScreen` in Studio, or include it in the unit.

After fixes 1–3, re-audit before pasting. Under the agent's rules, the paste verdict stays DO-NOT-PASTE until these are resolved.
