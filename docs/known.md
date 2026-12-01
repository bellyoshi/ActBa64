# 既知の問題（AB 4.20 仕様をそのまま踏襲）

ActBa64 の不具合ではなく、**ActiveBasic 4.20 と同じ挙動**として把握しておく項目。

言語の正本は [language.md](./language.md)。ActiveBasic と結果がずれる点は [different.md](./different.md)。

### 定数 `TRUE` (=1) と関係演算の真 (-1) が一致しない

- **定数** `TRUE` / `FALSE` は **1 / 0**（Win32 慣習・BasicHelp）。
- **関係演算**（`=` など）の**式の値**は、真 **-1**、偽 **0**。
- そのため `(TRUE = TRUE)` は **-1** になるが、`(-1 = TRUE)` は **`-1 = 1` で偽**になり、連鎖比較 `(TRUE = TRUE) = TRUE` は直感とずれる（AB 4.20 も **`False`**）。

```basic
#console
If (TRUE = TRUE) = TRUE Then
    Print "True"
Else
    Print "False"    ' AB 4.20 / ActBa64 ともこちら
End If

If (-1 = -1) = -1 Then
    Print "True"     ' こちらは真
Else
    Print "False"
End If
```

比較結果そのものを扱うときは **`-1` / `0` リテラル**や中間変数を使う。回帰: `test/t_true_chain.abp`。

### `As` の無い `Dim` に文字列を入れると数が表示される

`As` を書かない `Dim` は、初期値が文字列でも `String` 型にならない（`As` を省いた `Dim` は `Double`。[language.md §3.1](./language.md#31-const--dim)）。変数には文字列の中身ではなく番地が入り、`Print` すると数が表示される。AB 4.24 も同じ（`47497632` のような数を表示する）。

```basic
#console
Dim a = "hello world"
Print a              ' 4400915 のような数（AB 4.24 も数）
Print "hello world"  ' hello world
```

#### 解決策

`String` 型で宣言してから入れる。

```basic
Dim a As String
a = "hello world"
Print a              ' hello world（AB 4.24 / ActBa64 とも）
```

`Dim a = "hello world" As String` と `Dim a$ = "hello world"` は、ActBa64 では `hello world` を表示するが、AB 4.24 では空の行になる。AB4 と両方で使うソースでは、上の形（宣言してから代入）にする。

### 小文字 `true` / `false`

AB 4.20 では **`true` / `false` は識別子として無効**。ActBa64 も **`TRUE` / `FALSE`（大文字）のみ**組み込み。小文字は未定義変数としてエラーになる。

#### 解決策

ソースの先頭で定義する。`true` を関係演算と同じ **-1** にしておくと、`(true = true) = true` も真になる。

```basic
TypeDef boolean = Long
Const true = -1
Const false = 0
```

### 識別子の大小区別（AB 4.20 同様）

**定数・変数・Sub/Function・Declare 名・Type/Class 名**は定義どおりの綴りで参照する（`TRUE` ≠ `true`、`Foo` ≠ `foo`）。**言語キーワード**、**組み込みランタイム**（`FillMemory` / `memcpy` / `malloc` 等）だけ大小無視。Win32 API は `api.idx` の Declare 名（および Alias の裸名）と一致させる。
