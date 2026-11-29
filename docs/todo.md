# 未実装・今後の作業

実装状況の正本は [language.md](./language.md)。ActiveBasic との差分の詳細は [different.md](./different.md)。AB 4.20 と同じ挙動の既知の問題は [known.md](./known.md)。

**AB 4.20 ヘルプ（テキスト）:** ローカル参照 `docs/ActiveBasic4.20.md`（gitignore）。本書は BasicHelp.html の抽出であり、以下はその記載と ActBa64 実装の差分メモ。

**意図的に対応しない（todo 対象外）**

- DirectX 9 / `d3d9types.sbp` / `dx_graphics.sbp`（D3D9）— 代わりに **D3D11**（`Include/d3d11/`・サンプル `dx_d3d11.sbp`）

## 実装優先度

判断の目安: **4.20 資産の移植しやすさ**、**Win32/COM/D3D11 サンプルの完成度**、**言語核の穴埋め**、**エディタ UX**。優先度は随時見直す。

| 段階 | 意味 |
|---|---|
| **P0** | 次に手を付ける候補。移植・CI・代表サンプルで詰まりやすい |
| **P1** | P0 の後。互換・生産性が上がるが代替手段あり |
| **P2** | 中長期。ゲーム/メディア/RAD や大規模 Include |
| **P3** | 低優先・方針未定。`On Error` など |

### P0 — 移植・基盤

（当面なし。次は P1）

### P1 — 言語・相互運用

- **`Integer` の大きさ**: ActBa64 は 4 バイト（`Long` の別名）、AB 4.24 は 2 バイト。2 バイトに合わせるか今のままにするかを決める（[different.md](./different.md#動作が異なるもの) に相違点として記載）
- **存在しないメンバーをエラーにする**: `Dim s As String` の `s.Length` や `s.Foo` がコンパイルを通り、でたらめな値（`1074019691` など）を返す。String や基本型の変数に `.名前` を付けたらエラーにする
- **Prompt 窓**: `basic\prompt.sbp` 相当（`Color`・Prompt 窓の `Locate` / `Cls` / `Inkey$` / `Input$`）。いまは `#n88basic` / `#prompt` の N88 画面だけ
- **`#console` と `#prompt` の同時指定**: `Locate` の二重定義でコンパイルエラーになる。後ろの指定を優先するか、分かりやすいエラーにする
### P2 — OOP・メディア・規模

- **ネスト手続き**（AB 4.24 の BasicCompiler もネストした `Sub` で落ちるので、4.24 の互換のためには要らない）
- **`Int64` / `QWord`** の `-actba32` の配列・Type のメンバ・Declare と関数ポインタの仮引数（スカラー・仮引数・戻り値・演算は済み）
- **符号無し演算**の AB 4.20 ルール完全化
- **DirectX 高レベル**: `CImage2D` / `CMeshModel` / `CRectPolygon`、`dx_input` / `dx_music` の D3D11・XAudio2 等への置き換え
- **`InitProc` / `RenderProc` 雛形**: `.pj` テンプレート化（RAD 全面再現の前段）
- **ProjectEditor の RAD**: F12 の切り替え、窓と部品の位置・大きさの書き戻し、ツールボックス（Button / Image / Panel / CheckBox / RadioButton / EditBox / Label / GroupBox）での部品の追加は済み。次は部品の削除・名前と Caption の編集・イベントの行の生成。AB4 互換の `.wnd` から `Callback.wbp` / `MakeWindow.wbp` を作るのは済み（`#USEWINDOW=1`、[projecteditor.md §7.1](./projecteditor.md#71-ab4-互換の-radusewindow1)）。`.wnd` の編集画面、背景色・ImageBox の画像、`.idx` / `MainWnd.sbp` の生成はまだ
- **Win32 `api_*.sbp` 増分**: 需要に応じ `Declare` / idx 追加

### P3 — 保留・非推奨に近い

- **`On Error` / `Resume`** — 現代コードでは優先低。デバッガ・明示チェックを推奨。AB 4.24 の BasicHelp の目次に無く、AB 4.24 の BasicCompiler でもエラーになる

---

## AB 4.24 との突き合わせ（2026-11-29）

AB 4.24 の BasicHelp.chm の目次と付属 Include（`basic\function.sbp` / `command.sbp` / `prompt.sbp`、`memory.sbp`、`system\string.sbp`）にある命令・関数を、小さなプログラムで ActBa64 と AB 4.24 の BasicCompiler の両方にかけた結果。

- **通ったもの**: `Abs` `Atn` `Cos` `Exp` `Fix` `Int` `Log` `Rnd` / `Randomize` `Sgn` `Sin` `Sqr` `Tan`、`CDbl` `CInt` `CSng` `CDWord`、`HIBYTE` `LOBYTE` `HIWORD` `LOWORD` `MAKELONG` `MAKEWORD`、`Space$` `String$` `InStr` `Val`（`&H` `&O` 指数）`Hex$` `Oct$`、`_splitpath`、`malloc` `calloc` `realloc` `free`、`memcmp`、`GetBasicColor`、`pow` `ipow` `ldexp` `rand` `srand`、`Set*` / `Get*`、`Print Using`、`Write`、`Dim` の初期値、多次元配列、`With`、`Enum`、`TypeDef`、`Private`。BasicHelp の Win32API の章の 449 項目は、ヘルプ側の綴り違いと MCI の定数を除き、すべて Include にある
- **ActBa64 に無いもの**: 上の P1 の項目、DirectX 9 の高レベル部品（下の表）、`Field` の変数割り当て形、`#resource` の MENU / DIALOG / VERSIONINFO、RAD の残り
- **AB 4.24 にも無かったもの**（互換の対象外）: `On Error` / `Resume`、ネストした手続き、値を持つ `#define`、代入先の `Mid$`、`Swap`、`Static` 変数、`Enum名.メンバ`

## AB 5.0 の言語機能

[activebasic-versions.md](./activebasic-versions.md) のとおり 5.0 は対応しないが、予定していた機能は少しずつ取り込む。AB 5.0 の `ablib\src\Classes` で使われている書き方を ActBa64 にかけた結果（2026-11-29）。

| 状態 | 項目 |
|---|---|
| 使える | `#require`、引数つきの `Const`（`Const SQ(x) = ...`）、`/* */` のコメント、`Protected`、`Dim x = 値`（型を推定）、`Dim c As C(引数)`（コンストラクタに渡す）、`Delete` しない `New` |
| 使えない | `Namespace` / `Imports`、`Interface` / `Implements`、`Abstract`、`Delegate`、`Try` / `Catch` / `Finally` / `Throw`、`Foreach`、ジェネリクス（`Class List<T>`）、演算子の多重定義（`Function Operator +`）、`Static` のメンバーとメソッド、クラスの中の `Const`、`Nothing` / `Is`、`Return 値`、`AndAlso` / `OrElse`、`SByte` / `Boolean` 型、`For` での暗黙の変数宣言、`Object` / `String` クラスと `System.*` のクラス群（`Console.WriteLine` など） |

---

## 言語・構文

| 項目 | メモ（AB 4.20 参照） |
|---|---|
| `On Error` / `Resume` | エラートラップ（4.20 制御命令とされるが、AB 4.24 の BasicCompiler はエラー） |
| プリプロセス自動定義 | `_WIN64` / `_AB_VER4` 等は有。`_DEBUG` は `-debug` のときだけ定義。`-debug` は `.abdbg` も書く（デバッガー本体は [debugger.md](./debugger.md) の D1 から） |
| `#resource` の MENU / DIALOG / VERSIONINFO | ICON / BITMAP は `src/rc` の `rc.exe`。その他の rc 文は未 |
| ネスト手続き | 4.20 は Sub/Function 内定義可とされるが、AB 4.24 の BasicCompiler は落ちる |
| 関数ポインタの厳密シグネチャ照合 | 引数型の照合は未 |
| `Int64` / `QWord` | 4.20 基本型一覧。64bit 出力と `-linux` は済み。`-actba32`（edx:eax の組）はスカラー・仮引数・戻り値・演算が済み、配列・Type のメンバ・Declare と関数ポインタの仮引数は 32bit として読み警告を出す（`Char` は `Byte`） |

## 数値・型

| 項目 | メモ（AB 4.20 参照） |
|---|---|
| 符号無し演算 | 4.20: 両オペランドが符号無し型なら符号無し演算 |
| `LongLong` / `QWord` / `Int64` 算術 | 64bit 出力と `-actba32` は済み |

## GUI・Win32・マルチメディア

| 項目 | メモ（AB 4.20 参照） |
|---|---|
| ProjectEditor の RAD | フォームデザイナは窓と部品の位置・大きさ、ツールボックスでの部品の追加（F12）。AB 4.20 の `.wnd` からの `Callback.wbp` / `MakeWindow.wbp` の生成は済み（`#USEWINDOW=1`）。`.wnd` を編集する画面と `MainWnd.sbp` の生成はまだ |
| `InitProc` / `QuitProc` / `RenderProc` / `InputActionProc` | 4.20 DirectX プロジェクトのフック。手書きメッセージループで代替 |
| Win32 `api_*.sbp` 全量 | 4.20 は 382 関数超。主要 API は `default.idx` + `Declare` |
| MENU 等の型付きリソース | ICON / BITMAP は対応。LoadMenu 向けは未 |

### DirectX（4.20 は D3D9 + `dx_*.sbp` → ActBa64 は D3D11 で段階的に）

| 4.20（D3D9 系） | ActBa64 | メモ |
|---|---|---|
| `dx_SetDefaultLight` / `dx_SetLightOff` | 未 | ライト |
| `CImage2D` / `CMeshModel` / `CRectPolygon` | 未 | 高レベル描画 |
| `CInputKeyboard` / `CInputMouse` | 未 | `dx_input.sbp`（DirectInput） |
| `CAudio` / `CAudio3D` / `CListener` | 未 | `dx_music.sbp` |
| `dx_ui.sbp` 等 | UI ラッパは未 | キー・TextOut 以上は未 |

## 標準ライブラリ

- BasicHelp の `basic\*.sbp` / `system\*.sbp` 相当を `.abp` として増やす（4.20 目録: `basic\function.sbp`, `basic\prompt.sbp`, `system\string.sbp` など）
- 4.20 の `#N88BASIC As EXE` / `IDNAME` 相当（実行ファイル名・サブシステム指定）は `.pj` / CLI で代替検討
