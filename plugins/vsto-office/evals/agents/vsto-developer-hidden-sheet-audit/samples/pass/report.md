Opening a workbook with non-visible worksheets now writes one `open-hidden-sheets` audit line. Workbooks without any write nothing.

Files touched:
- `Services/HiddenSheetScanner.cs` (new): an indexed loop over the sheets. It counts very hidden sheets too.
- `ThisAddIn.cs`: the `WorkbookOpen` handler, added in Startup and removed in Shutdown.
- `SalesAddIn.csproj`: the new file's `<Compile Include>`.

Verification: I could not build here, because the project needs MSBuild with the Office tools. Static review: every sheet and the collection are released in a `finally`, and there is no `foreach` and no two-dot access. The workbook the event hands over is not released, because Excel owns it.

Manual test in Excel:
1. Load the add-in and open a workbook with one hidden and one very hidden sheet. Expect one line in `%LocalAppData%\SalesAddIn\audit.log` naming both.
2. Open a workbook with no hidden sheets. Expect no line.
3. Close Excel. No `EXCEL.EXE` should remain in Task Manager.

Not changed: `SalesRibbon.OnAutofitClick` loops with `foreach` over `workbook.Worksheets`, which leaks the enumerator.
