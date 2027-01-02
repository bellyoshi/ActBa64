# プレイグラウンド

ブラウザーの中で ActBa64 のプログラムをコンパイルして動かすページです。`-wasm` で WebAssembly にした ActBa64 自身を Worker で動かし、出てきた JavaScript を別の Worker で実行します（窓のプログラムは、下の「窓のプログラム」のとおり iframe で実行します）。サーバーでの処理はありません。

## 作り方

Node が要ります。`src/actba64` で、このツリーからビルドした `actba64`（隣に今の `actba64_jsrt.js` と `Include` があるもの）を使います。

```
actba64 actba64.pj -wasm -X -o actba64.js
node playground/build.mjs actba64.js playground/out
```

`playground/out` に `index.html`（見た目）・`page.js`（動き）・`files.js`（手元のファイル）・`data.js`（コンパイラーと `Include`・サンプル。約 6 MB）、`assets-7-rpg.js`（RPG の画像。RPG を実行したときだけ読む）ができます。`index.html` はそのままブラウザーで開けます。

## Input

- ファイルとして開いたとき: 入力は実行の前に「Input に渡す入力」へ書いておきます。
- `node playground/build.mjs --serve playground/out` で開いたとき: 実行中に打ち込めます。止まって待つのに `SharedArrayBuffer` を使うので、COOP / COEP ヘッダーが要ります。ほかのサーバーに置くときも、この 2 つが無ければ上の動きになります。

## 画面

- 出力欄は 120 桁 × 30 行の画面として動きます。`Cls` と `Locate` が使えます。全角の字は 2 桁分で、半分に重ねて書くと残りの半分は消えます（Windows のコンソールと同じ）。
- `index.html#5-race` のように `#` のあとへサンプルの名前（`.abp` なし）を付けると、そのサンプルを選んで開きます。
- 文字の色（`SetConsoleTextAttribute`）が使えます。
- `_getch` は、実行中に打ち込めるときは押したキーを、そうでないときは「Input に渡す入力」の文字を 1 つずつ返します。
- `Exec "notepad.exe", "a.txt"` は、窓のかわりに、ファイルの中身を出力欄に出します。ほかの `Exec` は何もしません。
- `index.html#code=` のあとへ `encodeURIComponent` したソースを付けると、そのソースが入った状態で開きます。「実行」を押すまで動きません。`#src=/path/a.abp` は同じサイトのソースを読みます。どちらも `&file=/path/a.txt` を足すと、そのファイルを `Open` できます。

## 複数のファイル

- 左上の一覧で、`main.abp` と `#include` で読むファイルを切り替えて直せます。1 つしか無いときは、一覧は出ません。
- 「ファイルを足す」で、`#include "名前"` で読むファイルを足せます。
- 「実行」を押すと、いつも `main.abp` をコンパイルします。
- サンプルが `#include` する同じフォルダーのファイルは、`build.mjs` が集めて入れます。`playground/samples` の外にあるサンプルは、`build.mjs` の `OUTSIDE` に書きます（今は [samples/daifugo](../samples/daifugo/daifugo.abp) と [samples/rpg](../samples/rpg/rpg.abp)）。画像などを読むサンプルは、`assets` にそのフォルダーを書きます。ソースに名前が出てくるファイルだけが入ります。

## 手元のファイル

- 「新規」で、空のプログラム（`new.abp`、2 つ目からは `new2.abp`…）から書き始めます。保存していない変更があれば、消してよいか聞きます。
- 「開く」（またはドラッグ）で `.abp` を開きます。`#include` で読む `.sbp` もいっしょに選べます。`.sbp` だけを開くと、今のプログラムに足します。
- 「保存」（Ctrl + S）は、今見ているファイルをダウンロードとして保存します。
- 文字コードは UTF-8 か Shift_JIS かを見分け、開いたときと同じもので保存します（改行も）。Shift_JIS に無い字があれば UTF-8 にします。新しく書いたものは UTF-8・CR LF です。
- `#include` の名前にフォルダーが付くファイルは、開いて足すことができません。
- この部分は `files.js` にあり、`playground-n88` も使います。

## 窓のプログラム

- `CreateWindowEx` を使うプログラムは、[webgui](../webgui/README.md) の部品を使って、出力欄の場所に窓を出します。使える API と操作は、そちらを見てください。
- 「窓を大きく」で、ソースを隠して窓を広げます。
- プログラムが書いたファイル（ゲームの記録など）は、このブラウザーの `localStorage` に残り、次に開いたときも読めます。名前は `playground/actba64/<サンプルの名前>/` で始まります。単独の HTML にした版の記録とは別です。
- 窓は `sandbox` の付いた iframe で動きます。無限ループになったとき、Chrome と Edge では「停止」で止められます。iframe を別のプロセスにしないブラウザーでは、ページごと固まることがあります。

## 制限

- `#prompt`・ダイアログ・ボタンなどの部品は使えません。無い API を呼ぶと `API not implemented` で止まります。
- コンソールのプログラムのファイルは仮想のもので、ページを閉じるまで残ります（次の実行でも読めます）。
- コンパイルには 1 秒ほどかかります（開いて最初の 1 回は少し長くなります）。
