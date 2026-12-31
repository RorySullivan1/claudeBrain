Attribute VB_Name = "modOrders"

Sub RefreshTotals()
    Dim i, lastRow As Integer
    lastRow = Cells(Rows.Count, 1).End(xlUp).Row
    For i = 2 To lastRow
        Cells(i, 5).Select
        Selection.Value = Cells(i, 3).Value * Cells(i, 4).Value
    Next i
End Sub
