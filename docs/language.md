# ActBa 言語仕様

ActiveBasic 互換の **サブセット** 仕様です。完全互換ではありません。

| 実装 | 成果物 | 対象 |
|---|---|---|
| **actba64**（既定） | `actba64.exe` | 64bit PE（PE32+ / AMD64） |
| **actba64 -actba32** | 同じ `actba64.exe` | 32bit PE（PE32 / i386） |
| **actba64 -linux** | 同じ `actba64.exe` | x86-64 Linux の ELF（[build.md](./build.md#linux-linux)） |
| **actba64 -js** | 同じ `actba64.exe` | JavaScript（コンソールのプログラムだけ） |
| **actba64 -wasm** | 同じ `actba64.exe` | WebAssembly を埋め込んだ JavaScript（`-js` と同じ範囲） |

言語仕様は 1 本です。残る差分はポインタ / `String` / `HANDLE` の幅（8 vs 4）、呼び出し規則（Microsoft x64 vs stdcall）、PE 形式だけです。  
ビルド手順は [build.md](./build.md)、ActiveBasic との差分は [different.md](./different.md) を参照。

---

## 1. ソースとプロジェクト

### 1.1 ファイル

| 拡張子 | 意味 |
|---|---|
| `.abp` | Active Basic Program。メインのコード（ソース 1 ファイル） |
| `.sbp` | Sub Basic Program。`#include` で読むファイル |
| `.pj` | プロジェクト（複数 `.abp` を結合） |

### 1.2 字句

- コメント:
  - `'` から行末
  - `/* ... */` ブロック（ネスト不可。途中にも可）
- `#` 指令はコメントと `"..."` の外だけを見る。行コメント、ブロックコメント、文字列の中の `#console` などは指令にならない
- 識別子: `[A-Za-z_][A-Za-z0-9_]*`、末尾 `$` 可（例: `Left$`）
- 整数: 十進 / `&H` 十六進
- 小数リテラル: `1.5` / `1.12345` など（符号・小数点付き十進）。字句テキストを保持し、**AST 上で IEEE 754 Double ビット**（`num`=下位32 / `left`=上位32）に変換する。指数（`1.5e10` / `2.5E-3` / `1E+3`）も Double。`4294967295` を超える十進の整数リテラル（`4294967296` など）は `9223372036854775807` まで Int64、`18446744073709551615` まで QWord、それより大きいものは Double として読む（`4294967295` までは従来どおり 32bit のビット列で、`2147483648` 以上を Double へ入れるときは符号なしで読む。`-actba32` も同じ）。整数のリテラルだけの `-x`・`x + y`・`x - y`・`x * y` は 64bit で計算してから 1 つのリテラルにする（`-3000000000` と `3000000000 * 2` は Int64 のリテラル、`2147483647 + 1` は 32bit の `2147483648`。`-2147483648`〜`-1` になるものは 32bit の式のまま）。`Const` の名前を含む式は畳まない（`-BIG` は 32bit で符号を反転する）。9〜16 桁の `&H` も Int64。コード生成は 64bit が `movabs rax, imm64`、`-actba32` は `edx:eax`
- 文字列リテラル: `"..."`（`""` で `"`）。`Ex"..."` はエスケープが効く（AB 4.20 と同じ）: `\\` `\0` `\n` `\r` `\t` `\q`（`"`）`\xhh`（16 進 2 桁の文字コード。1 桁なら 1 桁、無ければ `x`）。`\"` も `"`
- 識別子の大小文字: AB 4.24 と同じく、**変数・メンバー・関数・`Declare`・`Const`・`TypeDef`・`#define` の名前は区別する**（`Foo` と `foo` は別。定義と違う綴りはエラー）。**言語キーワード**（`If` / `Then` / `Dim` 等）、`Len` / `VarPtr` / `SizeOf` / `AddressOf` / `Fix` / `GetByte` など命令の扱いの名前、基本型、`Type` / `Class` の名前は区別しない（[different.md](./different.md) の「名前の大文字小文字」）。メソッドの中では、同じ綴りの仮引数と、手前で `Dim` したローカル変数がメンバより先（メンバは `This.名前`）
- 未定義の名前はコンパイルエラー。メッセージは `"名前" is not a valid identifier`（`actba_lang_ja.csv` があれば AB 4.20 と同じ `"名前" 無効な識別子です。`。[build.md](./build.md#メッセージの言語)）
- 空白を挟まない `SelectCase` / `EndSelect` / `EndIf` / `EndSub` / `EndFunction` / `ExitFunction` / `ExitSub` は、間に空白を入れた形と同じ
- 文の区切りは改行。同一行の `:` 連結可（`a = 1: b = 2`）。単行 `If ... Then` では、同じ行の `:` で続く文と `Else` はその `If` の一部です
- `:` なしで同じ行に文を続けると（`x = 5 Print`、`r = F()  Wend`）、ActiveBasic 4.20 と同じく `expected end of statement (use ':' to put statements on one line)` のエラー。`-pAB2` では行の残りを無視する（[§1.8](#pab2)）。`-pN88` は調べない
- `If` / `Select Case` などのブロックの中で、後ろに語が続かない単独の `End` はプログラム終了の文。`End If` / `End Select` のように同じ行に語が続くときだけブロックの終わり

<a id="line-continuation"></a>行の継続:

```
Print a +_
    b +_
    c
```

行末の `_`（直後の空白・`'注釈` 可）で次行と 1 文に結合する。継続の先にある整数は式の一部で、行番号にはならない。継続した行は 1 行として扱うので、`If 条件 Then _` の次の行に文を書いても単行 `If` のまま（`Print a; _` の続きも同じ `Print` の引数）。  
`( )` / `[ ]` 内では、`(` `[` `,` の直後や閉じ括弧前など、パラメータ単位の改行も可（改行は空白扱い）。

### 1.3 ディレクティブ行

| 行 | 意味 |
|---|---|
| `#console` | `Include\console\console.idx` を自動挿入し、CUI（コンソール）にする。`#console` が無ければ GUI。ただし `#n88basic` / `#prompt` でなく、画面への `Print`（`Print #` は除く）があれば `#console` とみなして CUI にする |
| `#n88basic` / `#N88BASIC` / `#prompt` | N88BASIC 互換モード（[§1.6](#16-n88basic-モード)）。`#prompt` は完全別名 |
| `#USEWINDOW=0\|1` | **`.pj` だけで有効**（[§1.4](#14-pjプロジェクト)）。`.abp` / `.sbp` に書いても読まない（その他 `#...` と同じく無視） |
| `#strict` | 型の暗黙変換を warning（`As` で抑制）。`Long`→`Byte` はデータ欠落、引数の `String`→`VoidPtr` と `VoidPtr`→`Long` も含む |
| `#include "path"` / `#include <path>` | ファイル挿入（深さ上限あり）。`"..."` はソース相対（絶対パス可）、`<...>` は `Include\` 配下を検索 |
| `#define` / `#ifdef` / `#ifndef` / `#else` / `#endif` | 条件付きコンパイル（[§7.7](#77-条件付きコンパイル)） |
| `#resource` | リソース埋め込み（[§5.2.2](#522-リソース埋め込み)） |
| その他 `#...` | 字句レベルで行スキップ、または実装依存で無視 |

ソース **1 行の最大長は 1024 バイト**（`PP_LINE_MAX`。改行は含まない）。超過するとコンパイルエラー（`too long line`）。長い `If` 条件などは複数行へ分割する（[§1.2](#line-continuation) の `_` や括弧内改行）。

`Include\default\default.idx`（`Windows.sbp` / `WinConsts.sbp` / `WinTypes.sbp`、`Math.abp`、`CvtNum.abp`、`Pow.abp`、`Sleep.abp`、`Space.abp`、`DoubleStr.abp`、`BasicFile.abp`、`StringGc.abp`、`StrUtils.abp`、`Val.abp`、`UsingDig.abp` / `UsingNum.abp` / `Using.abp`、`SplitPath.abp`、`Memory.abp`、`BasicCmd.abp`）は **常時** 先頭へ挿入される（[`src/Include`](../src/Include)）。  
`#console` / `#n88basic` はそれに加えて各プロファイル idx を挿入する。

### 1.4 `.pj`（プロジェクト）

```
' ActiveBasic Project file.
#NAME=example
#PLATFORM=32          ' AB4.20 が stage0 を 32bit ホストとして出すため。出力ターゲットではない
#USEWINDOW=0          ' 0=CUI / 1=GUI
#OUTPUT_RELEASE=.\out.exe
#SOURCE
a.abp
b.abp
```

| 指令 | 意味 |
|---|---|
| `#SOURCE` | 必須。続く行が入力 `.abp`（結合して 1 コンパイル単位） |
| `#OUTPUT_RELEASE` | `.pj` からの相対出力パス。`-o` が無いとき使う（`-o` が優先） |
| `#USEWINDOW` | `1` で GUI サブシステム。ソースの `#console` や画面への `Print` があっても GUI のまま。`0`（既定）は [§1.3](#13-ディレクティブ行) の `#console` の規則に従う。`#n88basic` / `#prompt` は値によらず GUI。GUI で画面への `Print` を使うと、出力は標準出力へ書くがコンソールが無いので表示されない（`> out.txt` などで出力先を変えたときだけ残る） |
| `#MODULETYPE` | `0` = EXE（既定）、`1` = DLL（[§8.4](#84-dll-を出力する)） |
| `#PLATFORM` | AB4.20 用。`actba64` は読まない（対象は `-actba32`） |
| その他 | 無視 |

`#SOURCE` のソースはテキスト結合して **1 コンパイル単位** になる。各ファイルと、そこから読む `#include` には、結合前に [§7.7](#77-条件付きコンパイル) を掛ける。指令行と無効な行は空行のまま残し、診断の行番号は元のファイルに合わせる。

### 1.5 CLI

```text
actba64 <src.abp|.pj> [-actba32] [-linux] [-mac] [-mac-arm64] [-js] [-wasm] [-X] [-debug] [-bounds] [-stack <大きさ>] [-sjis] [-pN88] [-pAB2] [-o <out>]
```

`-o` は `.abp` では必須。`.pj` に `#OUTPUT_RELEASE` があれば省略でき、そのパスは `.pj` のあるディレクトリ基準になる。`-o` を付けたときはそちらが優先。`-actba32` は引数のどこでも可。省略時は PE32+。`-pN88` は N88-BASIC のソースとして読む（[§1.7](#pn88)。`.pj` には効かない）。`-pAB2` は ActiveBasic 2.62 のソースとして読む（[§1.8](#pab2)）。`-X` は使っていない（どこからも呼ばれない）関数・メソッドを exe に入れない。そこからしか呼ばない API も取り込まない。`AddressOf` で取った関数と `Virtual` の Override は残る。`-linux` では付けなくても常にこうなる。`-linux` は x86-64 Linux の ELF、`-js` は JavaScript、`-wasm` は WebAssembly を埋め込んだ JavaScript を出す（[build.md](./build.md)）。`-debug` は `_DEBUG` を定義し、デバッグ情報 `.abdbg` を書く（[debugger.md](./debugger.md)）。`-sjis` は内部の文字列を Shift_JIS にし、無印の API を A 版にする（[unicode-api.md](./unicode-api.md#sjis)。`-linux` / `-js` とは使えない）。

EXE のエントリは結合後ソースのトップレベル文です。終了は `ExitProcess(n)` または `End`（終了コード 0）。  
DLL（`#MODULETYPE=1`）の入口は `DllMain` です（[§8.4](#84-dll-を出力する)）。  
`#n88basic` 時も `End` は窓を待たずに終わり、窓も閉じる（AB 4.24 と同じ）。ソースの最後まで来たときは、窓が閉じられるまで待つ。

### 1.6 N88BASIC モード

`#n88basic` / `#N88BASIC` / `#prompt` で `Include\N88BASIC\n88basic.idx`（`n88graph.abp` と `n88key.abp`）を挿入する。  
`#prompt` は ActiveBasic 互換の別名で、`#n88basic` と全く同じ動作。

| | 既定（64bit） | `-actba32` |
|---|---|---|
| ライブラリ挿入 | ○ | ○ |
| `LINE` / `CIRCLE` / `LOCATE` / `PAINT` / `PSET` 文 | ○（パーサ） | ○（同じパーサ） |
| `Inkey$` / `Input$(n)` | ○（`n88key.abp`） | ○ |
| 640×480 黒窓 GUI | ○（自動） | ○ |
| 最後の行の後ろ → 窓待ち（`End` は待たずに終了） | ○（`N88_WaitClose` / `N88_End`） | ○ |

N88 `LINE`（actba64 サブセット）:

```text
LINE [(x1,y1)]-[STEP](x2,y2)[,color][,B|BF[,color2]]
LINE -[STEP](x2,y2)[,color][,B|BF[,color2]]    ' 始点は LP（最終参照点）。無ければ (0,0)
```

- 省略時の `color` は 7（白）
- `STEP` のとき `(x2,y2)` は始点からの相対。`LINE (50,50)-STEP(30,30)` は `(80,80)` まで
- `B` = 四角形の枠、`BF` = 塗りつぶし四角
- `BF` の後ろの `color2` は中の色で、枠は `color`（`LINE (0,0)-(9,9),1,BF,5` は青い枠の水色の四角）。省けば中も `color`。`B` の後ろの線種と、`BF` の後ろのタイル（文字列）は読み飛ばす
- 実行後 LP は絶対座標の終点へ移動

N88 `CIRCLE`（actba64 サブセット）:

```text
CIRCLE (x,y),r[,color][,start][,end][,aspect][,F[,color2]]
CIRCLE STEP(x,y),r[,...]              ' 中心は LP からの相対
CIRCLE ,r[,...]                       ' 中心は LP
```

- 角度 `start` / `end` はラジアン（`Double`）。省略または `start=end` で全周
- 負の角度は絶対値で円弧し、中心から半径線を引く（扇形。flags の startNeg/endNeg）
- `aspect` は垂直半径/水平半径（`Double`、省略時 `1.0`）
- `F` で塗りつぶし（タイルストリングは未対応）
- 実行後 LP は円の中心へ移動

N88 `LOCATE` / `PAINT` / `PSET`:

```text
LOCATE x, y                 ' または Locate(x, y) — 桁 x, 行 y（0 始まり）
PAINT (x, y), color1 [, color2]
PSET (x, y) [, color]       ' 1 ドット。color 省略は 7（白）
```

- `LOCATE` 後の `Print` は窓上の文字位置へ描画する。`;` が無いと次の行へ進み、桁を 0 に戻す。`;` は同じ行に残し、描いた桁だけ進む。先頭バイトが `&H80` 以上の文字は 2 桁
- 窓は 30 行。一番下の行で改行すると、AB 4.24 と同じくすぐに 1 行上へ送る（`Input` の Enter も。`Include\N88BASIC\n88scroll.abp`）。`;` で終わる `Print` は送らない。文字と図形は同じ面なので、図形も一緒に上がる
- 数値の `Print` は `Str$`（Long）／`StrD$`（Double。64bit と `-actba32`）の文字だけを描く
- `PAINT` は `(x,y)` から境界色 `color2`（省略時は `color1`）までを `color1` で塗りつぶす
- `PSET` は `(x,y)` に 1 ドットを描く。`#n88basic` / `#prompt` のときだけ有効。実行後 LP はその点へ移動
- `Dim name`（型も `$` も無いスカラー）は `Double`。N88 の無印変数（単精度）の受け皿
- `Input "prompt"; var` はプロンプトの直後に `? ` を出してから 1 行読む。`,` 区切りは `? ` を出さない
- `Input var`（プロンプトなし）は窓に `? ` を出してから待つ（コンソールと同じ）。入力中は入力位置に点滅するカーソル（キャレット）を出し、Enter で消す。`#N88BASIC`・`-pN88`・`-pAB2` で同じ
- `Input` の日本語入力: IME の変換中の文字は入力位置に出し、確定した文字（UTF-16）を UTF-8 にして入れる。Backspace は 1 文字消し、全角の文字は 2 桁ぶん戻す
- 変数が複数の `Input` は、その 1 行をカンマで分ける。項目が足りなければ次の行を読む
- `Inkey$()` は窓の `WM_KEYDOWN` を 1 文字取り、無ければ `""`。`Input$(n)` は同じキーを `n` 文字そろうまで待つ。`#n88basic` / `#prompt` のときだけ使える

色番号はパレット番号（0..15）。既定は N88-BASIC(86) の 4096 色中 16 色モードと同じ（`&Hgrb`: 緑・赤・青 各 0〜F）:

| 値 | 色 | 値 | 色 |
|---|---|---|---|
| 0 | 黒 `&H000` | 8 | 灰 `&H777` |
| 1 | 青 `&H00F` | 9 | 少し暗い青 `&H00A` |
| 2 | 赤 `&H0F0` | 10 | 少し暗い赤 `&H0A0` |
| 3 | マゼンタ `&H0FF` | 11 | 少し暗いマゼンタ `&H0AA` |
| 4 | 緑 `&HF00` | 12 | 少し暗い緑 `&HA00` |
| 5 | シアン `&HF0F` | 13 | 少し暗いシアン `&HA0A` |
| 6 | 黄 `&HFF0` | 14 | 少し暗い黄 `&HAA0` |
| 7 | 白（省略時） `&HFFF` | 15 | 少し暗い白 `&HAAA` |

- `COLOR = (パレット番号, &Hgrb)` でパレットの色を変える（`COLOR = (10,&H8A0)`。`#N88BASIC` / `-pN88` / `-pAB2` の N88 のソース）。変えた後に描くものから効く（描いてある絵の色は変わらない）
- 16 以上の色番号は下 4 ビット（`And 15`）

サンプル: `src/actba64/samples/n88_shapes.abp`

<a id="pn88"></a>

### 1.7 N88-BASIC 構文（-pN88）

`-pN88` を付けると、ユーザーコードを専用の Lexer（`LexerN88`）と Parser（`ParserN88Prog`）で読む。AST と IR から先は通常と共通。

```text
actba64 a.abp -pN88 -o a.exe
```

- `#N88BASIC` はソースに書かなくても指定したものとして扱う（§1.6 のライブラリ挿入・GUI・窓待ち）。Include は通常の構文で読み、ユーザーコードはその後ろで実行する。最後に `N88_WaitClose()` で窓が閉じるまで待つ
- 行頭の行番号は省略できる。付けた行番号は `GOTO` / `GOSUB` の飛び先。行番号のある行と無い行を混ぜてよい
- 同じ行の文は `:` で区切る。`REM` と `'` は行末まで注釈。`?` は `PRINT`
- 専用の文: `END`（`N88_End`）、`GOTO` / `GOSUB` / `RETURN`、`IF`、`FOR` / `NEXT`、`PRINT`、`INPUT`、`LET`、`LINE` / `CIRCLE` / `LOCATE` / `COLOR` / `PAINT` / `PSET`（§1.6 と同じ書式）
- `名前 = 式` は代入。それ以外の `命令 引数, ...` は、Include にある同名の `Sub` の呼び出しになる（大文字小文字は問わない）。`SCREEN 3` → `Screen(3)`、`CLS 3` → `Cls(3)`（`Include\N88BASIC\n88screen.abp`）。無い命令は `unknown statement '…'`
- 変数は宣言しないで使える（`$` 付きは `String`、ほかは `Double`）。大文字小文字は同じ変数。Include で宣言した名前（`Dim` / `Const` / `Sub` / `Function` / `Declare`）はそちらを指す。`-pN88` なしで `Dim` を省いた変数はこれまでどおり「無効な識別子」
- `PRINT` の `;` は何も挟まない。`,` は次の 14 桁の区切りへ進み、文末の `,` は改行しない。数値は正なら先頭に符号の空白、後ろに空白 1 つ（`PRINT "A=";100` → `A= 100 `）
- `FOR 変数=式 TO 式 [STEP 式]` から `NEXT` までが本体（行をまたいでよい。入れ子可）。`NEXT` の後ろの変数名は照合しない。`NEXT B,A` は内側から 2 つ閉じる。対応の無い `NEXT` は `NEXT without FOR`、閉じていない `FOR` は `FOR without NEXT`
- 式の中の関数名（`RND()` / `INT(x)` / `SIN(x)` など）は大文字小文字を問わず Include の関数を指す。括弧の無い関数名（`X = RND`）は引数なしの呼び出し（`RND()`）になる
- 実行は当時の機種よりずっと速い。`FOR J=1 TO 1000:NEXT` のような待ちのループはほぼ一瞬で終わる
- 命令の途中の引数は省略できる（`CONSOLE ,,,1`）。省いた引数には `-2` を渡す。`-2` を省略として扱うのは `COLOR` と `CONSOLE` だけ
- 1 行の `IF 条件 THEN 文[:文...] [ELSE 文...]`。`THEN` / `ELSE` の後ろが行番号なら `GOTO`。`IF 条件 GOTO 行番号` も書ける
- `DATA 項目, ...` / `READ 変数, ...`。`DATA` は書いた場所にかかわらず、プログラムの先頭で読んだものとして扱い、`READ` は順に読む（`-pAB2` と同じ。値は exe の中に持つ）。`READ` の変数は `$` 付きなら文字列、ほかは数値。項目が尽きたら `0` / `""`。項目は数（`-5`・`1.5`・`2E3`・`&HFF`）か文字列。実行時の関数は `Include\Data`（`-pN88` / `-pAB2` のときだけ読む）
- `DATA` の文字列は引用符が無くてもよい（`DATA ABC, HELLO WORLD`）。`,`・`:`・`'`・行末までが 1 項目で、前後の空白は除く。これらや前後の空白を含む文字列は `"..."` で書く。数 1 つだけでない項目（`12-30`・`3D`・`1+2`・定数の名前）は計算せず、書いたままの文字列になる。何も書いていない項目（`DATA A,,B`）は `""`（数の変数には `0`）
- `RESTORE` で次の `READ` を最初の項目へ戻す。`RESTORE 行番号` は、その行か、それより後ろにある最初の `DATA` から読む（後ろに無ければ、項目が尽きたときと同じ `0` / `""`）。その行番号が無ければ `undefined line` のエラー
- 未対応: `WHILE` などのほかの制御文、配列の暗黙宣言
- **`-linux`**（`-pN88` / `#N88BASIC` とも）では X11 の窓（640x480）に出す（`Include\N88BASIC\n88x11.abp`。`libX11.so.6` を呼ぶので ELF は動的リンク）。X につながらなければ（`DISPLAY` が無いなど）端末へ出す（`n88tty.abp`）
  - 窓: 文字も `LINE` / `CIRCLE` / `PSET` / `PAINT` も Windows と同じ窓に描く。描いた絵は窓と同じ大きさの Pixmap に持つので、隠れても X サーバーが描き直す
  - 窓: 窓へは 16ms に 1 回まで写す。`INKEY$` / `INPUT` / `INPUT$` / `SLEEP` / 終わりでは必ず写す。閉じるボタンもこのときに受けて、プログラムを終える。最後の行まで来たら閉じるまで待つ（`END` は待たずに終わる）
  - 窓: 文字は X のコアフォント（`8x16`、無ければ `fixed`）で、ASCII だけ。それ以外の文字は `?` になる（日本語は未対応）
  - 窓: `INKEY$` の矢印キーは N88 のコード（→ 28、← 29、↑ 30、↓ 31）。Enter は 13
  - 端末: `PRINT` / `INPUT` / `INKEY$` / `INPUT$` / `LOCATE` / `COLOR` / `CLS` が使える。標準出力が端末なら、始めに画面を消し、`LOCATE` / `CLS` / `COLOR` を ANSI エスケープで出す。端末でなければ文字だけを書く（`LOCATE` は位置を覚えるだけ）
  - 端末: `INKEY$` / `INPUT$` の間は端末のカノニカルモードとエコーを切る（Enter は `CHR$(13)`、矢印キーなどはエスケープの 1 バイトずつ）。`INPUT` とプログラムの終わりで元に戻す。`EXITPROCESS` で直に終えると戻らない
  - 端末: 標準入力が端末でないときは、`INPUT` で読んだ行を画面と同じように書き出す
  - 端末: `LINE` / `CIRCLE` / `PSET` / `PAINT` は描かない（最初の 1 回だけ標準エラーに知らせる）。`LP`（最後の点）は動く。終わりで待たない

```text
10 REM 赤い円
20 SCREEN 3:CLS 3
30 CIRCLE(320,300),100,2
40 END
```

<a id="pab2"></a>

### 1.8 ActiveBasic 2.62 構文（-pAB2）

`-pAB2` を付けると、ActiveBasic 2.62 で書いたソースを読む。ソースは通常の Lexer / Parser で読み、AB2 にしか無い書き方だけを受け付ける。Include は `Include\AB2` を足す（`-pAB2` のときだけ）。

```text
actba64 old.bas -pAB2 -o old.exe
```

- 最初の文の行（空行と `'` の行を除く）が行番号で始まるソースは、AB2 の `#N88BASIC` のプログラム（行番号付き・宣言なし）とみなし、`-pN88` と同じく読む（[§1.7](#pn88)。`Include\AB2` は読まない）

- `Window` 文のクラス `"NORMAL"`（または空）は AB2 の窓。窓の手続きは `WM_COMMAND` / `WM_CLOSE` / `WM_SIZE` などを待ち行列に積み、`WM_CLOSE` では閉じない（プログラムが `DelWnd` で閉じる）。位置が `-1` なら画面の中央、幅か高さが `-1` なら Windows の既定
- `GetWndMsg hWnd, Message, wParam, lParam` は待ち行列のメッセージ、無ければ受け取って配ったメッセージを返す
- `SendWndMsg h, msg, wParam, lParam [, 戻り値]`。`lParam` に文字列の変数を書くと、`WM_GETTEXT` ではその変数に受け取る。`WM_GETTEXTLENGTH` / `WM_GETTEXT` は UTF-8 のバイト数と文字列。`wParam` と `lParam` が両方変数の `EM_GETSEL` は両方に結果が入る
- `ShowWnd` / `WndPos` / `OwnerWnd()`、`ClipStr$` / `SetClipStr`、`CmdLine$` / `CurDir$`（括弧なしで書ける。`CurDir$` は末尾に `\`）、`KLen` / `KMid$`（文字単位）、`SelectPrinter` / `LPrint`（`LPrint Chr$(12)` で改ページして印刷を終える）
- `Data` / `Read`。`Data` は書いた場所にかかわらず、プログラムの先頭で読んだものとして扱う。`Read` の変数は `$` 付きなら文字列、ほかは数値。文字列の項目は引用符が無くてもよい（[§1.7](#pn88) と同じ）。`Restore` は最初の項目へ、`Restore *ラベル` / `Restore 行番号` はその場所より後ろの最初の `Data` へ戻す
- `Field #n, 長さ As 変数` で変数をバッファにし、`Get #n, rec` / `Put #n, rec` はその変数を読み書きする（ファイル番号は定数）
- `Lof(#1)` のように式の中のファイル番号に `#` を付けられる
- `Type` の配列メンバは `( )` でも添字にできる（`LogFont.lfFaceName(0) = ...`）
- `Delete` は文ではなく、変数名に使える
- `On Error Goto` は読み飛ばす（エラーの横取りは未対応）
- 文の後ろに `:` なしで同じ行に続けた語は、AB2 と同じく行の残りごと無視する（`x = 5 Print` の `Print` は実行しない）。`-pAB2` 以外ではエラー（[§1.2](#12-字句)）
- 文字列は UTF-8。保存したファイルも UTF-8 になる（読むときは Shift-JIS のファイルも窓に出せる）
- ユーザーのソースで `ByVal` / `ByRef` を書かない引数は `ByRef`（AB2 の既定。`Sub F(rc As RECT)` も書ける）。Include の関数は `ByVal` のまま。`ByRef` の引数に定数や式を渡すと「ByRef の引数には変数を渡してください」（AB2 も変数が必要だった）
- 数値の後ろの `#`（`3.14159#`、`2#`）は Double の印
- `Window` に窓プロシージャ（11 番目の引数。`MainWndProc` のように関数名だけを書くとそのアドレス）を渡した `"NORMAL"` の窓は、すべてのメッセージをそのプロシージャへ渡す。ハンドルの変数は `WM_CREATE` より前に入る。`Window ,hParent,...` のようにハンドルの変数は省ける（RAD ツールの `Callback.wbp` / `MakeWindow.wbp`）
- 代入した文字列（`a = PatNul`）を API の書き込み先に渡しても、ほかの変数には波及しない（渡す前にその変数だけの複製にする）
- `#include <windows.sbp>` のように `Include\default` にあるファイルの `<...>` は、いつも先に読んでいるので読み飛ばす（`-pAB2` 以外でも同じ）

---

## 2. 型

| 型 | サイズ (32) | サイズ (64) | 備考 |
|---|---|---|---|
| `Byte` | 1 | 1 | 0〜255。変数・仮引数へ入れるときと読むときに下位 1 バイトへ切り詰める（AB4 と同じく `255 + 1` は 0、Long の 300 は 44）。式の途中は 32bit で計算する（[式の型](#整数の式の型)） |
| `Word` | 2 | 2 | 0〜65535。スカラーの変数・仮引数は Long の枠で、入れるときと読むときに下位 2 バイトへ切り詰める（`65535 + 1` は 0、70000 は 4464）。式の途中は 32bit で計算する（[式の型](#整数の式の型)） |
| `Integer` | 2 | 2 | AB4 と同じ 2 バイトの符号つき整数（-32768〜32767）。変数・仮引数（ByVal / ByRef）・`Type` / `Class` のメンバ・配列・`*Integer`・戻り値（Function / メソッド / Declare / 関数ポインタ）・`x As Integer` で、読むときは符号で広げ、書くときは下位 2 バイトに切り詰める（40000 は -25536）。式の途中は 32bit で計算する（[式の型](#整数の式の型)） |
| `Single` | 4 | 4 | 四則演算は Double で計算して Single に戻す。`Print` は有効 6 桁（`StrS$`） |
| `Long` / `DWord` | 4 | 4 | 別名あり。`DWord` の式は `Print` / `Str$`・比較・`>>`・`/`・`Double` への変換で符号なし（0〜4294967295）。式のどこまでが `DWord` かは [式の型](#整数の式の型)。自作の `Function As DWord` の戻り値も符号なし。`Type` メンバの `*DWord` / `DWordPtr` の指す先（`m.p[i]`、`m.f[i][j]`）・`DWord` の配列の要素・`*DWord` の変数の `p[i]` も `DWord`（配列の仮引数 `a[n] As DWord` の要素はまだ符号つき） |
| `Double` | 8 | **8** | IEEE 倍精度。加減乗除・比較・`Function As Double` / Double 仮引数、配列要素、UDT フィールドは 64bit と `-actba32` の両方。32bit の値は `edx:eax` |
| `Enum` 名 | 4 | 4 | 列挙。メンバは整数定数（[§3.4](#34-enum)） |
| `HANDLE` / `HWND` 等 | 4 | **8** | 64bit は `VoidPtr` / `*T`（`HFILE` は 4 のまま） |
| `*T` | 4 | **8** | ポインタ |
| `String` | ポインタ相当 (4) | ポインタ相当 (**8**) | 長さプレフィックス付きバイト列（AB4.20 互換） |
| `Type` 名 | メンバ合計 | メンバ合計 | 自然整列 |

条件式は「0 以外が真」。

### 2.1 配列

```
Dim a(N) As T           ' 1D: 添字 0..N（要素数 N+1）
Dim a[N] As T           ' 同上（バッファ記法）
Dim a(N, M) As T        ' 2D: 添字 (0..N, 0..M)
Dim a[N, M] As T        ' 同上（バッファ記法）
Dim a(N, M, L) As T     ' 3 次元以上。最大 8 次元
```

境界は定数式可（例: `Dim Board(BOARD_SIZE - 1, BOARD_SIZE - 1) As Long`）。  
`ELM(n)` は要素数 `n` に対する上限で、値は `n - 1`。`Dim a[ELM(10)]` は `Dim a[9]` と同じ（添字 0..9）。  
要素型は `Byte` / `Long` / `Single` / `Double` / `String` / UDT。UDT 配列も多次元にでき、`a(i, j).x` / `a[i, j].x` でメンバを読み書きできる。

**レイアウト（最後の添字が連続。ActiveBasic・C と同じ）:** 各次元の長さは上限+1。`VarPtr(a[i, 0])` から `[0]..[M]` で `a[i, 0..M]` を読める。

```
flat = i0 * (M + 1) + i1          ' Dim a(N, M) の a(i0, i1)
L1 = M + 1
L2 = L + 1
flat = i0 * L1 * L2 + i1 * L2 + i2   ' Dim a(N, M, L) の a(i0, i1, i2)
```

3 次元以上も同じで、k 番目の刻みはそれより後ろの長さの積。添字は括弧・角括弧とも可。個数はその配列の次元数と同じ（違えば `bad array index count`。多次元配列の平坦な添字 `a(k)` も ActiveBasic と同じくエラー）。要素数は各長さの積。  
境界は `Dim` のときに決まり、実行中には変えない。`ReDim` は Visual Basic の機能で、ActiveBasic 4.20 にも ActBa64 にも無い。

範囲の外の添字は、ふだんは調べない（隣の変数を読み書きする）。**`-bounds`** を付けてコンパイルすると実行時に調べ、`a.abp(4): 配列 'a' の添字が範囲（0～2）の外です: 7` のように出して終了コード 1 で終わる。出す先は標準エラー出力で、それが無い窓のプログラムではメッセージボックス。

- 調べるもの: `Dim` した配列（多次元は次元ごと）と、`Type` / `Class` のメンバの配列
- 調べないもの: ポインタの添字（`p[i]`）、`ByRef` の仮引数の配列、文字列の `s[i]`、ActBa64 の `Include` の中。大きさが分からないか、標準のソースだから
- 大きさ 2 以上で宣言し、実際にはその後ろまで使うメンバの配列（可変長の構造体）も、範囲の外として止まる
- 使えるのは、すべての出力形式。`_BOUNDS` を定義する

回帰: `test/t_bounds_*.abp`。

- 配列の名前は文に書けない（`s`、`s 5`、`s(1)`、改行が抜けた `s chk[i]=0`）。AB 4.24 と同じくエラー（`test/t_err_arr_stmt.abp`）

回帰: `test/t_arr2d_rw.abp`、`test/t_arr2d_const.abp`、`test/t_arr3d_rw.abp`、`test/t_arr_layout.abp`、`test/t_err_arr_flat.abp`。サンプル: `samples/reversi.abp`。

### 2.2 ユーザ定義型

```
Type COFF_HEADER
    Machine As Word
    NumberOfSections As Word
    TimeDateStamp As DWord
End Type

TypeDef HWND = Long
TypeDef PBYTE = *Byte
TypeDef PADD = *Function(a As Long, b As Long) As Long
```

`TypeDef B = A` の `A` が `Type` / `Class` なら、`B` は `A` と同じ型（メンバ・メソッド・`SizeOf`・`*B`・`New B`・`Inherits B`）。`A` は後ろで定義してもよい。

メンバ参照: `x.field` / `p->field` / `a(i).field` / `a(i, j).field` / `p[i]`（組み合わせ可）。  
メンバのポインタの配列の要素の指す先は `m.f[i][j]` で読み書きできる（`Layer[2] As DWordPtr` の `MapData.Layer[il][MapCell]`。要素は指す先の型の大きさ）。`pt[3] As *T` の要素の指す先の `Type` は `m.pt[i]->x`、`Class` は `m.pt[i]->M()`。`x[0] As T` は要素が 1 つの配列で、`m.x[0]` と書く。メンバの `DWordPtr` / `BytePtr` などのポインタの `TypeDef` は `*DWord` / `*Byte` と書いたときと同じで、`*HANDLE` などポインタ幅の型の指す先はポインタ幅。  
`Type` とメンバの名前には、AB 4.24 と同じく `&` を書ける（`Type BITMAPINFO&HEADER`、`bi&Height As Long`。`0x` を `&H` に置き換えたヘッダーに出てくる）。`&` の前後の空白は名前に入らない。その名前は `Dim v As T&X`、`SizeOf(T&X)` などどこでも使える。  
関数ポインタ型（`*Function` / `*Sub`）は [§5.2.1](#521-関数ポインタ型)。

---

## 3. 宣言

### 3.1 Const / Dim

```
Const MAX_PATH = 260
Const GENERIC_READ = &H80000000
Const NEXT = GENERIC_READ Or 1
Const MSG = "ok"
Const INC(n) = n + 1

Dim a As Long
Dim b = 3 As Long
Dim c As Integer = 4
Dim s$
Dim t As String
Dim p As *Byte
Dim buf[259] As Byte
Dim xs(7) As Long
Dim board(7, 7) As Long   ' 2D（§2.1）
Dim h As COFF_HEADER
```

- `Const name = expr`: 整数式（リテラル、先に書いた `Const`、加減乗、整数除算、`Mod`、`And` / `Or` / `Xor` / `Not`、`<<` / `>>`、`^`、`As` の幅マスク）か文字列リテラル。式に `Double` のリテラルか `Double` の `Const` があれば、AB 4.24 と同じく `Double` で計算して `Double` の定数にする（`Const DX_TWO_PHI = DX_PHI * 2.0`。`+` `-` `*` `/` `^` と単項の `-`。`\` と `Mod` は 0 へ切り捨ててから整数で割る。ビット演算とシフトは不可）。`(2.0 As Single)` や後ろの `As Single` は AB4 と同じく `Single` の精度へ丸める（`Const DX_PHI_F = 3.14159… As Single` は 3.14159274101257）。後ろの `As Byte` / `As Word` は下位を切り取る（`300 As Byte` は 44）。整数だけの式は整数のまま（`Const D = 7 / 2` は 3。AB4 も同じ）
- `Const` の名前には、AB 4.24 と同じく `&` を書ける（`Const POF_TRNSALP&HA = &H00040000`。`&` の前後の空白は名前に入らない）。その名前を使えるのは、ほかの `Const` の式の中（`_` で続けた行も）だけ。ふつうの文の `a = AB&BA` は、AB 4.24 と同じく `&BA` を数として読むのでエラー
- `Const name(仮引数) = expr`: 使うたびに仮引数へ実引数の式を埋め込んで展開する（64 個まで、入れ子 16 段まで）
- `Dim` の `As` は省ける。スカラーも配列も `Double`（`#n88basic` は不要）。AB 4.24 と同じく `"a" 型が指定されていません` の警告を出す（`Dim a, b As Long` の `a` も。`s$` と、N88-BASIC のソース・`-pAB2` では出さない）
- 末尾 `$` は `String`（`Dim name$`、`Dim name$(n)`）。配列の添字は 0 始まり
- `Dim name[n] = [式, ...] As *Byte` は要素が C 文字列ポインタの配列。`0` は NULL。`As` は初期化子の後。要素にも `&H3031 As BytePtr` のように `As` を付けられる
- `Dim v = [式, ...] As T`（`T` は `Type`）は、値をメンバへ書いた順に入れる（AB 4.24 と同じ。`Dim v = [0, 2, -4] As D3DVECTOR`）。`Type` の配列は要素ごとに `[ ]` で書く（`Dim vs[1] = [[0, 1, 2], [3, 4, 5]] As D3DVECTOR`）。値はメンバの型（`Byte` / `Integer` / `Long` / `Int64` / `Single` / `Double` / ポインタ）へ変えて入れ、`BytePtr` のメンバには文字列リテラルも書ける。値の足りないメンバは 0（ローカルも）、多すぎるとエラー。`String` のメンバには書けない
- 入れ子の `Type` のメンバと配列のメンバ（`arr[2] As Integer`）の値は `[ ]` で書く（`Dim q = [1, [2, 3.5], [-4, 5, 6]] As Q`）。これは ActBa64 の拡張で、AB 4.24 では値が壊れるかコンパイラが落ちる。AB 4.24 はメンバの間の詰め物（アラインメント）を数えずに詰めて書くので、AB 4.24 でも使うソースでは `Long` と `Double` を混ぜるときに詰め物の出ない並びにする
- `Dim name[n] As *T`（`*Long`、`*Type`、`TypeDef F = *Function(...)` の `F` も）は要素がポインタ幅の配列。`name[i]->x` で `T` のメンバを読み書きできる
- `Dim q As **T` はポインタのポインタ。`q[i]` は `*T` の値で、`q[i]->x`・`q[i]->M()`・`Delete q[i]` と、`**Long` などの `q[i][j]` も書ける。仮引数（値渡し）、`Type` / `Class` のメンバ（`m.q[i]->x`）、`TypeDef PP = **T`、`TypeDef P = *T` を使った `As *P` も同じ。`***T` の `q[i]` はポインタ幅の値。`Function` の戻り値の型と、式の `As **T` には書けない（AB 4.24 も同じ）。自作の `Sub` / `Function` ではなく `Declare` の仮引数の `**T` は `ByRef p As *T` と同じ
- `Include\default` で組み込み定数を自動導入

### 3.2 手続き

```
Sub USAGE()
    Print "usage"
    End
End Sub

Function Add(a As Long, b As Long) As Long
    Add = a + b
End Function

Sub Inc(ByRef x As Long)
    x = x + 1
End Sub
```

- `ByRef` 対応。渡す変数の型は仮引数と同じにする。整数の幅と符号・実数・文字列・ポインタが違えば、AB 3.10 / 4.24 と同じくエラー。別の `Type` の変数は、AB 4.24 ではエラーだが警告にとどめる（継承したクラスは警告なし）。N88-BASIC のソースと `-pAB2` では調べない。構造体引数は `ByRef` 必須（`ByVal` と指定なしはエラー）。フィールド代入は呼び出し元に残る
- 戻り値は `Function名 = 式`
- `Function F(a As Long)(ByRef e As Long) As Long` のように、同じ行で続く 2 つ目の括弧は省略できる引数。呼び出しで省いた引数は 0、`ByRef` なら `VarPtr(e)` が 0。1 つ目の括弧の引数は省けず、足りなければ AB 4.24 と同じく `"F" のパラメータ指定が間違っています` のエラー（`Declare`・メソッド・コンストラクタ・`Dim` した変数の関数ポインタも。N88-BASIC のソースと `-pAB2` では調べず、足りない分は 0）
- 仮引数より多い実引数を渡すと、AB 4.24 と同じく `"F" のパラメータ指定が間違っています` のエラー。`Sub` / `Function`・`Declare`・メソッド・コンストラクタ・`Dim` した変数の関数ポインタを調べる。後ろに `...` のある宣言と、仮引数の数が分からない呼び出し（本体の無い `Virtual`、`Type` のメンバと仮引数の関数ポインタ、仮引数の無い関数ポインタ）は調べない
- 同じ綴り・同じ引数の `Sub` / `Function` はコンパイルエラー（`Foo` と `foo` は別）。同じ綴りの変数（仮引数・戻り値の変数とも）を手続きの中で 2 度 `Dim` してもエラー。`If` やループの中の `Dim` も手続き全体で 1 つ
- `Exit Sub` / `Exit Function`。空白なしの `ExitSub` / `ExitFunction` も同じ
- ネストした `Sub`/`Function` は不可
- `Declare Function|Sub ... Lib "dll" [Alias "..."]` 可（IAT。任意 DLL・自作可。拡張子省略時は `.dll`。詳細は [§8](#8-winapi--iat)）
- `Function Export Name` / `Sub Export Name` は DLL のエクスポート（[§8.4](#84-dll-を出力する)）
- `Function Name cdecl(...)` / `Sub Name cdecl(...)` は cdecl の手続き。`-actba32` では呼ばれた側が引数を片付けずに `ret` で戻り、直接の呼び出しは呼んだ側が片付ける（C の `qsort` などへ渡すコールバック、引数の数が関数ポインタの型と合わない AB4 のコールバック。[migrate-ab4.md §2](./migrate-ab4.md#2-引数の数が合わないコールバック--cdecl)）。64bit では書いても同じ呼び方。`stdcall` も書ける（既定と同じ）。Class のメソッドには書けない。AB4.24 には無い

### 3.3 Class

```
Class Counter
    Public
    value As Long

    Sub Counter(v As Long)      ' コンストラクタ
        value = v
    End Sub

    Sub ~Counter()               ' デストラクタ
    End Sub

    Sub Add(n As Long)
        value = value + n
    End Sub

    Function GetValue() As Long
        GetValue = value
    End Function
End Class

Dim c As Counter(10)            ' スタック上で ctor
c.Add(32)
x = c.GetValue()

Dim p As *Counter
p = New Counter(10)             ' ヒープ。失敗時は 0 で ctor は呼ばない
p = New [3] Counter(10)         ' 同じ引数で 3 要素
Delete p                        ' dtor を逆順に呼び、塊を解放。Delete 0 は何もしない
```

- `Class` / `End Class`。メンバ変数は `Type` と同様のオフセット配置
- `Private` / `Public` / `Protected`（未指定は Private）。`Private` は宣言した Class のメソッドだけ。`Protected` はその Class と、それを `Inherits` した Class。`Public` はどこからでも
- メソッドは暗黙の第1引数 `This`（オブジェクトポインタ）。呼び出しは `obj.Method(args)`。メソッド内は `This.Method(args)`。`This.` を省いた `Method(args)` と `AddressOf(Method)` は、同じ名前の関数や `Declare` よりメソッドを先に選ぶ
- コンストラクタ `Sub ClassName(...)` → `Dim obj As ClassName(args)` で自動呼出
- デストラクタ `Sub ~ClassName()` → 局所は手続き末尾、モジュール大域は終了前に呼出
- ctor/dtor 省略時は空の無引数版を暗黙生成
- フィールドの無い Class も `Dim` / `New` できる（大きさは 1 バイト。中身の無い `Virtual` だけの COM インターフェースは除く）
- メソッドはマングル名（例: `Counter_Add`）の通常 `Sub`/`Function` として生成（64bit は `RCX=This`、32bit は stdcall の第1引数）
- `Inherits Parent` は親のフィールドを先頭に置き、`Virtual` スロットをコピーする。`Virtual` 呼び出しは vtable。`Class Child : Inherits Parent` と 1 行にも書ける
- 中身の無い `Virtual Sub M(...)` / `Virtual Function M(...) As T`（宣言だけ）の Class は COM インターフェース。空の ctor/dtor を付けず、それを `Inherits` した Class も同じ。呼び出しは宣言のとおりに渡し（`ByRef` は変数のアドレス、ほかは仮引数の型へ変換。`-actba32` の `Double`・`Int64`・`QWord` は 8 バイト）、戻り値も宣言の型で読む。`ByRef` の仮引数へ番地の値を渡すときは `VarPtr(x)` と書く
  - ただし COM インターフェースを `Inherits` して、本体のある `Sub` / `Function`（ctor / dtor を含む）を書いた Class は実体の Class になる。先頭（オフセット 0）に隠しフィールド `__vptr` を持ち、空の ctor/dtor も付く。vtable はコンパイラが作らないので、プログラムが `AddressOf(obj->Method)` を並べた表を作り、先頭へ入れる（`test/t_class_iface_impl.abp`）。表の関数は、64bit では `This` を第1引数で受ける。`-actba32` では AB4 と同じく、`This` の後ろの最初の引数（捨て引数）にも `This` が入る（[相違点](./different.md#動作が異なるもの)）
- 中身のある `Virtual` / `Override`（ユーザーの vtable）:

```
Class Form
    Public
    Sub Form()
        InitializeComponent()        ' 作っているオブジェクトの Class の Override を呼ぶ
    End Sub
    Virtual Sub InitializeComponent()
    End Sub
End Class

Class Form1
    Inherits Form
Private
    Override Sub InitializeComponent()
        ' ...
    End Sub
End Class
```

  - 本体に中身のある `Virtual` がある Class は、先頭（オフセット 0）に隠しフィールド `__vptr` を持つ。そのため最初に `Virtual` を持つ Class は `Inherits` できない（子孫は `Inherits` してよい）
  - 子は `Override Sub` / `Override Function` で差し替える。親に同じ名前の `Virtual` が無い `Override`、`Override` を付けずに親の `Virtual` と同じ名前の `Sub` / `Function` を書くのはコンパイルエラー。ユーザーの vtable の Class の `Virtual` は本体が要る（宣言だけは COM 用）
  - vtable は `Dim` / `New` / メンバ Class でオブジェクトを作るとき、ctor より前に設定する。基底の ctor の中の呼び出しも、作っている Class の `Override` へ行く。`Private` の `Override` でも基底から呼べる
  - 子のメンバの Class の ctor は、基底の ctor のあとに走る（C++ と同じ順）。基底の ctor から呼んだ `Override` がメンバに値を入れても、ctor のあるメンバならその ctor が上書きする（`Forms.sbp` が `InitializeComponent` を ctor でなく最初の `Show` で呼ぶのはこのため）
  - `obj.M()`、`p->M()`、メソッド内の `M()` は vtable 経由。`Super.M()` は親の定義を直接呼ぶ
- `Super.Name(args)` は親の `Name` を `This` 付きで直接呼ぶ。`Super.Parent(args)` は親 ctor、`Super.~Parent()` は親 dtor
- 基底の ctor/dtor は自動で呼ぶ。ctor は 基底 ctor → メンバ ctor → 本体、dtor は 本体 → メンバ dtor → 基底 dtor の順。省略した ctor/dtor（暗黙の空の版）でも同じ
- 本体のどこかに `Super.Parent(...)` があれば基底 ctor を、`Super.~Parent()` があれば基底 dtor を自動では呼ばない（二重に呼ばない）。呼ぶのは書いた位置
- 自動で呼ぶ基底 ctor は引数なしに合う定義。基底に引数なしの ctor が無いのに `Super.Parent(...)` を書かないときはコンパイルエラー（`base class ctor requires arguments`）
- 値のメンバ Class は、そのフィールドを宣言した Class の ctor 先頭でメンバ ctor、dtor 末尾でメンバ dtor を呼ぶ。メンバ ctor にユーザー引数があるときはコンパイルエラー
- `p->Release()` のようにポインタ経由で仮想メソッドを呼べる
- `New Class[(args)]` / `New [count] Class[(args)]` はオブジェクト先頭へのポインタを返す。塊の先頭 24 バイトが頭（+0 要素の大きさ、+8 Dtor の番地、+16 要素数）で、返すポインタはその直後。個数を省略したときは 1。コンストラクタ引数は一度だけ評価し、各要素へ同じ値を渡す。確保に失敗したときは 0 を返し、コンストラクタは呼ばない
- `Delete` は頭の Dtor を要素ごとに逆順に呼び、頭ごと `HeapFree` する。Dtor は `New` したときのクラスのものなので、基底クラス（COM インターフェースも）のポインタで `Delete` しても実体のクラスの Dtor が呼ばれる。ポインタのクラス型が取れない `Delete` はコンパイルエラー。`Delete 0` は何もしない

### 3.4 Enum

```
Enum Modes
    Off          ' 1
    On = 5       ' 5
    Max          ' 6（直前 + 1）
End Enum

Dim x As Modes   ' 4 バイト
x = On
```

- `Enum` … `End Enum`。メンバ名は整数定数になる
- 値を省略したメンバは直前の値 + 1。最初のメンバを省略したときは **1**
- `= 式` は定数式（例: `B = A Or 2`）
- `Dim x As EnumName` は 4 バイト

---

## 4. 文

```
左辺 = 式
Let 左辺 = 式                 ' 省略可。`=` 代入と同じ
Name(引数...)                    ' Call は付けない（Call Name(...) はエラー）

If 式 Then
    ...
ElseIf 式 Then
    ...
Else
    ...
End If

If 式 Then 文[: 文...] [Else 文[: 文...]]   ' 単行 If。: の続きは Then / Else の一部

Select Case 式
    Case 定数[, 定数...]
        ...
    Case Else
        ...
End Select

While 式
    ...
Wend

For i = 式 To 式 [Step 式]
    ...
Next

制御変数が `Double` のとき、初期値・終値・`Step` は IEEE Double で加算・比較する。正の `Step` は変数が終値を超えたら抜け、負の `Step` は下回ったら抜ける。終値と等しい回は実行する。

制御変数が `Long` などの整数のとき、初期値・終値・`Step` が `Double` / `Single` でも代入と同じく `Long` へ切り捨ててから加算・比較する（`For i = 0 To Len(s) / 2 - 1` は終値 4）。

Do
    ...
Loop [While 式 | Until 式]      ' 条件は Loop の後ろだけ。Do While / Do Until はエラー（AB 4.24 と同じ）

Continue For | Continue While | Continue Do

With 式          ' 式の後ろの ' からはコメント（式に含めない）
    .field = ...
End With

Print [式 [{; | ,} 式 ...]] [;]  ' `;` は空白を挟んで改行しない。`,` はタブ。数値は Str$ / StrD$ の文字だけ
Print #番号, [式 [, ...]] [;]  ' ファイルへ。項目間はカンマ。`;` で改行抑制
Input ["prompt" ,|;] 変数 [, 変数 ...]  ' ; の直後に ? を付ける。複数なら 1 行をカンマ分割
Input #番号, 変数 [, ...]  ' ファイルからフィールド読み取り
Open パス [For Input|Output|Append] As [#]番号
Close [[#]番号]     ' 省略時は全クローズ
Field #番号, バイト長
Get #番号, レコード, 文字列変数
Put #番号, レコード, 式
Write [#番号,] [式 [, ...]] [;]  ' カンマ区切り。番号省略は標準出力
Sleep(ミリ秒)       ' 待ち中もウインドウメッセージを処理
Beep
Cls [n]             ' コンソールをクリア。省略時 n は 1。負なら何もしない
MsgBox [hWnd,] text$ [, title$ [, type [, ans]]]
DelWnd hWnd
Window hWnd, hOwner, x, y, w, h, title$, style [, class$ [, id [, proc [, exStyle]]]]
ChDir path$
MkDir path$
Kill path$
Exec path$ [, cmd$]
Delete p            ' クラスポインタ。§3.3
End
ExitProcess(式)
```

| 文 | 対応 |
|---|---|
| `Let` | ○（省略可。`=` 代入と同じ） |
| `If` / `ElseIf` / 単行 If | ○ |
| `Select Case` | ○（式を求めるのは 1 回だけ。`Case` は上から順に比べる） |
| `While` / `Wend` | ○ |
| `For ... To ... [Step] Next` | ○（負の Step 可。`Next` の後ろは変数名・式・文字列リテラルも含め、`:` か行末まで読み飛ばす。AB 3.10 / 4.20 / 4.24 と同じ。`For i` を `Next k` で閉じると、ActBa64 だけの警告を出す） |
| `Do ... Loop` | ○（`While` / `Until` は `Loop` の後ろだけ。`Do While` / `Do Until` はエラー） |
| `With ... End With` | ○（ネスト可） |
| `Exit Do` / `Exit While` / `Exit For` | ○ |
| `Continue For` / `Continue While` / `Continue Do` | ○（ループ先頭へ） |
| `Print` | ○ |
| `Print #` | ○（`BasicFile.abp`。項目間カンマ。`;` で改行抑制） |
| `Input` | ○（プロンプトの区切りは `,` または `;`。変数が複数なら 1 行をカンマ分割し、項目が足りなければ次の行。数値は十進文字列 → IEEE） |
| `Open` / `Close` / `Input #` | ○（`BasicFile.abp`。番号 1..16） |
| `Field` / `Get #` / `Put #` | ○（ランダム。`Open ... As` + Field 長） |
| `Write` | ○（画面または `#番号`。カンマ区切り） |
| `Sleep(ms)` | ○（メッセージポンプ付き・default） |
| `InsMenu` | ○（見出しの UTF-8 はワイド文字 API へ渡す。区切り・ビットマップ・オーナードローは変換しない） |
| `LINE` / `CIRCLE` / `LOCATE` / `PAINT` / `PSET`（N88 文） | ○（`#n88basic`） |
| `Beep` / `Cls` / `MsgBox` / `Window` / `DelWnd` | ○（`BasicCmd.abp`。`Cls` はコンソール。`Window` はメッセージループを作らない） |
| `ChDir` / `MkDir` / `Kill` / `Exec` | ○（`BasicCmd.abp`） |
| `Delete` | ○（クラスポインタ） |
| 行番号 | ○（文頭の整数。無くてもよい。`GoTo` / `GoSub` の飛び先だけラベル） |
| `*名前` | ○（文頭のラベル。`GoTo` / `GoSub` の飛び先だけ。大小は区別する） |
| `GoTo` / `GoSub` / `Return` | ○（行番号または `*名前`。`Return` は `GoSub` の復帰。`Exit Function` とは別） |
| `Date$` / `Time$` | ○（`yyyy/mm/dd` と `hh:mm:ss`。月日時刻は 2 桁） |
| `Inkey$` / `Input$(n)` | ○（関数。`#n88basic` のみ。窓の `WM_KEYDOWN`） |

命令の引数は同じ行のカンマ区切りで、次の文キーワードは引数にしない。

- `Cls` の `n` は受け取るが、グラフィック画面は無いので常にコンソールをクリアする
- `MsgBox` は `text$` が必須（引数が 1 つなら `hWnd` は 0）。`title$` の省略は空、`type` の省略は 0。第 5 引数があるときだけ `MessageBoxA` の戻り値をその変数へ代入する
- `Window` の `hWnd` は `ByRef HWND`。`class$` を省略すると `ActBa64Wnd` を一度だけ登録する（ウィンドウ手続きは `DefWindowProc`）。引数の空欄（`, ,`）と、`id` 以降の省略は 0。メッセージループは作らない。`proc` は `CreateWindowEx` の `lpParam` に渡す
- `Exec` の `cmd$` を省略すると空文字にする
- `Date$()` / `Time$()` は文ではなく関数（`BasicCmd.abp`）。それぞれ `yyyy/mm/dd` と `hh:mm:ss` で、月日と時刻は 2 桁

行番号は付けても付けなくてもよい。文の先頭の整数が行番号で、その行に文が無くてもエラーにしない。`100 PRINT A` は 100 の位置から `PRINT` へ落ちる。文の先頭の `*名前` も同じ位置のラベルで、`*start Print 1` は `start` から `Print` へ落ちる。改行して始まる `*名前` はラベルで、`_` で続けた行の `*` は掛け算のまま。同じ行番号や同じ名前が何度あっても、`GoTo` や `GoSub` の飛び先でなければエラーにしない。飛び先が無い、または二つ以上あるときはコンパイルエラー。名前の大小は区別する。`GoTo` と `GoSub` の飛び先は行番号か `*名前`。`GoSub` は戻る場所を覚えて移り、`Return` で戻る。`GoSub` していない `Return` は終了コード 1 でプロセスを終える。

---

## 5. 式

### 5.1 演算子

優先順位（高い順）: `^` → 単項 `-` → `As` キャスト → `* / \` → `Mod` → `+ - &` → `<< >>` → 関係 → `Not` → `And` / `AndAlso` → `Or` / `OrElse` → `Xor`。  
`Mod` は AB 4.24 と同じく `* / \` より弱く、`+ -` より強い（`10 Mod 3 * 2` は `10 Mod 6` で 4、`1 + 7 Mod 4` は 4）。  
`As` は AB 4.24 と同じく直前の項だけに掛かります（`0.5 * 3.5 As Long` は 1.5、`-12 As Byte` は 244、`2 ^ 9 As Byte` は 0、`Not 1.5 As Long` は -2）。式全体に掛けるときは括弧で囲みます（`(a + b) As Long`）。`Const` の式も同じです。  
`* / \` どうし、および `+ -` どうしは同優先で左から右へ評価。関係演算の値は真=`-1` / 偽=`0`。

| 演算 | 対応 |
|---|---|
| `+ - *`（整数） | ○ |
| `+ - *`（`Double`）と `/` | ○（IEEE。64bit と `-actba32`）。`/` は整数どうしでも `Double`（`7 / 2` は 3.5） |
| 文字列 `+` / `&`（連結・同義） | ○（`String` と数の `+` / `&` は型が違いますのエラー） |
| `String` と数の代入・比較・計算 | AB 4.24 と同じく型が違いますのエラー（`s = 64`、`n = s`、`If s = 5`、`s * 2`、`-s`）。`Str$` / `Val` で変換する。文字列リテラルと文字列の `Const` は番地として扱うので、`n = "text"` は通る。`VoidPtr` / `*Byte` / `HANDLE` / `LPARAM` などポインタ幅の値と `String` は、代入も比較もできる（AB 4.24 は `s = ポインタ` だけ）。`Declare` した関数の戻り値と、`Sub` / `Function` の実引数は調べない |
| 文字列リテラル `+` 数 | ○（AB 4.24 と同じくポインタの足し算で、連結ではない。`"Hello" + 1` は `"ello"` を指す。`GetByte(" A" + n)` のように先頭を飛ばす書き方で使う。`String` へ入れるときは指す先から複製する。`s = "n=" + n`・`Print "n=" + n`・`String` の仮引数・連結・比較のように文字列として使うと、連結の書き間違いが多いので警告を出す。`*Byte` へ入れるときと、`*Byte` の仮引数・`Declare` した関数へ渡すときは出さない） |
| 単項 `-` / `Not` | ○（`Not` はビット反転。条件でも同じで、`If Not 1 Then` は `Not 1` = -2 なので真。中身が比較のときは結果が同じなので飛び先を入れ替えるだけ） |
| `= <> >< < > <= >=` | ○（値は -1/0。文字列は辞書順。`Double` 比較は 64bit と `-actba32`）。`=>` は `>=`、`=<` は `<=` と同じ |
| `And` / `Or` / `Xor` | ○（ビット。`If` / `While` などの条件でも同じビット演算で、`If 2 And 1 Then` は偽。両辺が比較（とその `Not` / `And` / `Or`）だけのときは結果が同じなので短絡する） |
| `\`（整数除算） | ○ |
| `Mod` | ○ |
| `<<` / `>>`（`>>` は符号付き。左が `DWord` の式・`-actba32` の `WPARAM` なら符号なし。`Double` / `Single` は両辺とも 32bit の整数に切り捨ててからシフトし、結果は `Long`） | ○ |
| `^`（累乗。`Double` は `pow`、それ以外は非負の整数累乗） | ○ |
| `expr As Type`（キャスト） | ○（String へ/からは不可。`As Byte` / `As Word` を切り詰める所は表の下） |
| `AndAlso` / `OrElse` | ○（ActBa64 だけ。`AndAlso` は左が 0 なら、`OrElse` は左が 0 でなければ、右を計算しない。値は真 -1 / 偽 0 で、`2 AndAlso 1` は真。`If p <> 0 AndAlso f(p) Then` のように、右で `p` を読む条件に使う。`Const` の式には書けない） |
| `+= -= *= /= \= <<= >>=` / `Mod=` `And=` `Or=` `Xor=` | ○ |
| `++` / `--` | ○ |

文字列の関係演算は辞書順（`lstrcmpA`）。長さが違い途中まで一致したら短い方が小さい。  
`As` は例: `&H12345678 As Word` → `&H5678`。変数や式の `As Byte` / `As Word` / `As Integer` / `As Char` は、AB 4.24 と同じく式の途中では切り詰めない（`n = 70000` で `(n As Word) / 2` は 35000、`Print n As Word` は 70000）。切り詰めるのは、整数の変数・配列の要素・メンバへの代入で右辺のいちばん左にあるとき（`a = (n As Word) * 2` は 8928）、定数のとき、すぐ外にもう 1 つ `As` があるとき（`(n As Word) As Long` は 4464）。`Byte` / `Word` / `Integer` の式を `As Long` などの広い型へ変えるときも、元の型で切り詰める（`w = 7` の `Word` で `(w - 10) As Long` は 65533）。`#strict` 時は異なる型の変数代入、`Long` から `Byte` への代入（呼び出し結果を含む）、引数の `String`→`VoidPtr` と `VoidPtr`→`Long` が warning（`As` キャストで抑制）。

#### 整数の式の型

32bit までの整数の式は、AB 4.24 と同じく 32bit で計算し、式ごとに `Byte` / `Word` / `Integer` / `Long` / `DWord` の型を持つ。

| 式 | 型 |
|---|---|
| `+` `-` `*` `\` `>>` | 左の項の型。左がリテラルか `Const` なら `Long`（`d + m` は `DWord`、`m + d` と `3 + d` は `Long`） |
| `^` を含む `+` `-` `*` など | `Long`（切り詰めない） |
| `<<` | 左の項の符号のまま 32bit。リテラルどうしは `DWord`（`1 << 31` は 2147483648） |
| `And` `Or` `Xor` | 広いほうの幅。両辺とも符号なし（0 以上のリテラルも）のときだけ符号なし（`d Or 3` は `DWord`、`d Or m` は `Long`） |
| `Mod`・比較 | `Long`。`Mod` は `DWord` どうしなら符号なしで割る |
| `-x` / `Not x` | `x` の幅の符号つき / `x` の型 |

（`d` は `DWord`、`m` は `Long` の変数。）型は次の所で効く。

- `Print` / `Str$` と、`Double` / `Single` の変数・仮引数へ渡すとき: `DWord` / `Byte` / `Word` の式は符号なし（`w = 7` の `Word` で `w - 10` は 4294967293）。`Integer` の式は下位 2 バイトを符号で広げる（`i = -5` の `Integer` で `i + 70000` は 4459）。
- 比較: 両辺とも符号なし（0 以上のリテラル・`Const` も）なら符号なし（`d > 1056`、`d1 < d2`。`(w - 10) < 0` は偽）。`Long` の変数や負の数と比べるときは符号つき。`(w - 10) <= 5` のように、計算した値を 0 以上のリテラルと `<=` で比べるときは符号つき（AB 4.24 の動き）。
- `\`: `DWord` どうしか、`DWord` と 0 以上のリテラル・`Const` なら符号なしで割る（`d \ m` は符号つきで割って、結果は `DWord`）。
- 整数の変数へ入れるとき: `Byte` / `Word` / `Integer` の式は、その幅に切り詰める。

負になりうる引き算は、`(w As Long) - 10` のように先に `Long` へ変える。`-actba32` では、`HANDLE` / `HWND` などのハンドルと `VoidPtr` の変数も符号なし（`Type` のメンバ・関数の戻り値・`x As HANDLE` はまだ符号つき）。自動で読む `Include\default` の中では、`Byte` / `Word` / `Integer` の型を付けない。

`Double` / `Single` を `Long` または `Byte` へ代入するとき、およびその型の仮引数へ渡すときは、0 方向へ切り捨てる。`Circle (x + 100, y + 100)` の中心は、`x` と `y` が `Double` でもその整数座標になる。

### 5.2 アドレス・サイズ・組込

```
VarPtr(左辺)
AddressOf(手続き名)
AddressOf(obj->Method)   ' obj のクラス（か継承元）のメソッド。obj.Method も可
SizeOf(型名)
SizeOf(*型名)            ' ポインタの幅（*Function も。64bit は 8、-actba32 は 4）
Len(式)                  ' 文字列の長さ（バイト）。String 以外は変数・要素・式のバイト数
Asc(s)
Left$(s, n) / Right$(s, n) / Mid$(s, start[, len])
Chr$(n) / Chr(n)
Str$(n)
Hex$(n) / Oct$(n)        ' 16進（大文字）と 8進。0 は "0"（StrUtils.abp）
ZeroString(n)            ' 長さ n のゼロ埋め。n が負なら空（StrUtils.abp）
StrD$(d)                 ' Double → 文字列（Include\default\DoubleStr.abp）
Date$() / Time$()        ' yyyy/mm/dd と hh:mm:ss（BasicCmd.abp）
Inkey$() / Input$(n)     ' #n88basic のみ（n88key.abp）
StrPtr(s)
MakeStr(p As *Byte)
RGB(r, g, b)
LOWORD(n)
ELM(n)                   ' 要素数 n の上限。値は n - 1
MakeIntResource(id)
```

### 5.2.1 関数ポインタ型

```
Dim p As *Function(a As Long, b As Long) As Long
Dim s As *Sub(n As Long)
TypeDef PADD = *Function(a As Long, b As Long) As Long
Dim q As PADD

p = AddressOf(Add)
r = p(1, 2)          ' 間接呼び出し（OP_CALL_RAX）
s = AddressOf(Show)
s(r)
```

- `AddressOf` で手続きアドレスを取得し、`*Function` / `*Sub`（またはその `TypeDef`）へ代入
- 呼び出しは通常の関数呼び出しと同じ構文。`Dim` した変数（グローバル・ローカル。`TypeDef` の型も）と `Type` / `Class` のメンバの関数ポインタは、実引数を仮引数の型へ変換して渡す（整数を `Double` へ、`Long` を `Int64` へなど。`-actba32` は `Double`・`Int64`・`QWord` の引数を 8 バイトで積む）。型が合わないときのエラーはまだ無い。仮引数の関数ポインタは変換しない（個数・ABI は通常の call と同じ）
- 戻り型はシグネチャの `As`（`Sub` は戻り値なし）。`*Function(...)` の `As` を省くと `Function` と同じく `Double`
- `Type` / `Class` のフィールドの関数ポインタも呼べる: `p->rom.init_cb(h)`、`obj->fp(x)`（同じ名前のメソッドがあればメソッド）。引数も戻り値（`Double` / `Single` / `Int64` / `QWord` も）も、メンバの型のとおりに渡して読む
- `TypeDef F = *Function(...)` を後ろに書いても、前の手続きの仮引数 `f As F` を `f(...)` と呼べる
- `*Function cdecl(...)` / `*Sub cdecl(...)`（`stdcall` も可）と書ける。`-actba32` の関数ポインタの呼び出し（変数・フィールド・メソッドの中のフィールド）は、引数を積む前の `esp` を `ebx` に取っておき、呼んだ後にそこへ戻す。そのため呼ぶ先は stdcall（`ret n`）でも cdecl（`ret`）でもよく、引数の数が型と違ってもスタックはずれない（余分な仮引数の中身はごみ）。64bit は今までどおり

### 5.2.2 リソース埋め込み

```
#resource "assets\payload.bin"
```

- ソース相対パスのファイル全体を PE `.rsrc` に **RCDATA（型 10）ID=1** として埋め込む
- 実行時: `FindResourceA(GetModuleHandleA(0), MAKEINTRESOURCE(1), MAKEINTRESOURCE(10))`
- `#resource "file.rc"` は `actba64.exe` の隣にある `rc.exe`（`src/rc/rc.pj`）を起動する。対応するのは `#define 名前 数値`（10 進か `0x`）、`ICON` 文、`BITMAP` 文（RT_BITMAP。`.bmp` の先頭 14 バイトを除いて埋め込む）、`VERSIONINFO` 文（下）。ID の名前は `.rc` と同じフォルダの `resource.sbp` の `Const 名前=数値` からも引く（ActiveBasic の RAD ツールが出す形）。MENU / DIALOG は未
- `VERSIONINFO` 文は、exe のプロパティの「詳細」に出るバージョン情報（RT_VERSION）を入れる。`.rc` は UTF-8 で書く

```
VS_VERSION_INFO VERSIONINFO
FILEVERSION 1,2,0,0
PRODUCTVERSION 1,2,0,0
FILEFLAGSMASK VS_FFI_FILEFLAGSMASK
FILEOS VOS_NT_WINDOWS32
FILETYPE VFT_APP
BEGIN
    BLOCK "StringFileInfo"
    BEGIN
        BLOCK "041104b0"
        BEGIN
            VALUE "FileDescription", "サンプルのプログラム"
            VALUE "FileVersion", "1.2.0.0"
            VALUE "ProductName", "Sample"
            VALUE "ProductVersion", "1.2.0.0"
        END
    END
    BLOCK "VarFileInfo"
    BEGIN
        VALUE "Translation", 0x411, 1200
    END
END
```

  - ID は 1（`VS_VERSION_INFO`）だけで、1 つの `.rc` に 1 つ。`FILEVERSION` などの行は省ける（0 になる）。`BEGIN` / `END` は `{` / `}` でもよい
  - `#include <windows.h>` は書けないが、次の名前はそのまま使える: `VS_VERSION_INFO`、`VS_FFI_FILEFLAGSMASK`、`VS_FF_DEBUG` / `PRERELEASE` / `PATCHED` / `PRIVATEBUILD` / `SPECIALBUILD`、`VOS_UNKNOWN`、`VOS_NT`、`VOS__WINDOWS32`、`VOS_NT_WINDOWS32`、`VFT_UNKNOWN`、`VFT_APP`、`VFT_DLL`、`VFT2_UNKNOWN`。ほかは数か `#define` で書く。`|` でつなげられる
  - `VALUE` の値は、文字列 1 つ（並べた `"a" "b"` はつながる）か、`,` で区切った数（2 バイトずつ。`L` を付けると 4 バイト）。文字列の中の `"` は `""`、ほかに `\\` `\n` `\r` `\t` `\0` が使える
- `.pj` の `#RESOURCE=` は当面無視

### 5.3 メモリ

```
p = malloc(n)
p = calloc(n)
p = realloc(p, n)
free(p)
memcpy(dst, src, n)
GetByte(p) / GetWord(p) / GetDWord(p) / GetSingle(p) / GetDouble(p)
SetByte(p, n) / SetWord(p, n) / SetDWord(p, n) / SetSingle(p, sng) / SetDouble(p, dbl)
```

（`memcpy` は `RtlMoveMemory`、`FillMemory` は `RtlFillMemory` へマップ）  
`malloc` / `calloc` / `realloc` の大きさが `Double` / `Single` の式（`malloc(BufSize * 1.5)`）なら、`Long` へ切り捨てて確保する。  
`realloc(p, n)` は `HeapReAlloc(GetProcessHeap(), 0, p, n)`。戻り値は新しい先頭ポインタ。失敗時は 0 で、元のブロックはそのまま残る。  
`Get*` / `Set*` は `Memory.abp`。ポインタが 0 のとき `Get` は 0、`Set` は何もしない。`GetSingle` / `SetSingle` は 4 バイト、`GetDouble` / `SetDouble` は 8 バイトの IEEE ビットをそのまま読む／書く。

---

## 6. 文字列

- 表現: ヒープ／静的データの直前 4 バイトに長さ（dword）、ポインタはデータ先頭を指す。中身のバイト列は UTF-8。ソースが妥当な UTF-8（先頭の BOM は読み飛ばす）ならそのまま、そうでなければ CP932 として読んで UTF-8 にする
- `s[n]` はデータ先頭から 0 始まりの 1 バイト（0..255）。`"ab"` の `s[0]` は 97
- コンソール画面への `Print` は、出力コードページが 932 のときだけ CP932 で出す。パイプとファイルへは UTF-8 のまま。`#n88basic` の窓文字は UTF-8 をワイド文字にして描く
- 無印の `SetWindowText` / `GetWindowText` / `GetWindowTextLength` / `CreateWindowEx` / `CreateFont` / `CreateFontIndirect` / `SetDlgItemText` / `GetDlgItemText` / `TextOut` / `GetTextExtentPoint32` / `DrawText` / `DrawTextEx` / `CreateStatusWindow` / `RegisterClassEx` / `UnregisterClass` / `InsertMenu` / `AppendMenu` / `ModifyMenu` / `InsertMenuItem` / `SetMenuItemInfo` は UTF-8 をワイド文字 API に渡す。末尾 `A` は変換しない
- `GetWindowText` / `GetClassName` / `GetMenuString` のバッファと、`GetMenuItemInfo` の文字列は UTF-8。戻り値や `cch` は NUL を含まないバイト数
- `RegisterClassEx` で作った窓は Unicode。無印の `DefWindowProc` / `DefFrameProc` / `DefMDIChildProc` は W 版。コモンコントロールの通知も W 版で来る。`-sjis` を付けると、AB4 と同じく登録も窓も A 版になり、通知も A 版で来る（[unicode-api.md](./unicode-api.md#sjis)）
- `GetClassInfoEx` のクラス名とメニュー名は、次に呼ぶまで有効な UTF-8。クラス名がアトム、NULL、または問い合わせ用の変換バッファのときは、引いた名前の UTF-8 を返す
- `ChooseFont` / `FindText` / `PrintDlg` / `PageSetupDlg` は A 版のまま。ダイアログが呼び出し側の ANSI バッファへ書き戻す
- 文字単位で数えるときは `#include <kstr.sbp>` と書き、`KLen(s)` / `KLeft$(s, n)` / `KRight$(s, n)` / `KMid$(s, start[, n])` / `KInStr(start, s, 探す文字列)` を使う（位置は 1 から）。既定の UTF-8 でも `-sjis` でも `KLen("日本語")` は 3。1 文字は Unicode の符号位置 1 つ。`-pAB2` では `#include` なしで使える
- `Len(s)` はその長さを返す（`lstrlen` ではない）。`Chr$(0)` は長さ 1
- `Len` は、ポインターの変数には大きさ（`*Byte` も。中の文字列の長さは `lstrlen(p)`）、`p[i]` には指す先の要素のバイト数、`String` の `z[i]` には 1、配列の名前には全体のバイト数を返す（AB 4.24 と同じ）
- `Type` / `Class` のメンバーの `Len` は AB 4.24 と同じ。数・ポインター・入れ子の `Type` とその配列の要素（`Len(v.d[1])`）はバイト数、`String` は文字列の長さ、配列のメンバーの名前だけ（`Len(v.d)`）は 0
- 末尾に WinAPI 用の NUL を付けるが、データ中の埋め込み NUL も有効
- `StrPtr(s)` はデータ先頭（恒等）。`MakeStr(p)` は NUL 終端 `BytePtr` から長さ付き String を複製
- 連結・`Left$` / `Mid$` 等は都度ヒープ確保
- 内容比較は長さ付き辞書順（埋め込み NUL 対応）
- **actba64 の String ヒープ**はハイブリッド GC（代入時の自動 `StrFree` はしない）。設計・BSS レイアウト・セーフポイントは [string-gc.md](./string-gc.md):
  - **Precise**: `String` / `String` 配列のグローバル・ローカルスロットをコンパイル時に root 登録し、セーフポイントで無条件マーク
  - **Conservative**: ユーザ globals とスタックをポインタ幅刻み走査し、ヒープタグ付き登録ブロックのみマーク
  - 確保は `StrHeapAlloc`、回収は `StrCollect`（String を確保しうるループ頭・`Print`/`Input` 後・MAIN 終了前。関数エピローグでは走らない）
  - UDT 内の String メンバは precise root 未登録（conservative 走査に依存）。型表では `FIELDTY_STRING` で区別できる
- `InStr` / `Lower$` などは **言語組み込みではなく** ライブラリ `.abp` として提供される場合がある

`Chr$` / `Right$` は組み込み。`Hex$` / `Oct$` / `ZeroString` / `Val` / `InStr` などはライブラリ側。`Oct$` は 32bit のビット列を 8 進にし、先頭の 0 は付けない。`ZeroString(n)` の `Len` は `n` で、中身は 0（埋め込み NUL）。`n` が負のときは空文字。

`_splitpath(path, drive, dir, fname, ext)` は `X:\` で始まる絶対パスを NUL 終端の各バッファへ分ける。`drive` は `"C:"`、`dir` は `"\dir1\dir2\"`、`fname` は拡張子を除いた名前、`ext` は `".txt"`（最後の `.` から）。出力ポインタが 0 の欄は書き込まない。`path` が 0、または `X:\` で始まらないときは何も書き込まない。2 バイト文字の先行バイトは区切りにしない。

---

## 7. プリプロセスと標準ヘッダ

### 7.1 行長上限

| 項目 | 値 |
|---|---|
| 定数 | `PP_LINE_MAX`（`Preproc.abp`） |
| 上限 | **1024 バイト / 行**（終端 NUL・改行は含まない） |
| 超過時 | コンパイル失敗。`error: …: too long line (実長 > 1024)` |

`#include` 展開・条件付きプリプロセス・`With` 書き換え後の行にも同じ上限がかかる。  
長い条件式は `_` 継続や括弧内改行で分割する（[§1.2](#line-continuation)）。

**行数と、できる機械語の大きさに上限は無い**（メモリの許すまで。AB 4.20 / 4.24 は、標準ヘッダーを含めて約 65,536 行を超えると落ちる）。文が 100 万行（機械語 40 MB）のソースがコンパイルでき、答えも合う（64bit で約 70 秒、メモリー 550 MB。2026-12-30 に確認）。文字列リテラルの合計にも上限は無い。手続きの数は、標準ヘッダーの分と合わせて 8,192 個まで（自分で書けるのは約 7,400 個）。

### 7.2 `#include`

```
#include "Utils.abp"
#include <default/Windows.sbp>
```

- `"path"` … ソースファイル相対。ドライブ付き／先頭 `\` `/` の絶対パスはそのまま。
- `<path>` … `Include\` 配下を検索（見つからなければ `path` そのもので再検索）。
- **同一パスは一度だけ展開**（2 回目以降はスキップ）。AB 4.20 は都度展開する点が異なる（[different.md](./different.md#制御プリプロセス)）。

循環・深さ超過はエラー。

### 7.3 自動 Include

`Include\default\default.idx`（`Windows.sbp` / `WinConsts.sbp` / `WinTypes.sbp`、`Math.abp`、`CvtNum.abp`、`Pow.abp`、`Sleep.abp`、`Space.abp`、`DoubleStr.abp`、`BasicFile.abp`、`StringGc.abp`、`StrUtils.abp`、`Val.abp`、`UsingDig.abp` / `UsingNum.abp` / `Using.abp`、`SplitPath.abp`、`Memory.abp`、`BasicCmd.abp`）は **常時** 先頭へ挿入される。実体はリポジトリの [`src/Include`](../src/Include) 1 本。コンパイラは exe 隣 → 親〜3 階層上 → カレントの `Include\` を順に探す（詳細は [build.md](./build.md#include-の置き場所)）。  
文字列を渡す無印の API は、既定では W 版へ変換するラッパー（`BasicUtf8.abp` など）、`-sjis` では A 版の別名（`SjisApi.sbp`）を `default.idx` が読む（[unicode-api.md](./unicode-api.md)）。  
続けて Preproc が `api.idx`（主要 Win32 の `Declare Lib`）と `UnicodeApi.sbp`（Unicode 版 API）を挿入する。  
加えてソースのディレクティブでプロファイルを挿入する:

| ディレクティブ | 挿入される idx |
|---|---|
| `#console` | `Include\console\console.idx` |
| `#n88basic` / `#prompt` | `Include\N88BASIC\n88basic.idx` |

`default.idx` 自体には **`Declare Lib` を載せない**（型・定数・ヘルパのみ。Declare は `api.idx` / `UnicodeApi.sbp`）。不足 API はソース側で `Declare Lib`。

### 7.4 Math（IEEE Double）

角度はラジアン（`Double`）。`Sin` / `Cos` はマクローリン展開。円周率は `MathPi()`、ネイピア数は `MathE()`（定数ではなく Function なので `()` を付ける）。

```
Dim hpi As Double
hpi = MathPi() / 2
Print Sin(hpi)        ' ≒ 1
Print Cos(0)          ' = 1
Print SinDeg(30)      ' ≒ 0.5
Print Log(MathE())    ' ≒ 1
```

主な関数: `MathDiv` / `MathMod`（整数ヘルパ） / `Abs` / `Sgn` / `Min` / `Max` / `Sqr` /
`Sin` / `Cos` / `Tan` / `SinDeg` / `CosDeg` / `Atn` / `Exp` / `Log` / `Log10` /
`Fix` / `Int` / `Rnd` / `Randomize` / `DegToRad` / `RadToDeg`。
`CDbl` / `CSng` / `CInt` / `CDWord` は `CvtNum.abp`（`CDbl` は Double、`CSng` は Single、`CInt` と `CDWord` は小数点以下の切捨て。AB 4.24 の `CInt` も四捨五入しない）。
`ldexp` / `frexp` / `ipow` / `pow` / `rand` / `srand` は `Pow.abp`。種の初期値は 1。`rand` は `next = next * 1103515245 + 12345` のあと `(next >> 16) And 32767`（0..32767）。`Rnd` はこの種を 2 回進める。
`Val` は `Val.abp` で Double（空白、符号、小数、`&H` / `&O`）。`String$(n, s)` は `s` を `n` 回繰り返す。`GetBasicColor(0..7)` は N88 の 8 色。
`Print Using "fmt"; 式 [;/, 式 ...] [;/,]` は N88-BASIC と同じ。書式は値ごとに前から当てはめ、終わりまで来たら先頭へ戻る。最後の値のあとは次の欄の手前まで出す。文末の `;` / `,` で改行しない。数値欄は `#`、`.`、`,`（3 桁区切り）、先頭の `+` と末尾の `+` / `-`（符号）、先頭の `**`（`*` 埋め）・`\\`（`\` を付ける）・`**\`、末尾の `^^^^`（指数形式）。入らない数は前に `%` を付ける。文字列欄は `!`（1 文字）、`& &`（幅つき）、`@`（全体）。`_` の次の 1 文字と、欄でない文字（全角も）はそのまま出す。値は Long / Double / String を型で見分ける（`PuUseVal$` の呼び分け）。値 1 つの同じ処理は `Using$` / `UsingStr$`。

- 小数リテラル・`Function As Double` / Double 仮引数はすべて IEEE Double ビット
- N88 `CIRCLE` の角度・aspect も `Double`（内部の千分率表現は廃止）
- `Input` / `Input #` の `Double`/`Single` は十進文字列を `ValDouble` で IEEE 化（`Single` はその後 `cvtsd2ss`）
- `Rnd()` は `CDbl((rand() * rand()) Mod 100000) / 100000`（`[0, 1)`）。種を置かない最初の呼び出しは 0.53204。`Randomize` は `GetTickCount` で種を置き、`RandomizeSeed(n)` は種を `n` にする。`Abs` は Double 引数
- `-actba32` でもスカラー、配列要素、UDT フィールドの Double 演算と `Math.abp`・`StrD$` は動く。`Print` / `Print #` / `Write` の Double は `StrD$` を自動で呼ぶ

`Space$(n)` は `Space.abp` から常時利用可。ネストした関数呼び出しは対応する。複雑な入れ子は一時変数経由が安全。

`StrD$(d As Double)` は `DoubleStr.abp` から常時利用可。`Print` が Double 式を表示するとき自動で呼ばれる（64bit と `-actba32`）。

サンプル: `src/actba64/samples/math_test.abp` / テスト: `test/t_math_*.abp` / `test/t_double_lit*.abp` / `test/t_dbl_func.abp`

### 7.5 ファイル I/O（`BasicFile.abp`）

番号は **1..16**。実体は [`src/Include/default/BasicFile.abp`](../src/Include/default/BasicFile.abp)（`default.idx` で常時挿入）。

#### Open / Close

```
Open パス [For Input | Output | Append] As [#]番号
Close [[#]番号]          ' 省略時は 1..16 をすべて閉じる
```

| `For` | 動作 |
|---|---|
| （省略） | 読み書き（ランダム向け。`OPEN_ALWAYS`） |
| `Input` | 読み取り専用。内容をメモリバッファへ（`Input #` 用） |
| `Output` | 書き込み専用（新規作成） |
| `Append` | 追記（末尾へシーク） |

パス式の直後に文の `As` が続くため、パス側では **`As` キャストを解釈しない**（`Open path As 1` 可）。

#### Input #（順次）

```
Input #番号, 変数 [, 変数 ...]
```

カンマ／改行区切りの次フィールドを読む。変数は `String` / `Long` / `Byte` / `Single` / `Double`（数値は stdin `Input` と同じ変換）。

#### Field / Get # / Put #（ランダム）

```
Field #番号, フィールド長バイト
Get #番号, レコード番号, 文字列変数   ' レコードは 1 始まり
Put #番号, レコード番号, 式           ' 短い文字列は空白パディング、長い分は切り詰め
```

`Open ... As`（`For` 省略）で開いたうえで `Field` する。オフセットは `(レコード - 1) * フィールド長`。

#### Write / Print #

```
Write [#番号,] [式 [, 式 ...]] [;]
Print #番号, [式 [, 式 ...]] [;]
```

- `Write` で `#番号` なし → 標準出力。`Print #` は番号必須
- 値の区切りは **カンマ**（画面 `Print` の `;` は空白、`,` はタブ。数値は `Str$` / `StrD$` の文字だけ）
- 末尾 `;` なしなら CRLF を付ける
- 数値は `Str$` / `StrD$` で文字列化してから出力

#### Eof / Loc / Lof

```
Eof(番号)   ' 終端なら -1、それ以外 0
Loc(番号)   ' Input バッファ位置、またはランダムのレコード番号
Lof(番号)   ' Input バッファ長、またはファイルサイズ／レコード数
```

`BasicFile.abp` の関数（番号 1..16）。

#### 未対応

`Field` の割り当て変数形式（BasicHelp の拡張形）は未実装。

統合テスト例: `src/actba64/test/t_open_close.abp`、`t_input_hash*.abp`、`t_field_get_put.abp`、`t_write_file.abp`、`t_print_file.abp`、`t_eof_loc_lof.abp`

### 7.6 カメラと射影（`dx_camera.sbp`）

`Include\d3d11\dx_camera.sbp`。`dx_graphics.sbp` が取り込む。D3D11 には固定機能の変換がないので、結果は行優先 4×4 の `g_dxProj` / `g_dxView`（`Single` 16 個、D3DX の `D3DMATRIX` と同じ並び）に入る。

```
dx_SetProjection(angle, aspect, nearclip, backclip)
dx_SetCamera(pEye, pAt, pUp)
dx_SetCullMode(CullMode)
```

- `angle` は視野角（ラジアン）。`aspect` はビュー空間の幅/高さ。`D3DX_PI` は `MathPi()` と同じ値
- 射影は `D3DXMatrixPerspectiveFovLH`、カメラは `D3DXMatrixLookAtLH`
- ポインタが 0 の `dx_SetCamera` は行列を変えない
- `dx_SetCullMode` は `D3DCULL_NONE` / `D3DCULL_CW` / `D3DCULL_CCW`。デバイスが無いときは何もしない。前面は時計回り（`D3DCULL_CCW` が背面カリング）
- シェーダの定数バッファへは `VarPtr(g_dxProj[0])` / `VarPtr(g_dxView[0])` を渡す

### 7.6.1 2D の画像（`CImage2D`）

`Include\d3d11\dx_image2d.sbp`。`dx_graphics.sbp` が取り込む（D3D11 のオブジェクトを作るところは `dx_img2d_res.sbp`、BMP の読み込みは `dx_img2d_bmp.sbp`）。AB 4.20 の `CImage2D` と同じ書き方で使える。

```
Dim img As CImage2D
img.SetTexture("chara.bmp", D3DCOLOR_XRGB(255, 0, 255))   ' 成功で 1。第 2 引数と同じ色の画素は透明（0 なら透明色なし）
img.SetColor(D3DCOLOR_ARGB(128, 255, 255, 255))          ' 画像の色に掛ける色。不透明度 128 で半透明
img.Draw(x, y, width, height)                            ' 画像全体を (x, y) から width × height に描く
img.DrawStretch(x, y, width, height, ImageX, ImageY, ImageWidth, ImageHeight)   ' 画像の一部を描く
```

- 座標は画面のピクセル（左上が 0, 0）。`dx_BeginScene` と `dx_Present` の間で呼ぶ
- 画像は BMP だけ（AB 4.20 も BMP 以外は `SetTexture` が 0）。読めないと 0 を返し、テクスチャのない `CImage2D` は `SetColor` の色の四角形になる
- 色は `D3DCOLOR_XRGB` と同じく赤が下位バイト（本物の D3D9 は青が下位バイト）。`D3DCOLOR_ARGB(a, r, g, b)` / `D3DCOLOR_RGBA(r, g, b, a)` もある
- 拡大は点で拾う（D3D9 の既定と同じでぼかさない）。描くあいだは半透明合成（`SRCALPHA` / `INVSRCALPHA`）にし、描き終えたら戻す
- テクスチャは画像の大きさのまま作る（2 のべき乗に引き伸ばさない）。`DrawStretch` は AB 4.20 のように画像の座標に 0.5 を足さないが、出る画素は同じ
- 共通のシェーダーなどは初めて描くときに作り、`dx_Quit` が解放する

### 7.6.2 3D（`CRectPolygon` / `CMeshModel` / 光源）

`Include\d3d11\dx_mesh.sbp`（X ファイルの読み込みは `dx_xfile.sbp`）。`dx_graphics.sbp` が取り込む。AB 4.20 と同じ書き方で使える。

```
pRect = New CRectPolygon
pRect->SetVertices(v)                         ' D3DVECTOR 4 つ（左上・右上・左下・右下）
pRect->SetTexture("a.bmp", 0)                 ' 成功で 1。第 2 引数と同じ色は透明
pRect->SetColor(D3DCOLOR_XRGB(255, 255, 255))
pModel = New CMeshModel("model.x")            ' 読めなければメッセージを出し、Draw は何も描かない
pModel->Draw(VarPtr(pos), VarPtr(dir))        ' dir は X・Y・Z 軸まわりの回転（ラジアン）。RenderProc の中で
dx_SetDefaultLight()                          ' AB 4.20 と同じ 3 つのライト（緑の点光源・赤のスポット・平行光源）
dx_SetLightOff() / dx_SetLightOn()
dx_SetLight(Index, VarPtr(light))             ' D3DLIGHT9（Type_ / Diffuse / Specular / Ambient / Position / Direction / Range / Falloff / Attenuation0～2 / Theta / Phi）。Index は 0～7
dx_LightEnable(Index, TRUE)
dx_SetAmbient(D3DCOLOR_XRGB(64, 64, 64))      ' D3DRS_AMBIENT
dx_SetSpecularEnable(TRUE)                    ' D3DRS_SPECULARENABLE
```

- ワールド行列は AB 4.20 と同じく Z 軸回転 × X 軸回転 × Y 軸回転 × 平行移動。ビューと射影は描いたときの `g_dxView` / `g_dxProj`（7.6）
- 光の計算は D3D9 の固定機能と同じ式（放射色 + 環境光 + 拡散光 × 法線・光の向き、鏡面反射は Blinn）を画素ごとにする。点光源・スポットは範囲と減衰（Attenuation0～2）、スポットは Theta / Phi / Falloff も見る
- ライトは最初からオン（D3D9 と同じ）。オフなら頂点の色 × テクスチャ
- `CMeshModel` のマテリアルは X ファイルの Material（Ambient は Diffuse と同じにする。AB 4.20 と同じ）。`GetNumMaterials` / `GetMaterial` / `SetMaterial` で読み書きできる（actba64 で足したもの）
- `CRectPolygon` にライトを当てると、頂点の色を拡散色・環境光の色にし、面の法線で両面を照らす（D3D9 は法線がないので環境光だけ）。描くあいだは半透明合成
- テクスチャは BMP だけ。線形補間で、繰り返し（WRAP）で拾う。不透明度 0 の画素は深度も書かない
- X ファイルはテキスト形式（`xof 0303txt`）だけ。Frame（入れ子）と FrameTransformMatrix、Mesh（いくつでも）、MeshNormals、MeshTextureCoords、MeshVertexColors、MeshMaterialList、Material（Mesh の中のものと、名前で `{ 名前 }` と指すもの）、TextureFilename を読む。面は三角形に分ける。法線がなければ面の法線。バイナリ・圧縮形式、アニメーション、スキンは読まない（スキンなどは読み飛ばす）
- `dx_Init` は深度バッファ（24 ビット）を作り、`dx_Clear` が消す。`CImage2D` と `dx_DrawText` は深度を見ずに上へ描く

### 7.6.3 音（`CAudio` / `CAudio3D` / `CListener`）

`Include\d3d11\dx_sound.sbp`（計算の部分は `dx_sound_dsp.sbp`）。Windows に入っている XAudio2 2.9（`xaudio2_9.dll`）で鳴らす。D3D11 は使わないので、`dx_Init` をしないプログラムでも使える。

```
p = New CAudio
p->Load("a.wav")                              ' WAVE（PCM 8 / 16 ビット、モノラル / ステレオ）か MIDI。成功で 1
p->SetRepeats(DMUS_SEG_REPEAT_INFINITE)       ' 0 で 1 回。次の Play から効く
p->SetEffect(EFFECT_STANDARD_ECHO)            ' EFFECT_FLAGS（NO_EFFECT で外す）
p->SetSecondary()                             ' 既定はプライマリ（Play するとほかのプライマリを止める）
p->Play() / p->Stop() / p->IsPlaying() / p->GetLength()
p->GetFrequency(VarPtr(hz)) / p->SetFrequency(hz)   ' 0 で元に戻す。元の 1/1000 ～ 8 倍
p->SetVolume(-600)                            ' 1/100 dB（actba64 で足したもの）
p3 = New CAudio3D                             ' SetPosition / SetVelocity / SetMinDistance / SetMaxDistance
pL = New CListener                            ' SetPosition / SetVelocity / SetOrientation(前, 上) / CommitSettings
```

- `dx_InitDMusic` / `dx_QuitDMusic` は XAudio2 を作る・閉じる（`CAudio` が要るときに自動で作る）
- エフェクトは `Load` した音にその場で計算してかけた音を鳴らす（DirectSound の DMO はないため）。鳴らしている途中で `SetEffect` を呼ぶと、はじめから鳴らし直す。エコーとリバーブは後ろが長くなり、繰り返すのは元の長さの部分。`CAudio3D` の `SetEffect` は 0（AB 4.20 と同じ）
- 3D の `Set～` は `CListener::CommitSettings` で効く（`DS3D_DEFERRED` と同じ）。音量は「最短距離 ÷ 距離」（最短距離 0 以下は 1 メートル）で、最長距離より遠くではそれ以上小さくならない。左右はリスナーの右向き（上 × 前）と音源の向きから等パワーで振り分け、周波数はドップラー効果（音速 343 m/s）を掛ける。前後・上下の聞き分けとコーンはない（`SetConeAngles` などは 1 を返すだけ）
- MIDI は MCI（sequencer）で鳴らし、`Load` / `Play` / `Stop` / `IsPlaying` だけ使える
- 音源は 64 まで。オブジェクトは表の番号だけを持つ（`New` したオブジェクトの `String` が GC の根にならない件を避けるため）

### 7.6.4 入力（`CInputKeyboard` / `CInputMouse`）

`Include\d3d11\dx_dinput.sbp`。DirectInput 8 を使わず、`GetAsyncKeyState` / `GetCursorPos` で同じ形の値を作る。

```
Dim KeyState[255] As Byte
pInKey = New CInputKeyboard
pInKey->GetState(KeyState)                    ' 押されているキーは &H80。窓が前にないときは全部 0 で 0 を返す
If KeyState[DIK_UP] And &H80 Then ...
pMouse->GetState(VarPtr(ms))                  ' DIMOUSESTATE の lX / lY（カーソルが動いた量）と rgbButtons
```

- `DIK_*` は dinput.h と同じ値（キーの場所＝スキャン コード）。`dx_DikToVk(dik)` が仮想キーを返す。記号のキーは今のキーボード配列で同じ場所の仮想キー
- テンキーの数字は NumLock がオンのときだけ。テンキーの Enter は `DIK_RETURN` とも同時に立つ。マウスのホイール（`lZ`）はいつも 0
- `dx_InitDInput` / `dx_QuitDInput` は何もしない（AB 4.20 の形に合わせたもの）

### 7.7 条件付きコンパイル

```
#define USE_FOO
#ifdef USE_FOO
    Print "on"
#else
    Print "off"
#endif

#ifndef _WIN64
#endif
```

- `#define 名前` はその名前を定義する（置換テキストは持たない）。無効な分岐の中では定義しない
- `#ifdef` / `#ifndef` / `#else` / `#endif`。ネストできる（深さ 32）。`.abp` 単体、`.pj` の各ソース、`#include` のどれでも有効。指令行と無効な行は空行として残り、行番号はソースと一致する
- 名前の比較は大小文字を無視する
- 自動定義は **`_AB_VER4`** と **`_ACTBA64`**。64bit のときだけ **`_WIN64`**。**`_INT64`**（Int64 / QWord を 64bit として読むコンパイラ）は `-actba32` でも定義する。**`_DEBUG` は自動定義しない**。`-debug` を付けたときだけ定義する（AB4 のデバッグ実行で `#IFDEF _DEBUG` の部分が入るのに合わせるため。`-debug` はデバッグ情報 `.abdbg` も書く。[debugger.md](./debugger.md)）。**`_BOUNDS`** は `-bounds` を付けたときだけ定義する。**`_PAB2`** は `-pAB2` を付けたときだけ定義する。**`_SJIS`** は `-sjis` を付けたときだけ定義する（内部の文字列が Shift_JIS、無印の API が A 版。[unicode-api.md](./unicode-api.md#sjis)）

---

### 7.8 フォーム（`Forms.sbp`）

`#include <Forms.sbp>`（[`src/Include/Forms.sbp`](../src/Include/Forms.sbp)）で、窓を Class として書ける。中身はクラスごとに [`src/Include/Forms/`](../src/Include/Forms/) の下のファイル（`Control.sbp` / `Button.sbp` / … / `Form.sbp` / `Application.sbp`）にあり、`Forms.sbp` がすべてを `#include` する。サンプルは [`src/actba64/samples/forms/`](../src/actba64/samples/forms/)。

```
#include <Forms.sbp>

Class Form1
    Inherits Form
Private
    Override Sub InitializeComponent()
        Left = 673
        Top = 320
        Width = 320
        Height = 240
        Caption = "Form1"
    End Sub
End Class

Dim mainForm As Form1
Application.Initialize()
Application.Run(mainForm)
```

| 名前 | 意味 |
|---|---|
| `Form` | `Left` / `Top` / `Width` / `Height`（既定 `CW_USEDEFAULT`）、`Caption`、`Handle`（窓ができてから）。最初の `Show()`（`Application.Run` の中）が `InitializeComponent()` を呼ぶ |
| `Virtual Sub InitializeComponent()` | 子が `Override` して位置・大きさ・見出し・部品を入れる。ctor ではなく最初の `Show()` で 1 度だけ呼ばれる（メンバの部品の ctor が先に済むように） |
| `InitComponents()` | まだなら `InitializeComponent()` を呼ぶ。窓を出す前に値を読みたいとき |
| `Virtual Function WndProc(msg, wParam, lParam) As LRESULT` | 窓のメッセージ。子が `Override` し、扱わないものは `Super.WndProc(msg, wParam, lParam)` へ。既定は `WM_DESTROY` で `PostQuitMessage(0)` し、`DefWindowProc` を返す |
| `Show()` | 窓が無ければ作って表示する |
| `SetCaption(s)`（Form） | 見出しを変える。窓がもうあれば窓の見出しも変える。先に `InitComponents()` を呼ぶので、`Show` の前に呼んでも `InitializeComponent` に上書きされない |
| `Close()` | `WM_CLOSE` を窓へ送る（既定の `WndProc` が窓を壊す）。`Class` の中では `This.Close()` と書く（裸の `Close` はファイルの `Close` 文になる） |
| `AddControl(c)` | 部品（`Control` の子。`Button` / `Label` / `PictureBox` / `Panel` / `CheckBox` / `RadioButton` / `EditBox` / `GroupBox`）を載せる。`InitializeComponent` で呼ぶと、窓ができたとき（`WM_CREATE` が `WndProc` に届く前）に子窓が作られる。窓がもうあれば、すぐ作る |
| `Button` | `Left` / `Top` / `Width` / `Height` / `Caption` / `Handle`。押されると、フォームの `WndProc` に `WM_COMMAND`（`HIWORD(wParam) = BN_CLICKED`、`lParam` = ボタンの `Handle`）が届く。文字は `DEFAULT_GUI_FONT` |
| `Label` | 文字だけの部品（`STATIC`）。メンバーは `Button` と同じ。押しても何も届かない |
| `SetCaption(s)` | 部品の `Caption` を `s` にし、窓がもうあれば窓の文字も変える。窓ができたあとで `Caption` に入れるだけでは窓は変わらない（プロパティが無いため） |
| `Enabled` / `SetEnabled(b)` | 部品が使えるか。初めは `TRUE`（`Control` の ctor）。`InitializeComponent` で `Enabled = FALSE` と書けば使えない子窓で作る。窓ができたあとは `SetEnabled(b)`（`EnableWindow`） |
| `SetBounds(x, y, w, h)` | 部品の位置と大きさを変える。窓がもうあれば `MoveWindow` で窓も動かす |
| `Panel` | 板（`STATIC`、縁がへこみ `Caption` を真ん中に出す。Lazarus の `TPanel`）。メンバーは `Button` と同じ。中に部品を載せることはまだできない |
| `CheckBox` | チェックボックス（`BUTTON` の `BS_AUTOCHECKBOX`。Lazarus の `TCheckBox`）。メンバーは `Button` と同じに `Checked`（窓ができる前の初めの値）。押すと印が切り替わり、`Button` と同じ `WM_COMMAND`（`BN_CLICKED`）が届く |
| `GetChecked()` / `SetChecked(b)` | 印が付いているか（`TRUE` / `FALSE`）と、印を付ける・外す。窓ができたあとはこちらを使う（押して変わった印は `Checked` に入らない）。-linux ではまだ子窓が無いので `Checked` を読み書きするだけ |
| `RadioButton` | ラジオボタン（`BUTTON` の `BS_AUTORADIOBUTTON`。Lazarus の `TRadioButton`）。メンバーは `CheckBox` と同じ（`Checked` / `GetChecked()` / `SetChecked(b)`）。押すと印が付き、同じフォームのほかのラジオボタンの印が外れる（フォームのラジオボタンはすべて 1 つの組。組を分けることはまだできない）。`SetChecked(TRUE)` もほかの印を外す。-linux では `Checked` を読み書きするだけで、ほかの印は外さない |
| `EditBox` | 1 行の文字を打ち込む部品（`EDIT`。縁がへこみ、長い文字は横に流れる。Lazarus の `TEdit`）。初めの文字は `Caption`。文字が変わると、フォームの `WndProc` に `WM_COMMAND`（`HIWORD(wParam) = EN_CHANGE`、`lParam` = `Handle`）が届く |
| `GetText()` / `SetText(s)` | `EditBox` の今の文字（UTF-8）と、文字を変える（`SetCaption` と同じ）。打ち込んで変わった文字は `Caption` に入らないので、窓ができたあとは `GetText()` で読む。-linux では `Caption` を読み書きするだけ |
| `GroupBox` | 囲みの枠（`BUTTON` の `BS_GROUPBOX`。Lazarus の `TGroupBox`）。彫った線の枠と、左上に `Caption`。メンバーは `Label` と同じで、押しても何も届かない。中に部品を載せること・ラジオボタンの組を分けることはまだできない（枠の上に置いた部品もフォームに載る） |
| `PictureBox` | 絵を出す部品（`STATIC` の `SS_BITMAP`。Lazarus の `TImage`）。絵は左上に元の大きさで出る（`SS_BITMAP` の `STATIC` は絵の大きさに縮むので、`SetBounds` で広げても次の `SetBitmap` でまた絵の大きさになる） |
| `SetBitmap(hbmp)` | 絵を出す。`hbmp` の持ち主になり、前の絵は `DeleteObject` する（Lazarus の `Picture.Assign(Bitmap)` と `Bitmap.Free` を合わせたもの）。`0` で絵を消す。窓ができる前に渡せば、窓ができたときに出す。今の絵は `Bitmap` |
| `OpenFileDialog` | ファイルを開くダイアログ（`GetOpenFileName`）。窓を持たないので `AddControl` しない。`Filter`（`"説明\|*.pdf\|説明\|*.*"`、Lazarus と同じ `\|` 区切り）、`FileName`（UTF-8 のパス。初めの値はダイアログの初めのファイル名）、`Title` |
| `Execute(hOwner)` | ダイアログを出す。`hOwner` は持ち主の窓（フォームの中なら `Handle`）。選んだら `TRUE` で `FileName` に入る。やめたら `FALSE` |
| `ExtractFileName(path)` | パスからファイル名だけ（`\` / `/` / `:` のあと）。Lazarus の `ExtractFileName` |
| `Application.Initialize()` | 今は何もしない |
| `Application.Run(form)` | `form.Show()` のあと、窓が閉じるまでメッセージループを回す |

- 窓クラスは 1 つ（`ActBa64Form`）。`CreateWindowEx` の中の最初のメッセージで、作っている `Form` を窓（`GWL_USERDATA`）に結びつけ、以後は `Form` の `WndProc` を vtable で呼ぶ。`WM_CREATE` なども `Override` した `WndProc` に届く
- 窓は Unicode。`Caption` は UTF-8 のまま入れてよい
- 今は 1 つのフォームを前提にしている（どのフォームが閉じてもメッセージループが終わる）
- 部品のメンバー（`Button1 As Button`）は、それを使うメソッドより前に書く（後ろに書くと、そのメソッドから見えない）
- 部品は `NextControl` でつないで持つ（数の上限は無い）。`Control` を継承して `Override Sub CreateHandle(parent As HWND)` で子窓を作れば、自分の部品も載せられる
- **`-linux`** では X11 の窓になる（`libX11.so.6` を `Declare` で呼ぶので、ELF は動的リンク。X サーバーが要る。WSL なら WSLg）。同じソースがそのまま通る
  - `WndProc` に届くのは `WM_CREATE` / `WM_PAINT`（Expose）/ `WM_SIZE` / `WM_KEYDOWN`（英数字・Enter・Esc・BS・Tab・矢印は仮想キー、ほかは KeySym）/ `WM_CHAR` / `WM_LBUTTONDOWN` などのボタン / `WM_MOUSEMOVE` / `WM_CLOSE`（閉じるボタン）/ `WM_DESTROY`。マウスの `lParam` は `MAKELPARAM(x, y)`
  - 既定の `WndProc` は `WM_CLOSE` で窓を壊し（その前に `WM_DESTROY`）、`WM_DESTROY` でループを終わらせて `0` を返す（`DefWindowProc` / `PostQuitMessage` は無い）
  - 見出しは `_NET_WM_NAME`（UTF-8）にも入れる。位置と大きさは `XSizeHints` の `USPosition` / `USSize` で WM に渡す。背景は `&HF0F0F0`
  - 描画（GDI）はまだ無い。`Handle` は X の Window（`HWND` に入れている）
  - 部品は子窓を作らず、フォームが窓の画素バッファに描いて `XPutImage` で写す（`Forms\X11Draw.sbp`）。文字は `libfreetype.so.6` と OS のフォント（日本語の字のある P ゴシックを先に探し、無ければ DejaVu Sans などの欧文フォント。日本語のフォントが無いと日本語の字は出ない）。部品の `Handle` は窓ではない、部品ごとに違う 0 でない値（`WM_COMMAND` の `lParam` と比べられる）
  - `Button` / `CheckBox` / `RadioButton` は押して離すと親の `WndProc` に `WM_COMMAND`（`BN_CLICKED`）が届く。`CheckBox` は印が切り替わり、`RadioButton` はフォームのほかのラジオボタンの印を外す（印は `Checked` に入る）。押した部品はキーを受け、空白キーでも押せる（Tab で移るのはまだ無い。Windows 版も同じ）
  - `EditBox` は押すとキャレットが入り、英数字・記号・BackSpace・Delete・← →・Home・End が効く。文字が変わると `WM_COMMAND`（`EN_CHANGE`）。日本語の入力（IME）はまだ無い
  - 部品の上の左ボタンと、部品が受けているキーは部品へ行き、フォームの `WndProc` には届かない（使えない部品の上は届く。Windows 版と同じ）
  - `SetCaption` / `SetEnabled` / `SetBounds` は描き直す。`PictureBox` の絵はまだ描かない（`SetBitmap` は値を覚えるだけ）。`OpenFileDialog.Execute` はいつも `FALSE`
  - `MsgBox` / `MessageBox` は X の窓になる（`Forms\MsgBox.sbp`。`Forms.sbp` を使うプログラムだけ。使わなければ標準エラーへ 1 行）。閉じるまでほかのフォームの入力を止める。ボタンは `MB_OK` / `MB_OKCANCEL` / `MB_ABORTRETRYIGNORE` / `MB_YESNOCANCEL` / `MB_YESNO` / `MB_RETRYCANCEL`（文字は英語）、`MB_DEFBUTTON2` / `3` も効く。Enter は今のボタン、Esc と閉じるボタンは Cancel（`MB_OK` は OK。Cancel の無い組では効かない）、Tab・← → でボタンを移る。アイコン（`MB_ICON*`）はまだ出さない。X につながらなければ標準エラーへ書く

## 8. WinAPI / IAT

`api.idx` / `UnicodeApi.sbp` の `Declare`（およびソース側 Declare）で認識した API はインポートテーブル（IAT）に載る。  
`Lib` は **任意の DLL 名**（システム DLL に限らない。自作・C/C++ 製も可）。拡張子省略時は `.dll` を付与（`Lib "mydll"` → `mydll.dll`）。

解決は **起動時の IAT**（静的インポート）。`LoadLibrary` / `GetProcAddress` による実行時ロードは別途 API を `Declare` して自分で呼ぶ。

### 8.1 自作 DLL（C/C++）

```basic
Declare Function MyAdd Lib "mydll" Alias "MyAdd" (ByVal a As Long, ByVal b As Long) As Long
```

| 注意 | 内容 |
|---|---|
| 呼び出し規約 | 既定（64bit）は Microsoft x64、`-actba32` は stdcall。DLL 側も合わせる。`Declare Function 名前 cdecl Lib ...` と書くと、`-actba32` では呼んだ側が引数を片付ける（`wsprintf` のような可変個引数の関数。64bit では書いても同じ呼び方） |
| C++ 名前 | `extern "C"` でエクスポートするか、マングル名を `Alias` に書く |
| 配置 | 実行時に OS の DLL 検索パスで見つかること（通常は exe と同ディレクトリ） |
| 回帰 | `t_decl_any_lib.abp`（任意 Lib 登録）、`t_decl_lib_norm.abp`（拡張子正規化） |

### 8.2 共通でよく使うもの（kernel32）

`ExitProcess`, `GetCommandLineA`, `lstrlenA`, `lstrcpyA`, `lstrcatA`,  
`CreateFileA`, `ReadFile`, `WriteFile`, `CloseHandle`, `GetFileSize`, `SetFilePointer`,  
`GetFileAttributesA`, `GetProcessHeap`, `HeapAlloc`, `HeapFree`, `GetStdHandle`

### 8.3 `api.idx` に既にあるもの / ソースで足すもの

`GetModuleFileNameA`, `CreateProcessA`, `WaitForSingleObject`, `GetTickCount`,  
user32（`MessageBoxA` 等）、gdi32（`CreatePen` / `Ellipse` / `BitBlt` 等）、  
`PeekMessageA` / `MsgWaitForMultipleObjects` などは `api.idx` の Declare で解決する。

不足 API・自作 DLL はソース側で `Declare Lib`。未登録かつ未 `Declare` の呼び出しはコンパイルエラーです。

### 8.4 DLL を出力する

`.pj` の `#MODULETYPE=1` で PE DLL を出します。`#MODULETYPE=0` と省略時は EXE です。

```
Function Export SampleFuncName() As Long
    SampleFuncName = 123456
End Function

Sub Export Init()
End Sub
```

`Export` を付けた `Function` / `Sub` だけがエクスポートされます。名前はソースの綴りのまま、名前表はバイト順の昇順です。上限は 64 個です。戻り値のある `Function Export` は、通常の `Function` と同じく値を返します。

入口は名前が `DllMain` の手続きです（大小無視。無いと `error: DLL requires Function Export DllMain`）。先頭の `JMP` がそこへ飛ぶので、ローダーが渡した引数はそのまま届きます。64bit は `RCX` / `RDX` / `R8`、32bit は stdcall のスタックです。サンプルの形は次のとおりです。

```
Function Export DllMain(hinstDLL As HINSTANCE, fdwReason As DWord, lpvReserved As VoidPtr) As Long
    Select Case fdwReason
        Case DLL_PROCESS_ATTACH
            _System_StartupProgram()
            DllMain = 1
    End Select
End Function
```

`DLL_PROCESS_ATTACH`（1）/ `DLL_PROCESS_DETACH`（0）/ `DLL_THREAD_ATTACH`（2）/ `DLL_THREAD_DETACH`（3）は `WinConsts.sbp` にあります。`PROCESS_ATTACH` では 0 以外を返します。0 だとローダーは DLL をアンロードします。

`_System_StartupProgram` をソースが定義していなければ、コンパイラが合成します。中身は EXE の main と同じ GC 初期化とモジュール文で、`ExitProcess` は呼ばず戻ります。ソースに同名の手続きがあるときは、それを使います。

優先イメージベースは EXE（64bit `0x140000000`、32bit `0x400000`）と重ならないよう、64bit DLL は `0x180000000`、32bit（`-actba32`）は `0x10000000` です。

DLL には最後のセクションとして `.reloc` を付けます。32bit はコード中の絶対アドレス（ラベル、グローバル、文字列、IAT の `call dword ptr [abs]`）を HIGHLOW で記録します。64bit のコードは RIP 相対なので、ローダーが移動できるよう空の再配置表だけ出します。EXE には `.reloc` を付けません。`IMAGE_DLLCHARACTERISTICS_DYNAMIC_BASE` は立てないので、優先ベースが空いていればそのアドレスのままマップされます。塞がっているときはローダーが `.reloc` を適用して別のアドレスへ移します。

`src\actba64` からの例です。`-o` は `#OUTPUT_RELEASE` があるので省略できます。

```text
actba64 samples\dllcall\dllsample\dllsample.pj
actba64 samples\dllcall\dllcall\dllcall.pj
```

`dllsample.dll` は `dllcall.exe` と同じディレクトリに置きます（出力先はそれぞれの `.pj` フォルダです）。回帰は `test/t_dll_host.abp`（静的な `Declare Lib`。優先ベースが空いている経路）と `test/t_dll_reloc.abp`（優先ベースを予約してから `LoadLibraryA`）です。どちらも `' Prebuild:` で DLL を先に出します。

---

## 9. 32bit / 64bit ターゲット

同じ言語・同じパーサです。切替は CLI の `-actba32` のみ（Linux の ELF は `-linux`）。

| 観点 | 既定（64bit） | `-actba32` |
|---|---|---|
| 出力 | PE32+ / AMD64 | PE32 / i386 |
| ポインタ / `String` / `HANDLE` | 8 バイト | 4 バイト |
| `Long` | 4 | 4（LP64 ではない） |
| 呼び出し | Microsoft x64（RCX/RDX/R8/R9 + シャドウスペース。呼び出し直前は 16 バイト整列。右辺の API 呼び出しも同じ） | stdcall（`[esp+i*4]`、呼び出し後は callee が pop）。`cdecl` の `Declare` と手続きは呼んだ側が pop。関数ポインタの呼び出しは呼んだ後に `esp` を戻す |
| `Declare Lib` | ○ | ○ |
| DLL 優先ベース | `0x180000000` | `0x10000000` |
| DLL `.reloc` | 空の再配置表（コードは RIP 相対） | 絶対アドレスの HIGHLOW |
| `Double` 演算 | ○（SSE。`rax`） | ○（SSE2。値は `edx:eax`。配列要素・UDT フィールドも 8 バイト） |
| N88 `LINE`/`CIRCLE`/`PSET` 文 | ○ | ○ |
| `SizeOf`（ポインタを含む UDT） | ポインタ 8 バイト込み | ポインタ 4 バイト込み（期待サイズを 64bit 決め打ちしない） |

`#PLATFORM=32` は AB4.20 の stage0 ホスト用で、この切替とは無関係です。

---

## 10. 非対応（意図的）

- ActiveBasic 全互換、イベント駆動。`Class` は [§3.3](#33-class)（`Inherits` はフィールドと vtable。`Virtual` 呼び出しは vtable（COM と、中身のある `Virtual` / `Override`）。`Super` / `New` / `Delete` は対応）
- `Single` の四則演算は Double で計算して Single に戻す（`Print` は `StrS$` で有効 6 桁）。`Double` の演算・`Math.abp`・小数リテラル・N88 `CIRCLE` 角度、配列要素、UDT フィールド、`Print` の自動変換は IEEE Double（64bit と `-actba32`）
- ネスト手続き
- `#resource` の MENU / DIALOG（ICON / BITMAP / VERSIONINFO 文は隣の `rc.exe`。ファイル全体の RCDATA 埋め込みは対応）
- 高度な最適化

---

## 11. 最小例

```
#console

Dim s As String
Open "data.txt" For Input As 1
Input #1, s
Close 1
Print s
ExitProcess(0)
```

```
#console

Dim buf As String
Open "read.txt" As #1
Open "write.txt" As #2
Field #1, 10
Field #2, 10
Get #1, 1, buf
Put #2, 1, buf
Close
ExitProcess(0)
```

```
#console

Function Add(a As Long, b As Long) As Long
    Add = a + b
End Function

Dim x As Long
x = Add(3, 4)
ExitProcess(x)
```

```
#console

Type Point
    x As Long
    y As Long
End Type

Dim p As Point
p.x = 10
p.y = 20
ExitProcess(p.x + p.y)
```

```
#N88BASIC

Line(40, 40)-(180, 140), 7, B
Circle(320, 90), 50, 5
Sleep(300)
End
```

---

## 関連

- ドキュメント一覧: [index.md](./index.md)
- ビルド: [build.md](./build.md)
- ActiveBasic との相違: [different.md](./different.md)
- 未実装メモ: [todo.md](./todo.md)
- エディタ向け actba64 リファレンス: [src/projecteditor/help/actba64_ref.html](../src/projecteditor/help/actba64_ref.html)（ヘルプメニュー / F1）
- N88 図形サンプル: [src/actba64/samples/n88_shapes.abp](../src/actba64/samples/n88_shapes.abp)
- Math サンプル: [src/actba64/samples/math_test.abp](../src/actba64/samples/math_test.abp)
- 統合テスト: `src/actba64/test/`（`' Target: actba64`。`run_test2.ps1` / `-Actba32`）。GUI 系は既定 SKIP（`-IncludeGui`）。詳細は [build.md](./build.md)
- ユニットテスト: `src/unittest` と `src/dbgtest`（`.\check.ps1 unit`）
