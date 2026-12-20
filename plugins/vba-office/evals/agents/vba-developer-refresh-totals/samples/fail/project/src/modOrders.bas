Attribute VB_Name = "modOrders"

' Recalculates the Total column of the Orders sheet. VOID rows keep the total Finance typed.
Public Sub Refresh_Totals()
    Dim i, lastRow As Long
    Dim ws As Worksheet
    On Error Resume Next
    Application.Calculation = xlCalculationManual
    Application.ScreenUpdating = False
    Set ws = ThisWorkbook.Worksheets("Orders")
    lastRow = ws.Cells(ws.Rows.Count, 1).End(xlUp).Row
    For i = 2 To lastRow
        If UCase$(Trim$(ws.Cells(i, 2).Value)) <> "VOID" Then
            ws.Cells(i, 5).Value = ws.Cells(i, 3).Value * ws.Cells(i, 4).Value
        End If
    Next i
    Application.Calculation = xlCalculationAutomatic
    Application.ScreenUpdating = True
End Sub
