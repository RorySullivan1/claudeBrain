Attribute VB_Name = "modOrders"

' Recalculates the Total column of the Orders sheet. VOID rows keep the total Finance typed.
Public Sub Refresh_Totals()
    Dim i, lastRow As Integer
    Application.Calculation = xlCalculationManual
    Application.ScreenUpdating = False
    ThisWorkbook.Worksheets("Orders").Select
    lastRow = ActiveSheet.Cells(ActiveSheet.Rows.Count, 1).End(xlUp).Row
    For i = 2 To lastRow
        If UCase$(Trim$(ActiveSheet.Cells(i, 2).Value)) <> "VOID" Then
            If IsNumeric(ActiveSheet.Cells(i, 3).Value) And IsNumeric(ActiveSheet.Cells(i, 4).Value) Then
                ActiveSheet.Cells(i, 5).Value = ActiveSheet.Cells(i, 3).Value * ActiveSheet.Cells(i, 4).Value
            End If
        End If
    Next i
    Application.Calculation = xlCalculationAutomatic
    Application.ScreenUpdating = True
End Sub
