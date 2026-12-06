# watchprobe

abdbg のウォッチ式（`w`）と条件付きブレークポイントは、コンパイラの式パーサで式を読む
（`src/actba64/ParserWatch.abp` の `ParseWatchExpr`。計算は `src/abdbg/AdExpr.sbp` が AST をたどって行う）。
abdbg にはコンパイラの全部ではなく、`ParseWatchExpr` から届くファイルだけを入れる。
このフォルダは、その「届くファイル」を調べて `abdbg.pj` / `dbgtest.pj` に書く道具と、最初の試作。

## 切った枝

引き込みが大きい 2 か所は、コンパイラでは別のファイルに分け、abdbg では空の版（`src/abdbg/AdParseStub.sbp`）を使う。

| 関数 | コンパイラのファイル | 引き込むもの |
|---|---|---|
| `ParseCastFnPtr` | `ParserCastFnPtr.abp` | `x As *Function(...)` の仮引数の並び → ByRef の既定値 → プリプロセッサ・ファイル・コマンドライン |
| `ParseFactorTryMacro` | `ParserFactorMacro.abp` | 引数付き Const マクロの表と展開 |

## パーサが変わったとき

- 今あるファイルの中の変更は、そのまま abdbg にも入る（abdbg.pj は `..\actba64\*.abp` を指している）
- 新しく別のファイルの関数を呼ぶようになると、abdbg と dbgtest のビルドが `unknown API/call '...'` で止まる
  （`src/abdbg/run_test.ps1` と `src/dbgtest/rundbgtest.ps1` は毎回ソースからビルドするので、CI で分かる）。そのときは:

  ```
  python deps.py --cut=parsecastfnptr,parsefactortrymacro
  python pjlist.py            # abdbg.pj と dbgtest.pj に足りないファイルを足す
  python pjlist.py --check    # 足りない / 余分があれば 1
  ```

- 届く関数の中で `Print` しないこと（abdbg は標準出力を ProjectEditor との通信に使う）。`python prints.py` で探せる
- `ParseCastFnPtr` / `ParseFactorTryMacro` の引数や戻り値を変えたら、`AdParseStub.sbp` も合わせる（合っていなければビルドが止まる）
- 新しい AST の種類・演算子は、`AdExpr.sbp` が `not supported in a watch` の誤りを返す。計算させるには `AxNode` に足す

## 道具

```
python deps.py [--cut=名前,...]   # ParseWatchExpr から届く関数・ファイルを数える（deps.json を書く。名前の出現だけを見るおおまかな解析）
python why.py [ファイル名 ...]     # そのファイルを引き込む呼び出しの経路
python verify.py                  # deps.json のファイルだけで watchprobe をビルドして動かす
python pjlist.py [--check]        # deps.json から abdbg.pj / dbgtest.pj を書く・調べる
python prints.py                  # 届く関数の中の Print など
```

## 調べた結果（2026-12-06）

- 何も切らないと、関数 3998 個のうち 484 個・ファイル 209 個のうち 51 個（watchprobe.exe は 0.7MB。全部入りは 2.3MB）
- 2 か所を切ると 334 個・40 ファイル。abdbg.exe は 422KB → 742KB
- 使われない関数の中に無い名前があってもビルドできる。`boolean`（`common/bool.abp`）が無いと、コンパイラはエラーを出さずに落ちる（0xC0000005）
- パーサは `a(i)` を `AST_CALL` にする（配列か関数かは lowering で決める）。`AdExpr` は名前の後の `( )` を添字として読む
- 印の無い 32bit の整数リテラルは 0 .. 4294967295（`ParserLitFold.abp` と同じ）。`-2147483648` は単項の `-` と 2147483648 の木
- 強さの順はコンパイラと同じ。試した時点のコンパイラは `*` `/` `\` `Mod` を同じ強さにしていたが、AB4.24 は
  `10 Mod 3 * 2` = 4、`20 \ 3 * 2` = 12 で `Mod` だけ `*` より弱い。コンパイラを AB4.24 に合わせた（`t_mod_prec`）
