Attribute VB_Name = "CoachingList"
Option Explicit

Private Const CSAT_TARGET As Double = 3.5
Private Const FCR_TARGET As Double = 0.65

Public Sub BuildCoachingList()
    Dim wb As Workbook
    Dim src As Worksheet
    Dim dst As Worksheet
    Dim lastRow As Long
    Dim lastCol As Long
    Dim r As Long
    Dim outRow As Long
    Dim nameCol As Long
    Dim teamCol As Long
    Dim csatCol As Long
    Dim fcrCol As Long
    Dim csat As Variant
    Dim fcr As Variant

    Set wb = ActiveWorkbook
    On Error Resume Next
    Set src = wb.Worksheets("Agents")
    On Error GoTo 0
    If src Is Nothing Then
        MsgBox "Could not find an 'Agents' sheet in this workbook.", vbExclamation
        Exit Sub
    End If

    nameCol = FindColumn(src, "Agent")
    teamCol = FindColumn(src, "Team")
    csatCol = FindColumn(src, "CSAT Avg")
    fcrCol = FindColumn(src, "FCR Rate")
    If nameCol = 0 Or teamCol = 0 Or csatCol = 0 Or fcrCol = 0 Then
        MsgBox "The Agents sheet is missing one of the expected columns.", vbExclamation
        Exit Sub
    End If

    Application.ScreenUpdating = False
    Application.DisplayAlerts = False
    On Error Resume Next
    wb.Worksheets("Coaching").Delete
    On Error GoTo 0
    Application.DisplayAlerts = True

    Set dst = wb.Worksheets.Add(After:=wb.Worksheets(wb.Worksheets.Count))
    dst.Name = "Coaching"
    dst.Range("A1:E1").Value = Array("Agent", "Team", "CSAT Avg", "FCR Rate", "Reason")
    With dst.Range("A1:E1")
        .Font.Bold = True
        .Font.Color = RGB(255, 255, 255)
        .Interior.Color = RGB(31, 56, 100)
    End With

    lastRow = src.Cells(src.Rows.Count, nameCol).End(xlUp).Row
    lastCol = src.Cells(1, src.Columns.Count).End(xlToLeft).Column
    src.Range(src.Cells(2, 1), src.Cells(lastRow, lastCol)).Interior.ColorIndex = xlNone
    outRow = 2

    For r = 2 To lastRow
        csat = src.Cells(r, csatCol).Value
        fcr = src.Cells(r, fcrCol).Value
        If IsNumeric(csat) And IsNumeric(fcr) And Not IsEmpty(csat) Then
            If csat < CSAT_TARGET Or fcr < FCR_TARGET Then
                dst.Cells(outRow, 1).Value = src.Cells(r, nameCol).Value
                dst.Cells(outRow, 2).Value = src.Cells(r, teamCol).Value
                dst.Cells(outRow, 3).Value = csat
                dst.Cells(outRow, 4).Value = fcr
                dst.Cells(outRow, 5).Value = Reason(csat, fcr)
                src.Range(src.Cells(r, 1), src.Cells(r, lastCol)).Interior.Color = RGB(248, 203, 173)
                outRow = outRow + 1
            End If
        End If
    Next r

    dst.Columns("C").NumberFormat = "0.00"
    dst.Columns("D").NumberFormat = "0.0%"
    dst.Columns("A:E").AutoFit
    Application.ScreenUpdating = True

    MsgBox (outRow - 2) & " agent(s) added to the Coaching sheet.", vbInformation
End Sub

Private Function Reason(ByVal csat As Double, ByVal fcr As Double) As String
    If csat < CSAT_TARGET And fcr < FCR_TARGET Then
        Reason = "Low CSAT and FCR"
    ElseIf csat < CSAT_TARGET Then
        Reason = "Low CSAT"
    Else
        Reason = "Low FCR"
    End If
End Function

Private Function FindColumn(ByVal ws As Worksheet, ByVal header As String) As Long
    Dim cell As Range
    For Each cell In ws.Range(ws.Cells(1, 1), ws.Cells(1, ws.Columns.Count).End(xlToLeft))
        If Trim$(CStr(cell.Value)) = header Then
            FindColumn = cell.Column
            Exit Function
        End If
    Next cell
    FindColumn = 0
End Function
