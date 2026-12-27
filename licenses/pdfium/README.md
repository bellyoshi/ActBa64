# 以前同梱していた PDFium のライセンス

v0.1.4 から v0.3.8 までのソース（と、その間のコミット）には、サンプルのビューアー用に `pdfium.dll`（64bit、142.0.7401.0）が入っていました。場所は `src/actba64/samples/viewer`、のちに `src/actba64/samples/viewerby2nd` です。今は同梱していませんが、過去の版には残っているので、そのライセンス文をここに置きます。

この DLL は ActBa64 のものではありません。[bblanchon/pdfium-binaries](https://github.com/bblanchon/pdfium-binaries) が配布している PDFium のビルド（[chromium/7401](https://github.com/bblanchon/pdfium-binaries/releases/tag/chromium/7401) の `pdfium-win-x64.tgz`）と同じファイルです。

| ファイル | 中身 |
|---|---|
| [LICENSE](LICENSE) | ビルドの配布元（pdfium-binaries）のライセンス |
| [pdfium.txt](pdfium.txt) | PDFium 本体のライセンス |
| そのほか | PDFium に含まれるライブラリーのライセンス |

どれも配布物に入っていた文面のままです。ActBa64 本体のライセンスは [LICENSE](../../LICENSE)（MIT）です。

English: Source versions v0.1.4 to v0.3.8 bundled a third-party `pdfium.dll` for a sample viewer. It is no longer bundled. This folder holds the license texts that came with that build, unmodified.
