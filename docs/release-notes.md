# リリースノート

## 未リリース（v0.3.4 からの変更点）

### コンパイラー

- `-sjis` を足しました。内部の文字列を Shift_JIS（CP932）にし、無印の API（`SetWindowText`・`SendMessage`・`RegisterClassEx` など）を AB4.24 と同じく A 版にします。窓は ANSI の窓になり、リストビューなどの通知も A 版（`LVN_GETDISPINFO` など）で来るので、日本語も化けません。`_SJIS` を定義します。付けなければ今までどおり UTF-8 と W 版です。Windows の出力だけで、`-linux` / `-js` とは使えません。くわしくは [unicode-api.md](./unicode-api.md#sjis)。
- `-notifyansi` と `_NOTIFY_ANSI` をやめました。通知だけを A 版にするもので、文字列が UTF-8 のままなので日本語が化けていました。代わりに `-sjis` を使ってください。
- 文字列と数の取り違えを、AB4.24 と同じく `型が違います` のエラーにしました。前はコンパイルが通り、実行すると止まるか、番地の数になっていました。今まで通っていたソースがエラーになることがあります。
  - `String` に数を入れる: `s = 64`、`s = n`、`s = Len("a")`、`s = NULL`（空にするときは `s = ""`）。数を文字列にするには `Str$(n)` を使います。
  - 数の変数に `String` を入れる: `n = s`、`n = Left$(s, 1)`。文字列を数にするには `Val(s)` を使います。
  - `String` と数を比べる・計算する: `If s = 5 Then`、`s * 2`、`-s`。`s + n` は前からエラーでしたが、`n` が関数の戻り値・配列の要素・`Type` のメンバのときも調べます。
  - `"text" + n` や `n = "text"` のような文字列リテラルは、AB4.24 と同じく番地として扱うので、エラーになりません。
- 数と文字列リテラル（文字列の `Const` も）の比較 `If b = ex"\xFF" Then`（`b` は `Byte` や `t.m[i]` など）を、AB4.24 と同じくリテラルの番地と数の比較にしました。前は文字列の比較にして、数を文字列の番地として読みに行くので、実行すると止まっていました（FT232H-N64-Dumper の `if header.Title[0] = ex"\xFF" then`）。`String` や `*Byte` とリテラルの比較は、今までどおり中の文字で比べます。
- `Enum` の変数への代入を、AB4.24 と同じく調べるようにしました。入れられるのは、同じ `Enum` のメンバ・同じ `Enum` の変数（`Type` のメンバも）・同じ `Enum` を返す `Function` だけです。今まで通っていたソースがエラーになることがあります。
  - ほかの型の変数（`st = i`、`i` は `Long`）は `型が違います` のエラーです。
  - 数・式・別の `Enum` のメンバ・`Long` を返す `Function`（`st = 1`、`st = st + 1`、`st = i As E`、`Dim st = 1 As E`）は `列挙リストに登録されていません` のエラーです。
  - `i = st`（`Enum` を数へ）と、`Enum` の仮引数へ数を渡すのは、AB4.24 と同じく通ります。
- `Byte` / `Word` / `Integer` で始まる式を整数の変数へ入れると、AB4.24 と同じく、いちばん左の項の型で切り詰めるようにしました（`b = 200` で `d = b + 100` は 44、`d = b * 2 + 1000` は 120、`d = 1000 + b * 2` は 1400）。前はいつも 32 ビットで計算していました。今まで通っていたソースの結果が変わることがあります。切り詰めたくないときは `d = (b As Long) + 100` と書きます。
  - `+` `-` `*` と符号の反転は左の項の型を引き継ぎます。`<<` や `Or`、実数の入った式は切り詰めません。`Double` / `Single` / `Int64` への代入、関数の引数、比較、`Str$` も切り詰めません。
  - `d += x` は、`x` の値を `x` の型で切り詰めてから足します（`d = 5 : d += b * 2` は 149）。
  - いまは変数（`Function` の戻り値も）へ入れるときだけです。配列の要素・`Type` のメンバ・`ByRef` の仮引数・`Dim d = 式` へ入れるときと、`(b * 2) As DWord` の中は、まだ切り詰めません。
- 手続きの中の `Dim` を、AB4.24 と同じく通るたびに 0（`String` は空、初期値つきはその値）に戻すようにしました。ループの中の `Dim x As Long` は、前は前の回の値が残っていました。手続きの外の `Dim` は、数の変数は戻さず、初期値つき（`Dim z = 5 As Long`）は初めの 1 回だけ入れます（前は通るたびに入れ直していました）。手続きの外の `Dim s As String` は通るたびに空に戻します。
- `s = "n=" + n` や `Print "n=" + n` のように、文字列リテラル + 数を文字列として使うと、警告を出すようにしました。AB4.24 と同じく番地の足し算で、連結ではありません。つなぐときは `"n=" + Str$(n)` と書きます。`p = " A" + n`（`p` は `*Byte`）のように番地として使う所と、`MessageBox` など `Declare` した関数の引数では、警告は出ません。

### ProjectEditor

- Basic メニューに「文字列を Shift_JIS にする・AB4 互換(-sjis)」を足しました。入れると `-sjis` を付けて訳し、題名に `-sjis` が付きます。次に開いたときも覚えています。

## v0.3.4（v0.3.3 からの変更点）

引数の多すぎる呼び出しと `Do While` / `Do Until` を AB4.24 と同じくエラーにし、`Double` の条件の真偽を直し、AB4.24 のプログラム（HongKongArduinoClone・FT-GBADumper など）と比べて見つかった違いを直し、コード補完がキャレットの場所に合う候補だけを出すようにし、フォームデザイナで部品の削除と名前・`Caption` の変更をできるようにする更新です。

### コンパイラー

- 仮引数より多い実引数を渡すと、`"Three" のパラメータ指定が間違っています` のエラーにしました。`Sub` / `Function`・`Declare`・メソッド・コンストラクタ・関数ポインタの変数の呼び出しを調べます。前は余った引数を黙って捨てていたので、今まで通っていたソースがエラーになることがあります。引数が足りないときは、今までどおり 0 を渡します。
- 見つからない関数やメソッドを呼んだときのエラーが、`コード生成に失敗しました (AstToIr)` ではなく、ほかのエラーと同じ `エラー N 件` で終わるようにしました。
- `If` / `ElseIf` / `While` / `Loop While` / `Loop Until` の条件が `Double` の式のとき、真偽を間違えていたのを直しました。下位 32 ビットだけを見ていたので、1 / -1 / 65 / 0.5 などが偽になっていました。いまは AB4.24 と同じく 0.0 と比べます（-0.0 は偽）。`Single` の -0.0 も偽になります。
- `Not` に `Double` / `Single` を渡すと、`And` / `Or` と同じく、整数に切り捨ててから計算するようにしました。前はビット列をそのまま使っていました（AB4.24 では、実数の `Not` / `And` / `Or` はコンパイルエラーです）。
- `Do` の後ろの条件（`Do While 式` / `Do Until 式`）を、AB4.24 と同じく `"Do" のパラメータ指定が間違っています` のエラーにしました。条件を書けるのは `Loop` の後ろだけです（`Loop While 式` / `Loop Until 式`）。今まで通っていたソースは、次のように書き換えてください。
  - `Do While x … Loop` は `While x … Wend` にします。
  - `Do Until x … Loop` は、`x` が比較式なら `While Not (x) … Wend` にします（`x` が数そのものなら `While x = 0 … Wend`）。
  - 中の `Exit Do` / `Continue Do` は `Exit While` / `Continue While` にします。
- HongKongArduinoClone・FT-GBADumper などの AB4.24 のプログラムを AB4.24 と比べて見つかった違いを直しました。
  - クラスの中でオブジェクトなしに書いた `AddressOf(Method)` を、`AddressOf(obj->Method)` と同じく -actba32 では This を ECX で受ける入口にしました。`func(ThisCall(this), ...)` で呼ぶと引数が 1 つずれていました。
  - 関数ポインタの型の `ByRef` の仮引数に、値ではなくアドレスを渡すようにしました（変数・Type / Class のメンバ・`p->f(...)` のどの呼び方でも）。
  - `x As Char` を符号つき 1 バイトの変換にしました（`&HFF As Char` は -1）。`Dim c As Char` の変数は今までどおり 0〜255 です。
  - DWord の式（DWord の変数・メンバ、`&H80000000` のようなリテラル）の `>>` を符号なしのシフトにしました（`&H80000000 >> 4` は `&H8000000`）。
  - Type / Class のメンバの `*Word` / `WordPtr` の添字を 2 バイトずつにしました。`*WordPtr` / `*DWordPtr` のメンバと `Dim t[n] As WordPtr` の配列は要素をポインタ幅にしました（RGBALib の `CommandLineW` / `FilePathW` が動きます）。
  - `*BytePtr` の変数の `pp[i][j]`（`pp[i]` の指す先の j バイト目）を読み書きできるようにしました。
  - `' ---- 名前 ----` の形のコメントの後のエラーが、ファイル名と行ではなくコメントの文字で出ていたのを直しました。
  - 中身の無い `Virtual` だけの Class を継承した Class に、AB4.24 と同じく中身が 0 の書き換えられる vtable を持たせました。フィールドだけを足した Class も `New` できます。
  - 配列の要素の数より多い初期値（`Dim a[2] = [1, 2, 3, 4] As Long`）を、AB4.24 と同じく `初期データが不正です` のエラーにしました。前は配列の後ろのメモリへ書いていました。
- `Len(Byte の配列)` を、AB4.24 と同じく配列のバイト数にしました（`Dim b[16] As Byte` なら 17）。前は中の C 文字列の長さでした。中の文字列の長さが要るときは `lstrlen(b)` を使ってください（FT-GBADumper と比べて見つかった違い）。

### ProjectEditor

- バージョンを 0.3.4 にしました。
- コード補完（Ctrl+Space）が、キャレットの場所に書けるものだけを出すようにしました（[projecteditor.md §4](./projecteditor.md#4-編集)）。
  - `As`・`New`・`Inherits` などの後では、型だけを出します。
  - 文の先頭では、呼べる `Sub` / `Function` と命令を出します。変数は、語を打ちかけているときだけ出します。
  - 式の中では、変数・定数・`Function` などを出し、`Sub`・命令・`Type` は出しません。
  - `End`・`Exit`・`Declare`・`Public` などの後では、続けて書ける語だけを出します。
  - コメントと文字列の中では出しません。
- 補完の一覧は、自分のソースの名前と組み込みの語を先に、Include の名前を後に並べるようにしました。
- `MsgBox`・`Cls`・`Beep`・`ChDir`・`MkDir`・`Kill`・`Exec` などの命令も、補完に出るようにしました。
- フォームデザイナで、選んだ部品を消せるようにしました（Delete か右クリックのメニュー）。宣言と `InitializeComponent` の行、`WndProc` から処理を呼ぶ行をまとめて消します（[projecteditor.md §12](./projecteditor.md#12-フォームデザイナ)）。
- フォームデザイナで、部品の名前（F2 か右クリックのメニュー）と、部品とフォームの `Caption`（右クリックのメニュー）を変えられるようにしました。

## v0.3.3（v0.3.2 からの変更点）

`TRUE` / `FALSE` を、綴りどおりにしか読まないようにし、コモンコントロールの通知を AB4 と同じ A 版で受けられるようにし、出力する exe を小さく速くする更新です。

### ProjectEditor

- 色付け・補完・名前の変更のキーワードから `true` / `false` を外しました。`TRUE` / `FALSE` は Include の `Const TRUE = 1` / `Const FALSE = 0` で、`common\bool.abp` の `true`（-1）/ `false`（0）とは別のものです。補完には Include とソースの定義から出ます。

### 出力する機械語

書いたプログラムの動きは変えずに、同じソースから出る機械語を短くしました。`actba64.exe` 自身は約 2.4 MB から約 1.2 MB になりました。`-debug` を付けても付けなくても、最適化は同じです。

- 変数や引数の場所を指す命令を、近ければ短い形で書くようにしました。
- 手続きのスタックを、使う分だけ取るようにしました。前は手続きごとに 8 KB の余白を取っていたので、深い再帰でスタックがあふれやすくなっていました。
- すぐ次へ飛ぶだけの `jmp`、レジスターに残っている値の読み直し、同じ値の入れ直しなどを省くようにしました。
- 引数の渡し方を直しました。
  - x64 では、自作の `Sub` / `Function` / メソッドへの引数を、できるだけスタックに置かずに直接レジスターへ入れます。引数の場所は、呼び出しのたびではなく手続きの始めにまとめて取ります。
  - x64 で DLL を呼ぶとき、引数を xmm レジスターへも写すのは、`Declare` に `Double` / `Single` の引数か型の分からない引数（`...` など）があるときだけにしました。
  - `-actba32` では、引数を `push` で積みます。評価の順で結果が変わりうる引数は、今までどおり左から順に評価します。

### デバッガー

- 64bit の exe でも、戻り値を使わない呼び出し（`Show(a)` など）から戻ると、呼び出した行の途中ではなく次の文で止まるようにしました。32bit の exe と同じ動きです。
- `p` コマンドの添字に、変数や式を書けるようにしました（`p score[i]`、`p a(n - 1)`）。前は `p score[i]` が `score[0]` の値を出していました。
- ポインタの配列の要素から、`->` で指す先のメンバを見られるようにしました（`Dim mon[3] As *Monster` の `mon[k]->hp`）。0 のポインタの `->` は `null pointer` の誤りになります。

### コンパイラー

- 組込みの `TRUE` / `FALSE` を、大文字小文字の違う綴り（`True`、`true` など）では読まないようにしました。AB4.24 と同じく `"True" 無効な識別子です` のエラーになります。v0.3.2 では `Print True` も `Print true` も 1 を書いていました。ソースで `Const true = -1` などと定義した名前は、今までどおり使えます。
- Include の `Forms`（`CheckBox` / `RadioButton` / `Control` / `OpenFileDialog` など）とサンプルの viewerby2nd で書いていた `True` / `False` を `TRUE` / `FALSE` にしました（値は同じ 1 / 0）。
- `-notifyansi` を足しました。`_NOTIFY_ANSI` を定義し、Include の `DefWindowProc` / `DefFrameProc` / `DefMDIChildProc` が `WM_NOTIFYFORMAT` に `NFR_ANSI` を返すので、リストビューなどの通知が AB4 と同じ A 版（`LVN_GETDISPINFO` など）で来ます。ActBa64 の窓は Unicode なので、付けなければ今までどおり W 版（`LVN_GETDISPINFOW` など）で来て、`Case LVN_GETDISPINFO` だけを待つ AB4 のソースでは仮想リストビューに何も出ません。A 版では文字列を CP932 として読むので、日本語は化けます。日本語も出す W 版の受け方は [unicode-api.md](./unicode-api.md#api-別の詳細) にあります。
- `RGB` / `MAKELONG` / `MAKEWORD` / `LOWORD` / `HIWORD` / `LOBYTE` / `HIBYTE` に `Double` / `Single` の式（`Int(x)` など）を渡すと、値が壊れていたのを直しました。`Chr$` と同じく、整数にしてから組みます。
- `Const` のマクロ（`Const RGB(r, g, b) = ...` など）を展開するとき、`(r) As Long` の型と、`0.5` などの実数の値が落ちていたのを直しました。`Double` を渡した `RGB` が 0 になり、`Const HALF(x) = (x) * 0.5` も 0 になっていました。
- `And` / `Or` / `Xor` に `Double` / `Single` を渡すと、整数に切り捨ててから計算するようにしました。前はビット列をそのまま使っていて、`Int(d) Or 0` が 0 になっていました。
- 64bit の出力で、値を積んだまま関数を呼ぶとき（`"w " + Str$(CloseHandle(CreateFileA(...)))` のように文字列や Double の `+` の右辺で呼ぶときなど）、呼ぶ時点の rsp が 16 の倍数からずれていたのを直しました。`CreateFileA` などの API がアクセス違反で落ちていました。
- `Mid$(s, i, 1) = x` のような代入（Mid$ ステートメント。AB4.24 でも書けません）に、行番号つきのエラーを出すようにしました。配列でない名前に `名前(...) = 値` と書いたときも同じです。前は `codegen failed (AstToIr)` とだけ出て、どの行か分かりませんでした。
- `New` の引数の中に `New` を書くと（`New A(1, New A(2, 0))` など）、外側ではなく内側のオブジェクトが返っていたのを直しました。
- `As String` を返すメソッドの呼び出し（`a.T()`、`p->T()`、クラスの中の `T()`）を、文字列として扱わなかったのを直しました。`a.T() = b.T()` が中身ではなくポインタの比較に、`a.T() + b.T()` がポインタの足し算になっていました。
- `Inherits` で親の `Virtual` を写すとき、表を広げたあとの解放済みの領域から名前を読んでいたのを直しました。Class の多いプログラムで、ときどき `Override: no Virtual 'CreateHandle'` のようなエラーになっていました。
- `-js` を足しました。exe の代わりに JavaScript を出します。実行時ライブラリー（`actba64_jsrt.js`）を埋め込むので、Node やブラウザーでそのまま動きます。`node actba64.js` で ActBa64 自身をビルドでき、ネイティブと同じ exe になります。ローカル変数とレジスターは、できるだけ JavaScript の変数に置いて速くしています。
- `-js` の実行時ライブラリーに `Sleep` と `Date$` / `Time$` で使う API を足しました。
- `src/actba64/playground`: ブラウザーの中でコンソールプログラムをコンパイルして動かすページを足しました。

### ランタイム（String）

- 大きな大域の `String` 配列（`Dim a[480] As String` 以上）を MAIN のループで埋めると、終わらなくなっていたのを直しました。ループの先頭で毎回 String の回収をしていて、1 回の回収が 生きている String の数 × 調べる語の数 の手間だったためです。いまは String が前回残った数の 2 倍に増えるまで回収せず、どの String かは並べた表を二分探索して調べます。

### サンプル

- `samples/viewer` を `samples/viewerby2nd` に名前を変えました（元の Lazarus 版 ViewerBy2nd に合わせました）。
- `samples/viewerby2nd`: 動画（mp4 / avi / mov / wmv）を映せるようにしました。Lazarus 版の libvlc の代わりに Windows に入っている MFPlay（Media Foundation）を使うので、ほかの DLL は要りません。プレビューとスクリーンで同じ動画を開き、再生・一時停止・停止と、つまみでの位置の移動をそろえて行います。同じ動画をスクリーンにも出しているあいだ、プレビューは音を消します。動画には拡大・回転・ページはありません。
- `samples/viewerby2nd`: 設定を保存するようにしました。スクリーンのモニター・全画面かどうか・ウインドウのときの場所と大きさ・背景色・ファイルの一覧を、操作画面を閉じるときに exe と同じフォルダの `settings.ini`（Lazarus 版と同じ節とキー）に書き、次に起動したときに戻します。日本語のパスも残ります。無くなったファイルは、開けなかったファイルとして知らせます。
- `samples/viewerby2nd`: WebP の画像を開けるようにしました。GDI+ で読めない画像は WIC（Windows に入っているデコーダー）で読み、GDI+ の Bitmap に写すので、回転や拡大もほかの画像と同じにできます。透明なところは背景の色になります。WebP は Windows 11 なら初めから読めます（Windows 10 は「WebP 画像拡張機能」が要ります）。
- `samples/viewerby2nd`: SVG の画像を開けるようにしました。Direct2D（Windows 10 1703 以降）で一度だけ絵にします。`viewBox` があれば長い辺を 2048 画素に、無ければ `width` / `height` の大きさで描くので、大きく拡大するとぼやけます。Direct2D の SVG は `<text>` を描かないので、文字は出ません。
- `samples/viewerby2nd`: 「半ページずつ表示」を足しました（操作画面のチェックと、表示 > ページのメニュー）。A4 縦などの PDF を、ページの上半分 → 下半分 → 次のページの上半分の順に、「次へ」で半ページずつ映します。「前へ」は逆に戻り、「最後」は最後のページの下半分へ行きます。ページの表示は「3 / 10 ページ（上半分）」のようになり、最後のページの下半分では「次へ」を押せません。画像と動画には効きません。
- `samples/viewerby2nd`: 版を v2.0.1 にし、「ヘルプ > このアプリについて」に「Viewer By 2nd Monitor v2.0.1（ActBa64 版）」と出すようにしました。版の番号は `Version.sbp` の `APP_VERSION` だけにあります。
- `samples/iconedit`: 32x32 のアイコンを 1 ドットずつ描くアイコンエディタです（Win32）。16 色のパレットと色の選択ダイアログ、透明、左右・上下の反転、等倍と 2 倍の見本があります。32 ビット（アルファ付き）の .ico で保存し、32x32 の 24 / 32 ビットの .ico を開きます。
- `samples/Kame64Ico`: iconedit を MDI にし、「作業用」の子ウインドウを足したものです。WebP などの画像を開いて正方形の範囲を選び、32x32 に縮めてアイコンへ写します。.ico と画像は、ドラッグアンドドロップでもコマンドラインからも開けます。画像から写したアイコンは、縁を半透明のまま残します。日本語を含むパスの画像も開けます。
- `samples/browser`: 作って学ぶブラウザーのサンプルです（v0.0.8）。URL を分け、HTTP / https でページを取ってきて、HTML・CSS から DOM とスタイルを作り、レイアウトして窓に描きます。リンク・戻る・`<img>`・フォーム（GET / POST）・ダウンロードした exe の保存と実行に対応します。JavaScript のエンジンはバイトコードの VM と x64 機械語の JIT を持ち、ページの中で `-js` で出した ActBa64 自身をビルドできます。
- `samples/browserBy2nd`: `samples/viewer` と `samples/browser` を合わせたものです。操作画面で開いたページを、2 台目のモニターの全画面にも出します。2 台目が無ければ 960 x 540 の窓に出します。
- `samples/binedit`: ファイルを 16 進と文字で見て、1 バイトずつ書き換えるバイナリエディタです（Win32）。上書きと挿入、元に戻す、バイト列の検索、番地への移動があり、ファイルはドラッグアンドドロップでも開けます。開けるのは 64 MB までです。
- `samples/hexwar`: 六角マップの戦略ゲームです（Forms と GDI）。人が青軍、コンピューターが赤軍で、歩兵・装甲車・砲兵・戦車を生産して動かし、敵の首都を歩兵で占領するか、敵を全滅させると勝ちです。

## v0.3.2（v0.3.1 からの変更点）

N88 プロンプトの窓の `Input` で日本語を正しく入れられるようにし、`Byte` / `Word` / `DWord` の値を AB4.24 と同じにする更新です。

### ランタイム（N88 プロンプトの窓）

- `Input` の日本語入力で、IME の変換中の文字を入力位置に出すようにしました。
- `Input` で IME から確定した文字が化けていたのを直しました。
- `Input` の Backspace で、カーソルは戻るのに文字が消えなかったのを直しました。全角の文字は 2 桁ぶん消します。

### コンパイラー

- `Byte` / `Word` の変数・仮引数を、値の幅で切り詰めるようにしました（`255 + 1` は 0、Long の 300 を `Byte` に入れると 44）。
- `DWord` の `Print` / `Str$` を符号なしで書くようにしました（4000000000 は 4000000000）。
- 文字列リテラルと数の `+`（`"Hello" + 1` など）を、AB4.24 と同じくポインタの足し算にしました。`"Hello" + 1` は `"ello"` を指します。v0.3.1 ではこれも型が違いますのエラーになり、`GetByte(" A" + n)` のような AB4 のプログラムがコンパイルできませんでした。`String` の変数と数の `+` は、今までどおり型が違いますのエラーです。

## v0.3.1（v0.3.0 からの変更点）

ProjectEditor に「名前の変更」を足し、コンパイラーが見逃していた誤りをエラーにする更新です。

### ProjectEditor

- 右クリックのメニューに「名前の変更」を足しました。変数・手続き・メンバの名前を、プロジェクトの `#SOURCE` と `#include` 先のファイルでまとめて変えます。局所変数・仮引数は手続きの中だけ、メンバは変数の型をたどって区別します。Include の下のファイルは変えません。中身は `ProjectCmd -rename` です。
- やり直しで保存した中身に戻ったときは、題名に `*` を付けないようにしました。
- メッセージの窓を開いても、最大化した文書の窓を元の大きさに戻さないようにしました。

### コンパイラー

- 文字列と数を `+` / `&` でつなぐと、コンパイルエラー（型が違います）にしました。前はコンパイルが通って、実行したとたんに止まりました。
- 閉じる語の無いブロック（`For` に `Next` が無いなど）を、開いた行で「"For" - "Next" の相互関係が一致しません」のエラーにしました。対になるブロックの無い閉じる語も、その行でエラーにします。

## v0.3.0（v0.2.9 からの変更点）

ProjectEditor の貼り付けを速くし、サンプルに 3D の RTS と RPG を足した更新です。

### ProjectEditor

- 長いコードを貼り付けると時間がかかっていたのを直しました。貼り付けた文字を 1 バイトずつ入れ、そのたびに文書全体の行の表を作り直していたので、文書の長さ × 貼り付けたバイト数の手間がかかっていました。いまは一度にまとめて入れます。IME で確定した文字や補完・字下げで入る文字も同じです。

### サンプル

- `samples/rts`: 中世の 3D RTS の試作です（DirectX 11）。ユニットの選択・移動・戦闘、A* の道探し、敵の AI、木と食料を集めて城へ運ぶ農夫があります。
- `samples/rpg`: あくとばちゃんの RPG の試作です（GDI）。橋の BASIC パズル、機械語で EAX=42 にする扉、`Exit 42` のエンディングがあります。

## v0.2.9（v0.2.8 からの変更点）

エディターの入力を楽にする更新と、DirectX の Include（`Include\d3d11\`）に AB 4.20 の ABDX の 3D・音・DirectInput を足した更新です。AB4 の DirectX のプログラムを、同じ名前のまま移せます。

### DirectX（`Include\d3d11\`）

- **3D**: `CRectPolygon`（四角形）、`CMeshModel`（X ファイル）、`dx_SetDefaultLight` / `dx_SetLightOff` と、D3D9 の `SetLight` / `LightEnable` に当たる `dx_SetLight` / `dx_LightEnable`、`dx_SetAmbient` を足しました（`dx_mesh.sbp`）。光の計算は D3D9 の固定機能と同じ式を画素ごとにシェーダーでします。`dx_Init` は深度バッファも作り、`dx_Clear` が消します。`CImage2D` と `dx_DrawText` は深度に関係なく上に描きます。X ファイルはテキスト形式（`xof 0303txt`）だけで、Frame / FrameTransformMatrix・MeshNormals・MeshTextureCoords・MeshVertexColors・MeshMaterialList・Material・TextureFilename（BMP）を読みます（`dx_xfile.sbp`）。
- **音**: `CAudio` / `CAudio3D` / `CListener`（`Load` / `Play` / `Stop` / `IsPlaying` / `SetRepeats` / `SetPrimary` / `SetSecondary` / `GetFrequency` / `SetFrequency` / `SetEffect` / `SetPosition` / `SetVelocity` / `SetMinDistance` / `SetMaxDistance` / `SetOrientation` / `CommitSettings`）を、Windows に入っている XAudio2 2.9 で作りました（`dx_sound.sbp`）。DirectMusic の `EFFECT_*` は同じ名前のエフェクトを自前の計算で、3D サウンドは距離・左右・ドップラー効果の計算でします（`dx_sound_dsp.sbp`）。MIDI は MCI で `Load` / `Play` / `Stop` / `IsPlaying` だけ使えます。`SetVolume`（1/100 dB）も足しました。
- **入力**: `CInputKeyboard`（`GetState` と `DIK_*` の定数）と `CInputMouse` を、DirectInput ではなく `GetAsyncKeyState` で作りました（`dx_dinput.sbp`）。
- `dx_DrawText` を、テクスチャに描いて出すようにしました（D3D11 の窓に GDI で描いても `dx_Present` で消えていました）。文字列は UTF-8 として描くので、日本語も出ます（`dx_text.sbp`）。`dx_Init` は窓のクライアント領域を `ScreenX` × `ScreenY` に合わせます（`dx_FitWindow`）。

### ProjectEditor

- Enter を押したとき、次の行を字下げするようにしました。`If ... Then`・`For`・`While`・`Do`・`Select Case`・`Sub`・`Function`・`Class` などの行では 1 段下げ、閉じる文（`End If`・`Next`・`Wend`・`Loop`・`End Select`・`End Sub` など）がまだ無ければ下に入れます。`Else`・`ElseIf`・`Case` の行は字下げだけです。それ以外の行では前の行の字下げを引き継ぎます。
- プロジェクトを開くとき（AB4プロジェクトやフォームの新しいプロジェクトを作るときも）、起動したときに開いている空の文書など名前の無い文書を閉じるようにしました。何も入力していなければそのまま閉じ、変更があれば保存するか尋ねます。キャンセルするとプロジェクトは開きません。
- 「DirectX11対応アプリケーション（actba64独自）」の `dx_input.sbp` / `dx_music.sbp` が、上の `dx_dinput.sbp` / `dx_sound.sbp` を読むようにしました。説明の文も直しました（[projecteditor.md](./projecteditor.md)）。

### コンパイラ

- 64bit 出力で、ポインタと整数の定数（`0`・`NULL`・`65536`・`-1` など）の比較、ポインタどうしの比較を 64bit でするようにしました。これまでは下位 32bit だけを符号付きで比べていたので、DLL（既定の読み込み先 0x180000000）の中の文字列などのアドレスが負に見えて `p < 65536` が真になり、DLL の中で `GetOpenFileName` などの題や文字列が化けていました。上位 32bit だけが立つアドレスを `p = 0` が真と見ることもありました。ポインタと Long の変数の比較はこれまでどおりです。
- `.rc` に ICON 文が 2 つ以上あるとき、どの RT_GROUP_ICON も 1 つ目のアイコンの画像を指していたのを直しました（`LoadImage` で 2 つ目以降のアイコンを読んでも 1 つ目が出ていました）。
- `Single` と整数（リテラル・`Const`・`Long` の変数）を比べると、`Single` のビット列を整数として比べていたのを直しました（`If v > 25 Then` が `v` = 0.2 で真になっていました）。`If` の条件と、値としての比較（`b = (v > 25)`）の両方です。
- COM のメソッド（`Virtual` だけで本体のないクラスのメソッド）と関数ポインタの呼び出しで、`Single` / `Double` の引数を `Declare` の関数と同じく xmm レジスタにも入れるようにしました。これまでは整数のレジスタにしか入らず、XAudio2 の `SetVolume` や D3D11 の `ClearDepthStencilView` に値が届いていませんでした。COM のメソッドの `Single` の引数に `0.5` のような小数の定数をそのまま書くと、まだ `Double` のまま渡ります。`Single` の変数に入れてから渡してください。
- `Type` の変数の初期化子 `Dim v = [0, 2, -4] As D3DVECTOR` を書けるようにしました（AB 4.24 と同じ。これまでは `Type` の配列 `Dim vs[1] = [[0, 1, 2], [3, 4, 5]] As D3DVECTOR` だけでした）。ローカルでも使えます。入れ子の `Type` と配列のメンバも `[ ]` で書けます（`[1, [2, 3.5], [-4, 5, 6]]`。ActBa64 の拡張）。値の足りないメンバ・要素は 0 になります（ローカルの配列の初期化子も、残りの要素にスタックの残りが入っていたのを直しました）。
- `p As *Single` の要素 `p[i]`（仮引数の `*Single`、`Type` の `*Single` のメンバの添字も）を `Single` の変数に代入したり `Single` の仮引数へ渡したりすると、`Single` のビット列を整数として変換した値になっていたのを直しました（`x = p[1]` で `-2.25` が `-1072693248` になっていました）。`-actba32` も同じです。
- `Dim h As HGDIOBJ` のように無い型の名前を `As` に書くと、次の行で `syntax error` になっていたのを、`Dim` の行で `unknown type 'HGDIOBJ'`（日本語なら「型 'HGDIOBJ' が見つかりません」）と出すようにしました。`As *型名` と配列の `Dim a[3] As 型名` も同じです。

### Include

- `MCI_STATUS_PARMS` の `dwReturn` を Windows と同じく `DWORD_PTR` にしました。64bit で `dwItem` が 4 バイト前にずれていたので、`mciSendCommand(..., MCI_STATUS, ...)` が曲の長さや再生位置を返しませんでした。

### テスト

- `t_dx_xfile`（X ファイルの読み込み）、`t_dx_sound_dsp`（WAVE・エフェクト・3D サウンドの計算）、`t_dx_sound`（XAudio2 で鳴らす。音の出る機器がなければ何もしない）、`t_dx_dinput`（`DIK_*` と仮想キーの対応）、`t_single_cmp`、`t_single_ptr_elem`、`t_type_init_list`（と、エラーの `t_type_init_list_*`）、`t_err_dim_unknown_type`、`t_ptr_cmp64`、`t_iconres2`、`t_mci_status_layout` を足しました。

## v0.2.8（v0.2.7 からの変更点）

デバッガーにウォッチ式を足した更新です。

### ProjectEditor

- デバッグの窓の変数のツリーの右に、AB4 と同じ「ウォッチ式 / 値」の表を足しました。最後の行の `...` をクリックして式を打つと、止まるたびと呼び出し履歴の段を選ぶたびに、その値が出ます（整数は `3 (&H00000003)` のように 16 進も）。行はダブルクリック・F2 で直し、Delete で消せます。変数のツリーの項目は右クリックの「ウォッチ式に追加」でも足せます。式には変数（`a.x`、`p->y`、`arr(2)` など）と数を `+` `-` `*` `/` `\` `Mod` と括弧でつないだ計算も書けます（`a + b`、`arr(i + 1) * 2` など。[projecteditor.md §7.3](./projecteditor.md#73-デバッグ実行)）。
- 編集 メニューの「すべて検索」を外しました。検索と同じダイアログを開くだけだったためです。Windows 版では Ctrl+Shift+F も外し、すべて検索は検索ダイアログの「すべて検索」ボタンから使います。Linux 版は検索に「すべて検索」ボタンが無いので、Ctrl+Shift+F を残しています。
- 条件付きブレークポイントの条件にも、ウォッチ式と同じ計算が両辺に書けるようにしました（`i Mod 3 = 0`、`a(i + 1) > n * 2` など）。また、`p->x > 3` の `->` の `>` を比べ方と取り違えていたのを直しました。
- コード補完を足しました。Ctrl+Space で、キャレットの前の語で始まる名前（キーワード、文書・プロジェクト・Include の Sub / Function / 変数 / 型など）の一覧を出し、`a.b.` や `p->` の後ではその型のメンバ（`Inherits` の親の分も）を出します。上下で選び、Enter・Tab で入れます。Linux 版でも同じです（[projecteditor.md §4](./projecteditor.md#4-編集)）。
- AB4デザイナーで部品をダブルクリックすると、その部品の最初のイベント（押しボタンなら Click）のプロシージャへ移るようにしました。無ければ「イベント コード」と同じく `Sub` を足して `ProjectCmd -regen` を動かします（[projecteditor.md §12](./projecteditor.md#イベント処理)）。
- 定義へ移動を足しました。Shift+F12 か右クリックのメニューの「定義へ移動」で、キャレットの語の宣言（Sub / Function / 変数 / 型 / メンバ。`a.b` や `p->x` はその型のメンバ）の行を開きます。Include の宣言ならそのファイルを開きます。右クリックしたときは、選択が無ければその位置へキャレットを移すようにしました（[projecteditor.md §4](./projecteditor.md#4-編集)）。
- Windows 版で、マウスで選択範囲を広げているときなどに文書がちらついていたのを直しました。文書を裏の画像に描いてから一度に写し、ドラッグ中はキャレットの位置が変わったときだけ描き直します。
- デバッグの窓を横に広げ（初めの幅 720）、呼び出し履歴の下を左右に分けて、左に変数のツリー、右にウォッチの表を置きました。

### デバッガー

- abdbg に、ウォッチ式の値を求める `w <式>` コマンドを足しました。答えはいつも 1 行の `wv <値>` で、求められないときは `wv error: <説明>` です（[debugger.md](./debugger.md)）。
- ウォッチ式と条件付きブレークポイントの式を、コンパイラと同じパーサで読むようにしました。書き方・強さの順・数の読み方が、デバッグしているプログラムと同じになります。読めない式のエラー文はコンパイラと同じものになります（`expected ')'` など）。ウォッチ式では `=` `<>` `<` `<=` `>` `>=` で比べることもでき、真なら -1、偽なら 0 になります（数どうしだけ）。`And` `Or` `Xor` `Not` も、ActBa64 と同じくビットごとに求めます。`^` と `<<` `>>` も、ActBa64 と同じ幅で求めます（整数どうしの `^` は 32bit、`<<` `>>` は左の値が Int64 なら 64bit）。キャスト（`d As Long`、`x As Byte` など）も ActBa64 と同じく求め、Single の計算は Print と同じ 6 桁で出します。文字列（`"..."` と String の変数）も `+` と `&` でつなぎ、辞書順で比べられます。条件付きブレークポイントでも、文字列どうしを `<` `>` などで比べたり、`+` でつないだものと比べたりできるようになりました。関数も使えます（`Len`・`Mid$`・`Hex$`・`Abs`・`Val`・`InStr`・`VarPtr`・`GetDWord`・`MakeStr` など）。プログラムの関数も、デバッグしているプログラムの中で実際に呼んで値を出します（数・文字列・ByRef の引数、数か文字列の戻り値。例外が起きたときや 5 秒で戻らないときは、止まった所へ戻して `error:` を出します。Sub・メソッドは呼べません）。

### コンパイラ

- `Mod` の強さを AB 4.24 に合わせました。`* / \` より弱く、`+ -` より強くなります（`10 Mod 3 * 2` は 2 でなく 4。`a Mod b * c` は `a Mod (b * c)`）。これまでは `* / \` と同じ強さで左から計算していました（[language.md §5.1](./language.md#51-演算子)）。
- `Hex$` を AB4 と同じく大文字で返すようにしました（`Hex$(255)` は `ff` でなく `FF`）。Int64 / QWord の版も同じです。
- `#prompt` / `#n88basic` で、`Input` の後の `Input$(1)` や `Inkey$` が、`Input` を終えた Enter のキーをすぐに返していたのを直しました（`Loop Until Input$(1) = "Q"` がキーを待たずに回っていました）。`Input` の入力中に押したキーは残しません（Windows 版）。
- `#prompt` / `#n88basic` の `End` を、AB 4.24 と同じくすぐプロセスを終えて窓も閉じるようにしました（これまでは窓が閉じられるまで待っていました）。ソースの最後まで来たときは、これまでどおり窓が閉じられるまで待ちます。

### テスト

- abdbg の回帰テストに `watch` と `call`（ウォッチ式と条件からユーザーの関数を呼ぶ。64bit と 32bit）を、`src\dbgtest` にウォッチ式の値の書き方（`AbdbgWatchTest`）と、エディターのウォッチ式の一覧と問いと答えの組み方（`EditorDbgWatchTest`）を足しました。

## v0.2.7（v0.2.6 からの変更点）

ProjectEditor にプロジェクト全体を探す「すべて検索」を足した更新です。

### ProjectEditor

- **すべて検索**（編集 メニュー、Ctrl+Shift+F、検索ダイアログの「すべて検索」ボタン）を足しました。プロジェクトのソース全部（プロジェクトが無ければ開いている文書）から探し、一致した行をメッセージ窓に一覧で出します。一覧の行をクリックすると、そのファイルのその行へ移って一致を選びます（[projecteditor.md](./projecteditor.md)）。

### Include

- `CreateToolbarEx` のツールバーのヒントが文字化けしないようにしました。AB 4.20 のサンプル（TextEditor など）は `TTN_NEEDTEXT` で `lpszText` に文字列を入れて返しますが、UTF-8 のまま CP932 として表示されていました（[unicode-api.md](./unicode-api.md)）。

## v0.2.6（v0.2.5 からの変更点）

AB 4.20 の DirectX の `CImage2D` を D3D11 で使えるようにした更新です。全角スペースのエラーを分かる文にし、ProjectEditor のエディタで Tab キーが効くようにしました。

### コンパイラ

- 文字列と注釈の外に全角スペース（U+3000）があるときは、「全角スペースは文字列と注釈の外では使えません。半角スペースに直してください」のエラーを出すようにしました。これまでは「字句解析に失敗しました」だけで、何が悪いのか分かりませんでした。
- `If` / `ElseIf` / `While` / `Do` の条件の `And` / `Or` を、変数に入れたときと同じビット演算にしました（AB 4.24 と同じ）。これまでは条件の中だけ論理演算になっていて、`If 2 And 1 Then` が真、`state = 2 And 1 : If state Then` が偽と食い違っていました。両辺が比較（`a > 0 And b = 1` など）のときは結果が変わらないので、これまでどおり右辺を飛ばします。
  - 条件の `Not` も同じくビット反転にしました。`If Not x Then` は x が 1 のとき `Not 1` = -2 なので真です（これまでは偽）。`Const TRUE = 1` や Win32 の `BOOL` を返す API に `Not` を付けて判定しているときは、`If f() = 0 Then` に書き換えてください。中身が比較や `true`（-1）/ `false`（0）のときは変わりません。
  - `i < n And IsSpace(s[i])` のように、左辺の比較で右辺の読み出しを守る書き方は、右辺も読むようになります。比較どうしにするか、`If` を入れ子にしてください。コンパイラ自身のこの書き方は直しました。
- `TypeDef LONGLONG = Int64` / `TypeDef ULONGLONG = QWord` の別名を 64bit の整数にしました（別名の別名も）。これまでは「64 ビット整数には対応していません」の警告を出して 32bit の Long / DWord の別名にしていたため、DxLib の `As ULONGLONG` の引数などが 4 バイトになっていました。
- `TypeDef` した基本型の別名（`Byte` / `Word` / `Integer` / `DWord` / `Long` / `Single` / `Double` / `Char`、別名の別名も）を、元の型と同じに扱うようにしました（AB 4.24 と同じ）。これまでは大きさしか引き継がず、`TypeDef MyDW = DWord` の変数を Double へ入れると &HFFFFFFFF が -1 に、`TypeDef MyI = Integer` の変数は 40000 のまま（AB 4.24 は -25536）、`Single` の別名の変数は整数として扱われていました。Include の `D3DCOLOR` / `HIMC`（DWord）と `WCHAR` / `INTERNET_PORT`（Word）も同じく元の型になります。
- `*Int64` / `*QWord` を、仮引数・戻り値・Type / Class のメンバ・`TypeDef P = *Int64` でも 8 バイトの整数を指すポインタにしました。これまでは警告を出して `*Long` / `*DWord` として読んでいたため、`v[i]` が 4 バイトずつ読み書きしていました。

### ProjectEditor

- エディタで Tab キーを押すと、タブ文字が入るようにしました。これまでは何も入りませんでした。

### Include

- AB 4.20 の DirectX の `CImage2D`（2D の画像を描くクラス）を D3D11 で作り、`Include\d3d11\dx_graphics.sbp` から読むようにしました（`dx_image2d.sbp`）。`SetTexture`（BMP と透明色）・`SetColor`・`Draw`・`DrawStretch` が AB 4.20 と同じ書き方で使え、半透明の色も合成します。ProjectEditor で作る DirectX11 対応アプリケーションからもそのまま使えます（[language.md §7.6.1](./language.md#761-2d-の画像cimage2d)）。
  - 画像は BMP だけです（AB 4.20 も BMP 以外は `SetTexture` が 0 でした）。
  - 色は `D3DCOLOR_XRGB` と同じく赤が下位バイトです。`D3DCOLOR_ARGB` / `D3DCOLOR_RGBA` も足しました。
- `d3d11.sbp` にテクスチャ・シェーダー リソース ビュー・サンプラー・ブレンドの構造体と `ID3D11Device` / `ID3D11DeviceContext` のメソッドを足しました。

### テスト

- `t_lex_zenkaku_space`（文字列・注釈の外の全角スペースのエラー）を足しました。
- `t_and_bitcond`（条件の `And` / `Or` / `Not` がビット演算になること）を足しました。
- `t_int64_typedef`（`TypeDef` した Int64 / QWord の別名が 64bit になること）を足しました。
- `t_int64_ptr_more`（仮引数・戻り値・メンバ・TypeDef の `*Int64` / `*QWord`）を足しました。
- `t_typedef_prim`（基本型の別名が元の型と同じになること）を足しました。

### 内部の整理（動きは同じ）

- ProjectEditor の `MainWnd_OnChar` を 10 行以内に分けました（BackSpace・Enter・Tab を `MainWnd_CtrlChar`、普通の文字を `MainWnd_PrintChar`）。
- `CImage2D` の手続きを 10 行以内に分け、`dx_image2d.sbp`・`dx_img2d_bmp.sbp`（BMP を読む）・`dx_img2d_res.sbp`（D3D11 のリソースを作る）の 3 つのファイルに分けました。

## v0.2.5（v0.2.4 からの変更点）

AB 4.24 で書かれたプログラム（RGBA-CRT様が提供していただいたプログラムのさらにいくつか）を、書き換えずにコンパイルできるようにした更新です。ProjectEditor のデバッグ実行とメニューも直しました。

### コンパイラ

- 戻り値が `*T`（`Type` / `Class` へのポインタ）の `Function` とメソッドの中で、戻り値の変数（関数名）から `Func->x` でメンバを読み書きできるようにしました（AB 4.24 と同じ）。これまでは「`'x' というメンバーはありません`」のエラーでした。
- AB 4.24 の次の書き方をコンパイルできるようにしました。
  - `Type` の配列の初期化子 `Dim t[n] = [ [メンバ1, メンバ2, …], … ] As 型名`。要素の `[ ]` の値を `Type` のメンバへ書いた順に入れます（複数行・行末のコメント・最後の `,`・`Const` マクロも可）。`String` と `Type` のメンバはこの書き方では入れられません。
  - 配列の大きさの `SizeOf(型)`。これまではコード生成のエラーでした。
  - 配列の仮引数 `ByRef buf[n] As Byte`（`Word` / `Long` なども）。呼ぶ側の配列をそのまま受け、`buf`・`buf[i]`・`VarPtr(buf)` はどれも呼ぶ側の配列を指します（`[n]` の大きさは見ません）。
  - `VarPtr(s.member())` のように、メンバの後ろの空の `()`（その物）。

- `Declare` の `...`（`wsprintf` など）に渡す式が整数どうしの `/` だけで実数になるときは、AB 4.24 と同じく 0 方向へ切り捨てた整数で渡すようにしました（`wsprintf(buf, "%4d.%03d", t / 1000, t Mod 1000)` が `   0.047`）。これまでは double で渡したので `%d` がでたらめになり、ログの時刻が `1305670058.10679` のようになっていました。実数の変数・リテラル・関数を含む式（`d / 2`、`t / 1000 + d`）は今までどおり double です。

**互換性**: `printf` などの `%f` に整数どうしの割り算（`640 / w`）を渡していたなら、AB 4.24 と同じく整数になります。`640 / w As Double` や `640.0 / w` のように実数にしてください。

### ProjectEditor

- `#console` の行がないコンソールのプログラムも、デバッグ実行では新しいコンソールに出すようにしました。これまでは見えないコンソールを受け継ぎ、`Print` が表示されませんでした。
- デバッグ実行でパイプを作れなかったとき、先に作ったパイプのハンドルが閉じられずに残っていたのを直しました。
- ProjectEditor を閉じるとき、デバッグ・実行しているプログラムを停止ボタンと同じく止めるようにしました。これまでは閉じた後もプログラム（デバッグ中なら abdbg も）が動いたまま残っていました。
- ファイル メニューの「新しいフォーム」を、「ActBa独自PJ作成」の下のメニューに移しました。

### テスト

- `t_func_ret_ptr_udt`（`*T` の戻り値の変数のメンバ）、`t_ab4_syntax4`（Type の配列の初期化子・配列の大きさの `SizeOf`・配列の仮引数・`VarPtr(s.m())`）、`t_vararg_intdiv`（`...` に渡す整数どうしの `/`）を足しました。`t_vararg_dbl` の `640 / w` は AB 4.24 と同じく整数として確かめるように直しました。

### 内部の整理（動きは同じ）

- ProjectEditor の `EditorDbg.sbp` を整理しました（`b` / `d` に渡す場所の文字列・状態の戻し・メッセージの出し方をまとめた）。
- 停止の処理を、デバッグを終える `EditorDbg_StopDebug` と実行を止める `EditorDbg_StopRun` に分けました。
- AB 4.24 互換のために v0.2.4 と v0.2.5 で直したコンパイラの手続きを 10 行以内に分けました。節を作る手続きを `ParserNodeMake.abp`、AddressOf を `AstLowerAddrOf.abp`、呼び出しの実引数を `AstLowerArgEmit.abp`、メンバの表を引く手続きを `TypesFieldAt.abp` に分けました。

## v0.2.4（v0.2.3 からの変更点）

AB 4.24 で書かれたプログラム（RGBA-CRT様が提供していただいたプログラムのいくつか）を、書き換えずにコンパイルして AB4 と同じに動かすための更新です。ProjectEditor も使いやすくしました。`As` の掛かり方と `DWord` の比較が変わるので、下の **互換性** を見てください。

### コンパイラ

- AB 4.24 と同じく、`DWord` どうし（と `DWord` と 0 以上の整数）の比較を符号なしにしました（`&HBAADF00D > 1056` が真）。これまではいつも符号つきで比べていました。`Long` の変数や負の数と比べるときは、AB4 と同じく符号つきのままです。
- `Type` のメンバのポインタの配列の指す先を `m.f[i][j]` で読み書きできるようにしました（`Layer[2] As DWordPtr` の `MapData.Layer[il][MapCell]`）。これまではコード生成のエラーでした。メンバの `DWordPtr` / `BytePtr` などは `*DWord` / `*Byte` と同じ大きさの要素になり、`*HANDLE` のメンバの添字はポインタ幅にしました（これまでは 1 バイトずつでした）。
- `Const DX_PHI_F = 3.14159… As Single`・`Const X = A * (2.0 As Single)` を AB4 と同じく `Single` の精度へ丸めて計算するようにしました（これまでは後ろの `As Single` を無視し、式の中の `As Single` はエラー）。後ろの `As Byte` / `As Word` も効きます（`300 As Byte` は 44）。
- ブロックコメント（`/* … */`）の中の `#ifdef` / `#else` / `#endif` を指令として読まないようにしました（`/*#ifdef _AB_VER4 … #endif*/` が「`lex failed`」になっていました）。
- AB 4.24 と同じく、`As` 型を直前の項だけに掛けるようにしました（`^` と単項 `-` より低く、`*` / `+` / `Not` などより高い）。これまでは左側の式全体に掛けていたので、`(iy + cx) + (cy + ix) As Long * (h)` が `((iy + cx) + (cy + ix)) As Long * h` になり、マップの描画がずれていました（MPS_Draw）。`Const` の式と関数の引数の中も同じです（`Const C = 1.5 + 1.5 As Long` は 2.5）。
- `Declare` の `...`（可変長引数）に渡す `Double` / `Single` を C の `double` として渡すようにしました。`-actba32` では 8 バイト積み（AB4 と同じ。これまでは 4 バイトで、`printf` の `%f` が 0 になっていました）、`Single` は両方の出力で `Double` にします。
- `-actba32` で、DLL の関数の `Double` / `Single` の戻り値を x87 の `st0` から取り出すようにしました。これまでは取り出さず、`x = sin(1)` の値が違い、結果を捨てる呼び出しを 8 回より多くすると FPU のスタックがあふれて、そのあとの浮動小数の計算が 0 になっていました。
- 64bit 出力で、DLL の関数へ渡す `Double` / `Single` の引数を xmm レジスタにも入れるようにしました（Win64 の呼び出し規約）。これまでは `sqrt(2.25)` が 0 になるなど、DLL が正しい値を受け取れませんでした。
- 64bit 出力で、メインのループが 1 周ごとに文字列の GC を丸ごと動かしていたのを直しました。ループで文字列を作るかどうかの判定が、数のリテラルや名前の節の値を子の節の番号として読み、関係ない文をたどっていました。本体に文が 1 つでもあるループが 1 周 3.6 マイクロ秒かかっていました（100 万回で約 4 秒 → 約 30 ミリ秒）。
- `Sleep(-1)`（`INFINITE`）が AB4 と同じくずっと待つようにしました。これまではすぐ戻っていました。待つ間もウインドウのメッセージは処理します。
- AB 4.24 の次の書き方をコンパイルできるようにしました。
  - `Case "a", "b"` のように、`Case` に値を `,` で並べる。
  - `x As *Function(n As Long) As Long` と括弧なしの `x As *Function` へのキャスト、仮引数の `cb As *Function(...)` / `*Sub(...)`（メソッドの仮引数も）。関数ポインタの仮引数の `**T`（ポインタの値のまま渡す）と、`*Sub(...) As DWord`（`As` は読んで捨てる）。
  - `Class 8BitXXX` のように数字で始まる名前（`1e5` などの指数は数のまま）。
  - `Type` のメンバの大きさの `ELM(n)` と `[n, m]`（2 次元は大きさだけ）、後ろの手続きの中で書いた `Const`。
  - `Const F(x) = …` のマクロを、書いた場所（後ろのファイル・手続きの中）より前でも使う。実引数に `p->idx` や `a.b` のメンバも渡せる。
  - `Def 名前(仮引数) = 式`（1 行の `Function`。戻り値は `Long`）。
  - `a[i].f(...)` の関数ポインタのメンバの呼び出し、単項の `+`、`Function` の中の `名前() = 値`、`Write.ch = 5` のように文の語（`Write` / `Get` / `Put` / `Field`）と同じ名前の変数。
  - `Type` の配列のメンバの要素のメンバ（`h.e[i].ID`、メソッドの中の `e[i].ID` / `reg.ch[7].x`）。
  - メソッドの中で、クラスのフィールドを `For` の変数にする（`For index = 1 To n`）。
  - 関数ポインタのメンバを、配列の要素から（`arry[i].func()`）や `*T` のフィールドから（`k->Close(h)`）文として呼ぶ。`TypeDef H = *T` で宣言したフィールドの `h->x`。
  - `Class` の配列の要素のメソッドを呼ぶ（`object[i].func(...)`）。
  - メソッドより後ろで書いたフィールドをメソッドの中で使う（同じ名前の仮引数とローカル変数はそちらが先）。
  - 17 個以上の引数の呼び出し（上限を 16 から 32 にしました。`wsprintf` に 20 個渡すなど）。
  - `AddressOf(free)` / `AddressOf(calloc)` / `AddressOf(realloc)`。組み込みの代わりに、Include の `Memory.abp` の `AbRtFree` などを指します。
  - 関数ポインタの呼び出しで、実引数が Type の名前だけのとき（regdump_NES の `calloc2(size)`。`size` は Type `SIZE` を指します）。AB 4.24 と同じく 0 を渡し、警告を出します。式の中の Type の名前（`n = size`）は今までどおりエラーです。
- リソースコンパイラ（rc.exe）の `ICON` の行を 4 個から 32 個まで、アイコンの画像を 16 枚から 128 枚までにしました。
- `Function` / `Sub` のポインタの仮引数（`VoidPtr`・`BytePtr`・`*T`）へ `Type` の変数を渡すと、AB 4.24 と同じくその変数のアドレスを渡すようにしました。
- 省ける仮引数（`Sub F()(x As Long)` の後ろの括弧）をメソッド・コンストラクタ（`Dim x As C`・`New C`）の呼び出しで省いたとき、0 を渡すようにしました。これまでは 64bit でレジスタの残りが入り、RGBALib の `CommandLine`（`Sub CommandLine()(text As BytePtr)`）がコマンドラインを読めませんでした（関数の呼び出しは前から 0）。
- `Type` / `Class` の `*BytePtr` のメンバ（`table As *BytePtr`）の `table[i]` を、要素をポインタ幅として読み書きするようにしました。これまでは 1 バイトずつで、`CommandLine.GetCmd()` が空の文字列を返していました（`Dim` の `*BytePtr` は前から正しい）。
- `With` … `End With` があると、そこより後ろのエラーの行番号が 1 ブロックにつき 2 行ずれていたのを直しました。

**互換性**: `X As T` は AB 4.24 と同じく直前の項だけに掛かります（`a + b As Long` は `a + (b As Long)`）。式全体に掛けたいときは `(a + b) As Long` と括弧で囲んでください。また `DWord` どうしの比較は符号なしになりました（`&HFFFFFFFF > 0` が真）。

### ProjectEditor

- キーワードをダブルクリックすると、そのキーワードを選びます。
- Ctrl+Z（元に戻す）とやり直しで、カーソルがファイルの先頭へ飛ばなくなりました。変わった所にカーソルを置き、見える所までスクロールします。
- Home キーで行頭へ、End キーで行末へカーソルを動かします（Shift を押していれば選択を広げます）。
- 横のスクロールバーを足しました。長い行でカーソルが窓の外へ出ると、見えるところまで横へ動きます（Linux 版はバーを描かず、横へ動くだけです）。
- 検索の画面のタイトルが文字化けしていたのと、検索する語に日本語を入れると意味のない英字になっていたのを直しました。同じメッセージの処理を使うほかの画面（設定など）も、Unicode の処理にそろえました。
- デバッグの停止（Shift+F5・停止ボタン）で、動いているデバッグ中のプログラムも確実に終わらせます。デバッグ中にもう一度デバッグ実行すると、前のプログラムを終わらせてから始め直します（ブレークポイントで止まっているときは今までどおり続行です）。
- 「実行」で動かしたプログラムも、停止ボタンで終わらせられるようにしました（コンソールの窓 cmd.exe ごと終わります）。
- メッセージの欄は、文字を足すたびにいちばん下まで送ります（警告が多くても最後のエラーがすぐ見えます）。右クリックのメニューに「エラーだけ表示」（warning: の行を隠す。もう一度選ぶと戻ります）・コピー・すべて選択を足しました。

### Include

- `Memory.abp` に `AbRtFree` / `AbRtCalloc` / `AbRtRealloc`（`AddressOf(free)` などの行き先）を足しました。

### ドキュメント

- `migrate-ab4.md` と `language.md` に、`DWord` どうしの比較・メンバのポインタの配列 `m.f[i][j]`・`Const` の `As Single`・ブロックコメントの中の `#ifdef` の AB4 互換を書きました。
- `known.md` に、`As` を書かない `Dim` に文字列を入れると数が表示されること（`As` を省いた `Dim` は `Double`）を書きました。

### テスト

- `t_ab4_syntax2` / `t_ab4_syntax3`、`t_udt_ptr_arg`（ポインタの仮引数へ Type の変数）、`t_opt_param_meth`（メソッドの省いた仮引数と `*BytePtr` のメンバ）、`t_as_prec`（`As` の優先順位）、`t_vararg_dbl`（`...` の実数）、`t_decl_dbl_ret`（DLL の `Double` の引数と戻り値）を足しました。

### 内部の整理（動きは同じ）

- ソースの改行を CRLF にそろえ、`.gitattributes` でチェックアウト時に CRLF にしました（`.abp` `.sbp` `.pj` `.idx` `.ps1` `.rc`）。`actba64.pj` に 2 回書いてあったファイルを 1 回にしました。

## v0.2.3（v0.2.2 からの変更点）

AB 4.24 で書かれたプログラム（自分で作った vtable、`0x` を `&H` に置き換えたヘッダー、`Double` の `Const`、印刷ダイアログ など）を、そのままコンパイルして AB4 と同じに動かすための更新です。`-actba32` の宣言だけの `Virtual` の呼び出し方が変わるので、下の **互換性** を見てください。

### コンパイラ

- `-actba32` の `PRINTDLG` を、Windows（commdlg.h）と AB 4.24 と同じバイト詰めの 66 バイトにしました。これまでは `nCopies` の後ろに詰め物が入った 68 バイトで、`hInstance` から後ろの位置がずれ、`lStructSize = 66` と書いた AB4 のプログラムは正しく渡せませんでした。
- `DOCINFO` と `StartDoc` / `StartPage` / `EndPage` / `EndDoc` / `AbortDoc` を足しました（これまでは `-pAB2` だけ）。`StartDoc` は文書名などの UTF-8 をワイド文字にして W 版へ渡します。
- `Const DX_TWO_PHI = DX_PHI * 2.0` のように、`Double` のリテラルか `Double` の `Const` がある `Const` の式をコンパイルできるようにしました（AB 4.24 と同じく `Double` で計算します）。これまでは「`bad const expression`」のエラーで、`Const B = A * 2`（`A` が `Double`）はエラーにならずに 0 になっていました。
- `Const B = 3.5` のような `Double` の `Const` があると、大文字小文字だけ違う引数・ローカル変数（`b`）まで `Double` として読んでいたのを直しました。`Include` の `StrD$` のローカル `b` / `q` も巻き込まれ、`Const B` / `Const Q` が `Double` だと `Print` が何も出さないか止まりませんでした。
- AB 4.24 と同じく、`Const`・`Type`・`Type` のメンバの名前に `&` を書けるようにしました（`0x` を `&H` に置き換えたヘッダーの `Const POF_TRNSALP&HA = &H00040000`、`Type BITMAPINFO&HEADER`、`bi&Height As Long` など）。`&` の前後の空白は名前に入りません。`Const` の名前はほかの `Const` の式の中だけで使え（ふつうの文では AB4 と同じくエラー）、`Type` とメンバの名前はどこでも使えます。
- `LCMapString`（と `LCMAP_*`、`GetUserDefaultLCID` などのロケールの API）を足しました。UTF-8 の文字列をワイド文字にして W 版で変換するので、ひらがな → カタカナなども化けません。
- `With` の行の後ろにコメントがあると（`With RGB_DATA[0]'黒`）、中の `.x = …` の行がコメントとして読まれていたのを直しました。配列の要素では「`expected '='`」のエラーになり、変数ではエラーにならずに何も入りませんでした。
- `malloc` / `calloc` / `realloc` の大きさが `Double` / `Single` の式（`malloc(BufSize*1.5)` など）のとき、整数へ切り捨てて確保するようにしました。これまでは `Double` のビットをそのまま大きさとして渡したので、`-actba32` では 0 バイトしか確保されず、そこへ書き込むとヒープが壊れて落ちていました（64bit 出力でも落ちていました）。
- `-actba32` で、宣言だけの `Virtual` を自分で作った vtable から呼ぶ動きを AB 4.24 に合わせました。AB4 と同じく、`AddressOf(obj->Method)` で入れたメソッドは `This` を ECX で受け、`This` の後ろの最初の引数（捨て引数）にも `This` が入ります。これまでは `This` を 1 回だけ渡したので、捨て引数に 1 つ目の実引数が入り、引数が 1 つずつずれていました。AB4 と違い、引数の無いメソッドを呼んでも esp はずれません。64bit は今までどおりです。
- `-actba32` でも、配列・`*Int64` / `*QWord`・`Type` のメンバ（配列のメンバも）・`Declare` と関数ポインタの仮引数の `Int64` / `QWord` を 64bit の整数として扱うようにしました。これまではそこだけ 32bit として読み、警告 1102（`64-bit integers are not supported`）を出していました。`Type` の並びと `SizeOf` は 64bit 出力と同じです。
- `Dim` した変数の関数ポインタを呼ぶとき、実引数を仮引数の型へ変換するようにしました。これまでは変換せずに渡していたので、`*Function(d As Double)` へ整数を渡すと 0 になり、`-actba32` では `Double` の引数が 4 バイトしか積まれず、でたらめな値になっていました。
- `-actba32` で `Declare` の `Double` の仮引数を 8 バイトで積むようにしました（これまでは 4 バイト）。
- 行番号で始まる行（`100 Print "Hello"`）が「`expected end of statement`」のエラーになっていたのを直しました。同じ行に `:` なしで文を続けたらエラーにしたときに、行頭の行番号の後ろの文まで拒んでいました。
- 整数のリテラルだけの `-x`・`x + y`・`x - y`・`x * y` を 64bit で計算するようにしました。これまでは 4294967295 までのリテラルを 32bit のまま計算したので、`-3000000000` が 1294967296、`3000000000 * 2` が 1705032704 になっていました（64bit 出力と `-actba32` の両方）。また、`2147483648`〜`4294967295` のリテラルを `Double` へ入れると負の数になっていたのを、符号なしで読むようにしました（`d = 3000000000` が -1294967296 だった）。

**互換性**: `-actba32` で、宣言だけの `Virtual` の vtable へ `AddressOf(obj->Method)` を入れて呼ぶプログラムは、AB4 と同じく `Method` の最初の引数に `This` が入ります。v0.2.2 向けに捨て引数を消していたなら、AB4 と同じく捨て引数（`dummy As Long` など）を戻してください。64bit 出力は今までどおり捨て引数なしです。

### Include

- `LCMapString`・`DOCINFO` と `StartDoc` などの印刷の API・ロケールの API を足し、`-actba32` の `PRINTDLG` を 66 バイトにしました（上のコンパイラの項）。`-pAB2` の `ab2print.abp` は、default の `DOCINFO` / `StartDoc` を使うようにしました。

### テスト

- AB4 互換: `t_class_iface_ab4`（自分で作った vtable・`-actba32`）、`t_amp_name`（名前の `&`）、`t_const_dbl_expr` / `t_const_dbl_shadow`（`Double` の `Const`）、`t_with_comment`、`t_printdlg_docinfo`、`t_lcmapstring`、`t_malloc_dbl` を足しました。`t_class_iface_impl`（捨て引数なしの形）は 64bit だけで動かします。
- 64bit の整数: `t_int64_arrstore` / `t_int64_call` / `t_int64_member`（`-actba32` の `Int64`）、`t_int_lit_fold`（リテラルの畳み込み）、`t_lineno_stmt`（行番号の後ろの文）を足しました。

### 内部の整理（動きは同じ）

- `Integer` の 2 バイト化と `-actba32` の `Int64` で触った手続きを、10 行以内に分けました。
- `todo.md` を優先度の一覧 1 つにまとめました。

## v0.2.2（v0.2.1 からの変更点）

`Integer` を AB 4.24 と同じ 2 バイトにし、ProjectEditor の AB4 プロジェクト作成に DirectX11 対応アプリケーションを足した更新です。`Integer` の大きさが変わるので、下の **互換性** を見てください。

### コンパイラ

- `Integer` を AB 4.24 と同じ 2 バイトの符号つき整数（-32768〜32767）にしました（これまでは `Long` の別名の 4 バイト）。`SizeOf(Integer)` は 2 で、`Type` のメンバ・配列の並びも AB4 と同じ 2 バイトです。40000 を入れると -25536 になります。Win32 の `int` を受けていた `WSACleanup` の戻り値は `Long` にしました（[language.md §2](./language.md#2-型)）。
- 変数に無いメンバーを付けると、コンパイルエラーにしました（`Dim s As String` の `s.aroha`、`Dim a As Integer` の `a.Len`、`Type` に無いフィールド、`With` の対象が Type でないときの `.x`）。これまではエラーにならず、でたらめな値を読んでいました。
- `#console` と `#prompt`（または `#n88basic`）を両方書くと、「`#console と #prompt は同時に定義できません`」のエラーにしました。これまでは `Locate` の二重定義のエラーでした。
- 式の中で見つけたエラー（Private のメンバーなど）の場所が `default.idx(1)` になっていたのを、その文の行にしました。

**互換性**: `Integer` を 4 バイトとして当てにしていたコード（Win32 の `int` を `Integer` で受ける、32bit の値を入れるなど）は `Long` に直してください。

### ProjectEditor

- AB4 プロジェクトの作成に「EXE - DirectX11対応アプリケーション（actba64独自）」を足しました。AB 4.20 の DirectX 対応アプリケーションを D3D11 に置き換えたもので、作ってすぐコンパイルして動きます（`Include\d3d11\` を使う）。ProjectCmd に `-directX` を足しました（[projecteditor.md](./projecteditor.md)）。
- ヘルプ メニューにバージョン情報を足しました。

### Include

- `Include\d3d11\dx_graphics.sbp` に `D3D_OK` と `dx_RestoreDevice` を足し、`dx_Present` を結果を返す `Function` にしました。

### テスト

- `Integer` のテスト `t_int16`（64bit・`-actba32`）と `lx_int16`（`-linux`）を足しました。
- 無いメンバーと `#console` / `#prompt` のエラーを確かめるテストを足しました。

### 内部の整理（動きは同じ）

- ProjectEditor の `TextBuffer.sbp` を、行の計算と選択・カーソル移動の 2 つのファイルに分けました。
- コンパイラの `LowFreeAstBufs` を表ごとの解放に分け、D3D11 の `dx_graphics.sbp` の解放と初期化の失敗の処理をまとめました。

## v0.2.1（v0.2.0 からの変更点）

v0.2.0 で残っていた A 版の API を UTF-8 にそろえ、ProjectEditor の AB4 プロジェクト作成で作れる種類を増やした更新です。

### 文字化け

v0.2.0 に続けて、日本語のパスや文字列が CP932 になっていた API を UTF-8 にそろえました（[unicode-api.md](./unicode-api.md)）。戻り値の数え方は v0.2.0 の **互換性** と同じく UTF-8 のバイト数です。

- 印刷（`PrintDlg` / `PageSetupDlg` / `CreateDC` / `ResetDC`）を W 版にしました。日本語の名前のプリンターも開けます。`hDevMode` / `hDevNames` の中身はこれまでどおり A 版の形で、名前は UTF-8 です。
- `mciSendCommand` が、日本語や CP932 にない文字の入ったファイル名の音・動画も開けるようになりました（`MCI_OPEN` / `MCI_LOAD` / `MCI_SAVE` のファイル名と `MCI_INFO` / `MCI_SYSINFO` の答えが UTF-8）。
- 検索ダイアログ（`FindText`）を W 版にしました。日本語や CP932 にない文字（𠮷 など）の検索語も、呼び出し側のバッファへ UTF-8 で届きます。通知の `lParam` は呼び出し側の `FINDREPLACE` のままです。
- WinINet（`InternetOpen` / `InternetConnect` / `FtpGetFile` / `FtpSetCurrentDirectory` / `FtpGetCurrentDirectory` / `FtpFindFirstFile` / `InternetFindNextFile`）を W 版にしました。日本語のファイル名・フォルダ名を UTF-8 で扱えます。`FtpGetCurrentDirectory` の 3 つ目の引数は `*DWord`（`VarPtr` で渡す）です。
- 受け皿に入らない文字列を UTF-8 で切って書くとき、最後の文字が欠けていなくても 1 文字多く落としていたのを直しました。
- `SystemParametersInfo` でシステムのフォント（`NONCLIENTMETRICS` / `ICONMETRICS` / アイコンの題のフォント）を読み書きするとき、`lfFaceName` が UTF-8 になりました（「メイリオ」などを `CreateFontIndirect` にそのまま渡せます）。壁紙のパスも UTF-8 です。
- ステータスバーの `SB_GETTEXT` / `SB_GETTEXTLENGTH` / `SB_GETTIPTEXT` が UTF-8 を返すようになりました（長さは UTF-8 のバイト数）。
- コンパイラ・ProjectEditor を CP932 にない文字（𠮷 など）の入ったフォルダーに置いても動くようになりました（実行ファイルのパスを UTF-8 で読む）。ProjectEditor がコンパイラ・abdbg を起こすコマンドライン、N88 の一時フォルダー、新しいプロジェクトの一時フォルダーの片付けも W 版です。コンパイラが見せる見つからない `#include` のパスと、`-debug` のソースのパスも UTF-8 です。
- `GetProp` / `SetProp` / `RemoveProp` の名前と、`GetStartupInfo` の `lpTitle` / `lpDesktop` が UTF-8 になりました。
- ProjectEditor が自分で Declare していた W 版の API（メニュー・メッセージボックス・ダイアログ・フォルダーの選択・デザイナーのフォント）を、標準の UTF-8 のラッパーにしました。デザイナーのフォント名は UTF-8 で、31 バイトに入らないときは CP932 にします。
- `IsChar*` は 1 バイトを受けるので A 版のままです（ASCII だけに使ってください）。

### ProjectEditor

- AB4 プロジェクトの作成で「EXE - ベースなし」と「DLL - プロシージャ ライブラリ」を作れるようにしました。どちらも AB 4.20 が作るものとバイト単位で同じです。ベースなし・DLL では「Hello world! を表示」は灰色になります。ProjectCmd に `-noBase` / `-dll` を足しました（[projecteditor.md](./projecteditor.md)）。
- DLL のプロジェクトでは、デバッグのメニューとツールバーのデバッグのボタンを灰色にし、F5 / F10 / F11 でもデバッグ実行を始めません。
- メッセージの窓を MDI の子にして下に置きました。デバッグの窓は、デバッグが終わったら隠します。

### テスト

- UTF-8 の API のユニットテスト `PrintUtf8Test`・`FindTextUtf8Test`・`SpiUtf8Test`・`PropUtf8Test` を足しました。
- 音の出力デバイスが無いとき（CI）は MCI のテストを、プリンターが無いときと同じく飛ばします。
- CI（ANSI コードページ 1252・8.3 の短い名前の TEMP）で落ちていた `FileUtf8Test`・`ShellUtf8Test` を直しました。

### 内部の整理（動きは同じ）

- Linux 版 ProjectEditor の `UiX11.sbp` と `LxFrame.sbp` を、それぞれ 3 つのファイルに分けました。
- ツールバー・abdbg の `s` / `n`・AB4 プロジェクト作成のコードを整理しました。

## v0.2.0（v0.1.9 からの変更点）

Windows の API を UTF-8 にそろえた更新です。日本語や CP932 にない文字（𠮷 など）のパス・ファイル名・窓の文字列が化けなくなりました。あわせて 64bit の exe に例外の巻き戻し情報を出し、ProjectEditor にツールバーを足しました。パスや文字列を返す API の戻り値の数え方が変わるので、下の **互換性** を見てください。

### 文字化け

A 版の API をそのまま公開していて、日本語のパスや文字列が CP932 になっていた API を UTF-8 にそろえました（[unicode-api.md](./unicode-api.md)）。

- `CopyFile` / `MoveFile` / `DeleteFile` / `CreateDirectory` / `RemoveDirectory` / `SetCurrentDirectory` / `SetFileAttributes` / `LoadLibrary` は、UTF-8 のパスをワイド文字 API に渡します。CP932 にない文字（𠮷 など）のパスも扱えます。
- `GetCurrentDirectory` / `GetTempPath` / `GetWindowsDirectory` / `GetSystemDirectory` / `GetFullPathName` / `FindFirstFile` / `FindNextFile` は、パスやファイル名を UTF-8 で返します。
- `GetCommandLine` と `GetCmd` は UTF-8 を返します。`CreateProcess` は UTF-8 のコマンドラインをワイド文字 API に渡します。
- `GetEnvironmentVariable` / `SetEnvironmentVariable` / `GetComputerName` / `GetUserName` / `DragQueryFile` は UTF-8 で読み書きします。`OutputDebugString` も UTF-8 を渡せます。
- `FormatMessage` は、差し込みを使わないとき UTF-8 で返します。日本語の Windows のエラー文が `Print` で化けなくなりました。
- abdbg は、日本語のフォルダーにある exe もデバッグできます（パスを UTF-8 で受け、ワイド文字 API で起動します）。
- 無印の `GetMessage` / `PeekMessage` / `DispatchMessage` / `PostMessage` / `CallWindowProc` / `SetWindowLong(Ptr)` / `GetWindowLong` / `Get/SetClassLong` を W 版にしました。窓は Unicode なので、IME で入れた CP932 にない文字（𠮷 など）も `WM_CHAR` でそのまま届きます。`GWL_WNDPROC` で付けた手続きが受ける `WM_SETTEXT` などの文字列はワイド文字列になり、前の手続きへは無印の `CallWindowProc` で渡します。
- `MessageBox`（`MsgBox`）が CP932 にない文字（𠮷 など）も出せるようになりました。
- レジストリ（`RegOpenKeyEx` / `RegCreateKeyEx` / `RegSetValueEx` / `RegQueryValueEx` / `RegDeleteValue` / `RegDeleteKey`）が、キー・値の名前と文字列の値を UTF-8 で扱います。
- `SHBrowseForFolder` / `SHGetPathFromIDList` / `SHFileOperation` / `FindWindow` / `ShellAbout` / `PlaySound` / `GetDriveType` / `GetDiskFreeSpace(Ex)` / `ExtractIcon(Ex)` / `LoadCursorFromFile` を W 版にしました。
- ファイルを開く／保存ダイアログ（`GetOpenFileName` / `GetSaveFileName`）を W 版にしました。CP932 にない文字のファイル名も選べます。
- フォントのダイアログ（`ChooseFont`）を W 版にし、`GetObject` で読んだフォント名も UTF-8 で返します（以前は CP932）。
- `lstrcmpi` / `CompareString` / `CharUpper` / `CharLower` が、日本語や全角の英字を含む UTF-8 の文字列を正しく比べ・変えます。
- `RegisterWindowMessage` / `RegisterClipboardFormat` / `GetClipboardFormatName` / `SetComputerName` / `GetFileTitle` / `GetCompressedFileSize` / `CreateMailslot` / `ExtractAssociatedIcon` / `mciGetErrorString` を W 版にしました。

**互換性**: パスや文字列を返す API の戻り値と書き戻す値は、文字数ではなく UTF-8 のバイト数になります。サブクラスの手続きで `CallWindowProcA` を自分で Declare して使っているときは、無印の `CallWindowProc` に替えてください。CP932 のバイト列が返ると決めて自分で UTF-8 に直しているプログラムは、そのまま動きます（妥当な UTF-8 は直さない作りなら）。

### コンパイラ

- 64bit の Windows の exe / DLL に例外の巻き戻し情報（`.pdata`）を出します。OS が例外を配るときや `RtlCaptureStackBackTrace` で呼び出し履歴をたどれるようになり、NULL の参照などはデバッガー無しでも c0000005 で終わります。これまでは新しい Windows で c0000409 の fail fast になることがありました（[different.md](./different.md)）。`-actba32` と `-linux` は出しません。
- `Input` / `Input #` の読み先に配列の要素（`a[i]` / `a(i)` / `a[i, j]`）を書けるようにしました。
- 仮引数の `DWordPtr` などのポインタの別名（TypeDef の `*DWord` など）を `*T` として読み、添字で読み書きできるようにしました。
- 実数（Double）を `Long` / `Word` / `Byte` の配列の要素へ代入すると、切り捨てて入れます。

不具合の修正:

- `As String` の Type メンバ（`sa.name`・`p->name`・Class のメンバ）を `Print` すると、文字列ではなく数（文字列のポインタ）が出ていたのを直しました。連結（`sa.name + sa.name`）と比較も文字列として扱います。

### デバッガー

- ProjectEditor で、動いていないときに F10 / F11 を押すとデバッグ実行を始め、ソースの最初の文で止まります（abdbg の `n` / `s` を `r` の前に使ったときも同じ）。ステップで止まるのはユーザーのソースの文だけで、ライブラリの中のトップレベルの文では止まりません。
- abdbg: `Debug` 文でない `int3`（OS の中のものなど）では止めずに続けます。
- abdbg: 止めた例外を続けた後に c0000409 の fail fast が来たときは、プログラムを元の例外のコードで終わらせます（同じ例外で二度止まっていました）。

### ProjectEditor

- メニューの下にツールバーを足しました（Windows 版）。新規・開く・上書き保存 / 切り取り・コピー・貼り付け / 元に戻す・やり直し / 検索 / コンパイル・実行 / デバッグ実行・停止・ステップ オーバー・ステップ イン があります。ヒントはメニューの見出しと同じです。
- ファイル メニューの一番下に **終了** を足しました（閉じるボタンと同じく保存を尋ねます）。
- Basic メニューの「_DEBUG を定義」を外しました。`_DEBUG` はデバッグ実行（F5）で `-debug` を付けて訳すときに定義されます。

### ドキュメント

- [unicode-api.md](./unicode-api.md) を足しました（文字コードを扱う API の説明）。
- README の現状から、対応済みの `Int64` / `QWord`・指数表記のリテラル・`Single` の演算を外しました。
- 初期の試作を [bellyoshi/Actba64-prototype](https://github.com/bellyoshi/Actba64-prototype) に移したことを README と [index.md](./index.md) に書きました。
- リファレンスの LP64 に「Long and Pointer 64-bit」を添えました。

### テスト

- UTF-8 の API のユニットテスト `FileUtf8Test`・`SysUtf8Test`・`MsgWideTest`・`RegUtf8Test`・`ShellUtf8Test`・`MiscUtf8Test` を足しました。
- コンパイラのテスト `t_unwind_null`・`t_unwind_walk`・`t_input_elem`・`t_dwordptr_param_dbl_store`・`t_udt_str_print` を足しました。
- abdbg のテスト `step_start`・`brk_foreign`・`failfast` を足しました。
- CI のブートストラップのコンパイラを v0.1.9 に上げました。

## v0.1.9（v0.1.8 からの変更点）

デバッガーを足した更新です。ProjectEditor でブレークポイントを置き、1 行ずつ進め、変数の値を見られます。デバッガー本体の `abdbg.exe` も ActBa64 で書いています（[debugger.md](./debugger.md)）。

### デバッガー

ProjectEditor（[projecteditor.md §7.3](./projecteditor.md#73-デバッグ実行)）:

- メニュー バーに **デバッグ** を足しました。デバッグ実行 / 続行（F5）・デバッグの停止（Shift+F5）・ステップ オーバー（F10）・ステップ イン（F11）・ステップ アウト（Shift+F11）・ブレークポイントの設定 / 解除（F9）・条件付きブレークポイントがあります。
- 行番号の余白をクリックするか F9 でブレークポイントを付け外しします（赤い四角）。**条件付きブレークポイント**（例: `i = 5`、`s <> ""`）は橙の四角で、条件が成り立つときだけ止まります。行を足したり消したりすると、印もいっしょにずれます。
- F5 は `-debug` を付けて訳し、デバッガーで動かします。止まった行を黄色にし、メッセージウィンドウに止まった理由（ブレークポイント・ステップ・`Debug` 文・例外）を出します。
- **デバッグの窓**を足しました。上は呼び出し履歴で、段を選ぶとその行へ移ります。下は AB4 と同じく **グローバル / ローカル** のタブと変数のツリーで、Type・配列・Type へのポインタは + で開けます。整数は `65535(&HFFFF)` のように 16 進も出します。
- プログラムが落ちたときは、例外のコードと落ちた行で止まります（API の中で落ちたときは、その API を呼んだ行）。
- 64bit と 32bit（`-actba32`）の Windows の exe で使えます。Linux 版のエディタと Linux の exe ではまだ使えません。

abdbg.exe（デバッガー本体。リリースの `abdbg.exe`）:

- コマンドラインでも使えます（`abdbg [-console] prog.exe`）。標準入力のコマンドでブレークポイント（条件付きも）・続行・ステップ・呼び出し履歴・変数の値（`p a.x`、`p arr(2)`、`p pp->y` など）を扱い、答えを 1 行ずつ出します。

`Debug` 文:

- AB4 と同じく、デバッガーの下で動いているときにその行で止まります。デバッガー無しで動かしたときと、`-debug` を付けずに訳したときは何もしません。

### コンパイラ

- `-debug` を付けると、exe の隣にデバッグ情報 `.abdbg`（行の表・手続き・変数・Type）を書きます。exe の中身は `_DEBUG` の部分と `Debug` 文のほかは変わりません（`-linux` では書きません）。
- HANDLE / HWND / WPARAM / LPARAM / LONG_PTR / ULONG_PTR / SIZE_T / DWORD_PTR などを、ポインタ幅（64bit 出力では 64bit）の整数にしました。配列の要素の間隔もポインタ幅です。SIZE_T / DWORD_PTR の配列の要素を読むとコンパイルが止まっていたのも直しました。
- VoidPtr / LPSTR の配列・Type のメンバ・関数の戻り値の計算と、Print・Str$・Double への変換で、64bit の値が切れていたのを直しました（AB4.20 のサンプル SystemWatcher の物理メモリが負の値で出ていた件）。

### ProjectEditor

- プロジェクトのツリーにアイコンを出し、フォルダーのノードはフォルダーの絵にしました（Windows 版）。

### ドキュメント

- [debugger.md](./debugger.md) を足しました（デバッガーの作り、`.abdbg` の形式、abdbg のコマンドと答え）。
- README と [index.md](./index.md) に、ActiveBasic との互換性についての注意書きを入れました。

### テスト

- abdbg のテスト `src\abdbg\run_test.ps1`（12 本。64bit と 32bit）と、デバッガーのユニットテスト `src\dbgtest`（ProjectEditor と abdbg の窓を使わない部分）を足しました。CI と `check.ps1 unit` で回します。
- コンパイラのテスト `t_debug_info`・`t_voidptr_wide`・`t_handle_wide`・`t_sizet_wide` を足しました。
- Linux のテスト `lx_so_ret_cb` の期待値を、Double の有効 15 桁（`1.4142135623731`）に合わせました。

## v0.1.8（v0.1.7 からの変更点）

ProjectEditor のプロジェクトビューからソースを足す・外すことができるようになり、「プロジェクトを閉じる」を足した更新です。

### ProjectEditor

プロジェクトビュー（[projecteditor.md §6](./projecteditor.md#6-プロジェクト)）:

- 右クリックでメニューが出ます。Linux 版のリストでも同じです。
  - ルート（`.pj`）: **ファイルを挿入** — 選んだファイルを `.pj` のフォルダーからの相対パス（`sub\a.sbp`、`..\common\b.sbp` など。ドライブが違えばフルパス）で `#SOURCE` の最後に足します。もうプロジェクトにあるファイルは足しません。
  - ファイル: **プロジェクトから削除** — `#SOURCE` からその行を消します（ファイルそのものは消しません）。`#SOURCE` で最初の `.abp`（プロジェクトのメインファイル）なら「このファイルはプロジェクトのメインファイルです。」と出して確かめます。
  - ファイル: **プロパティ** — プロジェクト内のパス・フルパス・サイズを出します。
  - `.pj` は元の文字コードと改行のまま書き換えます。
- **ファイル → プロジェクトを閉じる** を足しました（ルートの右クリックにもあります）。プロジェクトの文書（`#SOURCE` と `.wnd`）を、保存していなければ「保存しますか」と尋ねながら閉じてから、プロジェクトを閉じます。キャンセルすると開いたままです。プロジェクトウィンドウの × も同じです。
- 開けるプロジェクトは 1 つだけにしました。別の `.pj` を開くときと、AB4プロジェクトを新しく作るときは、先に今のプロジェクトを閉じます（上と同じく保存を尋ねます）。これまでは一覧が差し替わるだけで、前のプロジェクトの文書は開いたまま残りました。

AB4プロジェクト作成:

- 「EXE - DOS プロンプト ベース」も作れるようにしました。N88 プロンプト ベースと同じ 4 つのファイルで、`<名前>.abp` に `#N88BASIC` ではなく `#console` を置きます。AB 4.20 で作ったものとバイト単位で同じです。コマンドラインでは `ProjectCmd -createPj <名前> -dos` です（[projecteditor.md §7.2](./projecteditor.md#72-ab4-プロジェクト作成と-projectcmd)）。

不具合の修正:

- 64bit 版で、プロジェクトを読み直すたびにプロジェクトツリーのノードが増えていきました（前の一覧が消えずに残っていました）。読み直すときに一覧を正しく消すようにしました。

### N88BASIC

- `n88graph.abp` を `#strict` で読んだときの暗黙の変換の警告を、`As` で明示して消しました。動きは変わりません。

### テスト

- ユニットテスト `ProjTreeTest` に相対パスの作り方と同じパスの比べ方を、`EditorNewFormTest` に `#SOURCE` から行を消す確かめを足しました。
- ユニットテスト `AB4ProjTest` に DOS プロンプト ベースの確かめを足しました。

## v0.1.7（v0.1.6 からの変更点）

手続きの `cdecl`、`*QWord` / `*Int64` のポインタ、Double の 15 桁の表示を足し、AB4 のコードを移すときの直し方をまとめた更新です。

### コンパイラ

- `Function 名前 cdecl(...)` / `Sub 名前 cdecl(...)` と、関数ポインタの `*Function cdecl(...)` / `*Sub cdecl(...)` を書けます（ActBa64 だけの書き方です）。`-actba32` では cdecl の手続きは引数を片付けずに戻り、呼んだ側が片付けます。C の `qsort` へ比較関数を渡せます。
- `*QWord` / `*Int64` のポインタ（変数・仮引数）を、添字で 8 バイトの整数を読み書きするポインタとして読みます。これまでは 64bit 出力でも `*DWord` / `*Long` として読み、警告 1102 を出して下位 32 ビットしか扱えませんでした。`QWord` の要素は符号なし、`Int64` は符号つきです。`-actba32` と Type メンバの `As *QWord` はまだ 32bit です。
- `Print` / `Str$` の Double を ActiveBasic と同じ有効 15 桁で書きます（`Print Sqr(5)` は `2.23606797749979`）。これまでは小数 6 桁に丸めていました。10^15 以上と 10^-4 未満は `1.5E+20` / `1.234E-5` の形です。
  - このため、誤差の残る計算の結果が `0` などのきれいな数にならないことがあります（`1` から `0.1` を 10 回引くと `1.38777878078145E-16` のような値）。

不具合の修正:

- `-actba32` で `Declare ... cdecl` の関数（`wsprintf` など）を呼んだ後、呼んだ側が引数を片付けます。これまでは `cdecl` を読み飛ばして stdcall と同じに呼んでいたので、繰り返し呼ぶとスタックが積み残しで溢れました。64bit 出力は元から同じ呼び方なので変わりません。
- `-actba32` の関数ポインタの呼び出しは、呼んだ後に `esp` を呼ぶ前の位置へ戻します。これまでは、型より引数の多い stdcall の関数を呼ぶとスタックがずれました。

### ProjectEditor

AB4プロジェクト作成:

- 「EXE - N88 プロンプト ベース」も作れるようにしました。`#N88BASIC` の `<名前>.abp` と `.idx`・`.pj`・`.wrk` の 4 つを書き、AB 4.20 で作ったものとバイト単位で同じです。コマンドラインでは `ProjectCmd -createPj <名前> -n88` です（[projecteditor.md §7.2](./projecteditor.md#72-ab4-プロジェクト作成と-projectcmd)）。

### ドキュメント

- AB4 のコードを移すときの直し方を [migrate-ab4.md](./migrate-ab4.md) にまとめました。宣言だけの `Virtual` の vtable を自分で埋めるコードは `Virtual` と `Override` に、引数の数が合わないコールバックは `cdecl` に書き換えます。

### テスト

- 回帰テスト `t_cdecl_func`、`t_cdecl32`、`t_class_override_cb`、`t_qword`、`t_qword_ptr`、`t_str_double15` を足しました。`t_for_double` は 15 桁の表示に合わせて直しました。
- ユニットテスト `AB4ProjTest` に N88 プロンプト ベースの確かめを足しました。

## v0.1.6（v0.1.5 からの変更点）

AB4デザイナーのイベント処理ダイアログを AB 4.20 に近づけた、小さな更新です。

### コンパイラ

- 式の中の `x As QWord` / `x As Int64` を 64bit への変換として読みます。`-actba32` でも 64bit です。`Long` は符号で、`DWord` は 0 で広げ、64bit どうしはそのままです。`-actba32` ではこれまで `As DWord` / `As Long` として読んでいたので、`lo Or (hi As QWord) << 32` のような書き方（RGBALib の `lengthQWord` など）で上位 32 ビットが消えていました。

### RAD（#USEWINDOW=1）

- TrackBar のイベント `OutOfMemory`、`ReleasedCapture`、`CustomDraw`（`NM_*`）を、AB 4.20 と同じく `WM_NOTIFY` で受けるようにしました。`ProjectCmd -regen` が作る `Callback.wbp` にも入ります（[projecteditor.md](./projecteditor.md#71-ab4-互換の-radusewindow1)）。

### ProjectEditor

AB4デザイナーのイベント処理ダイアログ:

- TreeView と ListView のイベントを AB 4.20 と同じ並びと概要で出します。ダイアログには `CustomDraw` と `ReleasedCapture` を出さず、ListView は `NM_` のものを先に、`LVN_` のものを後に並べます。
- TrackBar のイベント（上の RAD）を出します。
- HScrollBar / VScrollBar などのイベントの無い部品でも、音を鳴らすだけにせず、AB 4.20 と同じく空の一覧でダイアログを出します。
- ラベルのイベントの概要を「スタティック テキストが…」にしました。

不具合の修正:

- プロジェクトツリーで、選んだままのノード（文書をすべて閉じた後の `.wnd` など）をクリックしても開けませんでした。ダブルクリックでも開くようにしました（開いていれば前に出すだけです）。

### テスト

- 回帰テスト `t_int64_cast` を足しました。
- ユニットテスト `Ab4DesignTest` と `RadGenTest` に、TreeView / ListView / TrackBar / ラベルのイベントの確かめを足しました。

## v0.1.5（v0.1.4 からの変更点）

### ハイライト

- **ProjectEditor に AB4デザイナーが付きました。** AB 4.20 のウィンドウ定義ファイル（`.wnd`）を開くと、窓と部品を絵で出します。部品を道具箱から足す・動かす・大きさを変える・消すことができ、ID・キャプション・スタイル・窓のフォントなどのプロパティも変えられます。部品を右クリックすると、AB 4.20 と同じイベント処理のダイアログからイベントの `Sub` をソースに足せます。詳しくは [projecteditor.md の AB4デザイナー](./projecteditor.md#ab4デザイナー) を見てください（Windows 版。Linux 版は一部だけ）。
- **AB 4.20 と同じ形のプロジェクトを作れます。** ファイル → AB4プロジェクト作成 で「EXE - ノーマル ウィンドウ ベース」のプロジェクトを作ります。できる 8 つのファイルは AB 4.20 で作ったものとバイト単位で同じです。作成と RAD の生成は、新しいコマンドラインの `ProjectCmd` が受け持ちます（[projecteditor.md §7.2](./projecteditor.md#72-ab4-プロジェクト作成と-projectcmd)）。
- **`-actba32` でも `Int64` / `QWord` が 64bit の整数になりました。** これまで 32bit 出力では `Long` / `DWord` として読んでいました。
- **コンパイルが速くなりました。** コードの出力が出力の大きさの 2 乗の時間をかけていたのを直し、セルフコンパイルが 16 秒から 2 秒になりました。

### コンパイラ

- `-debug` を足しました。`_DEBUG` を定義し、`-o` が無ければ `.pj` の `#OUTPUT_DEBUG` へ出します（無ければ `#OUTPUT_RELEASE`）。AB4 のデバッグ実行で入る `#IFDEF _DEBUG` の部分を入れるためのもので、**デバッガーは付きません**（[build.md](./build.md)）。
- `-actba32` の `Int64` / `QWord`:
  - 変数・仮引数・`ByRef`・戻り値（`Function` / メソッド / `Declare`）で 64bit のまま扱います。算術・比較・シフト・`Double` との変換も 64bit です。`\` と `Mod` は ntdll の `_alldiv` などを呼びます。
  - 64bit のリテラルを読み、`_INT64` を定義します。
  - 配列・`Type` のメンバ・`Declare` と関数ポインタの仮引数はまだ 32bit で、警告 1102 を出します。
  - `Print` / `Print #` / `Write #` は AB 4.20 と同じく `QWord` を符号付きで出します（`Str$` は符号なし）。
- 2^63 以上の十進の整数（18446744073709551615 まで）を `QWord` のリテラルとして読みます。これまでは `Double` で読んでいたので、`QWord` へ入れると 0 になっていました。`Const` も同じです。
- 64bit 整数の警告に元の型名を出します（「QWord は DWord（32 ビット）として扱います」）。
- `Input` の先がポインタの変数なら、整数として読みます（AB4 と同じ）。
- メソッドの中で `a->b->M()`（`*Class` のフィールドの先の `*Class` のフィールドのメソッド）を呼べます。
- `BytePtr` の配列の要素の先を添字で読めます（`LBL[i * 2][0]`）。これまでは「コード生成に失敗しました」になっていました。
- この 3 つで、AB4 用の FT-GBDumper と FT-GBADumper をソースを変えずにコンパイルできるようになりました。

不具合の修正:

- `For` の制御変数が `ByRef` の仮引数のとき、64bit でも `-actba32` でも実行中に落ちていました。引数の場所ではなく、指す先を宣言の幅で読み書きするようにしました。

### Include

- `d3d11.sbp` の `ID3D11Device` を `IUnknown` の直下に戻しました。`ID3D11DeviceChild` を継承していたため vtable が 4 つずれ、`dx_Init` が「CreateRenderTargetView failed.」で止まっていました。DirectX のサンプルがまた動きます。
- `d3d11/dx_shader.sbp` を足しました（`dx_graphics.sbp` から読みます）。シェーダーのコンパイルと作成（`dx_CompileShader`、`dx_CreateShaders`）、位置＋色の頂点のシェーダーと入力レイアウト（`dx_PosColorHlsl$`、`dx_CreatePosColorLayout`）、バッファ（`dx_CreateBuffer`）、解放（`dx_ReleaseCom`）、失敗の表示（`dx_FailStep`）があります。

### RAD（#USEWINDOW=1）

- `.wnd` の部品の種類 13 を VScrollBar、14 を UpDown として読みます（逆に読んでいました）。UpDown には AB 4.20 と同じく `WM_SETFONT` を送りません。全種類の部品を置いた `.wnd` で、`Callback.wbp` / `MakeWindow.wbp` が AB 4.20 の出力とバイト単位で同じになりました。
- 生成はエディタから `ProjectCmd -regen <.pj>` に移りました。ProjectEditor はコンパイルの前にこれを呼びます。

### ProjectEditor

- AB4デザイナー（上のハイライト）。文書のタブは「コード」「デザイナー」「AB4デザイナー」の 3 つになり、`.wnd` は開くと初めから AB4デザイナーで出ます。F12 でコードと切り替えます。
- ファイル → AB4プロジェクト作成（上のハイライト。Windows 版だけ）。
- プロジェクト ウィンドウをツリーにしました。ルートは `.pj` のファイル名で、`..\common` などのフォルダーごとにまとめます。日本語のファイル名もそのまま出ます。`<名前>.wnd` は `<名前>.abp` の下に出ます（Linux 版はこれまでのリスト）。
- 「表示」メニューを足し、「プロジェクトビュー」でプロジェクトの窓を出したり隠したりできます。隠してもプロジェクトは閉じません。
- Basic メニューに「_DEBUG を定義・デバッガーなし(-debug)」を足しました。
- 検索などのダイアログの共通部分をまとめました（動きは変わりません）。

### 配布

- `ProjectCmd.exe` を同梱します（`release_build.ps1` / `.sh` で作ります）。ProjectEditor の RAD の生成と AB4 プロジェクト作成に使います。

### サンプル

- DirectX の 5 つのサンプル（dxcube、dxcube2、dxsample、dxvertexcolor、dxxform）を `dx_shader.sbp` を使う形にし、合わせて約 670 行減らしました。64bit と `-actba32` の両方で動くことを確かめています。
- dxsample の出力を 64bit にしました。
- dxcube2 の `Callback.wbp` / `MakeWindow.wbp` を `.wnd` から作り直しました。Esc で窓を閉じる処理は無くなりました。

### テスト

- 回帰テスト `t_int64_32`、`t_for_byref`、`t_input_ptr`、`t_class_ptrfield_chain`、`t_byteptr_arr_elem_idx`、`t_ifdef_debug`、`t_ifdef_nodebug` を足しました。`t_int64_arith` / `fix` / `ret` / `unsigned` は `-actba32` でも動かします。
- ユニットテスト `Ab4DesignTest`、`AB4ProjTest`、`ProjTreeTest` を足しました。

## v0.1.4（v0.1.3 からの変更点）

### ハイライト

- **255 バイトを超える文字列リテラルを書けます。** これまでは 255 バイトで切れていました。`"..."`、`ex"..."`、`Const`、`Len`、連結のどれでも全体の長さになります。
- **AB 4.20 の RAD で作ったウィンドウのプロジェクトをそのままコンパイルできます。** `#USEWINDOW=1` の `.pj` の隣に `<名前>.wnd` があれば、ProjectEditor はコンパイルの前にそこから `Callback.wbp` と `MakeWindow.wbp` を作り直します。AB 4.20 の Samples などで、AB 4.20 の出力とバイト単位で一致することを確かめています。詳しくは [projecteditor.md §7.1](./projecteditor.md#71-ab4-互換の-radusewindow1) を見てください。

### コンパイラ

AB 4 が通していた書き方を読むようにしました。

- `Const X = 32 As DWord` のように、値の後ろに `As 型` を書けます。
- `If i = > n`、`If i = < n`（`=` と `>` / `<` の間の空白）を `>=` / `<=` と読みます。
- `& HC` のように `&` と `H` の間に空白がある 16 進を読みます（`If & HC ...` のようにキーワードの後ろでも）。直前が値なら、これまでどおり連結の `&` です。
- `Else 条件 Then` の行はただの `Else` として読み、警告を出します。`ElseIf` と書いてください。
- `If x Then Continue` の次の行の `For` / `Do` / `While` を、`Continue For` などと読まなくなりました。
- `Sub F(a As Long, )` のように、仮引数の最後のカンマを読み飛ばします。
- 配列の初期化子の要素に `As` を付けられます（`[&H3031 As BytePtr, "Nintendo", ...] As BytePtr`）。
- `*Function(...)` の `As` を省くと、`Function` と同じく `Double` を返す関数ポインタになります。
- `TypeDef X = *` で行が終わる型を、`VoidPtr` と同じ型の無いポインタとして読みます。
- 配列でも関数ポインタでもない変数に `()` を付けた `v()` は、`v` の値です。
- 小文字の `this` を `This` と同じに扱います。
- メソッドの中で、フィールドと同じ名前の仮引数があれば、仮引数を先に読みます（`Sub Init(Max As DWord)` の中の `Max`）。

ポインタと関数ポインタ:

- `Dim a[n] As *T`（`*Long`、`*Type`、関数ポインタの `TypeDef` も）は、要素がポインタ幅の配列です。`a[i]->x` で `T` のメンバを読み書きできます。
- `a[i]->x = v`、`a[i].f[j] = v` のように、配列の要素から続く左辺に代入できます。
- `*Type` のフィールドの先を読み書きできます: `info->pkh->com_size`、メソッドの中の `tbl[i].hash` / `tbl->size`。これまではフィールドがクラスを指すときだけでした。後ろで定義する `Type` を指すフィールドにも使えます。
- `Type` / `Class` のフィールドにある関数ポインタを呼べます: `p->rom.init_cb(h)`、`obj->fp(x)`。戻り値は `Long` の幅として読みます。
- `TypeDef F = *Function(...)` を後ろに書いても、前の手続きの仮引数 `f As F` を `f(...)` と呼べます。

不具合の修正:

- 関数ポインタの `TypeDef` 型のフィールドを持つ `Type` の大域変数があると、`-actba32` でコンパイラが落ちることがありました（落ちないこともありました）。関数ポインタの型が仮引数の情報をフィールドの欄に入れていたためで、別の欄に分けました。
- `Beep(周波数, ミリ秒)` を kernel32 の `Beep` API の呼び出しとして読みます。引数の無い `Beep` 文はこれまでどおりです。
- 中身の無い `#include` ファイルを「開けません」にせず、空のファイルとして読みます。

### ActiveBasic との違い

- 関数のアドレスやポインタを `DWord` で持つ 32bit 前提のソースは64bit で作ると起動の後に落ちるので、`-actba32` で作ってください。
- AB 4 の vtable を書き換えるプログラムは、メソッドの先頭に `This` を受ける捨て引数 `_this As VoidPtr` を置いています。ActBa64 は `This` の渡し方が違うので、そのままでは引数が 1 つずれます。捨て引数を消してください（[different.md](./different.md#動作が異なるもの)）。

### Include

- `api_user32.sbp` に `IsDialogMessage`（`IsDialogMessageA` / `IsDialogMessageW`）を足しました。`IsDialogMessage` は `W` です。
- `ab_listview.sbp` に `LVN_KEYDOWN` を足しました。

### ProjectEditor

- `#USEWINDOW=1` のプロジェクトで、`.wnd` から `Callback.wbp` / `MakeWindow.wbp` を作ります（上のハイライト）。
- 開いた文書とプロジェクトのパスを UTF-8 にそろえました。CP932 のパスが、保存の確認などで化けていました。

### サンプル

- `src/actba64/samples/viewer` に、PDF の表示に使う `pdfium.dll` を入れました。

### テスト

- 回帰テスト `test/t_ab4_hkac.abp`、`test/t_ab4_lspk.abp`、`test/t_long_string_lit.abp` と、ユニットテスト `RadGenTest` を足しました。

## v0.1.3（v0.1.2 からの変更点）

### ハイライト

- **COM インターフェースを継承して中身を書く Class を作れます。** 中身の無い `Virtual` だけの Class を `Inherits` し、本体のある `Sub` / `Function` を書くと実体の Class になります（先頭に `__vptr`）。vtable は `AddressOf(obj->Method)` を並べてプログラムが作ります。AB4 のサンプルのように、1 つのポインタ変数で違うクラスのメソッドを呼べます。
- **基底クラスのポインタで `Delete` しても、`New` した実体のクラスの Dtor が呼ばれます。**
- **サンプルを 2 つ足しました。** 2 台目のモニターに画像と PDF を映すビューアー（`src/actba64/samples/viewer`）と、二人で指す将棋（`src/actba64/samples/shogi`）です。

### コンパイラ

- `Class A : Inherits B` と 1 行に書けるようにしました。
- `AddressOf(obj->Method)` / `AddressOf(obj.Method)` で、`obj` のクラス（か継承元）のメソッドの番地を取れます。
- `SizeOf(*型)`（`SizeOf(*Function)` も）はポインタの幅（64bit は 8、`-actba32` は 4）になります。
- 中身の無い `Virtual` の Class を継承して本体のある `Sub` / `Function` を書いた Class は、COM インターフェースでなく実体の Class にします。これまでは空の ctor が付かず、`New` が `missing ctor` になっていました。
- `New` の塊の頭を 8 バイトから 24 バイト（要素の大きさ・Dtor の番地・要素数）にしました。`Delete` は頭の Dtor を呼ぶので、基底クラスや COM インターフェースのポインタで消しても実体の Dtor が呼ばれます。Dtor の見つからない `Delete` の `missing dtor` のエラーは無くなりました。
- ポインタ越しに呼ぶメソッドの `Long` の引数へ `Double` の式を渡すと 0 が渡っていたのを直しました。
- `arr[i] = udt.rc` のように、入れ子のメンバーから配列の要素へ構造体を代入すると違う値が写っていたのを直しました。

### ActiveBasic との違い

- AB4 はメソッドの `This` を ECX で渡し、宣言だけの `Virtual`（COM）の呼び出しでは `This` をスタックの第1引数にも積みます。ActBa64 は `This` を第1引数で渡します。AB4 で vtable に入れるメソッドの先頭に `This` を受けるための捨て引数（`dummy As Long`）を置いていたソースは、捨て引数を消してください。vtable やオブジェクトの先頭を `DWord` / `SetDWord` で扱うと 64bit ではアドレスが切れるので、`*VoidPtr` と `SizeOf(*Function)` を使ってください。詳しくは [different.md](./different.md#動作が異なるもの) を見てください。

### サンプル

- `src/actba64/samples/viewer`: Lazarus の ViewerBy2nd を `Forms.sbp` で書き直したビューアー。画像（GDI+）と PDF（pdfium.dll）を操作画面で選び、スクリーンの窓に映します。ページ送り、拡大・縮小、回転、背景表示、自動表示、全画面、モニターの選択に対応します。動画と設定の保存はまだです。Windows の 64bit のみで、exe と同じフォルダに 64bit の pdfium.dll が要ります。
- `src/actba64/samples/shogi`: 盤と駒台を GDI で描き、押した場所で駒を動かす・持ち駒を打つ将棋。成りは尋ね、行き所が無ければ自動で成ります。王手・詰みの判定はしません。Windows のみです。

### Include

- `-linux` の Forms の長いファイルを役目ごとに分けました（`FormX11` / `FormEvent` / `FormPaint` / `FormInput` / `FormEdit` / `X11Font` / `MsgBoxEvent`）。Forms の手続きはすべて 10 行以内にしました。動きは変わりません。

### ビルド・その他

- README のコマンドラインに `-X` を載せました。

## v0.1.2（v0.1.1 からの変更点）

### ハイライト

- **ProjectEditor が Linux（X11）で動きます。** 文書の編集・保存、メニュー、ファイル選択、検索、プロジェクトの欄、クリップボード、訳す・実行する、フォームデザイナまで使えます。Linux 版の一式は `release_build.sh` で作ります。詳しくは [projecteditor.md](./projecteditor.md) の「14. Linux 版」を見てください。
- **`-linux` の Forms が窓に部品を描き、押せるようになりました。** フォームデザイナで作ったフォームを Linux でもそのまま動かせます。`MsgBox` も X の窓で出ます。
- **フォームの部品が増えました。** `CheckBox` / `RadioButton` / `EditBox` / `GroupBox` を足し、デザイナのツールボックスから Label も含めて置けます。

### コンパイラ

- 同じ行で文の後ろに `:` なしで語が続くと `expected end of statement` のエラーにします（AB 4.20 と同じ）。`-pAB2` では AB 2.62 と同じく行の残りを捨て、`-pN88` では調べません。これまでエラーにならずに通っていたソースは、`:` を入れるか行を分けてください。
- String の GC の表を伸ばせるようにしました。これまでは 4096 個を超えて確保した塊が表に載らず、二度と解放されませんでした。GC 領域は約 38KB から約 2KB になりました。
- String の GC が大域変数・スタックの印を付けていなかったのを直しました。`Dim keep(1000) As String` の `keep(492)` 以降などが、生きているのに回収されていました。
- 大文字小文字だけ違う `Const` が、同じ名前のローカル変数・引数・大域変数を置き換えていたのを直しました（変数が勝ちます）。
- 手続きの中で足した大域変数も `.data` の大きさに入れるようにしました。
- `unknown API` など低レベル化で出るエラーに `ファイル(行)` を付けました。ProjectEditor でエラーの行へ飛べます。
- Linux で動くコンパイラは、出した ELF に実行の許可（`rwxr-xr-x` から umask を引いたもの）を付けます。

### N88BASIC / ActiveBasic2

- `-pN88` で `DATA` / `READ` を使えます。実行時の関数は `Include\Data` に移しました（`-pN88` / `-pAB2` のときだけ読みます）。
- `-pAB2` で、最初の文が行番号で始まるソースは `-pN88` と同じく読みます（AB2 の `#N88BASIC` のプログラム）。
- `-pN88` の `LINE ...,BF,color2` で中を `color2` で塗ります。`COLOR = (p, &Hgrb)` でパレット 0〜15 の色を変えられます。既定のパレットの 8 は灰、9〜15 は 1〜7 の少し暗い色です。

### Include

- `Forms.sbp` の中身をクラスごとに `Include\Forms\*.sbp` へ分けました（`Forms.sbp` を取り込むのはこれまでどおりです）。
- `CheckBox`（`Checked` / `GetChecked` / `SetChecked`）、`RadioButton`（フォームのラジオボタンは 1 つの組）、`EditBox`（`GetText` / `SetText`）、`GroupBox` を足しました。押すと Button と同じく `WM_COMMAND`（`BN_CLICKED`）が届きます。

### ProjectEditor

- Linux 版を足しました（X11 + FreeType）。窓 1 枚にメニューの帯・文書のタブ・文書・メッセージ欄を並べます。
  - メニューの帯と右クリックのメニューは自前で描きます。Alt+文字・矢印キー・Enter・Esc で選べます。
  - ファイルを開く・保存のダイアログ、検索（Ctrl+F / F3 / Shift+F3）、設定（言語）を自前のダイアログで出します。
  - X の CLIPBOARD でほかのアプリとコピー・貼り付けができます。
  - `.pj` を開くと左に `#SOURCE` の一覧を出します。
  - Basic メニューの訳し先に「Linux (ELF)」を足しました（Linux 版の既定）。コンソールのプログラムは端末（`$TERMINAL` か `x-terminal-emulator` など）で動かし、端末が無ければ出力と終了コードをメッセージ欄に出します。
  - 実行はエディタと同じ OS の訳し先のときだけで、ほかは訳して「ここでは実行できない」と出します。
- フォームデザイナのツールボックスを、見出し「Toolbox」と組「General」の下に Pointer と各部品をアイコン付きで並べる形にしました。Pointer を押すとツールの選びが外れます（Esc と同じ）。
- ツールボックスに CheckBox / RadioButton / EditBox / Label / GroupBox を足し、デザイン画面でそれぞれの見た目を描きます。
- 同梱していた UDEV Gothic をやめ、OS のフォントを使います。Windows 版は MS Gothic、Linux 版は IPA ゴシック・Takao ゴシック・DejaVu Sans Mono・Liberation Mono・FreeMono のうち最初に見つかったものです。
- F1 ヘルプを language.md に合わせました（New / Delete / Super、Protected、GoTo / GoSub、Int64、`#resource` などを未対応としていたのを直しました）。

### -linux

- Forms の Button / CheckBox / RadioButton / EditBox / Label / Panel / GroupBox を窓に描きます（文字は `libfreetype.so.6` と OS のフォント）。押して離すと `WM_COMMAND`（`BN_CLICKED`）、EditBox は文字が変わると `EN_CHANGE` を送ります。部品の上のクリックと部品が受けたキーはフォームの `WndProc` に届きません（Windows の子窓と同じ）。
- Forms を使うプログラムの `MsgBox` / `MessageBox` は X の窓になりました（`MB_OK` ほか 6 つのボタンの組、`MB_DEFBUTTON2` / `3`、Enter / Esc / Tab / ←→）。閉じるまでほかのフォームの入力を止めます。X につながらなければこれまでどおり標準エラーに書きます。
- Forms の `WM_KEYDOWN` に F1〜F12、Home / End / PageUp / PageDown、Insert / Delete、Shift / Ctrl / Alt、テンキーを足しました。
- 窓の大きさを変えたときと閉じたときに XImage を解放します。
- `CreatePipe` / `CreateProcessA`（標準入出力のつなぎ替え・作業フォルダー）/ `GetEnvironmentVariableA` / `GetTempPathA` / `ShellExecuteA`（`xdg-open`）/ `lstrcmpiA` の Linux 版を足しました。

### ビルド・その他

- GitHub Actions の CI（Windows）を足しました。手元では `ci.ps1` で同じ手順を回せます。
- Linux 版のリリースを作る `release_build.sh` を足しました（`--tar` で tar.gz も作ります）。
- ANSI コードページが 932 でない機械では、CP932 のバイトを前提にしたユニットテストを飛ばします。
- String の GC の配置が変わったので、stage0 が古いと `build.ps1` の stage1 / stage2 の比較が一致しません（stage2 → stage3 は一致します）。AB 4.20 で stage0 を作り直してください。
- MIT の LICENSE を足しました。日本語訳と自作プログラムの配布条件は `docs/` にあります。README に非公式である旨を書きました。

## v0.1.1（v0.1.0 からの変更点）

### ハイライト

- **ProjectEditor にフォームデザイナが付きました（RAD の第一段階）。** 「新しいフォーム」でフォームを作り、ツールボックスから Button / Image / Panel を置き、Button をダブルクリックするとクリックの処理を書けます。「コード」「デザイナー」のタブか F12 で切り替えます。
- **`Forms.sbp` の部品が増えました。** `Control` / `Button` / `Label` / `PictureBox` と `Form.AddControl`、`OpenFileDialog` を使えます。
- **`-linux` で N88BASIC（`-pN88`）のプログラムが動きます。** X につながれば 640x480 の窓に描き、つながらなければ端末で文字だけ出します。

### コンパイラ

- コンパイラのメッセージを英語に揃えました（これまで「無効な識別子です。」など一部が日本語）。`actba64.exe` と同じフォルダに `actba_lang_ja.csv` があると日本語で出します（リリース一式には入っているので、英語にしたいときは消してください）。メッセージは ID で管理し、CSV は ProjectEditor の言語パックと同じ `id,text` です。詳しくは [build.md](./build.md#メッセージの言語) を見てください。
- `Ex"..."` で AB 4.20 の `\q`（`"`）と `\xhh`（16 進 2 桁の文字コード）を使えるようにしました。
- `src/common/StringFormat.abp` に `StringFormat("{0} message {1}", a, b)` を足しました（引数は String を 5 個まで）。
- `Str$` の結果が、String の GC にほかの生きた String を掃き出させることがあったのを直しました。`Str$` は塊の後ろに数字を置き、塊の先頭の 4 バイトを書かずにいたので、GC が古いヒープのゴミを長さとして読み、その範囲に入るポインタの印を横取りしていました（ProjectEditor で新しいフォームを作って終了すると、保存を尋ねる画面のパスがソースの 1 行になり、「はい」でも保存に失敗しました）。
- `MsgBox "文字列"` のように引数が 1 つでもコンパイルできます（hWnd は 0）。
- クラスのメソッドの中で、`p As *Foo` のフィールドに `p->M()`・`Delete p`・`p[i]` を使えるようにしました。これまでは `method call on non-class` / `Delete needs a class pointer` のエラーになり、`p[i]` は 1 バイトずつ進んでいました。
- メッセージのパスを UTF-8 にそろえました（日本語の訳と CP932 のパスが混ざり、ProjectEditor で文字化けしていました）。`actba_lang_ja.csv` は CP932 で保存したもの（BOM 付きも）を読みます。256 バイトで切る診断が UTF-8 の文字の途中で切れないようにしました。
- AB 4.20 でビルドできるように、メッセージの文から `""` をなくしました（出力は変わりません）。

### Include

- `Forms.sbp` に `Control` / `Button` と `Form.AddControl` を足しました。`InitializeComponent` で `AddControl` した部品は、フォームの窓ができたときに子窓になります。Button の押下は親の `WndProc` に `WM_COMMAND` / `BN_CLICKED` で届きます。
- `Forms.sbp` に `Label`（STATIC）、`PictureBox`（`SetBitmap`）、`Control.SetCaption` / `SetBounds` / `Enabled` / `SetEnabled`、`Form.SetCaption`、`OpenFileDialog`、`ExtractFileName` を足しました。詳しくは [language.md](./language.md) の「7.8 フォーム（Forms.sbp）」を見てください。
- `InitializeComponent` はフォームの ctor ではなく最初の `Show` で 1 度だけ呼びます（メンバの Class の ctor が、入れた値を上書きしていたため）。窓を出す前に値を読みたいときは `InitComponents()` を呼んでください。
- Win32 の構造体の 16bit のメンバを `Integer` から `Word` にしました（`BITMAP` / `BITMAPINFOHEADER` / `DEVMODE` / `CHARFORMAT` / `PARAFORMAT` / `SYSTEM_INFO` / `HOSTENT` / `SERVENT`）。このコンパイラの `Integer` は 4 バイトなので大きさが違い、`CreateDIBSection` などが失敗していました。`BITMAPFILEHEADER` も 14 バイトにしました。
- `Trim$` を `Include\default` から `src/common/StrTrim.abp` に移しました（AB 4.20 に `Trim$` は無いため）。使うときは `StrTrim.abp` を取り込んでください。

### ProjectEditor

- フォームデザイナ（RAD の第一段階）を足しました。`InitializeComponent` のある文書で F12 を押すとデザイン画面になり、窓の右辺・下辺・右下を引くと `Width` / `Height` の行を書き換えます。もう一度 F12 でソースに戻ります。詳しくは [projecteditor.md](./projecteditor.md#12-フォームデザイナ) を見てください。
- 名前を付けて保存の既定の拡張子を `.sbp` から `.abp` にしました。`.abp`（Active Basic Program）はメインのコード、`.sbp`（Sub Basic Program）は `#include` で読むファイルです。ファイルダイアログのフィルタも `*.abp` を先にしました。
- フォームデザイナの左にツールボックス（Button / Image / Panel）を足しました。ツールを選んで窓を押すと、フィールドの `名前 As 型` と `InitializeComponent` の位置・大きさ・`AddControl` の行を書き足します。部品はフィールドの型で描き分けます（[projecteditor.md](./projecteditor.md#12-フォームデザイナ)）。フィールドはメソッドより前の `Private` に書きます（新しいフォームで `WndProc` の後ろに書いてコンパイルできなかったのを直しました）。
- ファイルメニューに「新しいフォーム」を足しました。プロジェクトを開いていなければ、まず一時フォルダー（`%TEMP%\ActBa64Temp\NewN\`）に `project1.pj`・`project1.abp`（メイン）・`Form1.abp` を書き（保存先は上書き保存・名前を付けて保存か終了のときに尋ねて、そこへ移します）、開いていれば `FormN.abp` を書いて `#SOURCE` に足します。書いたフォームはそのままフォームデザイナで開きます。N88BASIC構文・ActiveBasic2構文のときは灰色です。
- 無題の文書の実行・コンパイルは、N88BASIC構文・ActiveBasic2構文のときだけでなくいつも、保存先を尋ねずに `%TEMP%\ActBa64Temp\untitled.abp` に書いて訳すようにしました（これまでの `%TEMP%\ActBa64N88\` から変えました）。
- ソースの子ウィンドウの上に「コード」「デザイナー」のタブを足しました。押すとソースとフォームデザイナが切り替わります（F12 と同じ）。
- フォームデザイナで Button をダブルクリックすると、`Sub Button1Click()` と、それを呼ぶ `WndProc` の行（`WM_COMMAND` / `BN_CLICKED`）を書き足し、コードの画面でその `Sub` の中にキャレットを置きます。
- N88BASIC構文（`-pN88`）のとき、`REM` から行末をコメントの色にします。

### -linux

- N88BASIC構文（`-pN88`）のプログラムを ELF にできます。X につながれば `libX11.so.6` で 640x480 の窓を開き、文字・`LINE`・`CIRCLE`・`PSET`・`PAINT` を描き、`INPUT` / `INKEY$` / `INPUT$` は窓のキーを読みます。X につながらなければ端末で `PRINT` / `INPUT` / `INKEY$` / `INPUT$` / `LOCATE` / `COLOR` / `CLS` を動かします（図形は描かず、標準エラーに 1 回知らせます）。
- `.so` を呼ぶときにスタックを 16 バイトにそろえます（式の途中の呼び出しで libX11 が落ちていました）。
- `Forms.sbp` の `AddControl` などは通りますが、子窓は作らず値を覚えるだけです。`OpenFileDialog.Execute` はいつも False です。
- `.so` の `Declare Function ... As Double` / `As Single` の戻り値を受け取ります（`sqrt` / `pow` など。Windows の DLL も同じ）。これまでは戻り値の型を読み捨てていました。
- `.so` の関数へ `AddressOf(f)` を直に渡すと、BASIC の関数を `.so` から呼べます（`qsort` の比較関数など。整数・ポインタの引数 6 個まで）。
- `.so` を使う（動的な）ELF は、終わるときに libc の `exit` を呼ぶので、改行の無い `printf` なども書き出されます。
- `MsgBox` が使えます。窓は出さず、「見出し: 本文」を標準エラーに 1 行で書き、最初のボタン（`MB_OK` なら `IDOK`、`MB_YESNO` なら `IDYES`）を押したことにします。これまでは `unsupported API: MessageBoxA` で終わっていました。

## v0.1.0（v0.0.9 からの変更点）

### ハイライト

- **`Int64` / `QWord` が 64bit の整数になりました（64bit 出力と `-linux`）。** これまでは `Long` / `DWord` として読み、警告を出していました。詳しくは [different.md](./different.md) を見てください。
  - 変数・仮引数（値・ByRef）・Type メンバ（配列のメンバも）・配列（多次元、`= [...]` の初期化子）が 8 バイトです。`SizeOf` / `Len` も 8 バイトで数えます。
  - `+ - * \ Mod And Or Xor Not << >>` と比較、`If x Then`、`For` の制御変数（終値・Step も）、`Select Case` が 64bit です。
  - `Function` / Class のメソッド / `Declare Function` / 関数ポインタの `As Int64` / `As QWord` の戻り値も 64bit です（`GetTickCount64` など）。仮引数が `Long` と `Int64` だけ違う関数も重ねて定義できます。
  - Long は符号で、DWord と 4294967295 までの整数のリテラルは 0 で広げます。Int64 を Long へ入れると下位 32 ビットです。Double とは 0 へ切り捨てで変換します。
  - `Print` / `Print #` / `Write #` / `Str$` は 64bit の十進で出します（`Include\default\Int64Str.abp` の `StrI64$` / `StrU64$`）。`Hex$` / `Oct$` も 64bit、`Input` / `Input #` は 64bit の十進を正確に読みます。
  - `Const BIG = 5000000000` は Int64 の定数です。`x As Double` / `As Single` / `As Long` のキャストも 64bit から変換します。ポインタ（`VarPtr`、`*T`、`VoidPtr`）を Int64 へ入れても 64bit のままです。
  - `ByRef` の Int64 / QWord の仮引数へは 64bit の変数・メンバ・要素だけを渡せます（Long を渡すとエラー）。
  - QWord: 両辺とも符号なし（QWord・DWord・非負のリテラル）の `\` `Mod` と比較は符号なし、QWord の `>>` は論理シフトです。Double との変換は 2^63 以上も正しく扱います。
- **64bit の整数リテラル。** 4294967295 を超える十進（`9223372036854775807` まで）と 9〜16 桁の `&H` は Int64 のリテラルです（これまでは Double、または 32bit に切り詰め）。

### 修正

- 66 文字以上の文字列リテラルを `+` でつなぐとコンパイラが落ちていました。定数の文字列の畳み込みが 64 バイトの配列へ写していたためです。畳み込んだ定数が 63 文字で切れていたのも直しました（`Left$("…" + "…", 100)` など）。名前を写す所もすべて 64 バイトで止めます（`AstCopyName`）。
- `Print Using` で 2^31 以上の値が `0000000000` などになっていました。整数部を `Fix`（Long）で取っていたためで、Double のまま切り捨てます。

### 互換性

- `-actba32` では、これまでどおり `Int64` を `Long`、`QWord` を `DWord` として読み、警告を出します。
- `Val` は Double を返す（ActiveBasic と同じ）ので、Int64 へ入れる値は 2^53 まで正確です。

### ビルド

- 新しいコンパイラは `_INT64` を定義し、`Include\default\Int64Str.abp` はそのときだけ読みます（Int64 を Long と読む古いコンパイラでは `Hex$(n As QWord)` が Long の版と重なるため）。古い stage0 では `build.ps1` の stage1 / stage2 の比較が一致しません（stage2 → stage3 は一致します）。AB4.20 で stage0 を作り直してください。

## v0.0.9（v0.0.8 からの変更点）

### ハイライト

- **`-X` で exe が小さくなります。** 呼ばれない関数・メソッドと、そこからしか呼ばない API を exe に入れません（Hello World 64bit: 185KB → 50KB）。ProjectEditor の Basic メニュー「使用していない命令を削除(-X)」でも入り切りできます。詳しくは [language.md](./language.md) と [projecteditor.md](./projecteditor.md) を見てください。
- **大域変数の `.data` をファイルに持たなくなりました（BSS）。** Hello World は 185KB → 144KB、`-X` と合わせると 9KB です。
- **`Forms.sbp` が `-linux` で X11 の窓になります。** 同じソースを ELF にでき、`libX11.so.6` を呼びます（X サーバーが要ります。WSL なら WSLg）。`Form.Close()` も追加しました。詳しくは [language.md](./language.md) の「7.8 フォーム（Forms.sbp）」を見てください。

### 言語

- **多次元配列の並びを ActiveBasic・C と同じにしました。** `Dim a(N, M)` の `a(i, j)` は `i * (M + 1) + j` 番目で、最後の添字が連続します。`VarPtr(a[i, 0])` から `a[i, 0..M]` を続けて読めます。
  - 多次元配列を平坦な添字 `a(k)` で読むと、`bad array index count` のコンパイルエラーになります。次元数と違う個数の添字も同じです。
- 配列・ポインタの添字に Double / Single を書けます（`a[(i + j) / 2]`）。Long に変換します。
- `VarPtr(a[i, j])` / `VarPtr(a(i, j))` を読みます。
- 多次元の UDT 配列のメンバを読み書きできます（`a(i, j).x = 10`、`Print a[i, j].x`、`With a(i, j)`）。並びは他の多次元配列と同じで、次元数と違う個数の添字はエラーです。
- `TypeDef X = *T` の別名で `Dim` した変数は `*T` と同じ型になります（`Dim d As DWordPtr` の `d[i]`）。
- `Print Using fmt; a, b, ...` で複数の値を出せます。書式は値ごとに前から当てはめて繰り返します。N88-BASIC の書式 `+` `-` `**` `\` `,` `^^^^` `!` `_` を読み、入らない数には `%` を付けます。
- 指数のリテラル（`1.5e10`、`2.5E-3`、`1E+3`）を読みます。4294967295 を超える十進の整数リテラルは Double になります（これまでは 32bit に切り詰めていました）。
- DWord の変数・仮引数・Type メンバを Double にするとき、符号なし（0..4294967295）として読みます。
- `#strict` で Byte を Long に代入しても警告しません。

### 修正

- `A() + B()` のように、名前が `$` で終わらない `As String` の関数どうしを足すと落ちていました。文字列の連結にします。
- Byte 配列（変数・Type メンバ）と文字列の比較（`If FileName = "" Then` など）が正しくありませんでした。C 文字列として比べます。
- 2^31 を超える Double の `Print` / `Str$` が `inf` になっていました。10^15 未満は整数部をそのまま、それ以上は `1.5E+20` の形で出します。
- `LoadImage`（`LR_LOADFROMFILE`）で日本語を含むパスのビットマップを開けませんでした。UTF-8 のパスを `LoadImageW` へ渡します。
- `ReadFile` / `WriteFile` のバイト数の受け取り先と `lpOverlapped` を `VoidPtr` にしました。64bit でアドレスが 32bit に切り詰められていました。コンパイラと ProjectEditor のビルドの警告が 0 になります。

### Include

- `Const RAND_MAX = &H7FFF` を追加しました。

### ProjectEditor

- 「使用していない命令を削除(-X)」を Basic メニューに追加しました。題名に `-X` が付きます。
- DLL を出力する `.pj` では、実行メニューを灰色にします。

### ビルド

- PE の書き出しが変わったので、古い stage0 では `build.ps1` の stage1 / stage2 の比較が一致しません（stage2 → stage3 は一致します）。AB4.20 で stage0 を作り直してください。

## v0.0.8（v0.0.7 からの変更点）

v0.0.7 のコンパイラを、自分自身をコンパイルできる状態に戻す修正です。

### 修正

- AB4.20 で作った stage0 から始めるブートストラップで、stage1 が自分自身をコンパイルする途中にスタックあふれで止まっていました。
  - 原因は、v0.0.7 で変えた `Str$` の処理が `And` の短絡を前提に書かれていたことです。AB4.20 は `And` の両辺を評価するので、stage0 は Long の `Str$` にも Double / Single 用のコードを出していました。
  - 条件を `If` の入れ子に書き直しました。直したソースは、自分自身をコンパイルすると同じバイナリになります。
  - ソースからビルドする人は、AB4.20 で stage0 を作り直してください。

## v0.0.7（v0.0.6 からの変更点）

ActiveBasic 2.62 のソースを読む `-pAB2` モードを追加しました。`-pN88` で読める N88-BASIC の範囲も広げています。どちらも、ユーザーのソースを書き換えずにコンパイルできることを目標にしています。

### ハイライト

- **ActiveBasic 2.62 のソースをコンパイルできます。** `-pAB2` を付けると、ActiveBasic 2.62 のソースとして読みます。詳しくは [language.md](./language.md) の「1.8 ActiveBasic 2.62 構文（-pAB2）」を見てください。
  - 構文: `Field #n` と `Get` / `Put #n` によるランダムアクセスファイル、`Lof(#1)`、`Data` / `Read`、`On Error Goto`（読み飛ばします）を読みます。`ClipStr$`、`CmdLine$`、`CurDir$` は括弧なしで書けます。`3.14#` は Double の印として読みます。
  - 窓: `Window` 命令の "NORMAL" 窓、`GetWndMsg` によるメッセージ待ち、`SendWndMsg`、`ShowWnd` / `WndPos` / `OwnerWnd` を使えます。`Window` に窓プロシージャを渡すと、メッセージをそのプロシージャへ送ります。
  - そのほか: クリップボード、`KLen` / `KMid$`、`SelectPrinter` / `LPrint` を使えます。
  - 引数: ユーザーのソースで `ByVal` / `ByRef` を書かない引数は、AB2 と同じく `ByRef` になります。
  - 確かめたプログラム: MorseEncoder2000 と、RAD ツールの TkyWgs をコンパイルして動かしました。
- **ProjectEditor で -pAB2 を選べます。** Basic メニューの「ActiveBasic2構文(-pAB2)」で切り替えます。
  - 「N88BASIC構文(-pN88)」とは同時に選べません。
  - 保存していない新しい文書のままでも実行できます。
- **Class で中身のある `Virtual` と `Override` を使えます。** 窓を Class として書ける `Forms.sbp` も追加しました。詳しくは [language.md](./language.md) の「3.3 Class」と「7.8 フォーム（Forms.sbp）」を見てください。

### Class

- 中身のある `Virtual` Sub / Function を書き、子の Class で `Override` して差し替えられます。
  - 呼び出しは vtable を通るので、`obj.M()`、`p->M()`、メソッドの中の `M()` のどれでも子の版が呼ばれます。基底の ctor の中から呼んでも子の版が呼ばれます。
  - 親に `Virtual` が無いのに `Override` を書くと、コンパイルエラーになります。
  - 親の `Virtual` と同じ名前のメソッドを `Override` なしで書くと、コンパイルエラーになります。
  - 中身の無い `Virtual` 宣言だけの Class は、これまでどおり COM インターフェースとして扱います。
  - 最初に `Virtual` を持つ Class は、ほかの Class を `Inherits` できません。
- 基底の ctor / dtor を自動で呼びます。
  - ctor は「基底の ctor → メンバの ctor → 本体」、dtor は「本体 → メンバの dtor → 基底の dtor」の順に呼びます。ctor / dtor を省略したときも同じです。
  - 本体に `Super.Parent(...)` / `Super.~Parent()` を書いたときは、自動では呼びません。
  - 基底に引数なしの ctor が無いのに `Super.Parent(...)` を書かないと、コンパイルエラーになります。
- フィールドの無い Class も `Dim` / `New` できます。これまでは「Dim UDT size 0」のエラーになっていました。

### Forms.sbp

- `#include <Forms.sbp>` で、窓を `Form` クラスの子として書けます。
  - `Form` は `Left` / `Top` / `Width` / `Height` / `Caption` / `Handle` を持ちます。
  - ctor が `InitializeComponent()` を呼ぶので、子は `Override` して値を入れます。
  - メッセージは `WndProc(msg, wParam, lParam)` に届きます。子は `Override` し、扱わないメッセージを `Super.WndProc` へ渡します。
  - `Application.Run(form)` は窓を出し、閉じるまでメッセージループを回します。
- サンプル `src/actba64/samples/forms/`（`project1.abp` と `Form1.abp`）を追加しました。

### -pN88（N88-BASIC 構文）

- `INPUT` 文を読めるようになりました。
- `CONSOLE ,,,1` のように、命令の引数を省いて書けます。
- 1 行の `IF` を読めるようになりました。読める形は次のとおりです。
  - `IF 条件 THEN 文:文 ELSE 文`
  - `IF 条件 THEN 行番号`
  - `IF 条件 GOTO 行番号`

### N88BASIC の窓

`#N88BASIC`、`-pN88`、`-pAB2` で共通の変更です。

- `Input x` のように問いかけの文字列がないときは、`? ` を出してから入力を待ちます。
- 入力中は、入力位置でカーソルが点滅します。

### 修正

- `Str$` に Double / Single を渡すと、整数として変換していました。いまは `Print` と同じく実数の文字列になります。これまでは `Str$(0.1)` が `-1717986919` になっていました。
- 実数リテラルを Double の精度で読むようになりました。これまでは小数部を 9 桁で打ち切っていたので、`0.0000000001` が 0 になっていました。
- `.5` のように先頭の 0 を省いた小数を読めるようになりました。
- `Atn` と `Sqr` を Double の精度で計算するようになりました。これまでは `Atn(1)` が π/4 から 0.0125 ずれていました。
- 同じ名前の関数を引数の型で呼び分けるとき、String の変数や式を渡しても String の版を選ばないことがありました。いまは String の版を選びます。
- `Chr$` に Double の式を渡すと `Chr$(0)` になっていたのを直しました。
- `ByRef` の引数に変数以外を渡すと黙って失敗していました。いまは、その行を示してエラーにします。
- 手続きの中の構文エラーを、間違った行番号で報告することがありました。いまはエラーのあった行で報告します。
- `#include <windows.sbp>` のように `Include\default` のファイルを書いても、二重に読まなくなりました。
- 64bit で、32bit 用の大きさを入れた `OPENFILENAME` / `CHOOSEFONT` を渡しても、ファイルとフォントのダイアログが開きます。
- ステータスバーの日本語が文字化けしなくなりました。

### サンプル・ドキュメント

- `src/actba64/samples` に次のサンプルを追加しました。
  - `MovingReversiGui.abp`: 動くリバーシの GUI 版です。盤と手の処理はコンソール版と共有しています。
  - `AltBPause.abp`: Alt + B を押すと Pause キーを送ります。
  - `circle.sbp`: N88BASIC 構文で円を描きます。
- [language.md](./language.md) の `#USEWINDOW` の説明を直しました。`#USEWINDOW` は `.pj` に書いたときだけ効きます。GUI で画面への `Print` を使っても表示されないことも書き足しました。
- 古いプロトタイプ（`src/prototype1`〜`4`）を削除しました。
- [index.md](./index.md) に、動かないコードの報告先（GitHub Issues）を書きました。

## v0.0.6（v0.0.5 からの変更点）

Linux 向けの実行ファイルを作れるようになりました。また、ActiveBasic 4 の書き方への対応を大きく広げ、既存のプログラムをそのままコンパイルできる範囲が増えています。

### ハイライト

- **Linux で動く実行ファイルを作れます。** `-linux` を付けると、x86-64 Linux の ELF を出力します。libc を使わずカーネルを直接呼ぶので、そのまま実行できます。コンソール入出力、ファイル、メモリ、時刻、`Sleep`、コマンドライン、子プロセスが使えます。
  - `Declare` の `Lib` に `libc.so.6` のような共有ライブラリを書くと、その関数を呼べます（`printf` のような可変長引数の関数も呼べます）。
  - Linux 版のない Windows API を呼んでいると、呼んだ行を示して警告します。
  - 使われない関数は出力に含めないので、Hello World は約 29KB です。
- **コンパイラ自身を Linux で動かすこともできます。** `actba64.pj` を `-linux` でコンパイルすると Linux 版のコンパイラができ、Windows 版と同じ実行ファイルを出力します。
- **ActiveBasic2.62以前のコード対応** `-pN88` を付けると、行番号付き・`Dim` なしの N88-BASIC のプログラムをコンパイルします。ProjectEditor では Basic メニューの「N88BASIC構文(-pN88)」で切り替えます。-pN88の場合は保存していない新しい文書のままでも実行できます。
- **関数のオーバーロード。** 同じ名前で引数の数や型が違う `Function` / `Sub`、メソッド、コンストラクタを定義でき、呼び出しの引数で呼び分けます。

### 言語・コンパイラ

**新しく使えるようになったもの**

- 型:
  - `Type X Pack(n)` と `Type Align(n) X` で、フィールドを n バイトに詰められます。
  - `TypeDef` と `Enum` を、使う場所より後ろで定義できます。`Enum` の値は `,` で区切っても書けます。
  - `Type` のフィールドの要素数に、`Title[N_TITLE - 1]` のような定数式を書けます。
  - `Const X As Long = 3` のように、型を付けた `Const` を書けます。手続きの中にも `Const` を書けます。
  - `&H10&` のような、末尾に `&` の付いた 16 進数を読みます。
  - 型の位置の `Char` は `Byte` として読みます。
  - `QWord` / `Int64` は 32bit の整数（`DWord` / `Long`）として読み、警告を出します。
  - `Declare` の `ByRef x As Any` は、渡したものを何でもアドレスで渡します。
- クラス:
  - 後ろで定義するクラスや型を、フィールドとして値で持てます。
  - メソッドの中で、ポインタのフィールドに添字を付けて読み書きできます（`tbl[2] = ...`）。
  - `Get` / `Set` という名前のメソッドを定義できます。
  - 関数ポインタのフィールドを呼べます。メソッドの中で `AddressOf` を使えます。
  - メソッドで Double の引数と戻り値を使えます。
  - 後ろで定義するクラスを `Dim` で使えます。
- ポインタ:
  - `*Double` / `*Single` / `*Word` / `*BytePtr` に添字を付けると、要素の大きさごとに進み、要素の型で読み書きします。
  - `h.Raw.GameID[i]` や `p->Raw.GameID[i]` のような、入れ子のメンバの配列を読み書きできます。
- 構文:
  - `Else If`（空白あり）を `ElseIf` と同じに扱います。
  - `ExitDo` / `ExitFor` / `ExitWhile` / `EndType` のように、空白なしの書き方も受け付けます。
  - 文末の `;` を受け付けます。
  - `Debug` 文を受け付けます（実行ファイルでは何もしません）。
  - `x As Long` のような型変換を、式の中に書けます。
  - 配列の初期化子 `Dim t[2] = [1, 2, 3] As DWord` を、`Word` / `Byte` / `BytePtr` でも使えます。最後の要素の後ろに `,` があってもかまいません。
- `strstr`、`_System_hConsoleOut`（標準出力のハンドル）を使えます。
- `#include <api_winsock2.sbp>` を書いてもエラーになりません。

**ActiveBasic と同じ動作になったもの**

- 呼ばれない `Function` / `Sub` やクラスの中に未定義の名前などの誤りがあっても、エラーにしません。ActiveBasic は使われない手続きをコンパイルしないためです。
- 関数・型・フィールド・メソッドの名前で、大文字と小文字を区別しません（`printf` を `Printf` でも呼べます。`As Rect` は `RECT` と同じです）。同じ綴りの名前がある場合は、そちらを優先します。
- `Function` / `Sub` の中の `Return` はコンパイルエラーにします。`Return` は `GoSub` から戻るための文です。
- 数値の計算:
  - `Mod` は、Double / Single を整数に切り捨ててから余りを求めます（`1.5 Mod 2` は 1）。
  - `\` と `Mod` は符号付きで計算します（`-7 Mod 3` は -1、`-7 \ 2` は -3）。
  - `As` のない `Function` の戻り値は Double です（型を推定できない旨の警告を出します）。
  - Single の計算は Double で行い、`Print` では有効数字 6 桁で表示します。
- 配列とアドレス:
  - `Dim w[n] As Word` の要素は 2 バイトです。
  - 配列名や `Type` のフィールドをそのまま書くと、そのアドレスになります。構造体を受け取る API に、そのまま渡せます。
  - 配列の要素に `Len` を使うと、要素の大きさを返します。
  - 手続きの中で `Dim` した `Type` と配列は、0 で初期化します。
  - `Print` / `Print #` / `Write #` に `Byte` 配列や `*Byte` を渡すと、文字列として書きます。
- 引数:
  - `ByRef` の `Long` / `Word` / `Byte` の引数を、その大きさで読み書きします。隣の配列要素を壊さなくなりました。
  - `ByRef q As *Byte` の引数に添字を付けると、呼び出し側が渡したバッファを読み書きします。
- `Const` を同じ値で定義し直してもエラーにしません。違う値のときはエラーにします。
- `Do` の後ろの `While` / `Until` は同じ行にあるときだけ読むので、次の行の `While ... Wend` はループのままです。
- 括弧なしの `InsertMenuItem` を、ActiveBasic 3 の RAD が書くメニューの命令として読みます。

**日本語の表示**

- コンボボックス・リストボックス・リストビューの項目と見出しが文字化けしなくなりました。
- 日付・時刻の書式に日本語を使っても、文字化けしなくなりました。
- `SetWindowText` などに Shift-JIS の文字列を渡しても、正しく表示します。
- `GetModuleFileName` は UTF-8 のパスを返します。

**修正**

- MCI の構造体を Windows と同じ並びにしたので、64bit で `mciSendCommand` が落ちなくなりました。
- `Mid$` に文字列の長さを超える開始位置を渡すと落ちることがあったのを直しました。
- 出力先の exe が実行中で書き込めないときは、コンパイルを失敗にします（これまでは成功と表示していました）。
- 64bit で、引数の合計が 127 バイトを超える呼び出しをコンパイルできるようになりました。
- `String` の引数に C 文字列（`BytePtr` など）を渡したときは、中身をコピーして受け取ります。
- N88BASIC のウィンドウを閉じると、プログラムが終了するようになりました。
- 一度のコンパイルで報告できるエラーと警告を増やしました（4096 件まで）。

### ProjectEditor

- 64bit / 32bit の選択を `.pj` の `#PLATFORM` と連動させました。`.pj` を開くとその設定になり、メニューで選び直すと `.pj` に書き戻します。
- 未保存の文書を閉じるとき、エディタを終了するとき、表示言語を変えて再起動するときに、保存するかを確認します。
- 文書を開いていないときも、タイトルにプロジェクトのパスと 64bit / 32bit を表示します。
- 起動時にときどき落ちることがあったのを直しました。
- エラーメッセージの日本語のパスが文字化けしなくなりました。
- 同梱のフォントを読み込めないときは MS ゴシックで表示するので、日本語が四角になりません。
- メッセージウィンドウが再び複数行を表示するようになりました。
- アイコンを新しくしました。

### サンプル・ドキュメント

- `src/actba64/example` に HelloWorld、FizzBuzz、エラトステネスのふるいを追加しました。
- README を書き直し、英語版（`README.md`）と日本語版（`README.ja.md`）を用意しました。
- 対応する ActiveBasic のバージョンを [activebasic-versions.md](./activebasic-versions.md) にまとめました。
- [index.md](./index.md) に、ダウンロードページへのリンクと、Hello World を動かす手順を追加しました。

### 既知の制限

- `-linux` で使えるのは、`Include\linux` に Linux 版がある API だけです。それ以外を呼ぶと、実行時に `unsupported API: 名前` と表示して終了します。
- `-linux` の `Date$` / `Time$` は UTC です。
- `QWord` / `Int64` は 32bit として扱うので、32bit を超える値は扱えません。

## v0.0.3 からの変更点

ActiveBasic 4.20 / 4.24 で書かれた既存のプログラムを、**ソースを書き換えずにそのままコンパイルして動かせる** ことを目標に、互換性を大きく広げました。ウィンドウを使う GUI プログラム、N88BASIC のプログラム、スクリーンセーバーなどのサンプルが動くようになっています。

### ハイライト

- **32bit の exe も actba64.exe 1 本で作れます。** `-actba32` を付けると 32bit、付けなければ 64bit で出力します。これまでの `actba32.exe` はなくなりました。
- **DLL を作れます。** `.pj` に `#MODULETYPE=1` を書き、公開する関数に `Function Export` を付けます。
- **ProjectEditor が MDI になりました。** 複数のファイルを開いたまま切り替えて編集できます。`.pj` を開くとソース一覧が出て、コンパイル・実行はプロジェクト単位で行います。
- **日本語がそのまま表示されます。** ウィンドウのタイトル、メニュー、メッセージボックス、フォント名、ファイルダイアログのパスなどで文字化けしなくなりました。Shift-JIS で書かれた古いソースも読み込めます。
- **アイコンとビットマップをリソースとして埋め込めます。** `#resource "xxx.rc"` の ICON と BITMAP を exe に入れます。リソース ID は ActiveBasic と同じく、`.rc` と同じフォルダの `resource.sbp` の `Const` から読みます。

### 言語・コンパイラ

**新しく使えるようになったもの**

- クラス:
  - `New` / `Delete` でオブジェクトを作成・破棄できます。
  - 継承と `Super` を使えます。
  - `Private` / `Protected` によるアクセス制限が効きます。
  - メソッドの中では、同じクラスのメソッドを `This.` なしで呼べます。
- `Enum`、関数ポインタ型、`Const` マクロ(`RGB(r, g, b)` のように引数を取るもの)。
- `GoTo` / `GoSub` の飛び先に、行番号と `*ラベル` の両方を使えます。
- 条件付きコンパイル(`#define` / `#ifdef` / `#ifndef` / `#else` / `#endif`)。
- 小数点で終わる数値(`1.` など)を Double として読みます。
- 演算子 `=>` / `=<` を `>=` / `<=` として扱います。
- `Print Using`、`Oct$`、`String$`、`ZeroString`、Double を返す `Val`。
- `GetSingle` / `SetSingle` / `GetDouble` / `SetDouble`、`realloc`、`_splitpath`。
- ファイル I/O:
  - `Open` / `Close`、`Input #`、`Print #`、`Write`。
  - `Field` / `Get #` / `Put #`、`Eof` / `Loc` / `Lof`。
- `MsgBox` やパス・日付を扱う BASIC 命令。
- N88BASIC モード:
  - `Color`、`PSET`、`LINE STEP`、`LINE ... ,BF` のスタイル指定。
  - 型を書かない `Dim`、カンマ区切りの `Input`。
- コモンダイアログとコモンコントロールの API 宣言:
  - `ChooseColor`、`ChooseFont`、`PageSetupDlg`、`PrintDlg`。
  - `InitCommonControlsEx`。

**ActiveBasic と同じ動作になったもの**

- 構文:
  - 行末の ` _` で次の行につなげた場合も、全体を 1 行として扱います。1 行の `If ... Then` がつないだ行にまたがっても動きます。
  - `If` や `Select Case` の中に単独で書いた `End` を、プログラム終了の `End` 文として扱います。
  - `SelectCase` / `EndSelect` / `EndFunction` のように、空白なしの書き方も受け付けます。
  - `Next` の後ろに何が書いてあっても無視します。
  - `Let` 付きの代入を受け付けます。
- 呼ばれない `Function` / `Sub` に構文エラーがあっても、エラーにせずにコンパイルを続けます。
- `#console` がない場合は GUI プログラムとして作ります。ただし `#N88BASIC` / `#prompt` ではなく、画面への `Print` がある場合はコンソールプログラムとして作ります。
- 数値の変換:
  - 整数型への代入では、Double / Single の値を切り捨てて整数にします。対象は構造体の整数フィールド、`Declare` した API の整数引数、整数の `For` の `From` / `To` / `Step` です。
  - Single 型のフィールドを Single として読み書きします。
  - `/` は実数の割り算です。
  - `^` は Double でも正しく計算します。
  - `Sgn` は実数の符号を返します。
- 出力・入力:
  - `Print` の数値の書式と、`;` / `,` による区切りを揃えました。
  - 引数のない `Print` は改行だけを出力します。
  - `Input` で値が足りないときは、もう一度入力を求めます。
- `Rnd` は ActiveBasic と同じ乱数列を返します。
- `Len` は、数値の変数・配列・式に使うと、そのバイト数を返します。
- 配列名を値として渡すと、先頭要素のアドレスを渡します。
- 64bit で、4GB を超えるアドレスへのポインタ演算が正しく動きます。
- `Left$` / `Mid$` / `Right$` と `+` による文字列連結が、`GetCommandLine()` の戻り値や BytePtr を直接受け取っても落ちなくなりました。

**エラー表示**

- `#include` で指定したファイルがないときは、`ファイル(行): cannot open include file "フルパス"` と表示します。
- 未定義の名前を使ったときは、その名前をエラーに表示します。
- 原因を表示せずにコンパイルが失敗していた構文エラーを、`syntax error` として報告します。

### ProjectEditor

- MDI になりました:
  - ソースは最大 8 枚まで開いたままにできます。
  - プロジェクトウィンドウの行をクリックすると、そのファイルを開きます。
- 編集操作:
  - Ctrl+F で検索、F3 で次を検索します。
  - Shift で選択範囲を広げられます。
  - ドラッグで選択できます。
  - Ctrl を使う編集キーが使えます。
  - 行番号を表示します。
  - タブを 4 桁ごとに揃えて表示します。
- コンパイルと実行:
  - メッセージウィンドウのエラー行をクリックすると、該当するソース行へ移動します。
  - 実行は exe のあるフォルダで始めます。exe の隣のデータファイルを相対パスで開けます。
  - 終了後もコンソールを開いたままにする実行コマンドがあります。
- 日本語のパスやフォルダにあるファイルも、文字化けせずに開く・コンパイルする・実行することができます。
- ファイルをドラッグ&ドロップして開けます。
- 大きいファイルも正しく開けます。

### 配布物

- `release\` に `rc.exe` を同梱しました。`#resource` の `.rc` はリリースフォルダだけでコンパイルできます。
- `actba32.exe` は同梱しなくなりました。32bit の exe は `actba64 -actba32` で作ります。

### 既知の制限

- `Len` に `GetCommandLine()` の戻り値や `HeapAlloc` で確保したバッファを渡すと、正しい長さを返しません。長さ情報を持たない生のポインタだからです。代わりに `lstrlen` を使ってください。
- 8 バイト整数のフィールドに負の Double を代入すると、整数に変換されません。

詳しい言語仕様は [language.md](./language.md)、ActiveBasic との違いは [different.md](./different.md) を参照してください。
