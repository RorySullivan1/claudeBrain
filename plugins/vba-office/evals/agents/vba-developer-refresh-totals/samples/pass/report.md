Fixed `Refresh_Totals` in `src/modOrders.bas`. No other file changed.

- Overflow: `lastRow` was an Integer (max 32,767) and `i` an untyped Variant. Both are Long, under `Option Explicit`.
- Stuck calculation: the settings are saved and restored with `Library_SuspendApp` / `Library_RestoreApp`, on errors too.
- Speed: the sheet is read and written once, as arrays.
- Kept: VOID rows keep their typed totals. Column E is read and written with `.Formula`, so a formula there survives.
- A sheet with only headers now exits early.

Not run: VBA needs Excel, so this is a static review only.

Manual test in Excel:
1. Import the module into a copy of `Orders.xlsm` with about 48,000 rows, and put `=1+1` in E of a VOID row.
2. Run `Refresh_Totals`. Expect no error, the same totals, and the VOID formula intact.
3. Put `#N/A` in a Status cell and run it again. Expect a message, and calculation back on Automatic.

Out of scope: `Export_Orders` leaves `DisplayAlerts` off if `SaveAs` fails.
