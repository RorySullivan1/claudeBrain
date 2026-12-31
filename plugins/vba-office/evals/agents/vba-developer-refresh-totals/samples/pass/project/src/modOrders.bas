Attribute VB_Name = "modOrders"
Option Explicit

' Recalculates the Total column of the Orders sheet. VOID rows keep the total Finance typed.
Public Sub Refresh_Totals()
    Dim ws As Worksheet
    Dim state As TAppState
    Dim src As Variant, totals As Variant
    Dim i As Long, lastRow As Long
    Dim errNumber As Long, errText As String

    Set ws = ThisWorkbook.Worksheets("Orders")
    lastRow = ws.Cells(ws.Rows.Count, 1).End(xlUp).Row
    If lastRow < 2 Then Exit Sub

    state = Library_SuspendApp()
    On Error GoTo Cleanup
    src = ws.Range("B2:D" & lastRow).Value
    ' Read with the Price column so one row still comes back as an array; .Formula keeps VOID rows' formulas.
    totals = ws.Range("D2:E" & lastRow).Formula
    For i = 1 To UBound(src, 1)
        If UCase$(Trim$(src(i, 1))) <> "VOID" Then
            If IsNumeric(src(i, 2)) And IsNumeric(src(i, 3)) Then totals(i, 2) = src(i, 2) * src(i, 3)
        End If
        totals(i, 1) = totals(i, 2)
    Next i
    ws.Range("E2:E" & lastRow).Formula = totals

Cleanup:
    errNumber = Err.Number
    errText = Err.Description
    Library_RestoreApp state
    If errNumber <> 0 Then MsgBox "Refresh_Totals: " & errText, vbExclamation
End Sub
