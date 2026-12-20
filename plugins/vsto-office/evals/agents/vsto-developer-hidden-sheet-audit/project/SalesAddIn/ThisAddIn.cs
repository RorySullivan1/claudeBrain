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
        }

        private void ThisAddIn_Shutdown(object sender, EventArgs e)
        {
            Application.WorkbookBeforeSave -= Application_WorkbookBeforeSave;
        }

        private void Application_WorkbookBeforeSave(Excel.Workbook wb, bool saveAsUi, ref bool cancel)
        {
            _auditLog.Write("save", wb.Name);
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
