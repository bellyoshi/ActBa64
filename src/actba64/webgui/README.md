# 窓のプログラムをブラウザーで動かす

`actba64 -js` の出力に、窓・描画・入力・音・ファイルの代わりを足して、ブラウザーで開ける HTML を 1 つ作ります。今は [samples/badon](../samples/badon/badon.abp) と [samples/daifugo](../samples/daifugo/daifugo.abp) を動かすための分だけがあります。

## 作り方

Node が要ります。`src/actba64` で、隣に今の `actba64_jsrt.js` と `Include` がある `actba64` を使います。

```
actba64 samples/badon/badon.abp -js -X -o bin/web/badon.js
node webgui/build.mjs bin/web/badon.js
```

`bin/web/badon.html` ができます。そのままブラウザーで開くか、どこかのサイトに置いてください。特別なヘッダーは要りません。

[プレイグラウンド](../playground/README.md)も、窓のプログラムを動かすのにこのフォルダーの部品を使います。

サイトに置くときは、作る HTML と題名も書けます。

```
node webgui/build.mjs bin/web/badon.js <サイト>/actba64/badon/index.html "赤竜の槍"
```

画像などのファイルを読むプログラムは、そのフォルダーも書きます。exe の隣にあるものとして読めます。

```
actba64 samples/rpg/rpg.abp -js -X -o bin/web/rpg.js
node webgui/build.mjs bin/web/rpg.js bin/web/rpg.html "あくとばちゃんの RPG" samples/rpg/assets
```

## しくみ

| ファイル | 中身 |
|---|---|
| `host.js` | ファイル。`localStorage` に置く |
| `gdi.js` | GDI。ビットマップ 1 枚を canvas 1 枚にする |
| `window.js` | 窓・マウス・指・キー・タイマー・音 |
| `page.html` | ページのひな形 |
| `build.mjs` | 上のファイルとプログラムを 1 つの HTML にまとめる |

ブラウザーではメッセージを待ち続けられません。`GetMessage` に来たところで例外を投げてプログラムから抜け、そのあとはイベントが来るたびに窓の手続きを直に呼びます。

## 操作

- 指で触ったときは、離すと左クリック、長く押すと右クリックになります。
- 記録（プログラムが書いたファイル）は、そのブラウザーに残ります。名前は `actba64/<プログラム名>/` で始まります。

## 制限

- `GetMessage` より後ろの文は実行されません（後始末をここに書いていても通りません）。
- 文字列は自動では回収されません（回収は MAIN のループの先頭で走り、ブラウザーではそこへ戻らないため）。文字列を作り続けるプログラムは、`WM_TIMER` の処理の初めなど、一時の文字列を使っていない所で `StrCollect()` を呼んでください。呼ばないと、しばらくして `out of memory (heap)` で止まります。
- 窓は 1 つだけです。ボタンなどの部品、`MsgBox`、メニュー、ダイアログはありません。`MessageBox` は OK だけのものを、ページの下の帯に出します（閉じるのを待ちません）。
- `LoadImage` は、圧縮の無い 8・24・32 ビットの BMP ファイルだけです。大きさは変えられません。
- 無い API を呼ぶと `API not implemented` と名前を出して止まります。`gdi.js` か `window.js` に `W.<API の名前>` を足してください。
- 音は `PlaySound` の `SND_MEMORY` で、8 ビットのモノラルの WAV だけです。最初にクリックするかキーを押すまでは鳴りません。
- `Meiryo UI` が無い環境では、ほかの字体を横に縮めて幅を合わせます。
