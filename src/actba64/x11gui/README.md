# 窓のプログラムを Linux で動かす

`actba64 -linux` の窓のプログラムに、窓・描画・入力・音の代わりを足して、X11 で動かします。`-mac` / `-mac-arm64` でも同じものが動きます（X11 の関数は `Include\mac` が Cocoa で作ります。`_LINUX` は `-mac` でも定義されます）。今は [samples/badon](../samples/badon/badon.abp) を動かすための分だけがあります。

## 使い方

プログラムの先頭で、`-linux` のときだけ読みます。ほかの書き換えは、パスの区切り（`\` と `/`）くらいです。

```
#ifdef _LINUX
#include "..\..\x11gui\X11Gui.sbp"
#endif
```

`src/actba64` で、隣に今の `Include` がある `actba64` を使ってビルドします。

```
actba64 samples/badon/badon.abp -linux -o badon
```

Windows でビルドしたときは、Linux へ写してから `chmod +x badon` をして、`./badon` で起動します。

## 要るもの

- X11 の画面（Wayland のデスクトップなら XWayland、WSL なら WSLg）。24 ビット以上の色
- `libX11.so.6`・`libfreetype.so.6`・`libfontconfig.so.1`（ふつうのデスクトップには入っています）
- 日本語のゴシックのフォント（`fonts-noto-cjk`、`fonts-ipafont` など）。WSL では、無ければ Windows のメイリオを使います
- 音は PulseAudio か PipeWire（`pipewire-pulse`）。無ければ鳴らないだけです

## しくみ

名前が `Lx_<API 名>` の関数を、actba64 がその API の呼び出し先にします（`Include\linux` と同じ）。

| ファイル | 中身 |
|---|---|
| `XgLib.sbp` | 共有ライブラリの宣言と、メモリの読み書き |
| `XgObj.sbp` / `XgDc.sbp` | GDI オブジェクトの表と DC |
| `XgFill.sbp` / `XgShape.sbp` / `XgBlt.sbp` | 四角・多角形・線・楕円・絵を写す |
| `XgFont.sbp` / `XgGlyph.sbp` / `XgText.sbp` | フォントを探す・字の絵を覚える・描く |
| `XgWin.sbp` / `XgMsg.sbp` / `XgEvent.sbp` | 窓・メッセージとタイマー・マウスとキー |
| `XgPulse.sbp` / `XgSound.sbp` | 音のサーバーとのやり取り・`PlaySound` |
| `XgFile.sbp` | ファイルの日時 |

絵は自前の 32 ビットのビットマップに描き、`EndPaint` で窓へ写します。四角・多角形・太さ 1 の線・`BitBlt`・`StretchBlt`（`HALFTONE` 以外）・`TransparentBlt` は、比べた絵では Windows の GDI と同じ点になります。太い線と楕円は、縁の点が少し違います。確かめるテストは [lx_x11gui.abp](../test/linux/lx_x11gui.abp) です。

## 制限

- 窓は 1 つだけで、大きさは変えられません。ボタンなどの部品、メニュー、ダイアログはありません（`MsgBox` は端末に出ます）。
- `WM_CHAR` は来ません。`WM_KEYDOWN` を使ってください。日本語の入力もできません。
- 字の斜体・下線・背景の色、点線のペン、`SRCCOPY` 以外の写し方はありません。
- 音は `PlaySound` の `SND_MEMORY` で、8 か 16 ビットの WAV だけです。前の音は止めずに重ねます。
- `FindFirstFile` に `*` と `?` は使えません。
- 無い API を使うと、コンパイラーが `has no Linux version` と警告します。`Lx_<API 名>` の関数を足してください。
