# ビルド手順

ActBa64 は **1 本のコンパイラ** `actba64.exe` です。Lexer → Parser → AST → IR まで共通で、機械語と PE だけ分岐します。既定は PE32+ / AMD64、`-actba32` で PE32 / i386 を出します（中間 `.asm` / `.obj` は出さない）。

ブートストラップ:

1. **stage0** — 人が ActiveBasic 4.20 で `actba64.pj` をビルド（32bit **ホスト**。`#PLATFORM=32` は AB4.20 用で、出力ターゲットではない）
2. **stage1 / stage2** — そのコンパイラが自分自身を 64bit ホストとしてビルド（`-actba32` なし）

前提 OS: Windows（PowerShell）

リポジトリ根の `.\release_build.ps1` が上記に加えて ProjectEditor を組み、`release\` へ配布一式をコピーする。標準ヘッダは [`src/Include`](../src/Include) の 1 本。

---

## 1. stage0（手動・AB4.20）

作業ディレクトリ: `src\actba64`

ActiveBasic 4.20 で `actba64.pj` をビルドし、`bin\stage0\actba64.exe` に置く（`.pj` の `#OUTPUT_RELEASE` も同じパス）。`bin\stage0` フォルダは先に作ること。

`#PLATFORM=32` は **AB4.20 が 32bit exe を出すため** だけ。コンパイル対象の切替には使わない（対象は CLI の `-actba32`）。

**注意:** AB4.20 は式の加算・乗算を 16bit 化することがある。古い stage0 では次が壊れる。

- `SizeOfImage` が小さくなり、OS が `%1 is not a valid Win32 application` で拒否する
- DLL のエクスポート RVA が切れる（例: `0x1000 + 0x11811` → `0x2811`）。呼び出しは終了コード `0xC000001D`（不正命令）になる
- `-actba32` の絶対アドレス（ラベル、グローバル、文字列、IAT）が連鎖加算のままだと同じ切り捨てになる
- DLL の `.reloc`（ページ RVA とセクション配置）が切れると、優先ベースが塞がったときにロードへ失敗する

現行ソースは `AlignUp`、`PeCalcLayout`、`CgSnapRva`、`CgAbs32Add`、`PeRelocRva` を DWord の段階代入にしてある。**stage0 を作り直すときはこのツリーで** AB4.20 ビルドすること。`build.ps1` は不正 PE を検知して stage3 等へフォールバックする。

---

## 2. actba64 自己ホスト

作業ディレクトリ: `src\actba64`

**前提:** `bin\stage0\actba64.exe` があること。

| ステージ | 内容 |
|---|---|
| stage0 | AB4.20 で作った 32bit ホスト `actba64.exe` |
| stage1 | stage0 が `actba64.pj` を **64bit** でビルド |
| stage2 | stage1 で自己コンパイル |
| 比較 | stage1 と stage2 の SHA256 一致 |

```powershell
cd src\actba64
.\build.ps1                 # Include を stage0/1/2 へコピー + 全段階 + 比較
.\build.ps1 -SkipCopy       # Include コピーをスキップ
.\build.ps1 -Stage1Only     # stage1 まで
.\build.ps1 -SkipStage1     # 既存 stage1 を使い stage2 のみ
.\build.ps1 -SkipCompare    # バイナリ比較をスキップ
```

成功時の主成果物: `bin\stage2\actba64.exe`

### Include の置き場所

正本は常に [`src/Include`](../src/Include)。`build.ps1` は（`-SkipCopy` でなければ）**`bin\stage0` / `stage1` / `stage2` の各 `Include\` へ同じ内容をコピー**する。exe 隣が検索の最優先なので、回帰テストや自己ホストでパス解決に依存しない。

コンパイラは `Include\...` を次の順で探す（`PreprocPj`）:

1. exe と同じディレクトリ（例: `bin\stage1\Include\`）
2. その親〜3 階層上（`bin\stageN\` からは `src\Include\` に到達）
3. カレントディレクトリの `Include\`

配布の `release\Include` も正本のコピー（ルート `release_build.ps1`）。

### コンパイラソースの分割

長大だった Parser / AstLower / Preproc / JsWriter は関数境界で分割している。行数の目標・上限は [coding.md](./coding.md)（ファイル **目標 400 / 上限 1000**、関数 **10 行以内**）。

`actba64.pj` の `#SOURCE`（および単体ホスト用 `actba64.idx`）で複数 `.abp` を結合する。

| 接頭辞 | 役割 | 主なファイル（例。正本は `actba64.pj` の `#SOURCE`） |
|---|---|---|
| `Parser*` | トークン → AST | `Parser` / `ParserExpr` / `ParserFactor` / `ParserNew` / `ParserCmd` / `ParserStmtIO` / `ParserFileStmt` / `ParserN88*`（`-pN88` は `LexerN88` + `ParserN88Prog*`） / `ParserDim` / `ParserClass*` / `ParserCtrl` / `ParserSelect` / `ParserProc` / `ParserDriver` ほか |
| `AstLower*` | AST → IR（`AstToIr`） | `AstLower` / `AstLowerApi` / `AstLowerRt*` / `AstLowerAddr` / `AstLowerExpr*` / `AstLowerPrint` / `AstLowerStmt*` / `AstLowerCond` / `AstLowerNew` / `AstLowerFileStmt` / `AstLowerDriver` ほか |
| `Preproc*` | `#include` / `.pj` 結合 | `Preproc` / `PreprocInc` / `PreprocStrict` / `PreprocCond` / `PreprocPj` / `PreprocPjSrc` / `PreprocRes` ほか |
| `Js*` | IR → JavaScript（`-js`） | `JsWriter`（共有の変数・出力バッファー） / `JsRegion` / `JsRename` / `JsStmt` / `JsOpMov` / `JsOpAlu` / `JsEmit`（`CompileIrToJs`） |
| `Wasm*` | IR → WebAssembly（`-wasm`） | `WasmWriter`（説明・共有の変数・バイト列） / `WasmPlan` / `WasmStmt` / `WasmOpMov` / `WasmOpAlu` / `WasmImport` / `WasmEmit`（`CompileIrToWasm`）。領域の切り分けと出力バッファーは `Js*` の物を使う |

`#SOURCE` の順序どおりに連結されるため、分割ファイル間で共有の `Type` / `Dim` / 手続きを参照できる。
使い方:

```text
actba64 <src.abp|.pj> [-actba32] [-linux] [-mac] [-mac-arm64] [-js] [-wasm] [-X] [-debug] [-bounds] [-stack <大きさ>] [-sjis] [-pN88] [-pAB2] [-o <out>]
```

`-pN88` は N88-BASIC のソースを読む（行番号は省略可）（[language.md §1.7](./language.md#pn88)）。`-pAB2` は ActiveBasic 2.62 のソースを読む（`ParserAB2*` と `Include\AB2`）（[language.md §1.8](./language.md#pab2)）。`-X` は呼ばれない関数を消して exe を小さくする（下の「呼ばれない関数を消す」と同じ解析を Windows の出力にも使う。Hello World は 157KB → 10KB）。PE の `.data`（大域変数）は中身が全部 0 なので、ファイルには持たない（BSS。`IMAGE_SCN_CNT_UNINITIALIZED_DATA`、ローダーが 0 で埋める）。

`-debug` は `_DEBUG` を定義する（`#IFDEF _DEBUG` の部分を入れる。AB4 でデバッグ実行したときと同じ。[language.md §7.7](./language.md#77-条件付きコンパイル)）。あわせて exe の隣に**デバッグ情報 `.abdbg`**（行の表・手続き・変数）を書く（`-linux` では書かない）。exe の中身は `_DEBUG` の分と `Debug` 文のほかはリリースと同じ。これを読むデバッガー本体が `abdbg.exe`（`src\abdbg`。`release_build.ps1` が `release\` に入れる）で、ProjectEditor の F5 から使う。作りと `.abdbg` の形式は [debugger.md](./debugger.md)。

`-bounds` は、配列の添字を実行時に調べる。範囲の外なら場所を示して終了コード 1 で止まる（[language.md](./language.md) の配列の節）。

`-stack` は、exe のスタックの大きさを変える（VC++ のリンカーの `/STACK` と同じ所に書く）。`-stack 16M`・`-stack 512K`・`-stack 8388608`（バイト）のように、64K〜1024M で書く。既定は 64bit が 8 MB、`-actba32` が 1 MB。`CreateThread` に大きさ 0 を渡して作ったスレッドも、この大きさになる。DLL では、読み込んだ exe のスタックを使うので効かない。Windows の出力だけで、`-linux` / `-js` / `-wasm` とは一緒に使えない。

`-sjis` は、出力するプログラムの内部の文字列を Shift_JIS（CP932）にし、無印の API を AB4.24 と同じく A 版にする。`_SJIS` を定義する。付けなければ文字列は UTF-8 で、無印の API は W 版（今までどおり）。Windows の出力だけで、`-linux` / `-js` / `-wasm` と一緒に使うとエラー。くわしくは [unicode-api.md](./unicode-api.md#sjis)。

`-js` は JavaScript を出す（コンソールのプログラムだけ）。`actba64.exe` の隣の `actba64_jsrt.js`（実行時ライブラリー）を出力に埋め込むので、`node out.js` でそのまま動く。ブラウザーの中でコンパイルして動かすページは [playground](../src/actba64/playground/README.md)。窓のプログラムは、使う API がそろっていれば [webgui](../src/actba64/webgui/README.md) でブラウザー用の HTML にできる（今は `samples/badon`・`samples/daifugo`・`samples/rpg`）。プレイグラウンドでも動く。

`-wasm` は `-js` と同じ形の `.js` を出すが、コードの部分が WebAssembly になる（base64 で埋め込むので 1 ファイルのまま。`node out.js` で動く）。使える API は `-js` と同じ。64 ビットの値を 32 ビット 2 つに分けずに計算するので速く、大きなプログラムでは出力も小さい（actba64 自身は `-js` の 16 MB に対して 5 MB）。違いは、まちがったアドレスの読み書きと 0 での割り算が wasm の例外で止まること。プレイグラウンドのコンパイラーはこれで作る。

`.pj` の `#OUTPUT_RELEASE` は `-o` が無いときに使う（パスは `.pj` ディレクトリ基準）。`-debug` のときは `#OUTPUT_DEBUG` を使い、無ければ `#OUTPUT_RELEASE` を使う。DLL は `#MODULETYPE=1` で、再配置は `PeReloc.abp` が `.reloc` に書く（[language.md §8.4](./language.md#84-dll-を出力する)）。

サンプル:

```powershell
.\bin\stage2\actba64.exe .\samples\n88_shapes.abp -o .\samples\n88_shapes.exe
.\bin\stage2\actba64.exe .\samples\math_test.abp -o .\samples\math_test.exe

# 32bit PE
.\bin\stage2\actba64.exe hello.abp -actba32 -o hello32.exe
```

### 統合テスト

`src/actba64/test`（`src\actba64` からは `test\`）は統合テストである。`' Target: actba64` 付き `.abp` / `.pj` をコンパイルして実行する。既定 64bit と `-Actba32` の両方で回せる。

ユニットテストは `src/unittest`（`unittest.pj`。共有の部品、標準ヘッダのラッパー、コンパイラとエディタの部品）と `src/dbgtest`（デバッガーの部分。[debugger.md](./debugger.md#テスト)）に置く。`run_test2.ps1` の対象ではない。

リポジトリ根の `check.ps1` が入口である。

- **git commit の前**は必ず `.\check.ps1 unit`（引数なしも同じ。`src/unittest` と `src/dbgtest`、[AB4 で通るか](#ab4-で通るかを調べる)）。ドキュメントを変えたら `.\check.ps1 docs`（相対リンクと見出し）。失敗したらコミットしない。振る舞いを変えたら、コミットしなくてもユニットテストを回す。
- **git push の前**は `.\check.ps1 integration`（下の `run_test2.ps1`、既定 stage1。続けて WSL での `run_test_linux.ps1` と `run_selfhost_linux.ps1`）。失敗したら push しない。

```powershell
.\run_test2.ps1                 # bin\stage1\actba64.exe（既定・64bit）
.\run_test2.ps1 stage0          # ブートストラップ起点（AB4.20 手動ビルド）の確認
.\run_test2.ps1 stage2
.\run_test2.ps1 stage2 -Actba32 # 同じテストを PE32 で
.\run_test2.ps1 -Rebuild
.\run_test2.ps1 -IncludeGui     # GUI 系も実行（下記。既定はスキップ）
.\run_test2.ps1 -KeepArtifacts
.\run_test2.ps1 -ShowSkipped    # SKIP 行も表示
```

| メタ | 意味 |
|---|---|
| `' Target: actba64` | このランナーの対象（必須） |
| `' Expect: N` | 終了コード期待値（省略時 0） |
| `' CompileFail: 1` | コンパイル失敗が期待。隣接 `test/<name>.err.txt` の各行が出力に含まれること（部分一致） |
| `' ExpectErrors: N` | `CompileFail` 時の診断件数下限（省略時 1） |
| `' Gui: 1` | 対話 UI 想定。**既定は SKIP**（`-IncludeGui` で実行） |
| `' Skip32: 1` | `-Actba32` 時はスキップ（ポインタ幅依存など） |
| `' Prebuild: file.pj` | 本体の前にその `.pj` をコンパイルし、成果物をテスト exe と同じディレクトリへ置く（DLL 名は `.pj` のベース名 + `.dll`） |
| `' Need: path 説明` | 実行に要るファイル（`src\actba64` からの相対パス）。無ければ、説明を付けて SKIP。`t_pe_sjis_open` は `release\ProjectEditor.exe` を起動するので、先に `.\release_build.ps1 -SkipSelfHost` を回す |

### CI（GitHub Actions）

`.github/workflows/ci.yml` が、`main` への push と pull request のたびに Windows で回す。中身はリポジトリ根の `ci.ps1` で、手元でも同じ手順を回せる。

0. ツール群のソースが AB4 で使えない書き方をしていないかを調べる（[AB4 で通るかを調べる](#ab4-で通るかを調べる)）
1. stage0 に、リリース（`BOOTSTRAP_TAG`、いまは v0.3.9）の `actba64.exe` を置く。ActiveBasic 4.20 は CI に置けないため
2. `build.ps1 -SkipCompare` で stage1・stage2 を作る。stage0 がソースより古いと stage1 と stage2 は一致しないことがあるので比べない
3. stage2 で自分をビルドした stage3 が stage2 とバイト単位で一致すること（自己ホストの固定点）
4. stage2 で `rc.exe`・ProjectEditor・ProjectCmd・`abdbg.exe` を作り `release\` に揃える（`release_build.ps1 -SkipSelfHost`。ProjectEditor を起動するテストがある）
5. ユニットテスト（`src/unittest` と `src/dbgtest`）と、stage2 での統合テスト（64bit と `-Actba32`。CI の機械は遅いので 1 本 20 秒まで）
6. 大きなソース（`tools/test_big_source.py`。33 万行と、合計 1 MB を超える文字列リテラル。64bit と `-actba32`）
7. デバッガーのテスト（`src\abdbg\run_test.ps1`。64bit と `-Actba32`）

`-linux` の出力の実行（WSL）は CI では回さない。手元の `.\check.ps1 integration` で確かめる。GC の領域の配置など、コンパイラが出すコードとリリースのコンパイラの食い違いでブートストラップが通らなくなったら、`BOOTSTRAP_TAG` を新しいリリースに上げる（`ci.yml` と `release.yml` の両方）。

### AB4 で通るかを調べる

ツール群のソースは、ActiveBasic 4.20 でビルドできる状態を保つ。`python tools/ab4_check.py` が、AB4 では使えない（ActBa64 だけの）書き方を探す。本物の AB4 でコンパイルする代わりに回す。ActiveBasic は要らない。

```powershell
.\check.ps1 ab4                             # チェックツールのテストと、下の 3 つの対象
python tools/ab4_check.py actba64           # 対象を選ぶ（actba64 / rc / projecteditor、または .pj / .abp のパス）
python tools/ab4_check.py --ab 424          # 4.24 で通ればよいとき（既定は 4.20 と 4.24 の両方）
python tools/ab4_check.py --rules           # 項目と根拠の一覧
```

指摘は `ファイル(行): 内容 [項目] (版)`。見つかれば終了コード 1、ファイルが開けないときは 2。`.\check.ps1 unit` と CI も、同じ 3 つを調べる。

- **対象**: `actba64.pj`・`rc.pj`・`ProjectEditor.pj` と、それらが使う `src/common`。`abdbg` と `ProjectCmd` は AB4 用の `.idx` が無く、AB4 でビルドする決まりも無いので既定では調べない。テストとサンプルにも使わない
- **読み方**: `#ifdef` は AB4 と同じに読む（`_ACTBA64`・`_LINUX`・`_WIN64` は未定義）。ActBa64 だけの書き方は `#ifdef _ACTBA64` で囲めば指摘されない。コメントと文字列の中は見ない
- **名前の一覧**: `tools/ab4_names.txt` は AB4 の標準ヘッダーにある名前。作り直すときは `tools/gen_ab4_names.py`

| 見つけるもの | 項目 |
|---|---|
| AB4 の標準ヘッダーにも組み込みにも無い名前（`Lower$`・`StrU_ToLowerChar` など。綴りの違いも）、AB4 に無いヘッダー | `name`・`include` |
| `AndAlso` / `OrElse` | `andalso` |
| 手続きと関数ポインタの型の `cdecl` / `stdcall`（`Declare` の `cdecl` は AB4 にもある） | `cdecl` |
| 中身のある `Virtual`、`Override` | `virtual`・`override` |
| `Dim x As T = 値`、`String` の `Dim` の初期値、入れ子の `Type` や配列のメンバーの初期値 | `dim-init`・`dim-string`・`nested-init` |
| 同じ名前の `Const`（値が同じでも）、AB4 の標準ヘッダーにある `Const` / `Type` / `Declare` の定義し直し | `const-dup`・`header-dup` |
| `.pj` にあって `.idx` に無いファイル、同じファイルの 2 度目の `#include` | `idx`・`include-twice` |
| `StrPtr("文字列リテラル")`（AB4 の `StrPtr` は `ByRef` の `String` を取る。`*Byte` の仮引数にはリテラルをそのまま渡す）、AB4 の予約語 `Def` を名前に使う | `strptr`・`reserved` |
| Shift_JIS として読むと閉じない UTF-8 の文字列 | `literal` |

オーバーロード・`Enum`・`Continue For`・空白の無い `EndIf` / `SelectCase`・`=>` は、AB4.20 / 4.24 でも通る（実機で確かめた）ので指摘しない。

2026-12-30 に、この 3 つの対象を AB4.20 と 4.24 の実機でビルドし、エラーも警告も無いことを確かめた。チェックは知っている書き方だけを探すので、大きく変えたあとは実機でも確かめる。`BasicCompiler.exe <ソースの絶対パス> <出力>` で動く（相対パスで渡すと、`..\common` の `#include` で落ちる。同時に 2 つ動かすと止まる）。

#### AB4 の行数の上限

AB4 は、標準ヘッダー（約 6,000 行）を含めて約 65,536 行を超えるソースで、落ちる（`0xC0000005`）か止まる。空行とコメントの行も数える。**無効な `#ifdef` の中の `#include` は数えない**（中に直接書いた行は数える）。

コンパイラー本体は `-mac` を足したときにこれを超えたので、AB4 でビルドするときだけ `-mac` / `-mac-arm64` / `-js` / `-wasm` の出力を外す。[`OtherOut.abp`](../src/actba64/OtherOut.abp) が、`_ACTBA64` が定義されていれば 21 個のファイルを `#include` し、無ければ空の手続きを置く。

- AB4 には元の `actba64.pj`（コマンドラインなら `actba64.abp` の絶対パス）をそのまま渡す。できたコンパイラーを stage0 にして `actba64.pj` をビルドすると、全部入りになる
- AB4 で作ったコンパイラーに、外した出力のオプションを渡すとエラーになる（終了コード 1）
- これらの出力のファイルを足すときは、`.pj` と `.idx` ではなく `OtherOut.abp` に `#include` を足す。外から呼ぶ手続きを足したら、`#else` の側に空の版も足す。忘れると `ab4_check.py` が `name` で指摘する
- `#ifdef` を `.idx` に置かないのは、AB4 の IDE が `.pj` の `#SOURCE` から `.idx` を作り直すため
- AB4 の条件付きコンパイルは `#ifdef` / `#ifndef` / `#else` / `#endif` だけ。`#if 式` は「文法が間違っています」になる（4.24 の実機）

```powershell
python tools/ab4_slim.py --check            # 元のソースの行数が上限に収まるかを調べる
python tools/ab4_slim.py                    # 上限を超えたとき用。空行とコメントだけの行を除いた写しを bin\ab4src\src に作る
```

`.\check.ps1 unit`・`.\check.ps1 ab4` と CI も行数を調べる。上限を超えれば失敗し、残りが 2,000 行を切ると警告を出す。

実機で測った値（2026-12-30。標準ヘッダーを除いた行数）:

| | AB4.24 | AB4.20 |
|---|---|---|
| 通った最大 | 59,354 行 | 59,612 行 |
| `-mac` を足した後の元のソース（約 60,700 行） | 落ちるか止まる | 落ちるか止まる |
| 写し（約 51,000 行） | エラー 0、警告 0 | エラー 0、警告 0 |
| 3 つの出力を外した元のソース（約 57,300 行。2027-01-02） | エラー 0、警告 0 | エラー 0、警告 0 |

- 効くのは行数で、手続きの数やバイト数ではない。`Const` 850 行や、長い式 400 行（50 KB）を足しても通り、コメントだけ 1,000 行や空行だけ 2,550 行を足すと落ちた。4.24 のほうが早く落ちるのは、標準ヘッダーが約 300 行長いため
- 4.20・4.24・ActBa64 のどれで作った stage0 から始めても、元のソースを 2 回ビルドしたコンパイラーはバイト単位で一致する
- 上限の近くでなくても AB4 は時々止まる。1 回で決めず、何度か動かして判断する
- DLL に分ける案は、今は採らない。`-mac` を外に出しても減るのは約 1,600 行、`src/common` と `Utils.abp` の、ポインタと数だけを渡す手続きでは約 550 行で、超えた分（約 1,400 行）に対して余裕ができない。Linux と Mac での自己ホストには Windows の DLL を使えず、DLL にしない版も要る
- 足りなくなったら、`-debug` や `-linux` の出力も同じやり方で外す（[todo.md](./todo.md#p3--保留)）

**見つけられないもの**（型や値、実行の順が要る）:

- `And` / `Or` の短絡を当てにした条件。AB4 はいつも右も計算するので、`If i < n And p[i] = 0 Then` は範囲の外を読む
- 式の 16bit 化と、定数だけの式の切り詰め（[coding.md §3](./coding.md#3-スタイル既存コードに合わせる)）
- 実数への `Not` / `And` / `Or`、代入と引数の型の違い（`#strict` の警告も）、足りない引数、ヘッダーの関数と引数の数や型が違う呼び出し
- `Type` のメンバーの名前と、メソッドの名前（`.` と `->` の後ろ）
- AB4 の標準ヘッダーにある `Function` / `Sub` と同じ名前の手続き（引数が違えばオーバーロードになる）、手続きの中の二重の `Dim`（ActBa64 もエラーにする）
- AB4 のコンパイラーが止まる・落ちる書き方（大きいアイコン、`.rc` の `#define` など。[§5](#5-projecteditor)）

未確認（指摘しない）: `Class A : Inherits B` を 1 行に書く形。

`rc.pj` の `#SOURCE` にファイルを足すときは、`actba64.idx` と同じく `rc.idx` にも足す（忘れると `idx` の指摘が出る）。AB4.20 / 4.24 でビルドするときは `rc.abp` を渡す。

### コンパイル診断（複数エラー）

形式: `error: <file>(<line>): <message>` / `warning: <file>(<line>): <message>`（英語）。パースは文単位で続行し、意味解析も可能な限り複数報告する。エラー時は末尾 `error: N error(s)`。警告のみならコンパイル成功しつつ `warning: N warning(s)`。パースで 1 件でも失敗したらコード生成は行わない。`#strict` は変数同士の代入型不一致を warning（`As` で抑制）。

異常系の例: `test/t_err_then.abp`（`Then` 欠落）、`t_err_end_if.abp`、`t_err_undef.abp`、`t_err_multi_*.abp`。

### メッセージの言語

コンパイラのメッセージは英語が既定。`actba64.exe` と同じフォルダに `actba_lang_ja.csv` があれば、そこに載るメッセージを日本語で出す（正本は [`src/actba64/actba_lang_ja.csv`](../src/actba64/actba_lang_ja.csv)）。`error: ` / `warning: ` の頭と `<file>(<line>)` は訳さない（ProjectEditor のエラー行ジャンプが読む）。

- メッセージは **ID** で管理する。ソースでは `Tr$(id, "英語")`、置き換えのあるものは `Tr1$(id, "bad array index count '{0}'", name)`（`Tr4$` まで。`{0}` は [`common/StringFormat.abp`](../src/common/StringFormat.abp) の `StringFormat`）。英語の文は呼び出し側に書いたものがそのまま既定
- CSV は ProjectEditor の言語パックと同じ `id,text`（UTF-8、BOM 可）。`,` や `"` を含む文は `"` で囲み、中の `"` は `""`。`#` の行と、ID が数でない行（見出しの `id,text`）は読み飛ばす。訳が空の ID は英語のまま
- 新しいメッセージは次の空き ID を使い、同じ文を何か所かで出すなら同じ ID にする。`python tools/check_msg_ids.py` が、同じ ID に違う英語の文が付いていないか、ID の無い `Tr$`、CSV の未使用 ID・`{0}` の食い違い・訳の無い ID を調べ、次の空き ID を出す
- テスト（`run_test2.ps1`）は CSV を `bin\stage*` に置かないので英語で照合する。`.err.txt` も英語で書く

**GUI の自動判定**（`' Gui: 1` が無くても GUI 扱い → 既定 SKIP）:

- `#USEWINDOW=1`
- ファイル名が `_pe_gui` で始まる（例: `_pe_gui5.abp`）

`-IncludeGui` 時は、一定時間プロセスが生きていれば PASS（メッセージループ型）。すぐ終了すれば `Expect` と比較する。

**その他のスキップ**（Summary 直後に内訳）:

| 理由 | 内容 |
|---|---|
| no Target | `' Target: actba64` が無い旧手動テスト |
| pj-covered | `.pj` の `#SOURCE` に含まれる `.abp`（プロジェクト側で実行） |
| gui | 上記 GUI（`-IncludeGui` で有効） |
| skip32 | `-Actba32` 時の `Skip32: 1`（ポインタ幅依存など） |
| missing Need file | `' Need:` のファイルが無い（`-ShowSkipped` が無くても理由を表示） |

`SizeOf(UDT)` やポインタ幅に依存する期待値は、64bit 決め打ちせず `SizeOf(*Byte)` 相当（例: ポインタ用ダミー Type）や `' Skip32: 1` で扱う。

### Linux（`-linux`）

`actba64 src.abp -linux -o out` は x86-64 Linux の静的 ELF（libc なし）を出す（Lib が `.so` の Declare があるときだけ動的リンク、下記）。コードは PE32+ と同じ Win64 規約のまま、配置も同じ RVA を `0x400000` に置く（`ElfHdr` / `ElfWriter`）。

- **API スロット**（`LinuxRt`）: 呼び出しは Windows と同じ `call [rip+IAT]`。スロットには `Include\linux` の BASIC 関数 `Lx_<API名>`（例: `Lx_WriteFile`）の絶対アドレスを書く。無い API は `unsupported API: 名前` を stderr に出して終了コード 127
- **スタブ**（`LinuxStub`）: `_start`（rsp を保存し `jmp main` を call）、`Lx_Syscall(番号, a1..a6)`、`Lx_StackBase()`。GC のスタック底は `gs:[8]` の代わりに保存した rsp
- `#ifdef _LINUX` が使える。`Print` の行末は LF。内部の UTF-8 をそのまま書く
- 今あるのは標準入出力（`Print`、`Input`）・終了・メモリ／C 文字列・ヒープ・ファイル（`Open` / `Print #` / `Write #` / `Input #` / `Get` / `Put`、`Kill` / `MkDir` / `ChDir`）・時刻（`Date$` / `Time$` は今は UTC）・`Sleep`・`GetCommandLine` / `GetModuleFileName`・`lstrcat`・`GetFullPathName`・子プロセス（`CreateProcess` / `WaitForSingleObject` / `GetExitCodeProcess`、`LxProc`）
- ファイルの API（`LxFile`）はパスの `\` を `/` として扱う（コンパイラが `"Include\"` のように組み立てるため）。`CreateProcess` はコマンドラインを空白で分け（`""` の中は 1 つ）、先頭のプログラムだけ `\` を `/` にして fork + execve。ハンドルは pid + `LX_PROC_BIAS`
- ファイルの行末も LF（`BaFileWriteNl`）。パスは UTF-8 のまま A 版の代わりへ渡す（`BasicPathWide` は `-linux` で 0）
- `Include\linux` では `*VoidPtr` / `*Word` の添字と `VoidPtr` の配列を使わない（どれも 4 バイト刻みになる）。8 バイト・2 バイトは `LxGetQ` / `LxSetQ` / `LxSetW` で読み書きする。`VoidPtr` を返す関数の呼び出しに式を足すと（`Lx_StackBase() + n * 8`）32bit に切れるので、いったん局所変数に入れてから足す
- **呼ばれない関数を消す**（`LinuxPrune`、`-linux` は常に、Windows の PE は `-X` のとき。Windows では API から先はたどらない）: IR を関数（`OP_LABEL` の直後が `OP_ENTER`）に分け、先頭（`jmp main`）から分岐・`OP_CALL_LAB`・`OP_LEA_RAX_LAB`（`AddressOf` / `Virtual`）・次の関数への落ち込み・API の Lx_ 版をたどる。届かない関数は `OP_NOP` にするので、コードも API の取り込みも文字列も出ない（Hello World は約 21KB）
- **警告**（`LinuxCheck`）: 残った呼び出しのうち Linux 版の無い API は `warning: file(行): 'MessageBeep' has no Linux version; …` を出す。行は呼んだ文（`OP_CALL_API` の `arg2`）。実行時ルーチンの中なら `warning: (runtime): …`
- 実際には通らないが静的には届く Windows 専用の呼び出し（`BasicPath` の W 版、`Sleep` のメッセージ処理など）は `#ifndef _LINUX` で外す
- **N88BASIC**（`Include\N88BASIC`）: 窓・GDI・UI スレッドの部分（`n88graph` の描く所、`n88thread` / `n88input` / `n88key` / `n88caret` 全体など）は `#ifndef _LINUX` で外し、`n88tty.abp` が同じ名前の関数（`N88_EnsureWindow` / `N88_PutText` / `N88_Print` / `N88_ReadLine` / `N88_DrawOnBoth` ほか）を持つ。`N88_EnsureWindow` が `n88x11.abp` の `N88X_Open`（XOpenDisplay）を試し、つながれば `g_n88X` で X の版（`N88X_*`。Pixmap に描いて窓の背景にする。PAINT は XGetImage → 自前の塗りつぶし → XPutImage）へ、つながらなければ端末へ。`SLEEP` の待ちは `Include\linux\LxTime` の `g_lxMsgWait` で X の版に差し替える。`LINE` などの本体（座標・`STEP`・LP）は共通のまま。`-pN88` の前置き（`PpN88HeadChunks`）にも `Include\linux` を入れる
- `MessageBoxA`（`LxConsole`、`MsgBox`）: 窓は出さず「見出し: 本文」を stderr へ 1 行。戻り値は最初のボタン（`IDOK` / `IDABORT` / `IDYES` / `IDRETRY`）
- `MultiByteToWideChar` / `WideCharToMultiByte`（`LxUnicode`）: コードページは何でも UTF-8 として扱う（Linux に CP932 は無い）
- 窓のプログラムは、使う API がそろっていれば [x11gui](../src/actba64/x11gui/README.md) を `#include` して X11 で動かせる（今は `samples/badon`）
- ELF のファイルでは `.idata` を `.text` の直後のページに置く（`.data` の 0 はファイルに持たない）
- **共有ライブラリ**（`ElfDyn` / `LinuxDyn` / `LinuxThunk`）: `Declare Function strlen Lib "libc.so.6" (s As BytePtr) As Long` のように Lib が `xxx.so` / `xxx.so.N` なら、その ELF は動的リンクになる（`PT_INTERP` = `/lib64/ld-linux-x86-64.so.2`、`PT_DYNAMIC`、`DT_NEEDED`、`R_X86_64_GLOB_DAT`）。ブロブは `.idata` の後ろのページ、GOT はその DLL の ILT（Linux では使わない）。`.so` が無ければ今までどおり静的
  - IAT スロットは取り込みごとの踏み台を指す。踏み台は `[rsp+8+8i]` の引数を SysV 規約に並べ替える（整数 → rdi, rsi, rdx, rcx, r8, r9、ByVal の `Double` / `Single` → xmm0..7、残りはスタック、`al` = xmm の数なので `printf` のような可変長引数も呼べる）。rsi / rdi は踏み台が保存する
  - 取り込みの名前は Declare の名前、シンボル名は Alias（同じ関数を型の違う Declare で呼べる）。Declare の `Double` / `Single` の仮引数へは呼び出し側でその型に変換する（Windows でも同じ）
  - 戻り値の `Double` / `Single`（`Declare Function sqrt Lib "libm.so.6" (x As Double) As Double`）は `xmm0` から受け取る（Windows の DLL も同じ）。
  - `.so` の Declare へ `AddressOf(f)` を直に渡すと、`f` の代わりに SysV → Win64 の踏み台を渡す（`qsort` / `bsearch` の比較関数、`pthread_create` など。整数・ポインタの引数 6 個まで）。変数に入れてから渡すと踏み台にならない。
  - 動的な ELF の `ExitProcess`（`End` やプログラムの終わりも）は libc の `exit` を呼ぶので、`printf` などの `stdio` のバッファも書き出される。静的な ELF は今までどおり exit_group。
  - 踏み台は `and rsp,-16` で rsp をそろえてから呼ぶ（式の途中の呼び出し `Str$(f(x))` などでは呼ぶ側の rsp が 16 にそろっていない。SysV の関数は movaps で落ちる）
  - 未対応: 構造体の値渡し、Double の引数を取るコールバック
  - 名前が実行時ルーチンと同じ（`rand` など）だとそちらが呼ばれるので、Alias で別の名前にする
- テストのメタ（`run_test_linux.ps1` だけ）: `' Args: …` 実行時の引数、`' Warn: N` 警告の数（省略時 0）、`' WarnAt: file(行)` 警告の場所、`' MaxSize: N` ELF の上限バイト数、`' Env: NAME=値` 実行時の環境変数（`DISPLAY=` で X の窓を開かせない）
- **ヒープ**（`LxHeap`）: `HeapAlloc` などは mmap した 4MB の領域から 16<<k バイトの区分で切り出し、区分ごとの空きリストで使い回す。1MB を超えるものは 1 つずつ mmap / munmap

```powershell
.\run_test_linux.ps1            # test\linux\*.abp を -linux でビルドし WSL で実行（WSL が無ければ SKIP）
.\run_test_linux.ps1 stage2
```

終了コードは `' Expect: N`、標準出力・標準エラーは隣の `<name>.out.txt` / `<name>.stderr.txt` とバイト単位で比べる。`check.ps1 integration` は `run_test2.ps1` の後にこれも回す。

#### Linux でのセルフホスト

`actba64.pj` と `src\rc\rc.pj` を `-linux` で作れば、Linux で動くコンパイラと rc になる（隣に `Include` を置く。`.rc` の `#resource` は隣の `rc` を起動する）。Linux 版のコンパイラは Windows 版と同じバイト列を出す（`-linux` の ELF も PE も）。

```powershell
.\run_selfhost_linux.ps1          # bin\linux へ Linux 版を作り、WSL で次を確かめる
.\run_selfhost_linux.ps1 stage2
```

- Linux 版が `actba64.pj -linux` で出す ELF = Linux 版そのもの（不動点）、`rc.pj -linux` の ELF = Linux 版の rc
- Linux 版が出す `actba64.exe` と `#resource` のテスト（`t_resource` / `t_iconres` / `t_bmpres`）の PE = Windows の同じコンパイラが出すもの
- `check.ps1 integration` は `run_test_linux.ps1` の後にこれも回す（WSL が無ければ SKIP）
- Linux 版のコンパイラは出した ELF を実行できるようにする（`ElfFlush` → `Include\linux\LxFile` の `LxMakeExec`。`chmod` で rwxr-xr-x から umask を引く）。Windows 版が出す ELF は Linux へ写してから `chmod +x` が要る（`/mnt/c` の上はいつも実行できるように見える）

#### Linux でのリリース

Linux の上で `release_build.sh` を動かすと、`release-linux/` に `actba64` / `rc` / `ProjectEditor` と `Include` / `help` などを揃える（`release_build.ps1` の Linux 版）。

```sh
./release_build.sh                     # ブートストラップ → stage1 → stage2 → stage3（stage2 = stage3）→ rc → ProjectEditor
./release_build.sh -b path/to/actba64  # ブートストラップ（Linux 版の actba64）を指定
./release_build.sh --skip-selfhost     # 既存の stage2 で rc と ProjectEditor だけ
./release_build.sh --tar               # actba64-linux-x86_64.tar.gz も作る
```

- ブートストラップは `-b`、環境変数 `ACTBA64`、`src/actba64/bin/linux/actba64`（`run_selfhost_linux.ps1` が作る）、PATH の `actba64` の順に探す
- 作業場所は `src/actba64/bin/lx/stage0..3`。ブートストラップは stage0 へ写し、今の `src/Include` を隣に置く（古い Include で stage1 を作らないため）

---

### macOS（`-mac` / `-mac-arm64`、作りかけ）

`actba64 src.abp -mac -o out` は x86-64 の Mach-O を出す。Windows で作ったファイルには実行の印が付かないので、mac で `chmod +x out` してから動かす。Apple シリコンの Mac では Rosetta 2 が要る。

`-mac-arm64` は Apple シリコン用の arm64 の Mach-O を出す（Rosetta 2 は要らない）。下に書く仕組みは `-mac` と同じで、`_ARM64` も定義される。違うのは次の 4 つ。

- **コード**（`CodeGenA64` / `A64`）: 同じ IR を arm64 の命令に写す。x64 のレジスターを `rax`→`x0`、`rcx`→`x1`、`rdx`→`x2`、`r8`→`x3`、`r9`→`x4`、`rbp`→`x29`、`rsp`→`x28` に決め打ちする。`sp` は 16 の倍数でないと使えず 8 バイトずつの push が書けないので、`x28` を代わりにする。戻り番地も x64 と同じくスタックに積むので、引数の位置・`GOSUB`・GC の走査は x64 と同じ
- **C の関数**（`A64Stub`）: 踏み台が `x0`〜`x7` / `d0`〜`d7` と `sp` に並べ替える。Apple の arm64 では可変長引数を全部スタックに置く。`Declare` からは可変長か分からないので、`printf` / `open` などは名前で見分ける（`A64VarFixed`）。表に無い可変長の関数は正しく呼べない
- **配置**: ページが 16 KB なので、節を `&H4000` ごとに置く（`TySectAlign`）
- **署名**（`MachoSign`）: Apple シリコンは署名の無い arm64 を動かさないので、証明書の要らない ad-hoc の署名を自分で付ける。Windows で作っても付く。ダウンロードしたファイルを開くときの Gatekeeper の警告は、これでは消えない（Developer ID の署名と公証が要る）


- `-linux` と同じ仕組みを使う。`TyIsLinux()` も 1 になり、`_LINUX` と `_MAC` の両方が定義される。違う所だけ `TyIsMac()` / `#ifdef _MAC` で分ける
- **API の代役**は `Include\linux` の `Lx_<API名>` をそのまま使う。その下の `Lx_Syscall` だけが `Include\mac\MacSys.abp` の BASIC の関数で、Linux の番号と引数を `libSystem` の関数に写す（macOS のシステムコールの番号は互換が保証されないため）
- **取り込み**: Lib が `xxx.dylib` の Declare は動的リンクで呼ぶ（`/` の無い名前は `/usr/lib` の下）。踏み台は `LinuxThunk` と同じ。`.so` の Declare は未対応 API として扱う
- **書き出し**（`MachoWriter` / `MachoLink`）: RVA は PE と同じで、`&H1_0000_0000` に置く。IAT のスロットは rebase、`.dylib` の関数は bind で dyld が埋める。入口は `LC_MAIN`（`MacStub`）
- **窓**: `Forms`・N88 の画面・`x11gui`（badon）が開く。どれも Linux では X11・FreeType・fontconfig を呼ぶので、使っている関数だけを `Lx_XOpenDisplay` のような名前で `Include\mac` に作り、Cocoa と CoreText で動かす。上の層は Linux と同じコード
  - `MxLib.sbp`（宣言）・`MxDraw.abp`（画素に描く）・`MxFont.abp`（文字。ヒラギノ角ゴ、N88 は Menlo）・`MxWin.abp`（`NSWindow`。画素を `CALayer` の `contents` にする）・`MxEvent.abp`（`NSEvent` を `XEvent` に）
  - `Declare` の `Lib` に `"AppKit.framework"` と書くと `/System/Library/Frameworks` のものを取り込む。`libc.so.6` / `libm.so.6` は `libSystem` に読み替える。ほかの `.so` の関数は `Lx_<関数名>` があればそれを呼ぶ
  - Cmd は Ctrl と同じに見せる。Cmd+Q と Cmd+W は閉じるボタンと同じ
  - 画面の無い所（ssh など）と、環境変数 `DISPLAY` が空のとき（`DISPLAY= ./prog`）は窓を開かない。N88 は端末で動く
  - 無いもの: 日本語の入力（IME）、クリップボード、Retina の細かさの文字（点をそのまま拡大する）、`.app` の形
- N88 の端末版（`INKEY$` / `INPUT$` の端末のモードは `MacSysIoctl` が Linux の `termios` の形に写す）
- **テスト**: `build_test_mac.ps1` が `test\linux`・`test\mac` と共通の `test\*.abp` を `-mac` で作り（Windows の窓を使うもの、Windows だけの API を呼ぶもの、`-sjis` は除く）、mac の上で `run_test_mac.sh` が動かす。`run_pty.py` は端末の中で動かしてキー入力を確かめる。`-Arch arm64` で `-mac-arm64` のものを作る（mac の 2 つの `.sh` には 2 番目の引数に `arm64`）。CI の mac は署名が壊れていても動いてしまうので、署名は `codesign --verify --strict` で確かめる。窓を開くテストは `run_gui_mac.sh` が動かし、サンプルの画面も撮る（Actions の成果物 `gui_shots_*`）。名前が `mac-` で始まるブランチに push すると GitHub Actions（`mac.yml`）が全部を回す
- **セルフホスト**: `actba64.pj` と `src\rc\rc.pj` を `-mac` で作れば、mac で動くコンパイラーと rc になる（隣に `Include` を置く）。`build_selfhost_mac.ps1` が Windows でそれと比べる相手を作り、mac の `run_selfhost_mac.sh` が、mac の上で出したもの（`-mac` の自分自身・rc・Windows の PE・Linux の ELF）が Windows で出したものとバイト単位で同じことを確かめる
- mac 版のコンパイラーが出したファイルには実行の印が付く（`LxMakeExec`）

## 3. リリース一式（`release\`）

リポジトリ根で実行する。

```powershell
.\release_build.ps1                 # actba64 ブートストラップ → rc.exe → ProjectEditor → ProjectCmd → abdbg → release\
.\release_build.ps1 -SkipSelfHost   # 既存 stage2 を使い、rc.exe・エディタ・ProjectCmd・abdbg の再コンパイルとコピーのみ
.\release_build.ps1 -SkipCompare
```

| パス | 内容 |
|---|---|
| `release\ProjectEditor.exe` | エディタ（64bit GUI） |
| `release\actba64.exe` | コンパイラ（既定 64bit、`-actba32` で 32bit） |
| `release\rc.exe` | リソースコンパイラ（`actba64.exe` が起動する） |
| `release\abdbg.exe` | デバッガー（[debugger.md](./debugger.md)） |
| `release\ProjectCmd.exe` | プロジェクトの作成・RAD のコードの生成・名前の変更（[projecteditor.md §7.2](./projecteditor.md#72-ab4-プロジェクト作成と-projectcmd)） |
| `release\Include\` | `src\Include` のコピー |
| `release\help\` | エディタ向け HTML ヘルプ |
| `release\templates\` | DirectX 11 のプロジェクトの雛形（ProjectCmd が読む） |
| `release\readme.txt` | 利用者向けの説明書（リポジトリ根の [readme.txt](../readme.txt) のコピー） |
| `release\actba_lang_ja.csv` | コンパイラのメッセージの日本語訳（消せば英語。[§メッセージの言語](#メッセージの言語)） |
| `release\actba64_jsrt.js` | `-js` / `-wasm` が出力に埋め込む実行時ライブラリー（`actba64.exe` の隣に置く） |
| `release\ProjectEditor_lang_*.csv` | UI 言語パック（既定は英語組み込み） |
| `release\keywords.txt` | エディタのハイライト予約語（1 行 1 語） |
| `release\setting.ini` | `Language=ja` 等（ファイル無し / `en` なら英語） |

`Include` の正本は [`src/Include`](../src/Include) のみ。`VoidPtr` は `*Byte`（ポインタ幅は **コンパイル対象** に従う: 既定 8、`-actba32` で 4）。

`Include\default` の Win32 の定数の値は Windows SDK のヘッダーから作る。`python tools/gen_win32_consts.py` が今の値と SDK の差を報告し、`--write` を付けると書き換える（Windows SDK と MSVC が要る）。定数を足すときは、`.sbp` に `Const` を書いてからこれを動かす。

`Type` の大きさと、メンバの位置と幅も SDK に合わせる。`python tools/gen_win32_types.py` が 64bit と 32bit の差を報告し、`--write` を付けるとテスト（`test\t_sdk_types*.abp`）を作り直す（Windows SDK と MSVC、`build.ps1` で作った stage2 が要る）。`Type` を足すか直したときは、`build.ps1` のあとにこれを動かす。64bit で 8 バイトになる整数のメンバは `_System_ULongPtr` / `_System_LongPtr`（32bit では `DWord` / `Long`）で書く。

前提:

- 初回は `src\actba64\bin\stage0\actba64.exe`（AB4.20）があること
- `src\projecteditor\Callback.wbp` と `MakeWindow.wbp` があること
- `release\ProjectEditor.exe` を起動したままだと上書きに失敗することがある

`release\` は `.gitignore` 対象（`bin\` と同様）。

### 配布 zip とリリースの下書き

GitHub の Actions で「Release draft」（`.github/workflows/release.yml`）を main で動かし、版の番号（`0.3.3` など）を入れる。CI と同じ手順でビルドとテストをし、`release\` を固めた `actba<版>.zip` を付けたリリースの下書きを作る。本文は [release-notes.md](./release-notes.md) のその版の節。先に `src/projecteditor/MainWnd.sbp` の `PE_VERSION` とその節を用意しておく。下書きを確かめて公開すると、タグが付く。

---

## 4. よくある失敗

| 症状 | 対処 |
|---|---|
| `stage0 missing: ...\actba64.exe` | AB4.20 で `actba64.pj` を `bin\stage0\` にビルドする |
| stage1 vs stage2 が DIFF | ソース変更直後など。`-SkipCompare` で継続し原因を調査 |
| テストで `compiler not found` | 先に `.\build.ps1`（または `-Rebuild`） |
| `ProjectEditor RAD file missing` | `Callback.wbp` / `MakeWindow.wbp` を `src\projecteditor\` に置く |
| `copy failed ... release\ProjectEditor.exe` | エディタを終了してから再実行 |
| ほぼ全テストが `build failed (exit=1)`・コンパイラ出力が空 | `Include` が見えていない／読み込み中に異常終了。`.\build.ps1`（コピー込み）をやり直すか、`Test-Path bin\stage1\Include\default\default.idx` を確認 |
| 途中まで PASS のあと大量に `build failed (exit=0)`、または PowerShell が `actba64.exe` を「認識できない」 | 実行中に `bin\<stage>\actba64.exe` が消えていることが多い（Windows Defender 等の隔離）。`Test-Path bin\stage1\actba64.exe` を確認し、リポジトリまたは `src\actba64\bin` を除外リストへ追加してから `.\build.ps1` → `.\run_test2.ps1` をやり直す |
| `warning: not found: Include\default\default.idx` | 上記 Include 検索パスを確認。正本欠落か、カレントが想定外 |
| AB4.20 で `すでに定義されています`（`WM_*` / `WS_*` / `LB_*` など） | その定数は [`src/Include/default/WinConsts.sbp`](../src/Include/default/WinConsts.sbp) に置く。エディタの `.sbp` へ再 `Const` しない（AB4.20 の標準ヘッダと重なる） |

---

## 5. ProjectEditor

操作仕様は [projecteditor.md](./projecteditor.md) です。`release\ProjectEditor.exe` は 64bit の MDI エディタで、隣の `actba64.exe` を呼びます。

標準ヘッダの正本は [`src/Include`](../src/Include) です。`release_build.ps1` が `release\Include` へコピーします。ProjectEditor 専用の Include コピーはリポジトリに置きません。

AB 4.20 と actba64 の両方で組むソースでは、AB 4.20 の標準ヘッダが既に持つ Win32 定数を `.sbp` に書きません。actba64 向けの共有定義は `WinConsts.sbp` に置き、`default.idx` が自動挿入します。

ProjectEditor を AB 4.20 でビルドするときの道具が 2 つあります。`python tools/ab4_literals.py` は、AB 4.20 が Shift_JIS として読むと閉じなくなる UTF-8 の文字列リテラルを探します（`--fix` で直す）。`python tools/ab4_stage.py` は、コンパイルが止まる場所を探すために、手続きの中身をコメントにした写しを `bin\ab4min` に作ります。
