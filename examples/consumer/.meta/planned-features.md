# Planned features

<!-- SHOWCASE SAMPLE: illustrative, NOT a live plan. It shows what a populated
     .meta/planned-features.md looks like and gives project-flow's SessionStart hook something
     to print. The epic numbers are illustrative. A real consumer replaces the rows with their
     own and removes this banner. -->
<!-- One row per feature. Horizons: now, next, later. Statuses: idea, epic #N, shipped #N.
     Graduate a row by filing an epic and writing its number into Status.
     Rules: project-flow's references/planned-features.md -->

Ship a VSTO Excel add-in, backed by Python tooling and docs, that the desk can install and use
under the corporate ClickOnce and no-admin constraints.

| Feature | Why | Horizon | Status |
|---|---|---|---|
| Ribbon and task pane over the analytics | The desk runs pricing and risk from inside Excel instead of a script | now | epic #41 |
| Pricing and risk analytics layer | One verified quant surface the add-in can call with no Office in the loop | now | shipped #27 |
| Error handling and diagnostics | A failed calculation tells the user why, and support can read a log | next | idea |
| Signed ClickOnce release with user docs | v1.0 installs on a managed machine without an admin | next | idea |
| Live market data feed | Prices refresh without a manual paste from the terminal | later | idea |
| Scenario comparison view | Two risk runs side by side, to answer "what changed" | later | idea |
