# ActiveBasic との相違点

完全互換ではない。言語の共通核は [language.md](./language.md)、ビルドは [build.md](./build.md)。AB 4.20 と同じ挙動として残る既知の問題は [known.md](./known.md)。

**ActiveBasic 4.20 仕様の参照:** ローカル `docs/ActiveBasic4.20.md`（gitignore。BasicHelp 抽出。型・文法・Win32/DirectX API・`dx_*.sbp` 等）。  
実装が本書より進んでいるときは [language.md](./language.md) を優先する。

---

## 機能の対応状況（非対応・制限を含む）

実装の正本は [language.md](./language.md)。本書は結果や有無が AB とずれる点だけを書く。対応していて結果も同じものは言語仕様側に書く。

### DirectX 9（ActiveBasic 付属ライブラリ）

- **ActiveBasic 仕様:** DirectX 9.0。Include は `d3d9types.sbp`、`dx_graphics.sbp`、`dx_input.sbp`、`dx_music.sbp`。`dx_Init(hWnd, ...)` → `dx_BeginScene` / `dx_EndScene` / `dx_Present`、`dx_GetDevice` で `IDirect3DDevice9` 取得。クラス `CAudio` / `CImage2D` / `CMeshModel` / `CInputKeyboard` 等。
- **ActBa64:** DirectX 9 は非対応。D3D9 プロジェクトはそのままでは動かない（移し方は [migrate-ab4.md §3](./migrate-ab4.md#3-directx-9-のプロジェクト--dx_sbp-を差し替える)）。`Include\d3d11\` の D3D11 版に、`dx_Init` などの関数と、AB 4.20 と同じ書き方の `CImage2D` / `CRectPolygon` / `CMeshModel` / `CAudio` / `CAudio3D` / `CListener` / `CInputKeyboard` / `CInputMouse` がある（画像は BMP だけ、X ファイルはテキスト形式だけなどの制限は [language.md §7.6](./language.md#76-カメラと射影dx_camerasbp) から §7.6.4）。

### 制御・プリプロセス

| 項目 | ActiveBasic 仕様 (BasicHelp) | ActBa64 |
|---|---|---|
| `#ifdef` / `#ifndef` | 条件付きコンパイル（`_DEBUG`, `_WIN64`, `_AB_VER4` 等を自動定義） | 構文は [language.md §7.7](./language.md#77-条件付きコンパイル)。`.pj` の各ソースと `#include` にも適用する。自動定義は **`_WIN64`（64bit 時）、`_AB_VER4`、`_ACTBA64`**。`_DEBUG` は自動定義せず、`-debug` を付けたときだけ定義する（デバッグ情報 `.abdbg` も書く。[debugger.md](./debugger.md)）。`_SJIS` も `-sjis` を付けたときだけ。`_ACTBA64` は AB 4.20 には無い |
| `#include` の再取り込み | 同じパスを複数回 `#include` すると、都度展開される | **パス単位で一度だけ**（2 回目以降はスキップ。AB 4.20 の都度展開とは異なる） |
| `On Error` / `Resume` | AB 4.24 の BasicHelp の目次には無く、AB 4.24 の BasicCompiler でもコンパイルエラー | 非対応（AB 4.24 と同じ） |
| `#define` | `#ifdef` / `#ifndef` で調べるだけの名前を定義する（値は持てない） | 同じ。`#define N 5` の `N` を式で使うとエラー（AB 4.24 も同じ）。値の定数は `Const` |

### 言語機能

| 項目 | ActiveBasic 仕様 (BasicHelp) | ActBa64 |
|---|---|---|
| 省略できる引数 | `Function F(a)(ByRef e As Long)` の 2 つ目の括弧 | 対応。省いた引数は 0、`ByRef` は `VarPtr` が 0。1 つ目の括弧の引数が足りなければ、AB 4.24 と同じくエラー（N88-BASIC のソースと `-pAB2` では 0 を渡す） |
| 多すぎる引数 | 「パラメータ指定が間違っています」のエラー | 同じ。本体の無い `Virtual` と、`Type` のメンバ・仮引数・仮引数の無い関数ポインタの呼び出しは調べない（[language.md §3.2](./language.md#32-手続き)） |
| 文字列と数の取り違え | `String` と数の代入・`+`・比較・計算は「型が違います」のエラー | 同じ。ただし `HANDLE` / `LPARAM` などポインタ幅の値と `String` の代入・比較（`lp = s`、`s = lp`）と、`Declare` した関数の戻り値は通す。`Dim s = 64 As String` は、AB 4.24 では通るが ActBa64 ではエラー（[language.md §5](./language.md#5-式)） |
| Byte / Word で始まる式の代入 | 整数の変数へ入れると、いちばん左の項の型で切り詰める（`b = 200` で `d = b + 100` は 44）。`(b * 2) As DWord` も中を切り詰める（144） | 変数（`Function` の戻り値も）へ入れるときは同じ。`ByRef` の仮引数へ入れるときと、`(b * 2) As DWord` の中（144）も同じ。配列の要素・`Type` のメンバ・`Dim d = 式` へ入れるときは切り詰めない（AB 4.24 ではまだ確かめていない） |
| 名前の `&` | （BasicHelp に記載なし）AB 4.24 は `Const`・`Type`・`Type` のメンバの名前に `&` を書ける。`Const` の名前はほかの `Const` の式の中だけで使える | 同じ（[language.md §3.1](./language.md#31-const--dim)、[§2.2](./language.md#22-ユーザ定義型)）。`Type` とメンバの名前は `As T&X` / `SizeOf(T&X)` などで使える |
| 関数ポインタの引数型 | 引数型の一致検査 | `Dim` した変数と `Type` / `Class` のメンバの関数ポインタは実引数を仮引数の型へ変換する。型が合わないときのエラーは未。仮引数の関数ポインタは変換しない（[language.md §5.2.1](./language.md#521-関数ポインタ型)） |

### リソース

| 項目 | ActiveBasic 仕様 (BasicHelp) | ActBa64 |
|---|---|---|
| `rc` ファイル取り込み | リソース埋め込み | **部分対応**（`#resource "file"` → RCDATA 1。`.rc` の ICON / BITMAP / VERSIONINFO は隣の `rc.exe`。MENU / DIALOG は未） |

### GUI・対話・マルチメディア命令

| 項目 | ActiveBasic 仕様 (BasicHelp) | ActBa64 |
|---|---|---|
| `Cls` | Prompt 窓のクリア | コンソール全面クリア（Prompt 窓ではない。引数は受け取るが常にテキスト画面） |
| `Inkey$` | `Inkey$()` — 非同期 1 文字 | **`#n88basic` / `#prompt` のみ**（`n88key.abp`）。窓の `WM_KEYDOWN`。無ければ `""` |
| `Input$(Length)` | 同期、指定長読み取り | **`#n88basic` / `#prompt` のみ**。同じキーを `Length` 文字待つ |
| `Color` / `Locate`（Prompt 窓） | `basic\prompt.sbp` の Prompt 窓の文字色・カーソル位置 | `#console` には `Color` が無い（`API / 関数 'Color' が見つかりません`。AB 4.24 も `#console` ではエラー）。`Locate` は `#console` ではコンソールのカーソル、`#n88basic` / `#prompt` では N88 の画面 |
| `#console` と `#prompt` / `#n88basic` を両方書く | — | コンパイルエラー（`#console と #prompt は同時に定義できません`）。どちらか一方にする |
| `Debug` | プログラムを止めてブレーク ポイント ダイアログを出す（IDE のデバッガー） | デバッガー（`abdbg.exe`）の下で動いているときだけ止まる（`IsDebuggerPresent` を見て `DebugBreak`）。デバッガー無しで動かしたときと `-linux` では何もしない（[debugger.md](./debugger.md#debug-文)） |
| RAD / `#RESOURCE` | Project Editor・リソース | AB4 の `.wnd` の RAD は ProjectEditor と `ProjectCmd -regen` で使える（[projecteditor.md §7.1](./projecteditor.md#71-ab4-互換の-radusewindow1)）。`#resource` 埋め込みは部分対応。`.pj` の `#RESOURCE=` は読まない |

---

## 動作が異なるもの

BasicHelp どおりに書いても結果が一致しない、または別の経路で実現する項目。

| 項目 | ActiveBasic 仕様 (BasicHelp) | ActBa64 の動作 |
|---|---|---|
| `#strict` | 厳密型チェック。異なる基本型間代入・ポインタ不一致等を警告 | 変数代入に加え、`Long`→`Byte`（呼び出し結果を含む）と引数の `String`→`VoidPtr`・`VoidPtr`→`Long` を warning（`As` で抑制）。数値リテラルは対象外。`Include\default` は抑制 |
| `Single` / `Double` | IEEE 浮動小数点演算 | **`Single`** の `+` `-` `*` `/` と符号反転は Double で計算して Single に戻す（Single どうしの `/` は Single）。`Print` の Single は `StrS$`（有効 6 桁。`4/3` は `1.33333`）。`Double` の配列要素と UDT フィールドは `-actba32` でも 8 バイト転送。`Print` の Double は 64bit と `-actba32` で `StrD$`（ActiveBasic と同じ有効 15 桁で、`Sqr(5)` は `2.23606797749979`。10^15 以上と 10^-4 未満は `1.5E+20` / `1.5E-5` の形。無限大は `inf`）。指数のリテラル（`1.5e10`）も読む |
| `Class` | `Inherits`、`Virtual` / `Override`、`Super.Method`、`New`/`Delete`、アクセス制御 | `Inherits` は親フィールドを先頭に置く。`Virtual` 呼び出しは vtable。宣言だけの `Virtual` は COM、中身のある `Virtual` は先頭に隠しフィールド `__vptr` を置き、子は `Override` で差し替える（vtable は ctor より前に設定するので、基底の ctor からも子の `Override` が呼ばれる）。`Super` は親関数の直接呼び出し。基底 ctor/dtor は自動で呼ぶ（本体に `Super.Parent(...)` / `Super.~Parent()` があるときは呼ばない）。`New` / `Delete` は対応（ヒープ塊の先頭 24 バイトに要素の大きさ・Dtor・要素数。基底クラスのポインタで `Delete` しても実体の Dtor）。メソッドはマングル名 + 暗黙 `This`（次の行） |
| メソッドの `This` の渡し方 | （BasicHelp に記載なし）AB4.24 は `This` を **ECX** で渡す。宣言だけの `Virtual`（COM）の呼び出しは、ECX に加えて `This` をスタックの第1引数にも積む | `This` は**第1引数**（64bit は RCX、`-actba32` は stdcall の第1引数）。COM の呼び出しも第1引数に `This` を渡す。`-actba32` は AB4.24 に合わせ、宣言だけの `Virtual` の呼び出しでは ECX にも `This` を入れ、`AddressOf(obj->Method)` は `This` を ECX で受ける入口を返す。そのため AB4 で「COM インターフェースの vtable に `AddressOf(obj->Method)` を入れ、`Method` の先頭に `This` を受けるだけの捨て引数（`dummy As Long`）を置く」書き方は、`-actba32` では AB4 と同じに動く（`test/t_class_iface_ab4.abp`。引数の無いメソッドを呼ぶと AB4 は `This` 1 個分 esp がずれたままだが、ActBa64 は呼んだ側で戻す）。64bit では捨て引数を消す（残すと引数が 1 つずつずれる）。vtable やオブジェクトの先頭を `DWord` / `SetDWord` で扱うと 64bit ではアドレスが切れるので、`*VoidPtr` と `SizeOf(*Function)` を使う（`test/t_class_iface_impl.abp`）。宣言だけの `Virtual` を継承した Class の `__vptr` は NULL のままで、`GetDWord(obj)` の先の vtable を書き換える書き方は想定しない。中身のある `Virtual` と `Override` に書き換える（[migrate-ab4.md §1](./migrate-ab4.md#1-vtable-を自分で埋めるコード--virtual-と-override)） |
| `**T`（ポインタのポインタ） | 変数・仮引数・`Type` のメンバ・`TypeDef` に書ける。`q[i]` は `*T` として読み書きできるが、`q[i]->x` はエラー、`**Long` の `q[i][j]` は違う値になる | 同じ所に書けて、`q[i]->x`・`q[i]->M()`・`q[i][j]` も使える（ActBa64 だけ。[language.md](./language.md)） |
| 手続き・関数ポインタの `cdecl` | （AB4.24 は `Declare` だけ。`Function F cdecl(...)` と `*Function cdecl(...)` はコンパイルエラー） | `Function F cdecl(...)` / `Sub S cdecl(...)` / `*Function cdecl(...)` を書ける（ActBa64 だけ）。`-actba32` では cdecl の手続きは `ret` で戻り、呼んだ側が片付ける。関数ポインタの呼び出しは呼んだ後に `esp` を戻すので、引数の数が型と違うコールバックでもスタックはずれない（AB4.24 はずれる）。[language.md §3.2](./language.md#32-手続き)、[migrate-ab4.md §2](./migrate-ab4.md#2-引数の数が合わないコールバック--cdecl) |
| N88 `CIRCLE` … `F` | タイルストリングによる塗りつぶし | `F` 塗りつぶしのみ（タイル未対応） |
| 組込 vs Include | `Left$` / `Len` / `InStr` / `Hex$` 等は `basic\function.sbp` 等 | **`Len` / `Asc` / `Chr$` / … / `ELM` / ビットマクロ等は組込**。`InStr` / `Hex$` / `Val` は **`StrUtils.abp`（`default.idx` 自動挿入）**。`GetByte` 等は **`Memory.abp`（同上）** |
| 数学関数 | `Sin` / `Cos` / `Abs` / `Sqr` 等（浮動小数） | **`Math.abp` のマクローリン展開**。複雑な入れ子は一時変数経由が安全 |
| `Int64` / `QWord` / `Char` | 基本型として定義 | 64bit 出力と `-linux` では 64bit の整数。変数・仮引数・Type メンバ（配列のメンバも）・配列・戻り値（Function / メソッド / Declare / 関数ポインタ）が 8 バイトで、`*Int64` / `*QWord`（変数・仮引数・戻り値・Type メンバ・TypeDef）の要素も 8 バイト。算術・比較・`For`・`Select Case`・`Print` / `Str$`・`SizeOf` / `Len` も 64bit。Long は符号で、DWord と 4294967295 までの整数のリテラルは 0 で広げる。4294967295 を超える十進（`9223372036854775807` まで）と 9〜16 桁の `&H` は Int64 のリテラル。QWord は、両辺とも符号なし（QWord・DWord・非負のリテラル）の `\` `Mod` と比較が符号なし、`>>` は論理シフト、Double との変換は 2^63 以上も正しく（符号なしの規則は 64bit の式だけで、DWord どうしの 32bit の演算は従来どおり）。`Val` は Double を経るので 2^53 まで正確。**`-actba32`** も 64bit の整数で、値は `edx:eax` の組（変数・配列・`*Int64` / `*QWord`・Type のメンバ（配列のメンバも）・仮引数（Declare と関数ポインタも、8 バイトで積む）・ByRef・戻り値（Function / メソッド / Declare）・算術・比較・シフト・`For`・Double との変換・`Print` / `Str$`・リテラル）。整数のリテラルだけの `-x`・`+`・`-`・`*` は 64bit で畳むので、`-3000000000` は Int64 / Double のどちらへ入れても -3000000000（AB 4.24 は Int64 へは同じだが、Double へは `-3000000000` が 1294967296、`-2147483648` が 2147483648 になる）。`\` `Mod` は ntdll の `_alldiv` などを呼ぶ。`DWord` は Double への変換だけ符号なし（DWord の配列・ポインタ先・`Function As DWord` の戻り値は Long と同じ）。`TypeDef A = Int64` / `TypeDef A = QWord`（`A` の別名も）の `A` も 64bit。型の位置（`As` / `SizeOf(` の後ろ）の **`Char` は `Byte`**（変数名の `char` はそのまま） |
| DLL 再配置 | ロード時のベース再配置 | DLL は末尾に `.reloc` を出す。32bit は絶対アドレスの HIGHLOW。64bit は空の再配置表（コードは RIP 相対）。EXE は出さない。`DYNAMIC_BASE` は立てないので、優先ベースが空いていればそのまま、塞がっていればローダーが移動する |
| 例外の巻き戻し情報（`.pdata`） | （AB4 は 32bit のみ） | 64bit の Windows の exe / DLL は `.pdata` を出す（`PeUnwind.abp`）。手続きはどれも `push rbp; mov rbp, rsp; sub rsp, N` で始まるので、rbp をフレーム レジスタにした UNWIND_INFO 1 つを全部の関数で共有する。これで OS が例外を配るときや `RtlCaptureStackBackTrace` で呼び出し履歴をたどれ、NULL の参照などはデバッガー無しでも c0000005 で終わる（以前は新しい Windows で c0000409 の fail fast になることがあった。`test/t_unwind_null.abp` / `t_unwind_walk.abp`）。`-actba32`（ebp の鎖）と `-linux` は出さない |
| `Function` の `As` 省略 | 戻り値の型を省くと既定の型（Double） | 戻り値は **Double**。戻り値に代入しなければ 0。型を推定できないので `cannot infer the type of Function 'f'; treated as Double` の警告を出す（コンパイルは続ける）。クラスのメソッドで `As` を省いた `Function` は従来どおり Long |
| `Const` の再定義 | 同じ名前の定数は一度だけ定義する | **同じ名前・同じ値（数値・Double・文字列とも）の再定義はエラーにしない**。標準ヘッダ（`default.idx`）が定義する `MB_OK` などを、ユーザのソースでも同じ値で定義していることがあるため。**値が違えば、後ろの定義の行で `Const 'a' is already defined with a different value` のエラー**。組込みの `TRUE` / `FALSE` は対象外（ソースで定義し直しても、組込みの値のまま） |
| ソース拡張子 | `.sbp` 推奨 | **メインのコードは `.abp`**（Active Basic Program。`.pj` で結合）、`#include` で読むファイルは `.sbp`（Sub Basic Program） |
| 呼ばれない手続き | 呼ばれない Function / Sub はコンパイルしない | 構文エラーのある最上位の Function / Sub は、名前がほかから参照されていなければエラーにせず読み飛ばす（参照されていれば元のエラー）。**構文は通るがコード生成で失敗した手続き・メソッド（未定義の名前など）も、本体（main）と Export からたどれなければエラーにせず、空の本体で出す**。たどれれば元のエラー |
| 名前の大文字小文字 | 変数・メンバー・関数・`Const`・`Declare`・`TypeDef`・`#define` の名前は区別する。命令と基本型、`Type` / `Class` の名前は区別しない | **AB 4.24 と同じ**。区別しない名前は、命令（`Print` / `If` / `Dim` など）、`Len` / `VarPtr` / `SizeOf` / `AddressOf` / `Fix` / `GetByte` などの `Get〇〇` と `Set〇〇` / `MsgBox` / `Randomize` / `Locate`、基本型、`Type` / `Class`（綴りどおりのものがあれば、そちらが先）。`Abs` / `Left$` / `Asc` / `malloc` / `FillMemory` / `LOWORD` / `RGB` などのライブラリの名前は綴りどおり。`HWND` / `WPARAM` / `VoidPtr` などは ActBa64 では基本型の扱いなので、`hwnd` でも通る（AB 4.24 はエラー）。**N88-BASIC のソース（`-pN88`・`#N88BASIC`・行番号付き）と `-pAB2` は、今までどおり区別しない** |
| `AndAlso` / `OrElse` | 無い（条件が両方とも要るときは `If` を入れ子にする） | 左だけで決まれば右を計算しない `And` / `Or`。AB4 でもビルドするソースでは使わない |
| 二重定義 | 同じ綴りの変数・メンバー・`Type` / `Class`・`Sub` / `Function`・`Declare`・`Const` はエラー。手続きの中の `Dim` は、`If` やループの中でも手続き全体で 1 つ | 同じくエラー（`already defined`）。違いは 3 つ。値が同じ `Const` は許す（上の「`Const` の再定義」）。**標準ヘッダー（`Include`）にある `Type` / `Declare` をユーザーのソースで書き直すのは許す**（AB 4.24 のヘッダーに無いものを補ったソースを通すため。`Type` は書き直したほうの形になる）。同じ名前の仮引数を 2 つ書くとエラー（AB 4.24 は通す）。同じ綴りの `TypeDef` の重ね書きは、AB 4.24 と同じく通す。`_System_hConsoleOut` は `#console` が無いソースでも使えるが、そのソースが自分で `Dim` したら（最上位の文）、AB 4.24 と同じくその変数になる。`#console` があれば二重定義のエラー |
| オーバーロード | 引数の数・型の違う同名の Function / Sub / メソッド / コンストラクタ | 2 つ目からの定義を内部で `name#2` … にし、呼び出しの引数の数と種類（整数・実数・ポインタ・構造体・文字列）で選ぶ。引数まで同じ定義は `already defined` |
| 前方参照の型 | 後ろで定義する型を使える | `TypeDef` / `Enum` も先に名前と大きさを登録する。基本型の別名（`TypeDef A = DWord` など）は、型の位置（`As` / `As *` / `SizeOf(` の後ろ）で元の型名に置き換えて読む。値で持つフィールドの型が後ろで定義される `Type` / `Class` は、字句の並びでその型の後ろへ移してから読む |
| `Len` | 文字列はバイト数（Shift_JIS なので `"日本語"` は 6）、それ以外は変数・式のバイト数 | `String` と文字列の式・関数の戻り値は文字列の長さ。ポインターの変数・メンバーは `*Byte` も大きさで、AB 4.24 の 4 に対し 64bit では 8（`-actba32` は 4。指す文字列の長さは `lstrlen(p)`）。`p[i]` は指す先の要素、`z[i]`（`z` は `String`）は 1。配列の名前は `String` やポインターの配列も全体のバイト数で、メンバーの配列の名前だけは 0。これらは AB 4.24 と同じ（[language.md](./language.md)）。Byte 配列は AB 4.24 と同じく配列のバイト数（`Dim b[16] As Byte` の `Len(b)` は 17。中の文字列の長さは `lstrlen(b)`）。数値のスカラー変数・数値のメンバ・数値の配列・数値リテラル・数値の式はバイト数（`Integer` / `Word` は 2）（`Len(len)` = 配列全体、`Len(0)` = 4）。`len` のように組み込み関数と同じ名前の変数も、`(` が続かなければ変数。文字列はどちらもバイト数で、既定の UTF-8 では `"日本語"` は 9、`-sjis` を付ければ AB 4.24 と同じ 6。`Left$` / `Mid$` / `InStr` もバイト単位 |
| Win32 API | `api_*.sbp` に `Declare` 定義が同梱 | **`default.idx` + `api.idx` + `UnicodeApi.sbp` 自動挿入**。任意 `Declare Lib "dll"`（自作 DLL 含む）可。未登録呼び出しはエラー |
| DirectX | DirectX 9 + `dx_*.sbp` | **DirectX 11**（[改良点](#directx-11)）。高レベルの `dx_*` は `Include\d3d11\` |
| 64bit | ver 4.20 はバグで実質困難 | **64bit PE32+ を正式サポート**（ポインタ・`String`・`HANDLE` = 8、`Long` = 4） |
| コンパイル | GUI IDE が主 | **CLI** `actba64 src -o out.exe` |

---

## 文字列の内部表現

ActiveBasic は Shift-JIS で Actba64 は UTF-8 という大きな違いがあります。

プログラミングの文字コードの違いというのは2つの側面を持っています。プログラムのソースのコードと実行時の文字列の内部構造としてどのエンコードを使っているかの２つです。

ActiveBasicは内部の文字列バイトは Shift-JIS（CP932）です。
ソースはUTF-8、Shift-JIS両方対応しています。当時はShift-JISで書くことを想定されています。

ActBa64 の文字列バイトは UTF-8 です。コンパイラーに `-sjis` を付けると、ActiveBasic と同じ Shift-JIS（CP932）になり、API も A 版を呼びます（[unicode-api.md](./unicode-api.md#sjis)）。以下は `-sjis` を付けないときの説明です。
ソースはUTF-8、Shift-JIS両方対応しています。
今後はUTF-8で書くことを推奨します。

### ソースコードについて
 ソースが妥当な UTF-8（先頭の BOM は読み飛ばす）ならそのまま保持します。
 それ以外は Shift-JIS(CP932) として解釈し、UTF-8 に変換してからコンパイルします。

### Print文
 文字化けがおこらないように工夫してあります。
 コンソールの出力コードページが Shift-JIS(CP932) のとき 
 内部の文字列はUTF8ですがCP932に変換して出力します。
 パイプとファイルへは UTF-8 のままです。

### API
 SetWindowTextAなどの最後のAがつくAPIはShft-JISで出力することを想定していて、そのままですとActba64では文字化けが起こります。
 そこでSetWindowTextがラッパーとなり関数内でUTF-8をUTF-16に変換しSetWindowTextWを呼び出します。
 Actba64上、内部でShift-JISは使われていません。
 ユーザー側のプログラムで・・・AがついているAPIを直接Declareしていた場合は残念ながら文字化けが発生しますので修正が必要になります。

API 別の詳細（変換する API・戻り値の決まり・まだ A 版のままのもの）は [文字コードと API](./unicode-api.md) にまとめています。

## 改良点

### コマンドラインからのコンパイラ実行

- **CLI ベースのコンパイル**
  - ActiveBasic が主に GUI ベースであるのに対し、本処理系ではコンパイラをコマンドラインから直接実行できる。
  - AI ツール・スクリプト・CI からの自動ビルド・テストが容易。

### 64bit 対応

- **64bit を正式サポート**
  - ActiveBasic ver 4.20 には 64bit 対応機能が存在するものの、バグにより実質的にコンパイル・実行が困難。
  - ActiveBasic ver 5 は RC のまま開発停止。
  - 本処理系は 64bit 環境を前提とした設計。

### DirectX 11

- **DirectX 9 の代わりに DirectX 11 を採用**
  - `Class` vtable から COM（`ID3D11Device` 等）を呼び出せる。
  - サンプル: [`src/actba64/samples/dxsample/`](../src/actba64/samples/dxsample/)（共通ヘッダ [`src/Include/d3d11/d3d11.sbp`](../src/Include/d3d11/d3d11.sbp)、各サンプルの `dx_d3d11.sbp` に `dx_Init` / `dx_Render` / `dx_Quit`）。
  - 行列変換（移動・回転・拡大縮小）+ キーボード操作: [`src/actba64/samples/dxxform/`](../src/actba64/samples/dxxform/)。
  - 6面立方体 + 行列変換: [`src/actba64/samples/dxcube2/`](../src/actba64/samples/dxcube2/)。
  - BasicHelp の DirectX 章の利用パターン（初期化 → メッセージループ内描画 → 終了）を D3D11 上で再現していく。
  - `dx_SetProjection` / `dx_SetCamera` は [`dx_camera.sbp`](../src/Include/d3d11/dx_camera.sbp)。ビューと射影は `g_dxView` / `g_dxProj`（デバイスの `SetTransform` はない）。`dx_SetCullMode` は [`dx_graphics.sbp`](../src/Include/d3d11/dx_graphics.sbp) がラスタライザステートへ渡す。
  - シェーダー・入力レイアウト・バッファの作成は [`dx_shader.sbp`](../src/Include/d3d11/dx_shader.sbp)（`dx_graphics.sbp` が取り込む）。`dx_CreateShaders(hlsl, pVS, pPS, pVSBlob)` は入口 `VS` / `PS`（`vs_4_0` / `ps_4_0`）をコンパイルして両シェーダーを作る。`dx_PosColorHlsl$()` は位置 float3 + 色 float4（28 バイト）の頂点のシェーダーで、`dx_CreatePosColorLayout(pVSBlob, pLayout)` がその入力レイアウトを作る（`pVSBlob` はここで Release する）。`dx_CreateBuffer(byteWidth, bindFlags, pData, pBuf)` は `D3D11_USAGE_DEFAULT` のバッファ。どれも成功で 1 を返し、失敗は `dx_FailStep` が手順の名前と HRESULT を出す。`dx_ReleaseCom(p)` は 0 でなければ Release して 0 にする。
  - AB 4.20 の `CImage2D` は [`dx_image2d.sbp`](../src/Include/d3d11/dx_image2d.sbp)（`dx_graphics.sbp` が取り込む）。`SetTexture`・`SetColor`・`Draw`・`DrawStretch` は AB 4.20 と同じ書き方。画像は BMP だけ（[language.md §7.6.1](./language.md#761-2d-の画像cimage2d)）。
  - AB 4.20 の `CRectPolygon` / `CMeshModel`（X ファイルはテキスト形式だけ）/ `dx_SetDefaultLight` などの光源は [`dx_mesh.sbp`](../src/Include/d3d11/dx_mesh.sbp)（[language.md §7.6.2](./language.md#762-3dcrectpolygon--cmeshmodel--光源)）。
  - DirectMusic の `CAudio` / `CAudio3D` / `CListener` は XAudio2 2.9 で鳴らす [`dx_sound.sbp`](../src/Include/d3d11/dx_sound.sbp)。MIDI は再生・停止だけ（[language.md §7.6.3](./language.md#763-音caudio--caudio3d--clistener)）。
  - DirectInput の `CInputKeyboard` / `CInputMouse` は `GetAsyncKeyState` で読む [`dx_dinput.sbp`](../src/Include/d3d11/dx_dinput.sbp)（[language.md §7.6.4](./language.md#764-入力cinputkeyboard--cinputmouse)）。

---

## 今後対応していくもの（現時点では未対応）

メモ・チェックリスト。実装状況は [language.md](./language.md) を優先する。

### 言語・構文

| 項目 | ActiveBasic 仕様 (BasicHelp) | メモ |
|---|---|---|
| 関数ポインタの厳密シグネチャ照合 | 引数型の一致検査 | `*Function` / 間接 call と、`Dim` した変数・`Type` / `Class` のメンバの実引数の変換は済。型の不一致のエラーは未 |

### ファイル I/O

| 項目 | ActiveBasic 仕様 (BasicHelp) | メモ |
|---|---|---|
| `rc` / `#resource` | リソースファイル取り込み | ファイル→RCDATA(1) は済。ICON / BITMAP / VERSIONINFO は隣の `rc.exe`。MENU / DIALOG は未 |

### GUI・Win32・マルチメディア

| 項目 | ActiveBasic 仕様 (BasicHelp) | メモ |
|---|---|---|
| DirectX 9 Include | `Include\directx9\`（`d3d9` / `d3dx9*` / `dinput` / `dsound` / `dmusic*`） | DirectX 9 のヘッダーそのものは移植しない。`dx_graphics` / `dx_input` / `dx_music` に当たる部品は `Include\d3d11\` にある（[改良点](#directx-11)）。バイナリの X ファイル・JPEG / PNG のテクスチャ・アニメーションなどは未（[todo.md](./todo.md)） |
| RAD | Project Editor | AB4 の `.wnd` の編集とコードの生成、`Forms.sbp` のフォームデザイナは済。残りは [todo.md](./todo.md#p2--projecteditor-の-rad) |
| Prompt 窓 | `basic\prompt.sbp`（`PromptProc` / `DrawPromptBuffer`） | `#prompt`（`#n88basic` の別名）の N88 画面が受け持つ（`Color` / `Locate` / `Cls` / `Inkey$` / `Input$`）。`prompt.sbp` そのものは移植しない。`#console` では `Print` / `Input` はコンソールで、`Inkey$` / `Input$` は無い（AB 4.24 も同じ） |
| N88 画面のスクロール | 一番下の行を越えると文字だけが上がり、図形は動かない | 文字も図形も一緒に上がる（同じ面に描いているため） |
| デバッガランタイム | `system\debug.sbp` の `_DebugSys_*` | IDE デバッガ用。移植しない（ActBa64 のデバッガーは別プロセスの `abdbg.exe` と `.abdbg` を使う。[debugger.md](./debugger.md)） |

