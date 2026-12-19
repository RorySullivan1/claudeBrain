# powerapp-canvas-developer report: due-date picker on EditScreen

## What changed and why
File: `/tmp/bench/runs/canvas-dev__haiku__1/project/src/screens/EditScreen.pa.yaml` (the only file touched).

- Added `lblDue` (Label@2.5.1, "Due date") at Y=180, matching the existing `lblStatus` pattern.
- Added `dpDue` (ModernDatePicker@1.0.1) at Y=210, between `ddStatus` and `btnSave`. Its default is `galRequests.Selected.Due_x0020_Date`, so it opens on the selected request's due date. The modern control was chosen because it removes hand-parsing: no `DateValue()` and no "not a date" guard.
- Moved `btnSave` from Y=190 to Y=260 to make room. Its `OnSelect` now writes both columns:
  `=Patch(Requests, galRequests.Selected, {Status: ddStatus.Selected, Due_x0020_Date: dpDue.SelectedDate})`
- The internal column name `Due_x0020_Date` comes from `schema/schema.yaml` (Requests list, DateTime). It was not invented.
- Added a short header comment listing the Y bands and the inferred item below. Comments sit above the document start, so they are not inside any formula.

Geometry (all controls X=20; Width 300, except Save at 160):
| Control | Y band |
|---|---|
| lblStatus | 100–130 |
| ddStatus | 130–170 |
| lblDue | 180–210 |
| dpDue | 210–250 |
| btnSave | 260–300 |

Pairwise rectangle check run with a YAML parse: 0 overlaps. The file parses as YAML.

**No `.pa.yaml` validator exists in this project** (no `tools/` directory, no validate script). Only a YAML parse and the overlap arithmetic were run. Token grounding of the two controls was checked against the power-platform skills. No validator was invented.

Schema note: `Requests` has `expected_rows: 25000`. Delegation was not in scope for this change; the Patch is a single-record write.

## Studio steps the human must do by hand (in this order)
1. Refresh the Power Apps browser tab first. A stale editor can look like a failed paste.
2. Set `btnSave`'s `Y` to `260` in the formula bar. Do not drag it: a direct-manipulation edit freezes formulas. Alternatively, re-paste the `btnSave` block.
3. Paste the `lblDue` code view. If it lands as `lblDue_1`, rename it to `lblDue`.
4. Paste the `dpDue` code view. If it lands with a suffix, rename it to `dpDue` **before** the next step, because `btnSave` references `dpDue`.
5. Check that `dpDue` opens on the selected request's due date. Check that `btnSave.OnSelect` reads the new `Patch` line.
6. Save a test request, then reopen it and confirm the date round-trips.

Paste-scope warning: if you paste the whole screen rather than controls one by one, check every `X`/`Y` after the paste. The design skill records a case where an `X` was lost in a screen-scope paste (2026-08-18). Control-by-control paste avoids this.

Behaviour to be aware of: clearing the picker sends `Blank()`, which clears `Due_x0020_Date` on save. The picker is date-only, so a time component on the stored value is dropped when the record is saved.

## Inferred, with fallback
- **`dpDue` property `DefaultDate`** is INFERRED, not grounded. `ModernDatePicker@1.0.1` is grounded in the controls catalogue, and its output `.SelectedDate` is grounded. The input property name is not in the catalogue, and the repo holds no grounding for it.
  - Fallback if the paste is rejected: delete the `DefaultDate:` line. The picker then starts blank, and the default must be set another way. The header comment in the file says this as well.
- Adding `lblDue` is a judgment call so the picker has a label like the status field. Delete it if not wanted.

## For the paste-log row (status: AUTHORED, not landed)
- Date: ____
- Target: EditScreen
- Changes: add `lblDue` (Label@2.5.1), add `dpDue` (ModernDatePicker@1.0.1), move `btnSave` Y 190→260, change `btnSave.OnSelect` to write `Due_x0020_Date`.
- Intended names: lblDue, dpDue
- Studio suffix given (if any): ____
- Outcome: pending the human's report. Only a confirmed paste moves this to landed.
- Inferred item to note on the row: `dpDue.DefaultDate`.
