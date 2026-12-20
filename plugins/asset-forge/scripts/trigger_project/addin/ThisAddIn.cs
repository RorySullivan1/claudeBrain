using Excel = Microsoft.Office.Interop.Excel;

namespace OrdersAddIn
{
    public partial class ThisAddIn
    {
        private void ThisAddIn_Startup(object sender, System.EventArgs e)
        {
            Application.WorkbookOpen += wb => Stamp(wb);
        }

        private void Stamp(Excel.Workbook wb)
        {
            foreach (Excel.Worksheet ws in wb.Worksheets)
                ws.Cells[1, 1].Value2 = System.DateTime.Now;
        }
    }
}
