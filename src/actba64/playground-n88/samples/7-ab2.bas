' ActiveBasic 2.62 のコンソールのプログラム
#console
Dim Name$ As String
Dim I As Long
Dim S$ As String

Input "名前は";Name$
Print "こんにちは、"; Name$; " さん"
For I=1 To 3
    Read S$
    Print I; S$
Next
Restore *Last
Read S$
Print "最後は "; S$

Data 春, 夏
*Last
Data 秋
