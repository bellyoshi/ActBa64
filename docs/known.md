# 既知の問題（AB 4.20 仕様をそのまま踏襲）

ActBa64 の不具合ではなく、**ActiveBasic 4.20 と同じ挙動**として把握しておく項目。

言語の正本は [language.md](./language.md)。ActiveBasic と結果がずれる点は [different.md](./different.md)。

### 落とし穴の一覧

コンパイラが教えてくれるもの:

| 書き方 | どうなるか | 直し方 |
|---|---|---|
| `Sub S(a As Long, b As Long)` を `S(1)` と呼ぶ | エラー | 引数をすべて渡す |
| `ByRef x As Long` へ `Byte` や `DWord` の変数を渡す | エラー（別の `Type` の変数は警告） | 同じ型の変数を渡す |
| `Dim a, b As Long` | 警告。`a` は `Long` ではなく `Double` | `Dim a As Long, b As Long` |

コンパイルは通り、AB 4.24 と同じ結果になるもの:

| 書き方 | どうなるか | 直し方 |
|---|---|---|
| `q = a * a`（`a` は `Long`、`q` は `Int64`） | 32bit であふれてから代入される | `q = a : q = q * a` |
| `If Not F() Then`（`F` が `TRUE` を返す） | `Not 1` は -2 なので真のまま | `If F() = 0 Then`。自分の関数なら `#include <bool.sbp>` の `true` を返す |
| `(1 = 1) = TRUE` | 偽（-1 と 1） | `= TRUE` と比べず、`If 式 Then` |
| `For i = 1 To n` の中で `n` を変える | 終わりの値を毎回読み直すので、回数が変わる | 別の変数に写してから回す |
| ループの中の `Dim k As Long` | 0 に戻らず、前の値が残る | ループの中で `k = 0` |
| `d - 1 < 0`（`d` は 0 の `DWord`） | 偽（4294967295 になる） | `d < 1` と書くか、`Long` を使う |
| `Len(s)` / `Left$` / `Mid$` | バイト単位。`"日本語"` は既定の UTF-8 で 9（AB 4.24 と `-sjis` は 6） | 文字数で数えるなら `#include <kstr.sbp>` の `KLen` など |

コンパイルは通り、動かすと落ちるか、黙って壊れるもの:

| 書き方 | どうなるか | 直し方 |
|---|---|---|
| 配列の範囲の外に書く | 隣の変数が変わる | `-bounds` を付けてコンパイルすると、実行時に場所が分かる。`Dim a[n]` の添字は 0〜n |
| `0` での整数の割り算、`0` のポインタを読む | 落ちる | 先に確かめる |
| `If p <> 0 And F(p[0]) Then` | `And` の右も計算されることがあり、`p` が 0 だと落ちる | `AndAlso`（ActBa64 だけ）か、`If` を 2 つに分ける |
| 同じポインタを 2 回 `Delete` | 64bit では落ちる。32bit では何も起きないように見えることがある | `Delete p : p = 0` とし、0 でないときだけ `Delete` |
| `String` の引数に数を渡す（`S(5)`） | 数を番地とみなすので落ちる | `S(Str$(5))` |
| 深い再帰や、大きなローカル配列 | スタックが足りずに落ちる（限界は[下の表](#再帰の深さとローカル配列の限界)） | ループに直すか、配列をグローバルか `New` / `malloc` にする。`-stack 16M` のようにスタックを大きくもできる |

### 再帰の深さとローカル配列の限界

スタックは 64bit が 8 MB、`-actba32` と AB 4.24 が 1 MB。ActBa64 では `-stack 16M` のように付けてコンパイルすると変えられる。足りなくなると何も表示せずに落ち、終了コードは `0xC00000FD` になる。下は Windows で落ちるまで動かして測ったおよその値で、引数や変数が増えると浅くなる。

| 手続きの中の配列 | 64bit の再帰の深さ | `-actba32` の再帰の深さ |
|---|---|---|
| なし | 10 万回 | 1.7 万回 |
| 100 バイト | 4.7 万回 | 6,500 回 |
| 1,000 バイト | 7,800 回 | 960 回 |
| 4,000 バイト | 2,000 回 | 200 回 |
| 10,000 バイト | 770 回 | 60 回 |

ローカル配列 1 つの大きさは、64bit で約 8 MB、`-actba32` で約 1 MB まで。AB 4.24 は 10 万バイトの配列でも `0xC0000005` で落ちる（5,000 バイトは動く）ので、AB4 でもビルドするソースでは数 KB までにする。

木の探索やクイックソートの深さ（数十〜数百回）なら問題ない。1000×1000 のマス目を 1 マスずつ再帰で塗りつぶすような処理は、ループと自前の配列に直す。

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

AB 4.20 / 4.24 では **`true` / `false` は識別子として無効**。ActBa64 も **`TRUE` / `FALSE`（大文字）のみ**組み込みで、綴りどおりにしか当たらない（v0.3.3 から）。`True` / `true` / `False` などは AB 4.24 と同じく `"True" is not a valid identifier`（無効な識別子です）のエラーになる（回帰: `test/t_true_case.abp`）。

#### 解決策

`#include <bool.sbp>` と書く（ActBa64 の `Include` にあり、下の 3 行と同じ）。AB4 でもビルドするソースでは、3 行を自分のソースに書く。`true` は関係演算と同じ **-1** なので、`(true = true) = true` も真になる。

```basic
TypeDef boolean = Long
Const true = -1
Const false = 0
```

`Not` はビット演算なので、`If Not F() Then` が思ったとおりに動くのは、`F` が -1 か 0 を返すとき（`true` / `false` や、比較の結果）だけ。`TRUE`（1）を返す関数や API では `Not 1` が -2 になって真のままなので、`If F() = 0 Then` と書く。

### 識別子の大小区別（AB 4.20 同様）

ActBa64 も AB 4.24 と同じく、ソースで付けた名前とライブラリの名前を綴りどおりにだけ探す（`TRUE` ≠ `True` ≠ `true`、`Abs` ≠ `ABS`）。区別しないのは命令・基本型・`Type` / `Class` の名前など。くわしくは [different.md](./different.md) の「名前の大文字小文字」（回帰: `test/t_name_case.abp`・`test/t_err_name_case.abp`）。
