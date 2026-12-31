**Changed** (`src/screens/EditScreen.pa.yaml`): added `lblDue` ("Due date") and `dpDue` (`ModernDatePicker@1.0.1`, token grounded in powerapp-canvas-controls) between `ddStatus` and `btnSave`. `dpDue.DefaultDate` is `galRequests.Selected.Due_x0020_Date`. `Due_x0020_Date` is the DateTime column in `schema/schema.yaml`. `btnSave`'s Patch now saves `Due_x0020_Date: dpDue.SelectedDate` along with Status. I used a date picker so there is no `DateValue()` parsing. I moved `btnSave` from Y=190 to Y=270 to make room.

**Geometry** (all X=20, bands checked pairwise, no overlaps):
- lblStatus 100–130
- ddStatus 130–170
- lblDue 180–210
- dpDue 210–250
- btnSave 270–310

**Validation:** this project has no `.pa.yaml` validator script, so none was run. I did not invent one. The checks were manual: tokens against the grounded catalogue, columns against the schema, and the rectangle check above.

**Studio steps (in order):**
1. Paste the updated EditScreen source.
2. Confirm `dpDue` shows the selected request's due date.
3. Pick a request, change the date, press Save, and check the list row.

**Inferred (not grounded):**
- `DefaultDate` is my assumption for the modern date picker's seed property. The catalogue grounds only `.SelectedDate` as its output. If the paste is rejected on that property, delete the `DefaultDate` line and set it in Studio's property bar, or use `SelectedDate` only if Studio shows it as an input.
- The existing `DropDown@0.0.45` and `Button@0.0.45` tokens were already in the file. I left them alone.

**Notes:**
- A blank due date writes Blank to the list on Save.
- `Requests` is expected to hold 25,000 rows. The Patch targets one record (`galRequests.Selected`), so delegation is not affected.
- I did not check how `galRequests` is filtered.

**Report back for the paste log:** whether the paste was accepted, whether the picker defaults correctly, and whether Save persisted the date.

Authored only. Nothing is landed until a human confirms it.
