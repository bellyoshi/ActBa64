ActBa64 説明書
==============

【名前】      ActBa64
【作者】      bellyoshi
【種別】      フリーソフト（オープンソース、MIT ライセンス）
【動作環境】  64bit 版の Windows 10 / 11（開発と動作確認は Windows 11）
【連絡先】    https://github.com/bellyoshi/ActBa64/issues
【配布元】    https://github.com/bellyoshi/ActBa64/releases


■ どんなソフトか

ActiveBasic の言語（4.20 / 4.24）の大部分をコンパイルできる、BASIC の開発環境です。
昔の ActiveBasic のプログラムを、できるだけソースを書き換えずに、今の Windows の
64bit の exe にすることを目標にしています。32bit の exe も作れます。

コンパイラ、エディタ、デバッガー、リソースコンパイラが入っています。

ActiveBasic を参考に独自に作ったもので、完全な互換性はありません。違いは次の
ページにまとめています。

  https://docs.actba64.com

ActBa64 は非公式のプロジェクトで、ActiveBasic の開発元である Discoversoft とは
無関係です。


■ インストール

インストーラーはありません。zip を好きなフォルダーに展開してください。
ファイルは同じフォルダーにまとめたまま使います。

書き込みに管理者の権限が要る場所（C:\Program Files など）は避けてください。

ほかに用意するソフトはありません。


■ アンインストール

展開したフォルダーを、フォルダーごと削除してください。
レジストリに設定は書きません。Windows の「アプリ」の一覧にも出ません。

次の場所に一時ファイルが残っていたら、それも削除してください。

  %TEMP%\ActBa64Temp

削除する前に、自分で作ったプログラムが残っていないかを確かめてください。展開先の
フォルダーに保存したもののほか、まだ保存先を決めていない新しいプロジェクトが、上の
一時フォルダーに入っていることがあります。


■ 使い方

1. ProjectEditor.exe を開きます。
2. プログラムを書きます。

     #console
     Print "Hello World!"

3. メニューの「実行」を選ぶと、コンパイルして動かします。

F1 キーで、言語のヘルプが開きます。

コマンドラインからも使えます。

     actba64 hello.abp -o hello.exe              （64bit の exe）
     actba64 hello.abp -actba32 -o hello32.exe   （32bit の exe）


■ 入っているもの

ProjectEditor.exe           エディタ。ふだんはこれを開きます
actba64.exe                 コンパイラ
rc.exe                      リソースコンパイラ
abdbg.exe                   デバッガー
ProjectCmd.exe              プロジェクトの作成などをするコマンド
Include\                    標準ヘッダ
help\                       F1 キーで開くヘルプ
templates\                  新しいプロジェクトの雛形
actba_lang_ja.csv           コンパイラのメッセージの日本語訳
actba64_jsrt.js             JavaScript / WebAssembly の出力に使うライブラリー
ProjectEditor_lang_*.csv    エディタの表示言語
keywords.txt                色分けするキーワード
setting.ini                 エディタの設定
LICENSE                     ライセンス（英語の原文）
readme.txt                  この説明書


■ 警告が出たとき

はじめて開くと「Windows によって PC が保護されました」という青い画面が出ることが
あります。exe に署名が無いためで、ウイルスが見つかったという意味ではありません。
配布元から自分で取ってきたものなら、「詳細情報」→「実行」で開けます。

ActBa64 と、ActBa64 で作った exe は、ウイルス対策ソフトに誤って検出されることが
あります。独自のコンパイラが作った、あまり出回っていない exe だからです。
検出されたときは、配布元から取り直しても同じかを確かめ、上の連絡先に知らせて
ください。

エディタ、コンパイラ、デバッガーは、自分からインターネットに接続しません。


■ ライセンスと、作ったプログラムの配布

ActBa64 は MIT ライセンスです。無料で使え、著作権表示とライセンスの文を付ければ
再配布もできます。無保証です。使って生じた損害について、作者は責任を負いません。
正式な条件は、同梱の LICENSE（英語）です。

ActBa64 で作ったプログラム（exe / dll）の著作権は、作った人にあります。無償でも
有償でも自由に配布でき、連絡は要りません。exe に組み込まれた ActBa64 の
ライブラリーの部分も、MIT ライセンスの表示を付けずに、その exe の一部として
配布できます。


■ 更新の内容

https://github.com/bellyoshi/ActBa64/releases を見てください。
版の番号は、ProjectEditor の「ヘルプ」→「バージョン情報」で分かります。
