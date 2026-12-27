#!/usr/bin/env python3
"""src/Include の Type の大きさと、メンバの位置と幅を Windows SDK と比べ、テストを作る。

    python tools/gen_win32_types.py            # 差の報告だけ
    python tools/gen_win32_types.py --write    # src/actba64/test/t_sdk_types*.abp を作り直す

ActBa64 の側は、ヘッダを #include した空のプログラムを bin/stage2 のコンパイラで -debug 付きで
訳し、.abdbg の type / field から読む（先に src/actba64/build.ps1 を実行しておく）。SDK の側は
sizeof と offsetof を MSVC で 64bit と 32bit のそれぞれで求める。SDK に無い Type は数えない。
"""
import collections
import glob
import os
import re
import subprocess
import sys
import tempfile

import gen_win32_consts as consts

COMPILER = os.path.join(consts.ROOT, "src", "actba64", "bin", "stage2", "actba64.exe")
TEST_DIR = os.path.join(consts.ROOT, "src", "actba64", "test")
HEADERS = consts.HEADERS + ["d3d11.h", "d3dcompiler.h", "d3d9.h", "xaudio2.h", "stddef.h"]
DX_INCLUDES = ["d3d11.sbp", "dx_graphics.sbp", "dx_dinput.sbp", "dx_sound.sbp"]
FIELDS_PER_LINE = 3
WIN_FILES = 3  # t_sdk_types1〜3.abp（1 つを 400 行以下にする）

# ActBa64 の名前 -> SDK の名前
TYPE_ALIAS = {"POINTAPI": "POINT"}
FIELD_ALIAS = {
    ("BITMAPINFO", "bmpColors"): "bmiColors",
    ("D3D11_DEPTH_STENCIL_DESC", "StencilMasks"): "StencilReadMask",
    ("D3D11_SAMPLER_DESC", "BorderColor0"): "BorderColor[0]",
    ("D3D11_SAMPLER_DESC", "BorderColor1"): "BorderColor[1]",
    ("D3D11_SAMPLER_DESC", "BorderColor2"): "BorderColor[2]",
    ("D3D11_SAMPLER_DESC", "BorderColor3"): "BorderColor[3]",
    ("D3DLIGHT9", "Type_"): "Type",
    ("SHFILEOPSTRUCT", "hWnd"): "hwnd",
    ("STATSTG", "dwType"): "type",
    ("STATSTG", "ntime"): "mtime",
    ("XAUDIO2_VOICE_STATE", "SamplesPlayedLo"): "SamplesPlayed",
}
# 大きさが SDK と違ってよいもの: SDK で後から増えた末尾のメンバが無い（AB 4.24 と同じ形）か、
# 末尾の配列の要素を増やしてある。メンバの位置は比べる
SIZE_DIFFERS = {"BITMAPINFO", "LVCOLUMN", "LVITEM", "MENUITEMINFO", "NMLVDISPINFO", "TVINSERTSTRUCT"}

# メンバの幅が SDK と違ってよいもの: 1 バイトのメンバと後ろの詰め物をまとめて 1 つにしてある、
# SIZE_DIFFERS の型を入れてある、など
WIDTH_DIFFERS = {
    ("BITMAPINFO", "bmpColors"), ("D3D11_DEPTH_STENCIL_DESC", "StencilMasks"),
    ("D3D11_RENDER_TARGET_BLEND_DESC", "RenderTargetWriteMask"), ("NMLVDISPINFO", "item"),
    ("XAUDIO2_VOICE_STATE", "SamplesPlayedLo"),
}

Type = collections.namedtuple("Type", "size fields")  # fields: {名前: Field}
Field = collections.namedtuple("Field", "pos width count")


def declared_types():
    """Include で宣言した Type の名前 -> d3d11 の下なら True。"""
    out = {}
    for path in glob.glob(os.path.join(consts.INCLUDE, "**", "*.?bp"), recursive=True):
        for m in re.finditer(r"^\s*Type\s+(?:Align\(\d+\)\s*)?(\w+)", consts.read(path), re.M | re.I):
            out.setdefault(m[1], os.sep + "d3d11" + os.sep in path)
    return out


def read_abdbg(path):
    names, types = {}, {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for p in (line.split() for line in f):
            if p[:1] == ["type"]:
                names[p[1]] = p[4]
                types[p[4]] = Type(int(p[2]), {})
            elif p[:1] == ["field"]:
                types[names[p[1]]].fields[p[-1]] = Field(int(p[2]), int(p[3]) * int(p[4]), int(p[4]))
    return types


def actba64_types(arch):
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "t.abp")
        with open(src, "w", newline="\r\n") as f:
            f.write("#console\n" + "".join("#include <d3d11\\%s>\n" % h for h in DX_INCLUDES))
        opts = ["-actba32"] if arch == "32" else []
        subprocess.run([COMPILER, src, "-debug", "-o", os.path.join(tmp, "t.exe")] + opts,
                       check=True, capture_output=True)
        return read_abdbg(os.path.join(tmp, "t.abdbg"))


def checks(types):
    """(型, メンバか None, 位置（型の行では 0）と大きさの C の式) の並び。"""
    for t, info in types.items():
        c = TYPE_ALIAS.get(t, t)
        yield t, None, "0, (int)sizeof(%s)" % c
        for f in info.fields:
            m = FIELD_ALIAS.get((t, f), f)
            yield t, f, "(int)offsetof(%s, %s), (int)sizeof(((%s*)0)->%s)" % (c, m, c, m)


def run_cl(tmp, items, arch):
    """コンパイルできない行の番号の集合と cl の出力。"""
    prologue = consts.PROLOGUE % "\n".join("#include <%s>" % h for h in HEADERS)
    with open(os.path.join(tmp, "p.cpp"), "w") as f:
        f.write(prologue)
        f.writelines('static void f%d() { printf("%d %%d %%d\\n", %s); }\n' % (i, i, x[2])
                     for i, x in enumerate(items))
        f.write("int main() {\n" + "".join("f%d();\n" % i for i in range(len(items))) + "}\n")
    bat = os.path.join(tmp, "b.bat")
    with open(bat, "w") as f:
        f.write('@call "%s" >nul\n@cl /nologo /std:c++17 /diagnostics:classic /w /Od p.cpp\n' % consts.vcvars(arch))
    r = subprocess.run(["cmd", "/c", bat], cwd=tmp, capture_output=True, text=True, errors="replace")
    first = prologue.count("\n") + 1
    bad = {int(n) - first for n in re.findall(r"p\.cpp\((\d+)\)\s*: (?:fatal )?error", r.stdout)}
    if r.returncode and not bad:
        sys.exit("cl failed:\n" + r.stdout[-3000:])
    return bad


def sdk_types(types, arch):
    items = list(checks(types))
    with tempfile.TemporaryDirectory() as tmp:
        while True:
            bad = run_cl(tmp, items, arch)
            if not bad:
                break
            gone = {items[i][0] for i in bad if i < len(items) and items[i][1] is None}
            items = [x for i, x in enumerate(items) if i not in bad and x[0] not in gone]
        out = subprocess.run([os.path.join(tmp, "p.exe")], capture_output=True, text=True, check=True).stdout
    sdk = {}
    for (t, f, _), line in zip(items, out.splitlines()):
        pos, width = map(int, line.split()[1:])
        if f is None:
            sdk[t] = Type(width, {})
        else:
            sdk[t].fields[f] = Field(pos, width, 1)
    # Hi は SamplesPlayed（64bit の整数）の上半分
    if "XAUDIO2_VOICE_STATE" in sdk:
        fields = sdk["XAUDIO2_VOICE_STATE"].fields
        fields["SamplesPlayedHi"] = Field(fields["SamplesPlayedLo"].pos + 4, 4, 1)
    return sdk


def field_diffs(t, got, want):
    for f, w in want.fields.items():
        g = got.fields[f]
        if g.pos != w.pos:
            yield "%s %d (SDK %d)" % (f, g.pos, w.pos)
        if g.width != w.width and (t, f) not in WIDTH_DIFFERS:
            yield "%s の幅 %d (SDK %d)" % (f, g.width, w.width)


def report(ab, sdk, arch):
    n = 0
    for t, want in sorted(sdk.items()):
        got = ab[t]
        diffs = list(field_diffs(t, got, want))
        if got.size != want.size and t not in SIZE_DIFFERS:
            diffs.insert(0, "size %d (SDK %d)" % (got.size, want.size))
        if diffs:
            n += 1
            print("%sbit %s: %s" % (arch, t, ", ".join(diffs)))
        extra = [f for f in got.fields if f not in want.fields]
        if extra:
            print("%sbit %s: SDK に無いメンバ %s" % (arch, t, ", ".join(extra)))
    print("%sbit: %d 個を比べ、違い %d 個" % (arch, len(sdk), n))
    return n


HEAD = """' Expect: 0
' Target: actba64
' Include の Type の大きさと、メンバの位置と幅が Windows SDK と同じか（64bit と 32bit）。
' python tools/gen_win32_types.py --write で作る。手で直さない
#console
%s
Dim g_name As String, g_base As VoidPtr, g_bad As Long

Sub Fail(what As String, got As Long, w64 As Long, w32 As Long)
    Print "NG "; g_name; " "; what; got; " SDK"; w64; w32
    g_bad = 1
End Sub

Function Want(w64 As Long, w32 As Long) As Long
    Want = w32
    If SizeOf(VoidPtr) = 8 Then Want = w64
End Function

' 型の名前、変数、大きさ、SDK の大きさ（0 なら比べない）
Sub T(name As String, p As VoidPtr, size As Long, w64 As Long, w32 As Long)
    g_name = name : g_base = p
    If w64 <> 0 And size <> Want(w64, w32) Then Fail("size", size, w64, w32)
End Sub

' メンバの名前、場所、SDK の位置
Sub F(name As String, p As VoidPtr, w64 As Long, w32 As Long)
    If p - g_base <> Want(w64, w32) Then Fail(name, p - g_base, w64, w32)
End Sub

' メンバの名前、幅、SDK の幅。Len はポインタには指す文字列の長さ（ここでは 0）を返すので、0 は見ない
Sub W(name As String, size As Long, w64 As Long, w32 As Long)
    If size <> 0 And size <> Want(w64, w32) Then Fail(name + " width", size, w64, w32)
End Sub

"""


def last_width(t, ab, s64, s32):
    """SDK より後ろに詰め物があると位置だけでは幅の違いが分からない。ポインタの幅のメンバの幅を調べる行。"""
    for f, o in s64.fields.items():
        if f in s32.fields and ab.fields[f].count == 1 and o.width == 8 and s32.fields[f].width == 4:
            yield 'W("%s", Len(v.%s), 8, 4)' % (f, f)


def test_lines(t, ab, s64, s32):
    """1 つの Type を調べる Sub の中身。"""
    size = "0, 0" if t in SIZE_DIFFERS else "%d, %d" % (s64.size, s32.size)
    out = ["    Dim v As %s" % t, '    T("%s", VarPtr(v), SizeOf(%s), %s)' % (t, t, size)]
    calls = ['F("%s", VarPtr(v.%s), %d, %d)' % (f, f, o.pos, s32.fields[f].pos)
             for f, o in s64.fields.items() if f in s32.fields]
    calls += last_width(t, ab, s64, s32)
    for i in range(0, len(calls), FIELDS_PER_LINE):
        out.append("    " + " : ".join(calls[i:i + FIELDS_PER_LINE]))
    return out


def write_test(name, names, ab, sdk, includes):
    lines, calls = [], []
    for t in names:
        lines += ["Sub T_%s()" % t] + test_lines(t, ab[t], sdk["64"][t], sdk["32"][t]) + ["End Sub"]
        calls.append("T_%s()" % t)
    text = HEAD % "".join("#include <d3d11\\%s>\n" % h for h in includes) + "\n".join(lines + [""] + calls)
    with open(os.path.join(TEST_DIR, name), "w", encoding="utf-8", newline="\r\n") as f:
        f.write(text + "\nExitProcess(g_bad)\n")


def main():
    declared = declared_types()
    ab, sdk = {}, {}
    for arch in ("64", "32"):
        ab[arch] = {t: v for t, v in actba64_types(arch).items() if t in declared and not t.startswith("_")}
        sdk[arch] = sdk_types(ab[arch], arch)
    bad = sum(report(ab[a], sdk[a], a) for a in ab)
    if "--write" in sys.argv[1:]:
        both = sorted(t for t in sdk["64"] if t in sdk["32"])
        win = [t for t in both if not declared[t]]
        for i in range(WIN_FILES):
            part = win[len(win) * i // WIN_FILES:len(win) * (i + 1) // WIN_FILES]
            write_test("t_sdk_types%d.abp" % (i + 1), part, ab["64"], sdk, [])
        write_test("t_sdk_types_dx.abp", [t for t in both if declared[t]], ab["64"], sdk, DX_INCLUDES)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
