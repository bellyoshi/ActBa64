# AI のための ActBa64 チートシート

AI に ActBa64 のプログラムを書かせるときに、最初に読ませる 1 枚です。ActBa64 は ActiveBasic 4.24 互換のコンパイラで、**Visual Basic / VB.NET / FreeBASIC とは別の言語**です。ここに無い書き方は、推測せずに [language.md](./language.md) で確かめてください。

`basic` の例はどれもそのままコンパイルでき、すぐ下の「出力」はその実行結果です。

この版は v0.3.9 の次の版に合わせています。`AndAlso` / `OrElse`、`bool.sbp`、`kstr.sbp`、`-bounds`、`-stack` は v0.3.9 以前には無く、ActiveBasic 4 にもありません。AB4 でもコンパイルするソースでは使わないでください。

## 1. ビルド

```text
actba64 hello.abp -o hello.exe
```

- 既定は 64bit の Windows exe。`-actba32` で 32bit、`-linux` で Linux の ELF、`-js` / `-wasm` で JavaScript（コンソールのプログラムだけ）
- `-bounds` を付けると、配列の添字を実行時に調べ、範囲の外ならファイルと行を示して止まる。**動きを確かめるときは付ける**
- `-stack 16M` でスタックの大きさを変える（既定は 64bit が 8 MB、`-actba32` は 1 MB。Windows の exe だけ）
- メインのソースは `.abp`、`#include "x.sbp"` で読むファイルは `.sbp`。文字コードは UTF-8
- エラーは `ファイル(行): 内容` の形で出る
- どこからも呼ばれない関数の中の誤りは、エラーにならないことがある。書いた関数は必ず呼んで確かめる

## 2. ひな形

コンソールのプログラムは先頭に `#console` を書く。`Main` は無く、手続きの外に書いた文が上から実行される。

```basic
#console

Function Add(a As Long, b As Long) As Long
    Add = a + b                 ' 戻り値は「関数名 = 式」
End Function

Sub Increment(ByRef x As Long)  ' 呼び出し元を書き換えるなら ByRef
    x = x + 1
End Sub

Dim i As Long
Dim total = 0 As Long           ' 初期値は As の前
For i = 1 To 3
    total = Add(total, i)
Next
Increment(total)

If total > 5 Then
    Print "total=" + Str$(total)
ElseIf total = 0 Then
    Print "zero"
Else
    Print "small"
End If

Select Case total
    Case 6, 7
        Print "6 or 7"
    Case Else
        Print "other"
End Select
```

出力:

```text
total=7
6 or 7
```

## 3. 書きがちな形 → 正しい形

### エラーになるもの

| 書きがちな形 | 正しい形 |
|---|---|
| `Do While x` / `Do Until x` | `While x` … `Wend`、または `Do` … `Loop While x` / `Loop Until x` |
| `Return 値` | `関数名 = 値`。途中で抜けるなら続けて `Exit Function` |
| `Case 1 To 5` | `If n >= 1 And n <= 5 Then`、または `Case 1, 2, 3, 4, 5` |
| `For Each v In a` | `For i = 0 To n - 1` |
| `Call S(1)` | `S(1)` |
| `a == b` / `a != b` | `a = b` / `a <> b` |
| `// 注釈` | `' 注釈`、`/* 注釈 */` |
| `True` / `False` / `true` | `TRUE` / `FALSE`（大文字だけ）。`#include <bool.sbp>` と書けば小文字の `true` / `false` も使える |
| `As Boolean` | `As Long`。`#include <bool.sbp>` と書けば `As boolean`（小文字） |
| `Const A = 1, B = 2` | `Const` は 1 行に 1 つ |
| `ReDim a(n)` | 大きさは変えられない。`malloc` / `realloc` を使う |
| `Try` / `On Error` | 例外は無い。戻り値を調べる |
| `IIf(c, a, b)` | `If` 文 |
| `s + n`（`String` の変数 + 数） | `s + Str$(n)` |
| `f()->x` | `p = f()` としてから `p->x` |
| `Line Input #1, s` | [§7](#7-ファイル) の `ReadAll` |
| `UCase$` / `LCase$` / `Trim$` / `LTrim$` / `Replace$` | `LCase$` は `Lower$`。ほかは無いので自分で書く |
| 変数名 `line` / `color` | 命令の名前とぶつかる。`lineNo`、`col` などにする |
| `Sub S(p As 構造体)` | `Sub S(ByRef p As 構造体)`。構造体は `ByRef` だけ |
| `InStr(s, "b")` | `InStr(1, s, "b")`。開始位置は省けない |
| `F(1)`（引数は 2 つ） | 引数をすべて書く |
| `ByRef x As Long` に `Byte` や `DWord` の変数を渡す | 同じ型の変数を渡す |
| `foo()`（定義は `Foo`） | 定義と同じ綴りで書く |
| 同じ手続きの中で同じ変数を 2 回 `Dim`（`If` やループの中も） | `Dim` は 1 回だけ。2 回目からは代入する |

### エラーにならず、結果が違うもの

コンパイルが通るので、特に注意する。「警告」と書いたものは警告が出るので、**警告も必ず直す**。

| 書きがちな形 | 起きること | 正しい形 |
|---|---|---|
| `"n=" + n`（リテラル + 数） | 連結ではなく番地の足し算（警告） | `"n=" + Str$(n)` |
| `If p <> 0 And G(p) Then` | `And` は両方を計算することがあり、`p` が 0 でも `G(p)` が呼ばれて落ちる | `If p <> 0 AndAlso G(p) Then`（「または」は `OrElse`）。AB4 でも使うなら `If` を 2 つに分ける |
| `If Not n Then` | `Not` はビット反転。`n` が 5 でも `TRUE`（1）でも真になる | `If n = 0 Then` |
| `If (a = b) = TRUE Then` | 比較の真は `-1`、`TRUE` は `1` なので偽になる | `If a = b Then` |
| `Dim x, y As Long` | `x` は `Double` になる（警告） | `Dim x As Long, y As Long` |
| `Dim s = "abc"` | `s` は `Double` になり、数が入る（警告） | `Dim s As String` としてから代入 |
| 引数なし関数の中で自分を `F()` と呼ぶ | 再帰せず、戻り値の変数を読む（コンパイラのバグ。修正予定） | 直るまでは、引数を付けるか、ループにする |
| ループの中の `Dim k As Long` | 前の回の値が残る | `Dim k = 0 As Long`、または `k = 0` |
| `For i` を `Next k` で閉じる | `i` のループが閉じる（警告） | `Next` か `Next i` |
| `For i = 1 To n` の中で `n` を変える | 終わりの値を毎回読み直すので、回数が変わる | 別の変数に写してから回す |
| `q = a * a`（`a` は `Long`、`q` は `Int64`） | 32bit であふれてから代入される | `q = a` のあと `q = q * a` |
| `If d - 1 < 0 Then`（`d` は 0 の `DWord`） | 4294967295 になり、偽になる | `If d < 1 Then`、または `Long` を使う |
| `S(5)`（引数は `String`） | 数を番地とみなして落ちる | `S(Str$(5))` |
| 配列の範囲の外を読み書きする | 隣の変数が変わる | `-bounds` を付けて確かめる |
| 同じポインタを 2 回 `Delete` | 64bit では落ちる | `Delete p` のあと `p = 0`。0 でないときだけ `Delete` |
| 深い再帰、大きなローカル配列 | 何も表示せずに落ちる | ループに直すか、配列を手続きの外か `malloc` にする。`-stack` で大きくもできる |

## 4. 型

| 型 | バイト数 | 備考 |
|---|---|---|
| `Byte` / `Word` / `DWord` / `QWord` | 1 / 2 / 4 / 8 | 符号なし |
| `Integer` / `Long` / `Int64` | **2** / 4 / 8 | 符号つき。整数はふつう `Long` を使う |
| `Single` / `Double` | 4 / 8 | `As` を省いた変数は `Double` |
| `String` | ポインタ | 中身は UTF-8。`Len` と `Mid$` は**文字数ではなくバイト数**で数える。文字数なら `kstr.sbp`（[§5](#5-組み込み関数)） |
| `*T` / `VoidPtr` / `HANDLE` / `HWND` | 8（`-actba32` は 4） | `Long` に入れない |

- 自分で付けた名前と関数の名前は**大文字と小文字を区別する**。`If` や `Dim` などの命令、基本型、`Type` / `Class` の名前は区別しない
- `Dim a[9] As Long` の要素は**10 個**（添字 0〜9）
- `/` は整数どうしでも `Double`。整数の割り算は `\`
- 型の変換は `式 As 型`。直前の項だけに掛かるので、式全体なら `(a + b) As Long`
- `+=` `-=` `*=` `/=` と `++` `--` が使える
- 1 行に文を 2 つ書くときは `:` で区切る。行の継続は行末の `_`

```basic
#console

Type Point
    x As Long
    y As Long
End Type

Sub Move(ByRef p As Point, dx As Long)
    p.x = p.x + dx
End Sub

Function Sum(a As *Long, n As Long) As Long     ' 配列はポインタで受ける
    Dim i As Long
    Dim t = 0 As Long
    For i = 0 To n - 1
        t = t + a[i]
    Next
    Sum = t
End Function

Dim p As Point
p.x = 10
Move(p, 5)
Print p.x

Dim v[2] = [1, 2, 3] As Long
Print Sum(v, 3)

Dim q As *Point
q = VarPtr(p)
q->y = 7
Print p.y

Print 7 / 2
Print 7 \ 2
Print 7 Mod 3
Print Len("あ")
```

出力:

```text
15
6
7
3.5
3
1
3
```

## 5. 組み込み関数

`#include` なしで使えます。

| 用途 | 関数 |
|---|---|
| 文字列 | `Len(s)` `Left$(s, n)` `Right$(s, n)` `Mid$(s, 開始, 長さ)`（開始は 1 から） `InStr(開始, s, 探す文字列)`（無ければ 0） `Lower$(s)` `Space$(n)` `String$(n, s)` |
| 変換 | `Str$(n)`（前に空白は付かない） `Val(s)` `Hex$(n)` `Oct$(n)` `Chr$(n)` `Asc(s)` |
| 数学 | `Abs` `Sgn` `Sqr` `Sin` `Cos` `Tan` `Atn` `Exp` `Log` `Int`（小さいほうへ） `Fix`（0 のほうへ） `Min(a, b)` `Max(a, b)`（どちらも `Long`） `MathPi()` |
| 乱数 | `Randomize` で種を置き、`Rnd()` は 0 以上 1 未満。0〜9 の整数は `Int(Rnd() * 10)` |
| 日時・時間 | `Date$()` `Time$()` `Sleep(ミリ秒)` `GetTickCount()` |
| メモリ | `malloc(n)` `calloc(n)` `realloc(p, n)` `free(p)` `memcpy(dst, src, n)` `VarPtr(x)` `StrPtr(s)` `MakeStr(p)` `SizeOf(型)` |

`Print a; b` は間に空白、`Print a, b` は間にタブを入れます。最後に `;` を付けると改行しません。

```basic
#console

Dim s As String
s = "Hello, World"
Print Mid$(s, 8, 5)
Print InStr(1, s, "World")
Print Lower$(s)
Print Hex$(255) + " " + Str$(1.5)
Print Val("12.5") * 2
Print Int(-1.5); Fix(-1.5)
Print s[0]
Print "a";
Print "b"
```

出力:

```text
World
8
hello, world
FF 1.5
25
-2 -1
72
ab
```

文字数で数えるときは `#include <kstr.sbp>` を書き、`KLen` `KLeft$` `KRight$` `KMid$` `KInStr` を使います。引数の順は `K` の無い関数と同じです。

```basic
#console
#include <kstr.sbp>

Dim s As String
s = "日本語abc"
Print Len(s); KLen(s)
Print KLeft$(s, 2)
Print KMid$(s, 2, 2)
Print KInStr(1, s, "語")
```

出力:

```text
12 6
日本
本語
3
```

## 6. Class と関数ポインタ

- メンバーは何も書かなければ `Private`
- コンストラクタは `Sub クラス名(...)`、デストラクタは `Sub ~クラス名()`
- 差し替えられるメソッドは `Virtual`、差し替える側は `Override`
- `New` で作ったものは `Delete` で消す。メンバーへはポインタから `->` で届く

```basic
#console

Class Animal
Public
    nLegs As Long
    Sub Animal()
        nLegs = 4
    End Sub
    Virtual Function Cry() As String
        Cry = "..."
    End Function
End Class

Class Dog
    Inherits Animal
Public
    Override Function Cry() As String
        Cry = "Wan"
    End Function
End Class

Function Twice(n As Long) As Long
    Twice = n * 2
End Function

Dim a As *Animal
a = New Dog()
Print a->Cry()
Print a->nLegs
Delete a

Dim f As *Function(n As Long) As Long
f = AddressOf(Twice)
Print f(21)
```

出力:

```text
Wan
4
42
```

## 7. ファイル

`Input #` は行ではなく、**カンマか改行までの 1 項目**を読みます。ファイル全体を読むには API を使います。

```basic
#console

Function ReadAll(path As String) As String
    Dim h As HANDLE
    Dim size As Long
    Dim got As DWord
    Dim buf As *Byte
    ReadAll = ""
    h = CreateFile(path, GENERIC_READ, FILE_SHARE_READ, ByVal 0, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, 0)
    If h = INVALID_HANDLE_VALUE Then Exit Function
    size = GetFileSize(h, 0)
    buf = calloc(size + 1)
    ReadFile(h, buf, size, VarPtr(got), ByVal 0)
    CloseHandle(h)
    ReadAll = MakeStr(buf)
    free(buf)
End Function

Open "cheat_tmp.txt" For Output As #1
Print #1, "apple,10"
Print #1, "melon"
Close #1

Dim item As String
Dim n As Long
Open "cheat_tmp.txt" For Input As #1
Input #1, item, n
Close #1
Print item; n

Print Len(ReadAll("cheat_tmp.txt"))
Kill "cheat_tmp.txt"
```

出力:

```text
apple 10
17
```

## 8. 窓のプログラム

`#console` は書きません。部品のメンバーは、それを使うメソッドより前に書きます。

```basic
#include <Forms.sbp>

Class MainForm
    Inherits Form
Private
    Button1 As Button
    Label1 As Label

    Override Sub InitializeComponent()
        Width = 320
        Height = 200
        Caption = "Sample"
        Button1.Left = 20
        Button1.Top = 20
        Button1.Width = 100
        Button1.Height = 30
        Button1.Caption = "押す"
        AddControl(Button1)
        Label1.Left = 20
        Label1.Top = 70
        Label1.Width = 200
        Label1.Height = 24
        Label1.Caption = "まだ"
        AddControl(Label1)
    End Sub

    Override Function WndProc(msg As DWord, wParam As WPARAM, lParam As LPARAM) As LRESULT
        If msg = WM_COMMAND Then
            If lParam = Button1.Handle Then
                Label1.SetCaption("押された")
            End If
        End If
        WndProc = Super.WndProc(msg, wParam, lParam)
    End Function
End Class

Dim mainWnd As MainForm
Application.Initialize()
Application.Run(mainWnd)
```

- Win32 API は `Declare` なしでそのまま呼べるものが多い。無いものだけ `Declare Function 名前 Lib "dll名" (...) As 型` を書く
- 文字列を渡す API は、末尾に `A` の付かない名前（`SetWindowText` など）を使う。`A` 付きは日本語が文字化けする

## 9. もっと詳しく

| 知りたいこと | 文書 |
|---|---|
| 文法・型・標準ライブラリのすべて | [language.md](./language.md) |
| ActiveBasic との違い | [different.md](./different.md) |
| `TRUE` と比較など、つまずきやすい動き | [known.md](./known.md) |
| 文字コードと API | [unicode-api.md](./unicode-api.md) |
| コマンドのオプション、`-linux` / `-js` / `-wasm` | [build.md](./build.md) |
| N88-BASIC（行番号・`LINE`・`CIRCLE`） | [language.md §1.6](./language.md#16-n88basic-モード) |
| 動く見本 | [src/actba64/samples](../src/actba64/samples) |
