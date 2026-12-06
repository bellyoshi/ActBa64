# watchprobe（試作）

ウォッチ式を、コンパイラの式パーサ（`ParseExpr`）で AST にできるか、
abdbg にリンクすると何を引き込むかを調べるための試作。

- 入口: `src/actba64/ParserWatch.abp` の `ParseWatchExpr(src, ast)`（式 1 つ → 根のノード番号。読めなければ -1）
- `watchprobe.pj` は、`ParseWatchExpr` から届くファイルだけを並べたもの（`verify.py` が書く）

## 使い方

```
python deps.py                    # ParseWatchExpr から届く関数・ファイルを数える（deps.json を書く）
python deps.py --cut=名前,名前    # その関数をスタブにしたら、どれだけ減るか
python why.py [ファイル名 ...]     # そのファイルを引き込む呼び出しの経路
python verify.py                  # deps.json のファイルだけでビルドして動かす
```

`deps.py` は、名前が出てくるかどうかだけを見るおおまかな解析。最後は `verify.py` で実際にビルドして確かめる。

## 結果（2026-12-06）

- 関数 3998 個のうち 484 個、ファイル 209 個のうち 51 個でビルドでき、動いた（exe は全部入りの 2.3MB に対して 0.7MB）
- 使われない関数の中に無い名前があってもビルドできる。使われる関数に無い名前があれば、コンパイラは `unknown API/call` を出す
- `boolean`（`common/bool.abp`）が無いと、コンパイラはエラーを出さずに落ちる（0xC0000005）
- 大きな枝:
  - `ParseApplyAs` → 関数ポインタへのキャスト → 仮引数の並び → ByRef の既定値 → `PpIsUserFile` で、
    プリプロセッサ・RawFile・CmdLine・ExePath まで入る。`ParseCastFnPtr` をスタブにすると 484 → 382
  - Super（ClassAcc）、AB2 のシステム変数、`With`、Const マクロ、`New` も切ると 296 / 38 ファイル
  - 残りは字句解析（約 80）と式パーサの本体
- 読めた AST の例:
  - `a(i + 1)` は `AST_CALL`（配列か関数かはパーサでは決めない。lowering で決める）。デバッガー側で、名前が配列なら添字として扱う必要がある
  - `p->x.y(3)` は `AST_CALL`（右が `AST_MEMBER`）
  - `7.9 \ 2` は `BOP_IDIV`、7.9 は `AST_NUM`（extra=4、Double のビット）
  - `1 +` や `a b` は -1 を返す（落ちない）。エラーの文は `Diag` に入るだけで、まだ取り出していない
