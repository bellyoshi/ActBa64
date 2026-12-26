#!/usr/bin/env python3
"""src/Include の Win32 定数を Windows SDK から作り直す。

    python tools/gen_win32_consts.py            # 差の報告だけ
    python tools/gen_win32_consts.py --write    # ファイルを書き換える

どの名前を公開するかは今の .sbp の Const から決め、値と並び順と式は SDK のヘッダから取る。
値は SDK を include した C++ を MSVC でコンパイルして求める（非 UNICODE = AB4 と同じ A 版の値）。
SDK に無い名前は今の値のまま「SDK に無い名前」の見出しの下へ置く。値が今の宣言と違う名前は
SDK の値にする。どちらも一覧に出す。

続いている Const のかたまりごとに、SDK のヘッダ名を見出しにして、そのヘッダでの出現順に並べる。
SDK で式になっているものは値を書き、式をコメントに残す（ほかの定数の宣言順に左右されない）。
"""
import collections
import glob
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INCLUDE = os.path.join(ROOT, "src", "Include")
TARGETS = ["default/*.sbp", "d3d11/dx_dinput.sbp"]
KITS = r"C:\Program Files (x86)\Windows Kits\10\Include"
VSWHERE = r"C:\Program Files (x86)\Microsoft Visual Studio\Installer\vswhere.exe"

HEADERS = """winsock2.h ws2tcpip.h windows.h windowsx.h commctrl.h commdlg.h cderr.h dlgs.h
richedit.h mmsystem.h mmreg.h digitalv.h shellapi.h shlobj.h shlwapi.h imm.h wininet.h
winspool.h winver.h ole2.h psapi.h tlhelp32.h dinput.h""".split()

HEADING = re.compile(r"^' (\w+\.h|SDK に無い名前)$")
CONST = re.compile(r"^\s*Const\s+(\w+)\s*=\s*(.*?)\s*$", re.I)
DEFINE = re.compile(r"^\s*#\s*define\s+(\w+)(?![\w(])\s*(.*)$")
ENUMERATOR = re.compile(r"^\s*(\w+)\s*(?:=\s*([^,/{}]*?))?\s*(?:,|/[/*].*|$)")


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return f.read()


def target_files():
    out = []
    for pat in TARGETS:
        out += sorted(glob.glob(os.path.join(INCLUDE, pat)))
    return out


def sdk_dir():
    vers = [v for v in os.listdir(KITS) if os.path.exists(os.path.join(KITS, v, "um", "WinUser.h"))]
    return os.path.join(KITS, max(vers))


def scan_sdk(names):
    """名前 -> [(ヘッダ名, 行番号, 定義の本文)]。"""
    found = collections.defaultdict(list)
    base = sdk_dir()
    for sub in ("um", "shared"):
        for path in sorted(glob.glob(os.path.join(base, sub, "*.h"))):
            with open(path, encoding="latin-1") as f:
                text = f.read()
            for no, line in enumerate(text.splitlines(), 1):
                m = DEFINE.match(line)
                if m is None and "#" not in line:
                    m = ENUMERATOR.match(line)
                if m and m.group(1) in names:
                    body = re.split(r"/\*|//", m.group(2) or "")[0].strip()
                    found[m.group(1)].append((os.path.basename(path), no, body))
    return found


def vcvars(arch):
    root = subprocess.run([VSWHERE, "-latest", "-property", "installationPath"],
                          capture_output=True, text=True, check=True).stdout.strip()
    return os.path.join(root, "VC", "Auxiliary", "Build", "vcvars%s.bat" % arch)


PROLOGUE = """#define WINVER 0x0A00
#define _WIN32_WINNT 0x0A00
#define DIRECTINPUT_VERSION 0x0800
#define _WINSOCK_DEPRECATED_NO_WARNINGS
%s
#include <stdio.h>
#include <type_traits>
#undef small
static void P(const char* n, const char* v) {
    if ((ULONG_PTR)v < 0x10000) printf("%%s\\tI\\t%%lld\\n", n, (long long)(ULONG_PTR)v);
    else printf("%%s\\tS\\t%%s\\n", n, v);
}
static void P(const char* n, const wchar_t* v) { printf("%%s\\tW\\t%%ls\\n", n, v); }
template <class T> static void P(const char* n, T* v) { printf("%%s\\tI\\t%%lld\\n", n, (long long)(LONG_PTR)v); }
template <class T> static std::enable_if_t<std::is_integral_v<T> || std::is_enum_v<T>>
P(const char* n, T v) { printf("%%s\\tI\\t%%lld\\n", n, (long long)v); }
"""


def evaluate(names, arch):
    """名前 -> ('I', 整数) か ('S', 文字列)。コンパイルできない名前は落とす。"""
    names = sorted(names)
    prologue = PROLOGUE % "\n".join("#include <%s>" % h for h in HEADERS)
    first = prologue.count("\n") + 1
    with tempfile.TemporaryDirectory() as tmp:
        bat = os.path.join(tmp, "b.bat")
        with open(bat, "w") as f:
            f.write('@call "%s" >nul\n@cl /nologo /std:c++17 /diagnostics:classic /w /Od p.cpp\n' % vcvars(arch))
        for _ in range(6):
            with open(os.path.join(tmp, "p.cpp"), "w") as f:
                f.write(prologue)
                f.writelines('static void f%d() { P("%s", %s); }\n' % (i, n, n) for i, n in enumerate(names))
                f.write("int main() {\n" + "".join("f%d();\n" % i for i in range(len(names))) + "}\n")
            r = subprocess.run(["cmd", "/c", bat], cwd=tmp, capture_output=True, text=True, errors="replace")
            bad = {int(x) - first for x in re.findall(r"p\.cpp\((\d+)\)\s*: (?:fatal )?error", r.stdout)}
            if not bad:
                break
            names = [n for i, n in enumerate(names) if i not in bad]
        if r.returncode:
            sys.exit("cl failed:\n" + r.stdout[-3000:])
        out = subprocess.run([os.path.join(tmp, "p.exe")], capture_output=True, text=True, check=True).stdout
    values = {}
    for line in out.splitlines():
        name, kind, val = line.split("\t", 2)
        values[name] = (kind, int(val) if kind == "I" else val)
    return values


def strip_parens(s):
    s = s.strip()
    while s.startswith("(") and s.endswith(")"):
        depth = 0
        for i, c in enumerate(s):
            depth += (c == "(") - (c == ")")
            if depth == 0 and i < len(s) - 1:
                return s
        s = s[1:-1].strip()
    return s


LITERAL = re.compile(r"^(?:\(\w+\))?\s*(0x[0-9a-f]+|-?\d+)[UL]*$", re.I)


def render(name, kind, value, body):
    """Const の 1 行。"""
    if kind != "I":
        return 'Const %s = "%s"' % (name, value)
    expr = strip_parens(re.sub(r"\s+", " ", body))
    m = LITERAL.match(expr)
    if m and m.group(1).lower().startswith("0x"):
        return "Const %s = &H%s" % (name, m.group(1)[2:].upper())
    if m or not expr:
        return "Const %s = %d" % (name, value)
    if 0xFFFF0000 < value <= 0xFFFFFFFF:
        value -= 1 << 32  # 通知コード（0U - 100U など）は負の数で書く
    text = "&H%X" % value if value > 9 else "%d" % value
    return "Const %s = %s  ' %s" % (name, text, expr)


def parse_literal(text):
    """今の宣言が数値リテラルならその値（符号の解釈ちがいは 32bit で比べる）。"""
    text = text.split("'")[0].strip()
    m = re.match(r"^&H([0-9A-F]+)$", text, re.I)
    if m:
        return int(m.group(1), 16)
    return int(text) if re.match(r"^-?\d+$", text) else None


def tidy(line):
    """SDK に無い名前の行を同じ書式にそろえる。"""
    name, text = CONST.match(line).groups()
    text = re.sub(r"\s+", " ", re.split(r"\s+'", text)[0])
    m = re.match(r"^&H([0-9A-F]+)$", text, re.I)
    if m:
        text = "&H%X" % int(m.group(1), 16)
    return "Const %s = %s" % (name, text)


class Generator:
    def __init__(self, files):
        self.texts = {p: read(p) for p in files}
        self.old = {}
        for t in self.texts.values():
            for line in t.splitlines():
                m = CONST.match(line)
                if m:
                    self.old[m.group(1)] = m.group(2)
        self.where = scan_sdk(self.old)
        self.values = evaluate(set(self.where), "64")
        # GWL_WNDPROC などは 64bit では undef されている
        self.values.update(evaluate(set(self.where) - set(self.values), "32"))
        self.kept = {}
        self.fixed = {}

    def place(self, name):
        """SDK での定義場所。A/W の両方があるときは値の合う式を選びたいので、素の値に近いものを先に見る。"""
        spots = self.where[name]
        kind, value = self.values[name]
        for spot in spots:
            m = LITERAL.match(strip_parens(spot[2]))
            if m and kind == "I" and int(m.group(1), 0) & 0xFFFFFFFF == value & 0xFFFFFFFF:
                return spot
        for spot in spots:
            if spot[2] and not LITERAL.match(strip_parens(spot[2])):
                return spot
        return (spots[0][0], spots[0][1], "")

    def usable(self, name, line):
        if name not in self.values:
            self.kept[name] = ("SDK に無い", line.strip())
            return False
        kind, value = self.values[name]
        now = parse_literal(self.old[name])
        if now is not None and (kind != "I" or now & 0xFFFFFFFF != value & 0xFFFFFFFF):
            self.fixed[name] = ("SDK の値 %r" % (value,), line.strip())
        return True

    def block(self, lines):
        by_header = collections.defaultdict(list)
        rest = []
        for line in lines:
            name = CONST.match(line).group(1)
            if not self.usable(name, line):
                rest.append(tidy(line))
                continue
            header, no, body = self.place(name)
            by_header[header].append((no, render(name, *self.values[name], body)))
        out = []
        for header in sorted(by_header, key=str.lower):
            out.append("' %s" % header)
            out += [text for _, text in sorted(by_header[header])]
        if rest:
            out += ["' SDK に無い名前"] + rest
        return out

    def rewrite(self, text):
        out, pending = [], []

        def flush():
            if pending:
                if out and out[-1].strip():
                    out.append("")
                out.extend(self.block(pending) + [""])
                pending.clear()

        for line in text.splitlines():
            if HEADING.match(line):
                continue  # 前に作った見出しは付け直す
            if CONST.match(line):
                pending.append(line)
            elif line.strip() or not pending:
                flush()
                out.append(line)
        flush()
        body = re.sub(r"\n{3,}", "\n\n", "\n".join(out)).rstrip("\n")
        return body.replace("\n", "\r\n") + "\r\n"


def main():
    gen = Generator(target_files())
    changed = 0
    for path, text in gen.texts.items():
        if not re.search(r"(?mi)^\s*Const\s", text):
            continue
        new = gen.rewrite(text)
        if new != text:
            changed += 1
            if "--write" in sys.argv:
                with open(path, "rb") as f:
                    bom = f.read(3) == b"\xef\xbb\xbf"
                with open(path, "w", encoding="utf-8-sig" if bom else "utf-8", newline="") as f:
                    f.write(new)
    for label, table in (("KEEP", gen.kept), ("FIX", gen.fixed)):
        for name, (why, line) in sorted(table.items()):
            print("%s %-32s %s | %s" % (label, name, why, line))
    print("const %d, from SDK %d, kept %d, fixed %d, files changed %d"
          % (len(gen.old), len(gen.old) - len(gen.kept), len(gen.kept), len(gen.fixed), changed))


if __name__ == "__main__":
    main()
