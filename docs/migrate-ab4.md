# AB4 のコードを ActBa64 へ移すときの直し方

ActiveBasic 4.20 / 4.24 では動いていても（あるいは動いているように見えても）、ActBa64 では壊れる書き方と、その直し方です。違いの一覧は [different.md](./different.md)、言語の仕様は [language.md](./language.md) にあります。

例には、Arduino 経由でスーパーファミコンのカートリッジを吸い出すツール（RGBA_CRT 氏の HongKongArduinoClone）にある書き方を使います。

| 書き方 | ActBa64 で起きること | 直し方 |
|---|---|---|
| 宣言だけの `Virtual` の、オブジェクトの先頭にある vtable（`GetDWord(obj)` の先）へ書き込む | vtable が無い（NULL）ので書き込んだ時点で落ちる | [中身のある `Virtual` と `Override`](#1-vtable-を自分で埋めるコード--virtual-と-override) |
| `calloc` した vtable を `SetDWord(obj, vtable)` でオブジェクトの先頭へ入れる | `-actba32` は AB4 と同じに動く（捨て引数に `This` が入る）。64bit は捨て引数の分だけ引数がずれ、`DWord` で番地が切れる | `-actba32` ならそのまま。64bit も使うなら [§1](#1-vtable-を自分で埋めるコード--virtual-と-override) |
| 引数の数が関数ポインタの型と合わないコールバック | `-actba32` でスタックの片付けがずれる。余分な引数にはごみが入る | [`cdecl` と、引数の数を合わせる](#2-引数の数が合わないコールバック--cdecl) |
| AB4 の「DirectX 対応アプリケーション」のプロジェクト（DirectX 9） | `directx9\d3dx9.sbp` を開けないエラー | [`dx_*.sbp` の 3 つを差し替える](#3-directx-9-のプロジェクト--dx_sbp-を差し替える) |
| DirectX の色を `&HFFFFFF00` のように 16 進数で直接書く | 赤と青が入れ替わる（黄色が水色になる） | [`D3DCOLOR_XRGB` などで色を作る](#4-directx-の色を-16-進数で書くコード--d3dcolor_xrgb) |

### いまはそのまま動くもの

次の AB4 の書き方は、以前の ActBa64 では直す必要がありましたが、いまは AB 4.24 と同じに動きます（多くは v0.2.3 から。どの版からかは [release-notes.md](./release-notes.md)）。直さなくてかまいません。

| 書き方 | 以前の ActBa64 | いま |
|---|---|---|
| `calloc` した vtable に `AddressOf(obj->Method)` を並べ、`SetDWord(obj, vtable)` で入れて、宣言だけの `Virtual` から呼ぶ（メソッドの先頭に `This` を受ける捨て引数） | 捨て引数に 1 つ目の実引数が入り、引数が 1 つずつずれた | `-actba32` は AB4 と同じく、捨て引数に `This` が入る（64bit は捨て引数なし。[§1](#1-vtable-を自分で埋めるコード--virtual-と-override)） |
| `Const POF_TRNSALP&HA = &H00040000`、`Type BITMAPINFO&HEADER`、`bi&Height As Long`（`0x` を `&H` に置き換えたヘッダー） | 構文エラー | 名前に `&` を書ける。`Const` の名前はほかの `Const` の式の中で、`Type` とメンバの名前はどこでも使える（[language.md §3.1](./language.md#31-const--dim)） |
| `Const DX_TWO_PHI = DX_PHI * 2.0`（`Double` の `Const` の式） | 「`bad const expression`」のエラー | AB4 と同じく `Double` で計算する |
| `With a[0]'コメント` | 中の `.x = …` がコメントとして消えた | `'` からはコメント |
| `malloc(BufSize * 1.5)`（大きさが `Double`） | 0 バイトしか確保されず、書き込むとヒープが壊れて落ちた | `Long` へ切り捨てて確保する |
| `PRINTDLG` の `lStructSize = 66`、`DOCINFO` と `StartDoc` | `-actba32` の `PRINTDLG` が 68 バイトで位置がずれた。`DOCINFO` が無く構文エラー | `-actba32` の `PRINTDLG` は 66 バイト。`DOCINFO` と `StartDoc` / `StartPage` / `EndPage` / `EndDoc` がある |
| `LCMapString(GetUserDefaultLCID(), LCMAP_KATAKANA, ...)` | 宣言が無くエラー | UTF-8 の文字列のまま変換できる |
| `If d1 > d2 Then`（`DWord` どうしの比較） | いつも符号つきで比べた（`&HBAADF00D > 1056` が偽） | AB4 と同じく符号なし |
| `MapData.Layer[i][j]`（メンバのポインタの配列の指す先）、`mapChip[n]`（`*HANDLE` のメンバ） | コード生成のエラー。`*HANDLE` の添字は 1 バイトずつ | 指す先の型の大きさで読み書きする |
| `Const DX_PHI_F = 3.14159… As Single`、`/*#ifdef … #endif*/`（DxLib.sbp） | エラー | AB4 と同じに読む |
| `b = 255: b = b + 1`（`Byte` / `Word` の変数があふれるのを当てにする） | 値の幅で切り詰めなかった（v0.3.1 まで） | AB4 と同じく 0（v0.3.2） |
| `Print d`、`Str$(d)`（`DWord` が 2147483648 以上） | 負の数で書いた（v0.3.1 まで） | AB4 と同じく符号なし（v0.3.2） |
| `GetByte(" A" + n)`（文字列リテラル + 数） | 型が違いますのエラー（v0.3.1） | AB4 と同じくポインタの足し算（v0.3.2） |
| `Print True`、`x = true`（`Const` の無い `True` / `true`） | 組み込みの `TRUE` として 1（v0.3.2 まで） | AB4 と同じく「無効な識別子です」のエラー（v0.3.3）。`TRUE` と書くか、`Const true = -1` を定義する |
| `Three(1, 2, 3, 4)`（仮引数は 3 個） | 余った引数を黙って捨てた（v0.3.3 まで） | AB4 と同じくエラー（v0.3.4） |
| `s = 64`、`n = s`、`If s = 5 Then`（`s` は `String`） | 通って、実行すると止まるか番地の数になった（v0.3.4 まで） | AB4 と同じく型が違いますのエラー（v0.3.5） |
| `d = b + 100`（`b` は `Byte`、`d` は `DWord`） | 32 ビットで計算した値が入った（v0.3.4 まで） | AB4 と同じく、いちばん左の項の型で切り詰める（v0.3.5） |
| `Print w - 10`、`If w - 10 < 0`（`w` は `Word` で 7） | 符号つきで -3 とした（v0.3.5 まで） | AB4 と同じく符号なしの 4294967293（v0.3.6） |
| `ByRef x As Long` へ `Byte` や `DWord` の変数を渡す | 黙って通し、隣の変数まで書きかえることがあった（v0.3.9 まで） | AB4 と同じくエラー。別の `Type` の変数を渡すのは、AB4.24 ではエラー、ActBa64 では警告（v0.4.0） |
| `InStr("abc", "b")`（開始位置を書き忘れた） | 足りない引数を 0 にして黙って通した（v0.3.9 まで） | AB4 と同じくエラー（v0.4.0） |
| `Print v.s[2]`、`x = v.d[1]`（`Type` のメンバの `String` / `Double` / `Single` の配列） | 番地の数や 0 になった（v0.4.1 まで） | AB4 と同じ値（v0.4.2） |
| `x[0] As T`（要素が 1 つの配列のメンバ）、`v.pt[1]->x`（`*T` の配列のメンバ） | エラーか、実行すると落ちるか、違う番地を読んだ（v0.4.1 まで） | AB4 と同じに読み書きする（v0.4.2） |
| `Len(p)`、`Len(p[1])`（`p` は `*Byte` などのポインタ） | 0 やでたらめな数（v0.4.1 まで） | AB4 と同じく、ポインタの大きさと、指す先の要素の大きさ（v0.4.2）。64bit ではポインタは 8 |
| 中身の無い `Virtual`（COM のインターフェース）の `ByRef` の仮引数へ変数を渡す | 変数の値を渡し、結果が戻らないか止まった（v0.3.5 まで） | 宣言のとおりアドレスを渡す（v0.3.6） |
| `Select Case Next()`（式の中で関数を呼ぶ） | `Case` の数だけ呼んだ（v0.3.5 まで） | AB4 と同じく 1 回だけ（v0.3.6） |
| リストビューなどの通知を `Case LVN_GETDISPINFO` で受ける、`"あ"` を 2 バイトとして数える | 通知は W 版で来て、文字列は UTF-8 | 既定は同じ。`-sjis` を付けると AB4 と同じ A 版と Shift_JIS（v0.3.6。[unicode-api.md](./unicode-api.md#sjis)） |

---

## 1. vtable を自分で埋めるコード → `Virtual` と `Override`

### AB4 の書き方

AB4.24 の Class には、中身のある `Virtual` も `Override` もありません。`Virtual Sub Init(...)` の後ろに `End Sub` を書くとエラーになり、子で同じ名前の `Sub` を書いても基底のポインタからは呼ばれません（空の vtable を呼んで落ちます）。そのため AB4 では、次のように「宣言だけの `Virtual` を持つ基底」の vtable へ、子のメソッドのアドレスを自分で書き込んでいました。

```basic
Class ProgressCallback
Public
    virtual Sub Init(Max AS DWord)
    virtual Sub Step(step AS Long, snesReadAdr As DWord)
    virtual Sub Final()
End Class

Type ProgressCallback_Vtable
    Init As VoidPtr
    Step As VoidPtr
    Final As VoidPtr
End Type

Class DumpRomProgressCallBack
    Inherits ProgressCallback
Public
    ' AB4 の COM 風の呼び出しは This を ECX とスタックの両方へ渡すので、スタックの方を受ける捨て引数
    Sub Init(_this As VoidPtr, Max AS DWord)
        ...
    End Sub
    Sub Step(_this As VoidPtr, step AS Long, snesReadAdr As DWord)
        ...
    End Sub
    Sub Final(_this As VoidPtr)
        ...
    End Sub
End Class

Function new_DumpRomProgressCallBack() As *DumpRomProgressCallBack
    Dim ret As *DumpRomProgressCallBack, vtable As *ProgressCallback_Vtable
    ret = new DumpRomProgressCallBack
    vtable = GetDWord(ret) As VoidPtr           ' オブジェクトの先頭の vtable
    vtable->Init  = AddressOf(ret->Init)
    vtable->Step  = AddressOf(ret->Step)
    vtable->Final = AddressOf(ret->Final)
    new_DumpRomProgressCallBack = ret
End Function
```

### ActBa64 で起きること

- ActBa64 では、vtable をプログラムが書き換えることを想定していません。宣言だけの `Virtual` の Class は COM インターフェースとして扱い、それを継承した Class の先頭（`__vptr`）は NULL のままです。`vtable->Init = ...` はアドレス 0 への書き込みになり、そこで落ちます。
- 64bit では `This` はメソッドの第 1 引数で 1 回だけ渡します（[different.md](./different.md) の「メソッドの `This` の渡し方」）。vtable を自分で用意して埋めても、`_this` に `Max` の値が入り、`Max` にはごみが入ります。`DWord` で番地を扱うと 64bit では上の 4 バイトも切れます。
- `-actba32` では、v0.2.3 から AB4.24 と同じく、メソッドが `This` を ECX で受け、宣言だけの `Virtual` の呼び出しは `This` を積んで ECX にも入れます。そのため `_this` に `This` が入り、`Max` も正しく届きます。

### `-actba32` だけでよいとき

vtable をオブジェクトの先頭から読んで書き込む所だけを、`calloc` した新しい vtable を `SetDWord` で入れる形に替えれば、捨て引数 `_this` はそのままで動きます（AB4 のサンプル class.abp と同じ形。`test/t_class_iface_ab4.abp`）。vtable は `Delete` の前に `free(GetDWord(obj))` で解放します。

```basic
Function new_DumpRomProgressCallBack() As *DumpRomProgressCallBack
    Dim ret As *DumpRomProgressCallBack, vtable As *ProgressCallback_Vtable
    ret = new DumpRomProgressCallBack
    vtable = calloc(SizeOf(ProgressCallback_Vtable))   ' GetDWord(ret) の代わり
    vtable->Init  = AddressOf(ret->Init)
    vtable->Step  = AddressOf(ret->Step)
    vtable->Final = AddressOf(ret->Final)
    SetDWord(ret, vtable)
    new_DumpRomProgressCallBack = ret
End Function
```

64bit でも使うなら、次の「直し方」のとおり `Virtual` と `Override` に書き換えます。

### 直し方

1. 基底の `Virtual` に中身を書く（何もしないなら空でよい。`Function` は既定の戻り値を入れる）
2. 子のメソッドに `Override` を付け、捨て引数 `_this` を消す
3. vtable の `Type` と、vtable を埋める `new_...` 関数を消す。作るのは `New`、消すのは `Delete` だけにする

```basic
Class ProgressCallback
Public
    Virtual Sub Init(Max As DWord)
    End Sub
    Virtual Function isCancel() As BOOL
        isCancel = FALSE
    End Function
    Virtual Sub Step(stepN As Long, snesReadAdr As DWord)
    End Sub
    Virtual Sub Final()
    End Sub
End Class

Class DumpRomProgressCallBack
    Inherits ProgressCallback
Public
    Override Sub Init(Max As DWord)
        ...
    End Sub
    Override Sub Step(stepN As Long, snesReadAdr As DWord)
        ...
    End Sub
    Override Sub Final()
        ...
    End Sub
End Class

Dim pc As *DumpRomProgressCallBack
pc = New DumpRomProgressCallBack
DumpRom2(hCOM, rom, size, VarPtr(mmap), pc)     ' 仮引数は progress As *ProgressCallback のまま
Delete pc
```

- 基底のポインタ（`progress As *ProgressCallback`）から呼んでも、子の `Override` へ行きます。基底の ctor の中から呼んでも同じです（[language.md §3.3](./language.md#33-class)）。
- 子に同じ名前の `Sub` を `Override` 無しで書くと、コンパイルエラーになります。`Override` の付け忘れに気づけます。
- 回帰テスト: `src/actba64/test/t_class_override_cb.abp`

### AB4 と ActBa64 の両方でビルドしたいとき

この書き方は AB4.24 では通りません。両方で使うソースは、`_ACTBA64`（ActBa64 だけが定義する）で分けます。

```basic
#ifdef _ACTBA64
Class ProgressCallback
    ...                ' 中身のある Virtual
End Class
#else
Class ProgressCallback
    ...                ' AB4 の宣言だけの virtual と vtable を埋める関数
End Class
#endif
```

---

## 2. 引数の数が合わないコールバック → `cdecl`

### AB4 の書き方

関数ポインタの型より引数の多い関数を入れて呼ぶ書き方です。

```basic
Typedef SfcMmcInitFunc = *Function(hCOM AS HANDLE) As BOOL
Typedef SfcMmcExitFunc = *Function(hCOM AS HANDLE, romBuffer As BytePtr)

Function SDD1_init(hSerial AS HANDLE, info As *SFC_CART_INFO) As BOOL    ' 型より 1 つ多い
    ...
End Function

Function SA1_SRAM_WRITE_exit(hCOM AS HANDLE, info As *SFC_CART_INFO, romBuffer As BytePtr)
    SA1_SramExit(hCOM, romBuffer)       ' romBuffer は 3 番目。呼ぶ側は 2 つしか渡さない
End Function

model->rom.init_cb = AddressOf(SDD1_init)
model->rom.init_cb(hSerial)             ' 引数 1 つで呼ぶ
```

### ActBa64 で起きること

- `-actba32` の既定の呼び方は stdcall で、呼ばれた側が自分の引数の分（ここでは 8 バイト）だけスタックを戻します。呼んだ側は 4 バイトしか積んでいないので、ずれます。
- 型に無い引数（`info` や 3 番目の `romBuffer`）には、スタックにたまたまあった値が入ります。`romBuffer[0]` を読むと落ちることがあります。

### 直し方

**まず、引数の数を型と合わせてください。** ごみの入る引数を使っているなら、それは移植と関係のないバグです。上の例なら `SA1_SRAM_WRITE_exit(hCOM, romBuffer)` にし、使っていない `info` は消します。

引数の数を合わせられないとき（C のライブラリへ渡すコールバックなど）は、手続きと型に `cdecl` を書きます。

```basic
Typedef SfcMmcInitFunc = *Function cdecl(hCOM AS HANDLE) As BOOL

Function SDD1_init cdecl(hSerial AS HANDLE, info As *SFC_CART_INFO) As BOOL
    ...
End Function
```

| 書く場所 | 意味（`-actba32`） |
|---|---|
| `Function 名前 cdecl(...)` / `Sub 名前 cdecl(...)` | 呼ばれた側は引数を片付けずに `ret` で戻り、呼んだ側が片付ける。直接呼んでも `AddressOf` で渡しても同じ |
| `*Function cdecl(...)` / `*Sub cdecl(...)`（`Typedef` / `Dim`） | 関数ポインタの型の印。どの関数ポインタの呼び出しも、呼んだ後に `esp` を呼ぶ前の位置へ戻すので、stdcall の関数も cdecl の関数も呼べる |
| `stdcall` | 書いても書かなくても同じ（既定） |

- 64bit では cdecl と stdcall は同じ呼び方なので、書いても変わりません。
- C ランタイムの `qsort` のように、C の関数へ渡す比較関数は `cdecl` にします（`Declare Sub qsort cdecl Lib "msvcrt.dll" ...`、比較関数は `Function CmpLong cdecl(a As *Long, b As *Long) As Long`）。
- `cdecl` を付けても、余分な引数の中身はごみのままです。片付けのずれが無くなるだけです。
- AB4.24 には手続きの `cdecl` も関数ポインタの `cdecl` もありません（コンパイルエラー）。両方でビルドするなら [§1](#ab4-と-actba64-の両方でビルドしたいとき) と同じく `#ifdef _ACTBA64` で分けます。
- 回帰テスト: `src/actba64/test/t_cdecl_func.abp`

---

## 3. DirectX 9 のプロジェクト → `dx_*.sbp` を差し替える

AB 4.20 の「EXE - DirectX 対応アプリケーション」で作ったプロジェクトは、プロジェクトのフォルダにある `dx_*.sbp` の 3 つを差し替えると、DirectX 11 で動きます。`dx_Init` などの関数と、`CImage2D`・`CRectPolygon`・`CMeshModel`・`CInputKeyboard`・`CAudio` などのクラスを、AB 4.20 と同じ書き方で使えます。

### ActBa64 で起きること

そのままコンパイルすると、DirectX 9 のヘッダーが無いのでエラーになります。

```
error: dx_graphics.sbp(7): cannot open include file "...\Include\directx9\d3dx9.sbp"
```

### 直し方

1. プロジェクトのフォルダを丸ごと写します。差し替えたあとは AB 4.20 ではビルドできないので、元のものを残しておきます。
2. ActBa64 の `templates\directx\`（ProjectCmd.exe の隣。リポジトリでは `src/projecteditor/templates/directx/`）から、次の 3 つを上書きで写します。`main.abp` は写しません。
   - `dx_graphics.sbp`
   - `dx_input.sbp`
   - `dx_music.sbp`
3. `.pj` を開いてコンパイルします。`.pj`・`.idx`・`<名前>.abp` は変えなくてかまいません。

- `.idx` の `#include` を書き換えるだけでは動きません。`.pj` の `#SOURCE` にある元の 3 つも読まれて、同じエラーになります。
- 元の `dx_*.sbp` に自分のコードを書き足していたら、上書きで消えます。先に別のファイルへ移してください。
- `cannot infer the type of Function 'InitProc'` の警告は、そのままでも動きます。消すには `Function InitProc() As Long` にします。

### 窓で動かすとき

AB 4.20 のひな形は全画面で動きます（`dx_Init` の最後の引数が `FALSE`）。全画面のままなら、変える所はありません。窓にするときは、次の 2 つを両方変えます。

```basic
ShowWindow(hMainWnd, SW_SHOW)                                ' 足す
If dx_Init(hMainWnd, ScreenX, ScreenY, TRUE) = 0 Then        ' FALSE を TRUE に
```

`MainWnd` は非表示で作られるので、`TRUE` にしただけでは窓が見えないまま動き続けます（AB 4.20 でも同じです）。

### 差し替えても動かないもの・違うもの

| 書き方 | ActBa64 |
|---|---|
| Direct3D 9 や D3DX を直接使うコード（`dx_GetDevice()->SetRenderState(...)`、`D3DXVECTOR3`、`D3DXMATRIX` など） | コンパイルエラー。`dx_*` の関数か Direct3D 11 で書き直す |
| `CMeshModel` の X ファイル | テキスト形式だけ |
| `CImage2D` の画像 | BMP だけ |
| MIDI | `Load` / `Play` / `Stop` / `IsPlaying` だけ |
| `dx_Clear` の背景色 | 黒ではなく紺 |
| 16 進数で直接書いた色 | 赤と青が入れ替わる（[§4](#4-directx-の色を-16-進数で書くコード--d3dcolor_xrgb)） |

使える関数とクラスは [language.md §7.6](./language.md#76-カメラと射影dx_camerasbp) から §7.6.4、違いの一覧は [different.md](./different.md#directx-11) にあります。

---

## 4. DirectX の色を 16 進数で書くコード → `D3DCOLOR_XRGB`

### AB4 の書き方

DirectX 9 の色（`D3DCOLOR`）は、上から不透明度・赤・緑・青の順に並んだ `DWord` です。この並びを当てにして、色を 16 進数で直接書くことがあります。

```basic
dx_DrawText(20, 20, "SCORE", &HFFFFFF00)        ' DirectX 9 では黄色
```

### ActBa64 で起きること

`Include\d3d11\` の `D3DCOLOR` は、赤と青の位置が逆です（赤が下位バイト）。上の例は水色になります。エラーにも警告にもなりません。

| | 並び（上位 → 下位） | 黄色 |
|---|---|---|
| AB 4.20（DirectX 9） | 不透明度・赤・緑・青 | `&HFFFFFF00` |
| ActBa64（DirectX 11） | 不透明度・青・緑・赤 | `&HFF00FFFF` |

白・黒・灰色・緑・紫（`&HFFFF00FF`）のように、赤と青が同じ値の色は変わりません。

### 直し方

色は `D3DCOLOR_XRGB(r, g, b)`、`D3DCOLOR_ARGB(a, r, g, b)`、`D3DCOLOR_RGBA(r, g, b, a)` で作ります。どれも AB 4.20 にもある名前なので、同じソースが両方で正しい色になります。

```basic
dx_DrawText(20, 20, "SCORE", D3DCOLOR_XRGB(255, 255, 0))
```

- `dx_DrawText` のほか、`CImage2D` と `CRectPolygon` の `SetColor`、`SetTexture` の透明色など、`D3DCOLOR` を渡す所はみな同じです。
- 色から成分を取り出すコード（`c And &HFF` を青として使うなど）も、赤と青を入れ替えてください。
- `D3DMATERIAL9` や `D3DLIGHT9` の色（`.r` `.g` `.b` を別々に入れる `D3DCOLORVALUE`）は、直さなくてかまいません。
