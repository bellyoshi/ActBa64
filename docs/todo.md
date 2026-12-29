# 未実装・今後の作業

実装状況の正本は [language.md](./language.md)。ActiveBasic との差分の詳細は [different.md](./different.md)。AB 4.20 と同じ挙動の既知の問題は [known.md](./known.md)。

**AB 4.20 ヘルプ（テキスト）:** ローカル参照 `docs/ActiveBasic4.20.md`（gitignore）。本書は BasicHelp.html の抽出であり、以下はその記載と ActBa64 実装の差分メモ。

**意図的に対応しない（todo 対象外）**

- DirectX 9 / `d3d9types.sbp` / `dx_graphics.sbp`（D3D9）— 代わりに **D3D11**（`Include/d3d11/`・サンプル `dx_d3d11.sbp`）
- AB 4.24 の BasicCompiler にも無いもの（AB 4.20 のヘルプにはあっても、4.24 の互換には要らない）: `On Error` / `Resume`、ネストした手続き（4.24 は落ちる）、値を持つ `#define`、代入先の `Mid$`、`Swap`、`Static` 変数、`Enum名.メンバ`

## 実装優先度

判断の目安: **4.20 資産の移植しやすさ**、**Win32/COM/D3D11 サンプルの完成度**、**言語核の穴埋め**、**エディタ UX**。優先度は随時見直す。

| 段階 | 意味 |
|---|---|
| **P0** | 次に手を付ける候補。移植・CI・代表サンプルで詰まりやすい |
| **P1** | P0 の後。互換・生産性が上がるが代替手段あり |
| **P2** | 中長期。ゲーム/メディア/RAD や大規模 Include |
| **P3** | 低優先・方針未定 |

### P0 — 移植・基盤

（当面なし）

### P1 — 言語・相互運用

（当面なし。次は P2）

### P2 — 言語・型

- **`Const` の名前を含む整数の定数式**: `Const BIG = 3000000000` の `-BIG` や `BIG * 2` を 64bit で畳む（リテラルだけの式は済み）
- **`-actba32` のハンドルの符号**: `HANDLE` / `HWND` などと `VoidPtr` は、変数だけ符号無し。`Type` のメンバ・関数の戻り値・`x As HANDLE` はまだ符号つき（整数の式の符号と幅は v0.3.6 で AB 4.24 に合わせた。[language.md](./language.md#整数の式の型)）
- **`Byte` / `Word` / `Integer` で始まる式の代入**: 配列の要素・`Type` のメンバ・`Dim d = 式` へ入れるときに切り詰めるか、AB 4.24 で確かめる
- **関数ポインタの厳密シグネチャ照合**: 引数型の一致検査（`*Function` と間接 call、`Dim` した変数と `Type` / `Class` のメンバの実引数の変換は済み）。仮引数の関数ポインタも仮引数の型で変換する
- **`Field` の変数割り当て形**

### P2 — リソース・Win32

- **`#resource` の MENU / DIALOG / VERSIONINFO**: `LoadMenu` などで使う型付きリソース。ICON / BITMAP は `src/rc` の `rc.exe` で済み
- **Win32 `api_*.sbp` 増分**: 需要に応じ `Declare` / idx 追加（4.20 は 382 関数超。主要 API は `default.idx` + `Declare`）

### P2 — DirectX（4.20 の D3D9 + `dx_*.sbp` を D3D11 で段階的に）

AB4 プロジェクト作成の「DirectX11対応アプリケーション」（`InitProc` / `QuitProc` / `InputActionProc` / `RenderProc` の雛形）は済み。

| 4.20（D3D9 系） | メモ |
|---|---|
| `dx_SetDefaultLight` / `dx_SetLightOff` / `CMeshModel` / `CRectPolygon` | 済み（`Include\d3d11\dx_mesh.sbp`）。X ファイルはテキスト形式だけ・テクスチャは BMP だけ。バイナリの X ファイル・JPEG / PNG のテクスチャ・アニメーションはまだ |
| `CInputKeyboard` / `CInputMouse` | 済み（`Include\d3d11\dx_dinput.sbp`。`GetAsyncKeyState` で読む）。マウスのホイール（`lZ`）はまだ |
| `CAudio` / `CAudio3D` / `CListener` | 済み（`Include\d3d11\dx_sound.sbp`。XAudio2 2.9）。MIDI は MCI で Load / Play / Stop / IsPlaying だけ。エフェクトは鳴らす前の計算、3D に HRTF・コーンはない |
| `dx_ui.sbp` の UI ラッパ | キー・TextOut より上 |

### P2 — ProjectEditor の RAD

- **フォームデザイナ**（`Forms.sbp`、F12）: 窓と部品の位置・大きさ、ツールボックスでの部品の追加、Button のダブルクリックで `Click` を足す、部品の削除、名前と `Caption` の変更は済み。次は Button 以外のイベントの行の生成、窓の位置（`Left` / `Top`）、`Panel1.AddControl` のような部品に載せる部品（[projecteditor.md §12](./projecteditor.md#12-フォームデザイナ)）
- **AB4デザイナー**（`.wnd`）: 編集画面、イベント コード、`Callback.wbp` / `MakeWindow.wbp` の生成（`#USEWINDOW=1`）、`.idx` / `MainWnd.sbp` の作成、ImageBox の画像は済み。次は `BGCOLOR` の 3D FACE 以外の背景（白・黒・色・ビットマップ）（[projecteditor.md §7.1](./projecteditor.md#71-ab4-互換の-radusewindow1)）
- **Linux 版**: フォームデザイナと AB4デザイナーは無い（[projecteditor.md §14](./projecteditor.md#14-linux-版)）

### P2 — 出力形式（Mac と ARM64）

次の順に進める。

1. **Mac x64**（作業中）: 自己ホストまで通し、Mach-O と Windows API の代わりの土台を固める
2. **Linux ARM64**: ARM64 の機械語を、動いている ELF の上で作る。WSL の `qemu-aarch64` で試せて、不具合を機械語の側に絞れる
3. **Mac ARM64**: 1 の Mach-O と 2 の機械語を合わせる。x64 版を Apple Silicon で動かす Rosetta 2 は、広く使えるのが macOS 27 までの予定なので、x64 版だけでは長く使えない

Mac x64 のうちに気をつけること（ARM64 で作り直さないため）:

- CPU で変わる値（Mach-O の CPU 種別、ページの大きさ（x64 は 4 KB、ARM64 は 16 KB）、再配置の種類）を 1 か所にまとめる
- システムコールを直接呼ばず、libSystem を通す（macOS は番号の互換を保証しない）
- ad-hoc のコード署名を早めに入れる（ARM64 の Mac では、署名の無い実行ファイルは起動しない）
- 書き込みと実行を同時に許すメモリーを使わない

Mac 版の配り方:

- 署名は ad-hoc だけにし、Apple の Developer ID（有料の開発者登録）での署名と公証は当面しない
- `tar.gz` を `curl` で取る手順を案内する。Gatekeeper が止めるのは、ブラウザーなどが `com.apple.quarantine` の印を付けたファイルで、`curl` では普通付かない
- ブラウザーで落とした人には、`xattr -d com.apple.quarantine actba64` で印を外してもらう
- 既定は、ビルド済み一式の `tar.gz`。窓のアプリと、ソースから作りたい人には、`curl` で `actba64` とソース・`Include` を取り、スクリプトで自分自身とほかのツールをビルドしてもらう（手元でビルドしたファイルには印が付かない。Xcode も C コンパイラーも要らない）
- ad-hoc 署名は、コンパイラーが出力のときに付ける（ARM64 では手元でビルドしたものにも要る）
- 自分自身をビルドするときは、別名で書き出してから `mv` で置き換える（署名済みの実行ファイルを同じ場所で書き換えると、Apple Silicon では次の起動で強制終了されることがある）
- x64 版の間は、Apple Silicon では先に `softwareupdate --install-rosetta` が要ることがある、と案内に書く
- できたアプリをブラウザーや AirDrop でほかの人に渡すと、印が付いて止められる。相手にも同じ手順でビルドしてもらう

ARM64 の機械語は、IR に x64 のレジスターを前提にした命令（`OP_MOVQ_RAX_XMM0` など）があるので、最初は `rax` や `rcx` を ARM64 の決まったレジスターに割り当て、1 命令ずつ置き換える。分け方は、同じ IR から出している `WasmOpAlu` / `WasmOpMov` を下敷きにする。

Windows ARM64・`.obj` / `.lib`・Android / iOS・RISC-V は後回し（未定）。

### P2 — デバッガー

- `abdbg.exe` と ProjectEditor のデバッグ実行は済み（ブレークポイント・条件付き・ステップ・呼び出し履歴・変数のツリー・ウォッチ式。64bit と `-actba32`。段階は [debugger.md](./debugger.md#段階)）。次は Linux 版（ptrace）

### P3 — 保留

- **機械語の 8 MB の上限（`code too large`）を無くす**: 置き場所を `CompCodeCap`（`Compiler.abp`）で 8 MB に決めている。`AstStore.abp` や `IrBuild.abp` と同じく、足りなくなったら広げる形にする。`Emitter.abp` は書く前に `capacity` を見ているのでそこで広げられるが、場所が移るので、`cb->buf` のポインタを持ち続けている所が無いかを確かめる。8 MB を超えると、`rel32` の飛び先や `.data` の位置も試し直す
  - 文が 35 万行と 50 万行のソースは、4 分半たっても終わらなかった（30 万行は 16 秒で `code too large`。2026-12-30）。メモリーは 1.6〜1.9 GB 使っていた。原因はまだ調べていない。8 MB の上限と一緒に見る
- **mini ビルド**: AB4 で最初の 1 段を作るときだけ、`-mac` / `-linux` / `-js` / `-wasm` / `-debug` の出力の中身を外した小さなコンパイラーを作る。別のソースにはせず、同じソースから作る。[行を減らした写し](./build.md#コンパイラー本体は写しをビルドする)でも AB4 の行数の上限に近づいたらやる。2026-12-30 の試作では、37 ファイルの約 6,900 行が約 300 行になり（外から呼ばれる 41 個の手続きは中身を空にして残した）、AB4.20 / 4.24 ともエラー・警告なしでビルドでき、その mini で作ったフル版は v0.3.9 から作ったものとバイト単位で一致した。残りは、外した機能を頼まれたときにエラーにすること
- 4.20 の `#N88BASIC As EXE` / `IDNAME` 相当（実行ファイル名・サブシステム指定）。いまは `.pj` / CLI で代わりにする
- **Int64 / QWord を本物の型名として字句解析する**: いまは字句解析で Long / DWord に読み替えて印（`Tok.wide`）を付け、64bit を読める所が `ParseTakeWide` で印を使い、使われなかった印を `ParseWarnWide` が警告する。対応の抜けはもう無い（2026-12-03 に TypeDef の別名・`*Int64` の仮引数／戻り値／メンバ・Declare の戻り値まで埋めた）ので、作り直しても利用者の得は小さい。やるなら `ParseTakeWide` の約 10 か所と `"long"` / `"dword"` を名前で比べる約 18 か所を書き換え、`TyPrimSize` に 8 バイトで足す。対応し損ねた所が 8 バイトの枠を 32bit で読み書きして黙って誤るので、その場合はエラーにする仕組みが要る。型の扱いを別の理由でまとめて作り直すときに一緒にやる

---

## AB 4.24 との突き合わせ（2026-11-29）

AB 4.24 の BasicHelp.chm の目次と付属 Include（`basic\function.sbp` / `command.sbp` / `prompt.sbp`、`memory.sbp`、`system\string.sbp`）にある命令・関数を、小さなプログラムで ActBa64 と AB 4.24 の BasicCompiler の両方にかけた結果。

- **通ったもの**: `Abs` `Atn` `Cos` `Exp` `Fix` `Int` `Log` `Rnd` / `Randomize` `Sgn` `Sin` `Sqr` `Tan`、`CDbl` `CInt` `CSng` `CDWord`、`HIBYTE` `LOBYTE` `HIWORD` `LOWORD` `MAKELONG` `MAKEWORD`、`Space$` `String$` `InStr` `Val`（`&H` `&O` 指数）`Hex$` `Oct$`、`_splitpath`、`malloc` `calloc` `realloc` `free`、`memcmp`、`GetBasicColor`、`pow` `ipow` `ldexp` `rand` `srand`、`Set*` / `Get*`、`Print Using`、`Write`、`Dim` の初期値、多次元配列、`With`、`Enum`、`TypeDef`、`Private`。BasicHelp の Win32API の章の 449 項目は、ヘルプ側の綴り違いと MCI の定数を除き、すべて Include にある
- **ActBa64 に無いもの**: 上の P2 の DirectX 高レベル部品・`Field` の変数割り当て形・`#resource` の MENU / DIALOG / VERSIONINFO・RAD の残り
- **AB 4.24 にも無かったもの**: 上の「意図的に対応しない」に入れた

## AB 5.0 の言語機能

[activebasic-versions.md](./activebasic-versions.md) のとおり 5.0 は対応しないが、予定していた機能は少しずつ取り込む。AB 5.0 の `ablib\src\Classes` で使われている書き方を ActBa64 にかけた結果（2026-11-29）。

| 状態 | 項目 |
|---|---|
| 使える | `AndAlso` / `OrElse`、`#require`、引数つきの `Const`（`Const SQ(x) = ...`）、`/* */` のコメント、`Protected`、`Dim x = 値`（型を推定）、`Dim c As C(引数)`（コンストラクタに渡す）、`Delete` しない `New` |
| 使えない | `Namespace` / `Imports`、`Interface` / `Implements`、`Abstract`、`Delegate`、`Try` / `Catch` / `Finally` / `Throw`、`Foreach`、ジェネリクス（`Class List<T>`）、演算子の多重定義（`Function Operator +`）、`Static` のメンバーとメソッド、クラスの中の `Const`、`Nothing` / `Is`、`Return 値`、`SByte` / `Boolean` 型、`For` での暗黙の変数宣言、`Object` / `String` クラスと `System.*` のクラス群（`Console.WriteLine` など） |
