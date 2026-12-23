# プレイグラウンド

ブラウザーの中で ActBa64 のコンソールプログラムをコンパイルして動かすページです。`-js` で JavaScript にした ActBa64 自身を Worker で動かし、出てきた JavaScript を別の Worker で実行します。サーバーでの処理はありません。

## 作り方

Node が要ります。`src/actba64` で、このツリーからビルドした `actba64`（隣に今の `actba64_jsrt.js` と `Include` があるもの）を使います。

```
actba64 actba64.pj -js -X -o actba64.js
node playground/build.mjs actba64.js playground.html
```

できた `playground.html`（約 13 MB）はそのままブラウザーで開けます。

## Input

- ファイルとして開いたとき: 入力は実行の前に「Input に渡す入力」へ書いておきます。
- `node playground/build.mjs --serve playground.html` で開いたとき: 実行中に打ち込めます。止まって待つのに `SharedArrayBuffer` を使うので、COOP / COEP ヘッダーが要ります。ほかのサーバーに置くときも、この 2 つが無ければ上の動きになります。

## 制限

- コンソールだけです。窓・`#prompt`・グラフィックなどは `API not implemented` で止まります。
- ファイルは実行ごとの仮想のもので、終わると消えます。
- コンパイルには数秒かかります。
