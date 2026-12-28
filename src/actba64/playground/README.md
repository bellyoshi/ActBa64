# プレイグラウンド

ブラウザーの中で ActBa64 のコンソールプログラムをコンパイルして動かすページです。`-wasm` で WebAssembly にした ActBa64 自身を Worker で動かし、出てきた JavaScript を別の Worker で実行します。サーバーでの処理はありません。

## 作り方

Node が要ります。`src/actba64` で、このツリーからビルドした `actba64`（隣に今の `actba64_jsrt.js` と `Include` があるもの）を使います。

```
actba64 actba64.pj -wasm -X -o actba64.js
node playground/build.mjs actba64.js playground/out
```

`playground/out` に `index.html`（見た目）・`page.js`（動き）・`data.js`（コンパイラーと `Include`・サンプル。約 6 MB）ができます。`index.html` はそのままブラウザーで開けます。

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

## 制限

- コンソールだけです。窓・`#prompt`・グラフィックなどは `API not implemented` で止まります。
- ファイルは仮想のもので、ページを閉じるまで残ります（次の実行でも読めます）。
- コンパイルには 1 秒ほどかかります（開いて最初の 1 回は少し長くなります）。
