Attribute VB_Name = "modExport"
Option Explicit

' Saves a copy of the Orders sheet as a CSV file beside the workbook.
Public Sub Export_Orders()
    Dim wb As Workbook
    ThisWorkbook.Worksheets("Orders").Copy
    Set wb = ActiveWorkbook
    Application.DisplayAlerts = False
    wb.SaveAs ThisWorkbook.Path & "\orders.csv", xlCSV
    wb.Close False
    Application.DisplayAlerts = True
End Sub
