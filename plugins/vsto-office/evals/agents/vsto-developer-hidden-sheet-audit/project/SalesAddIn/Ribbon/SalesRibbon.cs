using Excel = Microsoft.Office.Interop.Excel;

namespace SalesAddIn.Ribbon
{
    internal sealed class SalesRibbon
    {
        public void OnAutofitClick(Excel.Workbook workbook)
        {
            foreach (Excel.Worksheet sheet in workbook.Worksheets)
            {
                sheet.Columns.AutoFit();
            }
        }
    }
}
