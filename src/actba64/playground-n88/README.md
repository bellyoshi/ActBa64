# N88 プレイグラウンド

N88-BASIC（`-pN88`）と ActiveBasic 2.62（`-pAB2`）のプログラムを、ブラウザーの中でコンパイルして動かすページです。ActBa64 用の[プレイグラウンド](../playground/README.md)とは別のページで、コンパイラーを動かす部分（`worker.js`）と `build.mjs` の部品だけを共用します。サーバーでの処理はありません。

## 作り方

Node が要ります。`src/actba64` で、このツリーからビルドした `actba64`（隣に今の `actba64_jsrt.js` と `Include` があるもの）を使います。

```
actba64 actba64.pj -wasm -X -o actba64.js
node playground-n88/build.mjs actba64.js playground-n88/out
node playground-n88/build.mjs --serve playground-n88/out
```

`out` に `index.html`・`files.js`・`page.js`・`data.js`（約 6 MB）ができます。

## キー入力

- `--serve` で開いたとき: 実行中に `INPUT`・`INKEY$`・`INPUT$` へ打ち込めます。画面をクリックしてから打ってください。日本語入力も使えます。
- `index.html` をファイルとして開いたときと、COOP / COEP ヘッダーの無いサイトに置いたとき: 「先に書いておく入力」の欄から、`INPUT` には 1 行ずつ、`INKEY$` には 0.1 秒に 1 文字ずつ渡します。止まって待つのに `SharedArrayBuffer` を使うためです。
- `INKEY$` の英字は大文字で、矢印キーは Windows の仮想キーの番号です（Windows 版と同じ）。

## 開き方

- `index.html#2-graph` のように、サンプルの名前を付けるとそれを選んで開きます。
- `index.html#code=` のあとへ `encodeURIComponent` したソースを付けると、そのソースが入った状態で開きます。`&mode=ab2` を足すと ActiveBasic 2.62 です。「実行」を押すまで動きません。

## 手元のファイル

「新規」で、空のプログラムから書き始めます。ソースの種類は今のままで、名前は N88-BASIC なら `new.bas`、ActiveBasic 2.62 なら `new.abp` です。「開く」（またはドラッグ）で 1 つ開き、「保存」（Ctrl + S）でダウンロードとして保存します。文字コードの扱いは[プレイグラウンド](../playground/README.md)と同じです（`../playground/files.js`）。開いたとき、行番号で始まれば N88-BASIC、`#console` などがあれば ActiveBasic 2.62 を選びます。

## しくみ

| ファイル | 中身 |
|---|---|
| `screen.js` | 640×480 の画面。線・円・塗りつぶし・字を、自前の画素で描く |
| `run.js` | N88 の窓とスレッド、キー、カーソル。`#console` のプログラムの画面（80 桁 × 30 行） |
| `page.html` / `page.js` | ページ |
| `samples/*.bas` | サンプル。1 行目に `ActiveBasic 2.62` とあれば `-pAB2`。同じ名前の `.txt` は「先に書いておく入力」 |

プログラムは Worker で動き、描くと 16 ms に 1 回まで画面をページへ送ります。`GOTO` で回り続けていても、途中の絵が出て、「停止」で止まります。

`Include\N88BASIC` の UI スレッドは、`CreateThread` の中で `GetMessage` に来るまで動かし、例外で抜けて本体へ戻します。そのあとのメッセージは、本体が `INPUT` や `INKEY$` に来たときに渡します。

## 制限

- 画面は 1 つだけです。ActiveBasic 2.62 の `Window` やボタンを使うプログラムは動きません。
- 四角は Windows 版と点まで同じですが、斜めの線と円の縁は 1 点ほど違うことがあります。
- 文字列をつなぐだけのループを何百万回も続けると、メモリーが足りなくなって止まります（文字列が回収されないため。Windows 版でも増え続けます）。
- プログラムが書いたファイルは、次の実行には残りません。
