Attribute VB_Name = "modAppState"
Option Explicit

' Saving and restoring the Excel settings a macro switches off while it works.
Public Type TAppState
    Calculation As XlCalculation
    ScreenUpdating As Boolean
    EnableEvents As Boolean
End Type

Public Function Library_SuspendApp() As TAppState
    Dim state As TAppState
    state.Calculation = Application.Calculation
    state.ScreenUpdating = Application.ScreenUpdating
    state.EnableEvents = Application.EnableEvents
    Application.Calculation = xlCalculationManual
    Application.ScreenUpdating = False
    Application.EnableEvents = False
    Library_SuspendApp = state
End Function

Public Sub Library_RestoreApp(ByRef state As TAppState)
    Application.Calculation = state.Calculation
    Application.ScreenUpdating = state.ScreenUpdating
    Application.EnableEvents = state.EnableEvents
End Sub
