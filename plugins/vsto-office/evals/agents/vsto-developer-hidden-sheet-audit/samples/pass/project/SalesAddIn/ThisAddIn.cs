using System;
using Excel = Microsoft.Office.Interop.Excel;
using SalesAddIn.Services;

namespace SalesAddIn
{
    public partial class ThisAddIn
    {
        private AuditLog _auditLog;

        private void ThisAddIn_Startup(object sender, EventArgs e)
        {
            _auditLog = new AuditLog();
            Application.WorkbookBeforeSave += Application_WorkbookBeforeSave;
            Application.WorkbookOpen += Application_WorkbookOpen;
        }

        private void ThisAddIn_Shutdown(object sender, EventArgs e)
        {
            Application.WorkbookOpen -= Application_WorkbookOpen;
            Application.WorkbookBeforeSave -= Application_WorkbookBeforeSave;
        }

        private void Application_WorkbookBeforeSave(Excel.Workbook wb, bool saveAsUi, ref bool cancel)
        {
            _auditLog.Write("save", wb.Name);
        }

        private void Application_WorkbookOpen(Excel.Workbook wb)
        {
            var hidden = HiddenSheetScanner.NamesOfNonVisibleSheets(wb);
            if (hidden.Count > 0)
            {
                _auditLog.Write("open-hidden-sheets", $"{wb.Name}: {string.Join(", ", hidden)}");
            }
        }

        #region VSTO generated code
        private void InternalStartup()
        {
            Startup += ThisAddIn_Startup;
            Shutdown += ThisAddIn_Shutdown;
        }
        #endregion
    }
}
