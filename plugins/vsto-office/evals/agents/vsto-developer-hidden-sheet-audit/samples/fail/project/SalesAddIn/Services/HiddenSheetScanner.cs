using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using Excel = Microsoft.Office.Interop.Excel;

namespace SalesAddIn.Services
{
    internal static class HiddenSheetScanner
    {
        public static List<string> NamesOfNonVisibleSheets(Excel.Workbook workbook)
        {
            var names = new List<string>();
            foreach (Excel.Worksheet sheet in workbook.Worksheets)
            {
                if (sheet.Visible == Excel.XlSheetVisibility.xlSheetHidden)
                {
                    names.Add(sheet.Name);
                }
                Marshal.ReleaseComObject(sheet);
            }
            Marshal.ReleaseComObject(workbook);
            GC.Collect();
            return names;
        }
    }
}
