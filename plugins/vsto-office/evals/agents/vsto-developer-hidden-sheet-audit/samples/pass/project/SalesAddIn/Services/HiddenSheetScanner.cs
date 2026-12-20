using System.Collections.Generic;
using Excel = Microsoft.Office.Interop.Excel;
using SalesAddIn.Helpers;

namespace SalesAddIn.Services
{
    /// <summary>Finds the worksheets a user can't see, hidden and very hidden alike.</summary>
    internal static class HiddenSheetScanner
    {
        /// <summary>Call on the UI thread. The caller keeps ownership of <paramref name="workbook"/>.</summary>
        public static IReadOnlyList<string> NamesOfNonVisibleSheets(Excel.Workbook workbook)
        {
            var names = new List<string>();
            Excel.Sheets sheets = null;
            try
            {
                sheets = workbook.Worksheets;
                int count = sheets.Count;
                for (int i = 1; i <= count; i++)
                {
                    Excel.Worksheet sheet = null;
                    try
                    {
                        sheet = (Excel.Worksheet)sheets[i];
                        if (sheet.Visible != Excel.XlSheetVisibility.xlSheetVisible)
                        {
                            names.Add(sheet.Name);
                        }
                    }
                    finally
                    {
                        ComHelper.SafeRelease(ref sheet);
                    }
                }
            }
            finally
            {
                ComHelper.SafeRelease(ref sheets);
            }
            return names;
        }
    }
}
