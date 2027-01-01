# actba64 の String GC

文字列専用のハイブリッド GC。**アルゴリズム本体は Include**、コンパイラはルート・セーフポイント・BSS 領域・極小組込に限定する。言語仕様側の要約は [language.md §6](./language.md) を参照。

| 役割 | ファイル |
|---|---|
| 確保・precise マーク・掃き出し（Basic） | [`src/Include/default/StringGc.abp`](../src/Include/default/StringGc.abp) |
| GC 定数・武装フラグ | [`src/actba64/AstLower.abp`](../src/actba64/AstLower.abp) |
| 組込スタブ（Region / InRange / MarkUserBss / MarkStack） | [`src/actba64/StrGcStub.abp`](../src/actba64/StrGcStub.abp) |
| IR Collect 本体（主に `-actba32` セーフポイント） | [`src/actba64/StrGcCollect.abp`](../src/actba64/StrGcCollect.abp) |
| precise ルート登録 | [`src/actba64/AstLowerApi.abp`](../src/actba64/AstLowerApi.abp) / [`AstLowerStrQuery.abp`](../src/actba64/AstLowerStrQuery.abp) |
| セーフポイント・`LowFindFunc` 呼出 | [`src/actba64/AstLowerRt.abp`](../src/actba64/AstLowerRt.abp) |
| `cmp rcx,rax` / `gs:[8]` / `fs:[4]` | [`IR.abp`](../src/actba64/IR.abp) / Emitter / CodeGen |

C ランタイムや別 DLL は使わない。`HeapAlloc` / `HeapFree`（`kernel32`）だけを呼び、マーク表は PE の BSS（グローバル領域の末尾）に置く。

---

## 0. Include 公開 API

`default.idx` が常時 [`StringGc.abp`](../src/Include/default/StringGc.abp) を読む。

| 名前 | 役割 |
|---|---|
| `Function StrHeapAlloc(nbytes As Long) As VoidPtr` | HeapAlloc + `blocks[]` 登録。戻りは **ヘッダ先頭**（呼び出し側が +4） |
| `Sub StrGcMarkPrecise(p As VoidPtr)` | precise マーク |
| `Sub StrGcMarkCons(p As VoidPtr)` | conservative マーク（現行実装はタグ必須にしない） |
| `Sub StrGcMarkHeap()` | `New` / `malloc` などの塊の中の conservative 走査（§6.6） |
| `Sub StrCollect()` | 回収する数に届いていれば（`StrGcDue`）、表を並べ → グローバル precise → `GcMarkUserBss` → `GcMarkStack` → `StrGcMarkHeap` → sweep |

コンパイラが注入する組込（AST 無し・`LowAddFunc`）:

| 名前 | 役割 |
|---|---|
| `Function StrGcRegion() As VoidPtr` | BSS GC 領域先頭（`g_gcBaseOff`） |
| `Function StrGcGlobals() As VoidPtr` | ユーザ BSS 先頭 |
| `Function StrGcUserBssSize() As Long` | ユーザ BSS バイト数（= `g_gcBaseOff`） |
| `Function StrGcInRange(p, lo, hi As VoidPtr) As Long` | 符号なし `lo <= p <= hi`（32bit stdcall は `ret 12`） |
| `Sub GcMarkUserBss()` | ユーザ BSS の conservative 走査（1 語ごとに Include の `StrGcMarkCons`。無ければ IR Cons） |
| `Sub GcMarkStack()` | RSP〜TEB StackBase の conservative 走査（同上） |

コンパイラが残す手助け: precise ルート表、セーフポイント挿入、BSS `GC_REGION_SIZE` 追記、上記スタブ。

**32bit (`-actba32`)**: セーフポイントも 64bit と同様に Include の `StrCollect` を呼ぶ（BSS/スタックの conservative は IR スタブ）。IR `StrCollect` 本体は Include が無いときのフォールバック。

---

## 1. なぜ GC か

ActiveBasic 4.20 互換の `String` は **代入のたびに新しいヒープ塊を指すポインタ** になる。連結・`Mid$`・`Str$` は毎回確保する。参照カウントも、代入時の `StrFree` も行わない。

代入時に旧値をすぐ `HeapFree` すると、別名（同じ塊を指す別変数）や、関数の戻り値をまだ rax に載せる前に潰す事故が起きる。そこで **生きているポインタから到達できる塊だけ残し、残りをまとめて解放** する。

コンパクション（塊の引っ越し）はしない。一度確保したアドレスは、解放されるまで変わらない。`StrPtr` で取った内部ポインタも、親 `String` がマークされていれば有効なまま。

---

## 2. 文字列のメモリ表現

ActiveBasic と同じレイアウト。

```
  HeapAlloc が返す base
  ┌─────────────┬──────────────────┬────┐
  │ dword ヘッダ  │  バイト列（len）   │ NUL│
  └─────────────┴──────────────────┴────┘
         ▲                    ▲
         │                    └─ ユーザが見る String / StrPtr
         │                       （base + 4）
         └─ bit31 = ヒープ印（0x80000000）
            bit30..0 = 長さ（埋め込み NUL を含む）
```

- 確保サイズは `len + 5`（ヘッダ 4 + データ + 終端 NUL）。
- `Len(s)` は `[ptr-4] & 0x7FFFFFFF`。`lstrlenA` ではない。
- 静的リテラル（`OP_LEA_RAX_STR`）も直前 4 バイトに長さを持つが、**ヒープ印は付けない**。GC の `blocks[]` にも載らない。
- `MakeStr(p)` は `lstrlenA` で長さを取り、上記レイアウトへ複製する。

ヒープ印の意味:

- **precise マーク**では使わない（登録済み塊なら無条件にマーク）。
- **conservative マーク**では必須。ヘッダに印が無い塊はスキップする（確保直後でまだヘッダを書いていない窓、および「たまたまアドレス範囲に入った整数」への耐性の一部）。
- 旧 `StrFree`（印がある塊だけ `HeapFree(base)`）はどこからも呼ばれなくなったので消した。

---

## 3. 全体像

```
  Cat / Mid$ / Str$ / Chr$ / Input / MakeStr
            │
            ▼
     StrHeapAlloc(size)     ← HeapAlloc + blocks[] へ登録
            │
            ▼
     ヘッダに (len | 0x80000000) を書く
     rax = base + 4
            │
            ▼
     代入はポインタ格納のみ（旧値は即解放しない）
            │
            ▼
     セーフポイント
       1. ローカル precise ルートを marks[] に付ける（回収しないときは付けない）
       2. StrCollect（塊が回収する数に届いていなければ何もしない）
            blocks[] を base の昇順に並べる
            グローバル precise ルート
            ユーザ BSS の conservative 走査
            スタックの conservative 走査
            プロセスヒープの使用中の塊の conservative 走査
            未マーク塊を HeapFree、残りを前へ詰める（並びは崩さない）
            残した塊の marks[] を 0 に
```

回収するのは **String の塊だけ**。`malloc` や `New` の塊は、回収はしないが、中にある String のポインタは印を付けるために調べる（§6.6）。UDT や `*Byte` は precise ルートとしては登録しない。

---

## 4. BSS 上の GC 領域

モジュール `Dim` をグローバルへ割り当てたあと、その末尾に固定サイズの領域を足す。

```
g_gcBaseOff = g_globDataSize
g_globDataSize = g_globDataSize + GC_REGION_SIZE   ' 2104
```

オフセットは `AstLower.abp` 先頭の定数（Include は `StringGc.abp` の `STRGC_HDR_*`）。見出しの枠と塊ポインタ枠は **32/64 どちらも 8 バイト刻み**（`SHL_ECX_3`）。32bit では下位 4 バイトだけ使う。

| オフセット | 定数 | 内容 |
|---|---|---|
| 0 | `GC_HDR_COUNT` | 登録数 |
| 8 | `GC_HDR_CAP` | `blocks[]` / `marks[]` の容量（最初は 0） |
| 16 | `GC_HDR_BLOCKS` | `blocks[]` の先頭（ヒープ）。各要素は `HeapAlloc` の **base** |
| 24 | `GC_HDR_MARKS` | `marks[]` の先頭（ヒープ）。1 バイト/塊 |
| 32 | `GC_HDR_LO` | 登録した塊の最小の base（最初は 0） |
| 40 | `GC_HDR_HI` | 登録した塊の最大の終わり（base + 確保バイト数） |
| 48 | `GC_HDR_PRECISE_COUNT` | グローバル precise ルート数 |
| 56 | `GC_HDR_PRECISE_ROOTS` | ルートの BSS オフセット（各 4 バイト、最大 512） |
| 2104 | `GC_REGION_SIZE` | 領域全体 |

`blocks[i]` が指すのはユーザポインタではなく **ヘッダ先頭**。マーク時に `user = base+4`、`end = user+len` を計算する。

`blocks[]` と `marks[]` はヒープに置く。IR（マーク・回収）は見出しからポインタを読み（`LEA` のあと `LOAD_PTR`）、そこに添字を足す。数に上限は無く、満ちたら `StrHeapAlloc` が `StrGcGrow` で倍にする（最初は 1024）。

`StrHeapAlloc` は表に載せるたびに `[lo, hi]` を広げる（縮めない）。マーク（IR と `StrGcMarkOne`）はポインタがこの範囲の外なら表を探さずに抜ける。スタックやコードのアドレスはほとんどここで落ちるので、conservative 走査の多くが表を探さない。以前は BSS に `blocks[4096]` を置き、4096 個を超えた塊は表に載らず二度と解放されなかった（回帰: `t_strgc_many.abp`）。

---

## 5. 確保: `StrHeapAlloc`

[`StringGc.abp`](../src/Include/default/StringGc.abp) の `StrHeapAlloc`。コンパイラ組込経路（Cat / Mid$ / …）は `LowFindFunc("StrHeapAlloc")` で呼ぶ。

1. `GetProcessHeap` → `HeapAlloc(heap, 0, nbytes)`。
2. 失敗なら 0 を返す。
3. `count` が容量に達していれば `StrGcGrow` で `blocks[]` / `marks[]` を倍にする（新しい表に写し、古い表は `HeapFree`）。
4. 容量が足りれば `blocks[count] = base`、`count++`。`StrGcGrow` がメモリ不足で失敗したときだけ表に載せない（その塊はリーク）。
5. 戻りは base（ユーザポインタへの `+4` は Cat 等が行う）。

Include の `StrHeapAlloc` が無いとき（`default.idx` が見つからないとき）に使う IR の確保は表を伸ばさない。容量が 0 のままなので、その場合は塊を表に載せない。

---

## 6. マーク

### 6.1 共通本体

[`StringGc.abp`](../src/Include/default/StringGc.abp) の `StrGcMarkOne`。ポインタ範囲判定は組込 `StrGcInRange`（符号なし）。

入力は候補ポインタ `p`。`blocks[]` は base の昇順に並べてあり（`StrGcSortBlocks`。並んでいなければヒープソートで並べる。`marks[]` も一緒に動かす）、二分探索で引く。

```
if ptr == 0: return
if ptr が [lo, hi] の外: return
StrGcSortBlocks()
i = base <= ptr となる最後の添字（二分探索）。無ければ return
base = blocks[i]
len  = [base] & 0x7FFFFFFF
user = base + 4
end  = user + len
if StrGcInRange(ptr, user, end): marks[i] = 1
```

塊は重ならないので、`ptr` が入りうるのは base <= ptr となる最後の塊だけ。以前は表を頭から全部見ていたので、1 回の回収が 生きた数 × 走査する語数（precise ルート + ユーザ BSS の語 + スタックの語）になり、`Dim a[480] As String` を MAIN のループで埋めると終わらなくなっていた（回帰: `t_strgc_bigarr.abp`）。

`StrHeapAlloc` は表の末尾に足すので、並びは崩れる。どこまで並んでいるかは Include の大域 `g_sgcSorted` が覚える。

### 6.2 Precise: グローバル

MAIN 先頭で [`LowEmitGcPreciseRootsInit`](../src/actba64/AstLowerRt.abp) が、コンパイル時に集めた BSS オフセットを `precise_roots[]` へ書き、個数を `precise_count` に入れる。

`StrCollect` は各オフセットについて:

```
p = *(globals + precise_roots[i])   ' LOAD_PTR
StrGcMarkPrecise(p)
```

対象はモジュールの `Dim s As String` と `Dim a(n) As String` の各要素。**UDT メンバの String は型表で区別できないため入れない。**

### 6.3 Precise: ローカル

関数ごとに `g_fnPreciseRoots[]`（フレームオフセット）を持つ。セーフポイント直前の [`LowEmitPreciseLocalMarks`](../src/actba64/AstLowerRt.abp) が、Collect の **前** に:

```
LOAD_LOCAL off
CALL StrGcMarkPrecise
```

をルート数だけ出す。ここが marks[] を付ける唯一の「今のフレーム」経路。Collect 側はローカルオフセットを知らない。

登録タイミング:

- `LowAddSym` で `ty = TY_STRING` かつ ByVal（`isByRef = 0`）
- `TY_STRING_ARR` は要素ごとにオフセットを足す
- 関数の戻り値スロットも通常のローカルと同じ（名前は関数名）
- **ByRef String 引数は登録しない**（スロットはポインタのポインタ）

x64 の第 5 引数以降は `LowAddSym` 時点の負オフセットから、実在の `[rbp+0x30+(i-4)*8]` へ [`LowRetargetFnPreciseRoot`](../src/actba64/AstLowerApi.abp) で付け替える。付け替えないと、存在しないスタックスロットをマークして戻り String を落とす。

非引数ローカルは関数入口で 0 初期化。未初期化のゴミを String ポインタとしてマークしないため。String の配列は、入口では先頭の要素だけが 0 になり、残りは `Dim` を通るときに 0 にする（ほかの配列と同じ `LowDimZeroLocal`。回帰: `t_str_arr_zero.abp`）。

### 6.4 Conservative: ユーザ BSS

`offset = 0` から `g_gcBaseOff` 直前まで、ポインタ幅刻みで `LOAD_PTR` → `StrGcMarkCons`（Include。無いときは IR Cons で、表を頭から見る）。GC 領域自身は走査しない。

ここに UDT 内 String、`*Byte` に残ったユーザポインタ、誤って載った整数が混ざる。ヒープ印と範囲判定で、登録塊に当たらない値は無視される。

### 6.5 Conservative: スタック

Collect フレーム内の RSP から、TEB の **StackBase**（x64: `gs:[8]`、`OP_MOV_RAX_GS8`）の直前まで、ポインタ幅刻み。

- 走査するのは **メモリ上のスタック** だけ。rax / rcx / rsi などレジスタは見ない。
- Collect 自身のフレームも含む（候補ポインタが一時的に積まれていれば拾える）。
- 呼び出し元のフレームも、まだ return していなければ範囲に入る。

### 6.6 Conservative: プロセスヒープ

`StrGcMarkHeap` が `HeapWalk(GetProcessHeap())` で使用中の塊を全部たどり、中をポインタ幅刻みで見る。`New` したオブジェクト、`malloc` / `calloc` / `realloc` / `HeapAlloc` した `Type` の中の String はこれで残る（回帰: `t_gc_heap_str.abp`。以前は、大域とスタックから直に指されていない String が消えていた）。

- 確保と解放の側は何も記録しない。遅くならず、別のスレッドで `malloc` しても困らない。たどる間は `HeapLock` する。
- 塊がどこから指されているかは見ない。`Delete` / `free` するまで、中の String は生きているとみなす。
- String の塊（頭が ヒープ印 + 長さ で、大きさが 長さ + 5）と、`blocks[]` / `marks[]` は飛ばす。
- 値が `[lo, hi]` の外なら、関数を呼ばずに捨てる（`StrGcMarkRange`）。
- 手間（String でない塊の数 × 2 + バイト数 / 128。Windows が起動のときから持つ塊のぶんの 4096 を引く）を `g_sgcWork` に覚え、次に回収する数の下限にする（§8）。大きなバッファがあるときに、回収のたびに全部読み直すのを抑える。
- 見ないもの: `HeapCreate` した別のヒープ、`VirtualAlloc`、ポインタ幅にそろっていない場所（`Align(1)` の `Type`）の String。
- `-linux` / `-mac` は `LxHeap.abp` の `Lx_HeapWalk`、`-js` / `-wasm` は `actba64_jsrt.js` の `HeapWalk` がたどる。

---

## 7. 掃き出しと marks クリア

[`StringGc.abp`](../src/Include/default/StringGc.abp) の `StrGcSweep`。頭から見て、印の無い塊は `HeapFree`、印のある塊は前へ詰めて印を 0 に戻す。並びを崩さないので、次の回収で並べ直すのは新しく足した塊のぶんだけで済む（`g_sgcSorted = count`）。最後に `g_sgcNext = 残った数 × 2` とする。

IR の回収本体（Include が無いとき）は今も `i = count-1` から 0 方向へ swap-remove し、marks クリアは掃き出しの後。

---

## 8. セーフポイント（いつ集めるか）

[`LowEmitStrCollectSafepoint`](../src/actba64/AstLowerRt.abp):

```
LowEmitPreciseLocalMarks(ctx)   ' CALL StrGcMarkPrecise（Include。無ければ IR Precise）
CALL StrCollect                 ' Include（無ければ IR Collect）
```

`g_strGcArmed = 0` なら何もしない。`LowEmitCallStrHeapAlloc` が初めて成功すると武装する。

**回収する数（`StrGcDue`）:** セーフポイントは MAIN のループの先頭ごとに来るが、Include の `StrCollect` は、表の塊の数が次のどれにも届いたときだけ回収する。

- 前回の回収で残った数の 2 倍（`g_sgcNext`）
- `STRGC_MIN_COLLECT = 1024`
- ユーザ BSS のバイト数の 1/32（大きな大域配列があると 1 回の走査が重いので、間を空ける）
- 前回ヒープをたどった手間（`g_sgcWork`、§6.6）

届いていなければ `StrCollect` は何もせず、`StrGcMarkPrecise`（ローカル precise ルート）も印を付けない。印を付けて回収しないと、その印が次の回収まで残るため。回収を飛ばすのは塊を長く持つだけで、安全側。以前は毎回回収していたので、生きた String が多いとループ 1 回ごとに表全体を走査し、全体で 2 乗の手間になっていた。

**MAIN ループは例外:** セーフポイントは本体 lower **前**に出すため、その時点ではまだ武装していないことがある。`LowMaybeLoopStrCollect` が AST 上で確保（Cat / Mid$ 等）を見つけたら、先に武装してから Collect を出す（出さないとループ内の一時 String が `blocks[]` 上限まで溜まる）。

AST 上の見分け方（`LowAstNeedsStrGcHit`）: 文字列の `+` は構文解析の後も `BOP_ADD` のままで、`BOP_CAT` になるのは `&` だけなので、`BOP_ADD` は項の型（`LowIsStringExpr`）を見て連結かどうかを決める。以前は `BOP_CAT` だけを見ていたので、`a = b + "ABC"` だけのループでは回収されず、メモリーが増え続けた（回帰: `t_gc_concat.abp`）。数の足し算だけのループには、今までどおり何も足さない。

回収されない形も残っている: 関数の呼び出しだけで String を作るループ（上の理由で呼び出しは見ない）と、`Goto` で回るだけのプログラム（ループの節が無い）。`Print` などの文を通れば、そこで回収される。通らないときは `StrCollect()` を自分で呼ぶ。

**`New` したオブジェクトの `String` は根にならない（未修正）:** ヒープは走査しないので、`New` したオブジェクトのフィールドだけが指す String は、回収が走ると解放される。`&` や `Str$` のあるループ、`Print` の後と同じく、`+` のあるループでも起きる。大域の変数にも同じ String を入れておけば残る。

挿入箇所:

| 地点 | 理由 |
|---|---|
| `For` / `While` / `Do` のループ先頭（**MAIN のみ**） | メッセージループ等で回収。関数内は出さない（下記） |
| `Print` / `Input` のあと | 一時 String を回収 |
| モジュール MAIN 終了直前 | プロセス終了前の掃除（その後すぐ `ExitProcess`） |

関数エピローグでは Collect しない。`Mid$` や `Hl_Lower$` のような入れ子の終了時に、呼び出し元の `String` が conservative 走査から漏れて `HeapFree` されるのを避けるため。GUI ではメッセージループ（MAIN の `Do`）の先頭で回収する。関数内の一時値は、MAIN に戻ったあとで回収する。

**関数内ループでも Collect しない**（2026-09 修正）。`TrimCode$(Mid$(s, 10))` のように ByVal String 引数へ渡した `Mid$` 一時値が、関数内 `While`/`For` の Collect で unmarked のまま掃き出され、`"ja"` → `"a"` / `"j"` のように壊れる事例があった。呼び出し元のホーム領域や precise ルートがあっても再現するため、関数内セーフポイントは出さず MAIN に任せる。

**-actba32 の MAIN ループも Collect しない**（2026-10）。`junk` の Cat/Mid$ と `Mid$(t, 10)` を同じ `For` で回すと、Include `StrCollect` で回収は進むが UAF（AV）になる。IR Collect にすると回収が進まず `blocks[]` が上限まで伸びる。64bit の MAIN ループ Collect は有効。32bit は `Print` 後など従来のセーフポイントのみ。

---

## 9. コンパイラ側のルート表

コンパイル中のメモリ（実行ファイルには出ない）:

| 表 | 内容 |
|---|---|
| `g_preciseRoots[]` / `g_preciseRootCount` | グローバル String の BSS オフセット。MAIN で BSS へコピー |
| `g_fnPreciseRoots[]` / `g_fnPreciseRootCount` | 現在の関数のフレームオフセット。関数ごとにリセット |

上限はどちらも `GC_MAX_PRECISE = 512`。溢れた分は precise に乗らず、conservative 頼みになる。

---

## 10. ランタイムの出る順

`AstToIr` 末尾で文字列ランタイム本体のあと、GC **組込スタブ**だけを出す（アルゴリズム本体は Include の通常 Function）:

```
Cat / Mid / Str$ / Print / Input / Val / ...
MakeStr / StrCmp（呼ばれたとき）
StrHeapAlloc / Precise / Cons / Collect（IR・フォールバックおよび 32bit Collect）
StrGcRegion / Globals / UserBssSize / InRange / GcMarkUserBss / GcMarkStack
```

---

## 11. 制約と既知の落とし穴

生きたポインタが次のどれにも無いと、次のセーフポイントで塊は解放される。

1. **レジスタ専用の一時値**  
   ループ先頭の Collect の直前に、結果が rax だけ、スタックにも precise スロットにも無い。

2. **UDT の String メンバ**  
   precise 未登録。その UDT がグローバルか、スタックか、プロセスヒープの塊の中にあって、conservative に見える必要がある（§6.4〜6.6）。

3. **ByRef String**  
   実体スロットは呼び出し元側。呼び出し先のフレームオフセットはルートにならない。

4. **ヒープ印の無い塊**  
   conservative はスキップ。precise ならマークする。確保とヘッダ書き込みの間にセーフポイントは挿入していない。

5. **`malloc` と String の混同**  
   `MakeStr` は複製する。元バッファは回収の対象外（中の String のポインタは見る）。`free` は手動。

6. **4096 塊を超える確保（修正済）**  
   以前は表が 4096 個で満ち、超えた分はリークした。いまは表を倍にする。範囲 `[lo, hi]` の中のポインタは、Include の `StrGcMarkOne` では並べた表の二分探索で引く（IR のマークは今も線形探索）。

7. **関数ラベル ID と戻り型の衝突（修正済）**  
   `AST_FUNC.extra` をラベルで上書きすると `TY_STRING` と衝突し、戻りが precise から外れた。extra は Parser の戻り型のまま。

8. **塊の先頭のヘッダを書かない確保（`Str$`、修正済）**  
   `StrGcMarkOne` は `blocks[i]`（base）のヘッダで範囲を出し、**最初に当たった塊に印を付けて抜ける**。`Str$` は 20 バイトの塊の後ろに数字を右詰めで置き、長さは `start-4` に書くだけで、base の 4 バイトは HeapAlloc の未初期化のままだった。そこに古い文字列のゴミ（例: 0x5A5A5A5A）が残ると巨大な範囲になり、あとから確保した生きた String のポインタの印をこの塊が横取りし、本物の塊が掃き出された。いまは base にも `0x8000000F`（base+4〜base+19）を書く。StrHeapAlloc で取った塊は、中身をどこに置くにしても **base に塊全体を覆うヘッダを書く**こと（回帰: `t_gc_str_hdr.abp`）。

9. **IR のマークのループが最初の比較で抜けていた（修正済）**  
   `StrGcMarkPrecise` / `StrGcMarkCons` の IR 本体は `rcx = 数`、`eax = i` で `cmp ecx, eax` / `jge` としていたので、i = 0 で抜け、どの塊にも印を付けなかった。そのため `GcMarkUserBss` / `GcMarkStack` の conservative 走査は何もせず、生き残るのは precise ルート（大域は 512 個まで）だけだった。`Dim keep(1000) As String` の `keep(492)` 以降が MAIN のループの回収で解放されていた。いまは `rcx = i`、`eax = 数` で比べる（回帰: `t_strgc_globals.abp`）。回収の IR 本体（Include が無いとき）の precise と印の消去のループも同じ誤りを直した。

10. **大文字小文字だけ違う Const がローカルを置き換えた（修正済）**  
   Const の引き当ては綴りが合わないと大文字小文字を無視して探す。式の名前は変数より先に Const を見るので、ユーザの `Const N = 4` が `StringGc.abp` の `n` を 4 にし、空の表で `StrGcClearMarks` が `marks[0..3]` に書いて落ちた。いまは大文字小文字だけ違う Const は、同じ名前の変数（ローカル・引数・大域）に負ける（`LowFindConstVal`、回帰: `t_const_case_local.abp`）。

これらが重なると、解放済みポインタを `TextOut` / `lstrlenA` に渡し、画面のゴミ・白画面・アクセス違反になりうる。x64 では故障アドレスがヒープの下位 32bit だけに見えることがある（昔の符号付き 32bit 比較の名残、または既に unmap された下位アドレス）。

---

## 12. テスト

`src/actba64/test/` のうち GC を直接狙うもの:

| ファイル | 見ていること |
|---|---|
| `t_str_gc.abp` | `For` 内の大量 Cat のあと、先に入れたグローバル `keep` が残る |
| `t_gc_while.abp` | `While` 内 Cat でも同様 |
| `t_gc_nested.abp` | `While`+`Mid$` の内側で確保しない `For` が走っても元の行が残る |
| `t_gc_trim_mid.abp` | `TrimCode$(Mid$(t, 10))` + `Chr$` 圧力でも `"ja"` が残る |
| `t_gc_param.abp` | ByVal String 引数が callee 内ループ後も残る |
| `t_gc_udt.abp` | UDT の String メンバ（precise 外）がグローバル/ローカルとも残る |
| `t_gc_heap_str.abp` | `New` したオブジェクト、`malloc` / `calloc` / `realloc` した `Type`、1 MB を超える塊の中の String が残り、回収も効いている |
| `t_gc_blocks.abp` | 3000 回 Cat 後も `StrGcGetCount` が回収を始める数（1024）ほどで止まり、掃き出しが効いている（`Skip32`: 32bit MAIN ループ Collect は未） |
| `t_gc_concat.abp` | `+` の連結だけの `For` / `While` / `Do` でも、塊の数が回収を始める数（1024）ほどで止まり、配列の要素や Type のメンバの String が残る（`Skip32`） |
| `t_strgc_bigarr.abp` | 5000 要素の大域 String 配列を MAIN のループで 3 周埋めても止まらず、値が残り、表も膨らまない（`Skip32`） |
| `t_gc_str_hdr.abp` | `Str$` の塊がヒープのゴミの上に取られても、あとの String の印を横取りしない |
| `t_str_ret.abp` | String 戻りが、先行する Cat で有効になった Collect に潰されない |
| `t_malloc_makestr.abp` | UDT の `*Byte` + `malloc` + `MakeStr`。ヒープが高位でも複製が残る |

CUI で `Expect: 0`。GUI の描画ループまではカバーしない。

---

## 13. 実装を追うときのチェックリスト

コードを変えるとき、次が同時に成り立っているか。

- [ ] ローカル precise マークは **Collect より前**。marks クリアは **掃き出しより後**。
- [ ] ポインタの大小比較は 64bit 符号なし（`CMP_RCX_RAX` + `JB`/`JA`/`JAE`）。
- [ ] インデックス vs `count` は 32bit のままでよい。
- [ ] 関数エピローグは Collect のあとで戻り値をロードする。
- [ ] x64 の第 5 引数以降の String は precise オフセットを付け替える。
- [ ] `blocks[]` の添字は常に `i * 8`。`HeapFree` 前後でスタックの PUSH/POP が対になる。
- [ ] Include の掃き出しは前へ詰めて並びを崩さない（`g_sgcSorted`）。IR の掃き出しは swap-remove で `i` を進めない。
- [ ] 回収しないセーフポイントでは印を付けない（`StrGcMarkPrecise` も `StrGcDue` を見る）。
- [ ] 静的リテラルを `blocks[]` に載せない、ヒープ印も付けない。
