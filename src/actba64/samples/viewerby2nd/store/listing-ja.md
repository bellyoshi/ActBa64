# Store の掲載情報（下書き）

## 説明

2 台目のモニターやプロジェクターに、画像・PDF・動画だけを映すビューアーです。

手元の「操作画面」で次の資料を選び、準備ができてから「スクリーン」に出せます。見ている人には、選んだ資料だけが見えます。

- 画像（jpg / png / bmp / webp / svg）、PDF、動画（mp4 / avi / mov / wmv）を表示
- 映したまま、手元で次の資料を選んで確認
- PDF のページ送り。縦長のページを上下に分けて大きく映す「半ページずつ表示」
- 拡大・縮小（100〜500%）、回転、幅に合わせる
- PageUp / PageDown でページ送り
- 資料を隠して背景だけにする「背景表示」
- 一覧の順番を入れ替え
- 資料の並びと、ページ・拡大・回転を「発表セット」に保存して、本番で開き直せる
- 2 台目のモニターをつなぐと、自動でそこに全画面表示

動画と WebP は Windows に入っている機能で表示します。Windows の構成によっては、開けない形式があります。

## 短い説明

2 台目のモニターに、画像・PDF・動画だけを映すビューアー

## runFullTrust を使う理由（Submission options）

This is a Win32 desktop application (native x64 executable) packaged as MSIX. It needs runFullTrust to run its Win32 process, which shows a control window on one monitor and a full-screen presentation window on another, and opens the files the user selects. It does not use elevation, services, drivers or the network.

## 生成 AI の申告（ポリシー 11.16）

アプリの中で生成 AI は動かないので、対象外。

## 要るもの

- [ ] スクリーンショット（PNG、1366 x 768 以上。1 枚以上、4 枚以上が勧め）
- [ ] プライバシーポリシーの URL（privacy.md を公開する）
- [ ] 年齢区分の回答
- [ ] アプリ名の予約
- [ ] 予約した名前の「製品 ID」の値で、MSIX を作り直す（`make_msix.ps1 -Identity ... -Publisher ... -PublisherName ...`）

## 審査前の検査（App Certification Kit）

管理者の PowerShell で、`make_msix.ps1` の layout を `Add-AppxPackage -Register` で入れてから:

    & "${env:ProgramFiles(x86)}\Windows Kits\10\App Certification Kit\appcert.exe" test -packagefullname (Get-AppxPackage ViewerBy2nd.LocalTest).PackageFullName -reportoutputpath C:\Temp\wack.xml

2026-12-29 の v2.1.0 は総合で合格。任意の「ブロック済みの実行可能ファイル」だけ不合格だった。
ActBa64 の標準ライブラリーが持つ CreateProcess / ShellExecute の参照（ビューアーは使わない）と、
pdfium.dll の中の "reg" / "cdb" という並びが拾われたもの。
