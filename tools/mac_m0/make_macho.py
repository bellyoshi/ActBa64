#!/usr/bin/env python3
"""mac 対応の下調べ（M0）: 最小の Mach-O をリンカーも codesign も使わずに作る。

    python tools/mac_m0/make_macho.py 出力フォルダー

作る物（どれも "Hello from ..." を出して終了コード 42 で終わる）:
  x64           動的リンク（libSystem の write / _exit）、署名なし
  x64-static    dyld を使わず、syscall を直接呼ぶ（-linux と同じ作り方が mac で通るか）
  arm64         動的リンク、自前の ad-hoc 署名つき
  arm64-nosign  署名なし（起動を拒まれるはず）
  arm64-badsign 署名の後で __TEXT の余白を 1 バイト変えた物（ハッシュが合わない）
  arm64-nouuid  LC_UUID なし（新しい dyld が拒むかを見る）

動的リンクの物は、ActBa64 の IAT と同じ形も試す: 起動時に代役の関数のアドレスを
__DATA のスロットに書き、呼び出しはスロット経由にする（再配置の情報が要らない）。
x64 の代役は Win64 の規約で受けて SysV の規約で write を呼ぶ。
"""
import hashlib
import os
import struct
import sys

BASE = 0x100000000
PAGE = 0x4000           # arm64 のページ。x64（4 KB）でもそのまま使える
CODE_OFF = 0x1000       # コードのファイル位置（前はヘッダと余白）
DATA_OFF = PAGE
LINK_OFF = PAGE * 2
SLOT_WRITE, SLOT_EXIT, SLOT_SHIM = DATA_OFF, DATA_OFF + 8, DATA_OFF + 16
IMPORTS = [b"_write", b"__exit"]     # C の write と _exit
EXIT_CODE = 42

CPU = {"x64": (0x01000007, 3), "arm64": (0x0100000C, 0)}
R, RX, RW = 1, 5, 3


def align(n, a):
    return (n + a - 1) & -a


def name16(s):
    return s.encode().ljust(16, b"\0")


# --- コード（位置はすべてファイル先頭から = BASE から） ---

def code_x64(msg_len, at=None):
    """at が無い 1 回目は、大きさと位置を知るためだけに使う。"""
    at = at or {"shim": 0, "msg": 0}
    out = bytearray()

    def rip(op, target):
        out.extend(bytes.fromhex(op))
        out.extend(struct.pack("<i", target - (CODE_OFF + len(out) + 4)))

    out += bytes.fromhex("48 83 EC 28")                     # sub rsp,40
    rip("48 8D 05", at["shim"])                             # lea rax,[shim]
    rip("48 89 05", SLOT_SHIM)                              # mov [slot],rax
    out += b"\xB9" + struct.pack("<I", 1)                   # mov ecx,1
    rip("48 8D 15", at["msg"])                              # lea rdx,[msg]
    out += b"\x41\xB8" + struct.pack("<I", msg_len)         # mov r8d,len
    rip("FF 15", SLOT_SHIM)                                 # call [slot]
    out += b"\xBF" + struct.pack("<I", EXIT_CODE)           # mov edi,42
    rip("FF 15", SLOT_EXIT)                                 # call [_exit]
    shim = CODE_OFF + len(out)
    out += bytes.fromhex("57 56 48 83 EC 08")               # push rdi; push rsi; sub rsp,8
    out += bytes.fromhex("48 89 CF 48 89 D6 4C 89 C2")      # rdi=rcx; rsi=rdx; rdx=r8
    rip("FF 15", SLOT_WRITE)                                # call [write]
    out += bytes.fromhex("48 83 C4 08 5E 5F C3")            # add rsp,8; pop rsi; pop rdi; ret
    return bytes(out), {"shim": shim, "msg": CODE_OFF + len(out)}


def code_x64_static(msg_len, at=None):
    at = at or {"msg": 0}
    out = bytearray()
    out += b"\xB8" + struct.pack("<I", 0x2000004)           # mov eax,write
    out += b"\xBF" + struct.pack("<I", 1)                   # mov edi,1
    out += b"\x48\x8D\x35"                                  # lea rsi,[msg]
    out += struct.pack("<i", at["msg"] - (CODE_OFF + len(out) + 4))
    out += b"\xBA" + struct.pack("<I", msg_len)             # mov edx,len
    out += b"\x0F\x05"                                      # syscall
    out += b"\xB8" + struct.pack("<I", 0x2000001)           # mov eax,exit
    out += b"\xBF" + struct.pack("<I", EXIT_CODE)           # mov edi,42
    out += b"\x0F\x05"
    return bytes(out), {"msg": CODE_OFF + len(out)}


def code_arm64(msg_len, at=None):
    at = at or {"shim": CODE_OFF, "msg": CODE_OFF}
    out = []

    def adr(reg, target):
        d = target - (CODE_OFF + len(out) * 4)
        out.append(0x10000000 | (d & 3) << 29 | (d >> 2 & 0x7FFFF) << 5 | reg)

    def movw(reg, v):
        out.append(0x52800000 | v << 5 | reg)

    out.append(0xA9BF7BFD)      # stp x29,x30,[sp,#-16]!
    adr(9, at["shim"])
    adr(10, SLOT_SHIM)
    out.append(0xF9000149)      # str x9,[x10]
    movw(0, 1)
    adr(1, at["msg"])
    movw(2, msg_len)
    out.append(0xF9400149)      # ldr x9,[x10]
    out.append(0xD63F0120)      # blr x9
    movw(0, EXIT_CODE)
    adr(10, SLOT_EXIT)
    out.append(0xF9400149)
    out.append(0xD63F0120)
    shim = CODE_OFF + len(out) * 4
    adr(10, SLOT_WRITE)
    out.append(0xF9400149)
    out.append(0xD61F0120)      # br x9
    code = struct.pack("<%dI" % len(out), *out)
    return code, {"shim": shim, "msg": CODE_OFF + len(code)}


def make_text(gen, msg):
    _, at = gen(len(msg))
    code, at2 = gen(len(msg), at)
    assert at == at2
    return code + msg


# --- ロードコマンド ---

def segment(name, vm, vmsize, off, size, prot, sects=()):
    cmd = struct.pack("<II16sQQQQIIII", 0x19, 72 + 80 * len(sects), name16(name),
                      vm, vmsize, off, size, prot, prot, len(sects), 0)
    for sname, soff, ssize, salign, flags in sects:
        cmd += struct.pack("<16s16sQQIIIIIIII", name16(sname), name16(name),
                           BASE + soff, ssize, soff, salign, 0, 0, flags, 0, 0, 0)
    return cmd


def with_str(cmd, fixed, s):
    """末尾に文字列を持つコマンド（cmd, cmdsize, 文字列の位置, 残りの固定部, 文字列）。"""
    n = align(12 + len(fixed) + len(s) + 1, 8)
    body = struct.pack("<III", cmd, n, 12 + len(fixed)) + fixed + s
    return body.ljust(n, b"\0")


def bind_info():
    out = bytearray()
    for i, sym in enumerate(IMPORTS):
        out += b"\x11"                          # libSystem（1 番目の dylib）
        out += b"\x40" + sym + b"\0"
        out += b"\x51"                          # ポインター
        out += b"\x72" + bytes([i * 8])         # セグメント 2（__DATA）+ 位置
        out += b"\x90"
    out += b"\0"
    return bytes(out).ljust(align(len(out), 8), b"\0")


def symbols():
    strtab = b"\0"
    syms = b""
    for s in IMPORTS:
        syms += struct.pack("<IBBHQ", len(strtab), 1, 0, 0x100, 0)
        strtab += s + b"\0"
    return syms, strtab.ljust(align(len(strtab), 8), b"\0")


def macho(cpu, cmds, flags):
    body = b"".join(cmds)
    head = struct.pack("<IIIIIIII", 0xFEEDFACF, *CPU[cpu], 2, len(cmds), len(body), flags, 0)
    assert len(head + body) <= CODE_OFF
    return (head + body).ljust(CODE_OFF, b"\0")


# --- ad-hoc 署名（SuperBlob の中に CodeDirectory が 1 つ） ---

SIGN_PAGE = 4096
CD_HEAD = 88


def sign_size(limit, ident):
    return 20 + CD_HEAD + len(ident) + 1 + 32 * (align(limit, SIGN_PAGE) // SIGN_PAGE)


def signature(image, ident):
    n = align(len(image), SIGN_PAGE) // SIGN_PAGE
    hash_off = CD_HEAD + len(ident) + 1
    cd_len = hash_off + 32 * n
    cd = struct.pack(">9I4B4I4Q",
                     0xFADE0C02, cd_len, 0x20400, 0x20002,   # adhoc + linker-signed
                     hash_off, CD_HEAD, 0, n, len(image),
                     32, 2, 0, 12,                           # SHA-256、4 KB ごと
                     0, 0, 0, 0,                             # spare2, scatter, team, spare3
                     0, 0, PAGE, 1)                          # codeLimit64、__TEXT の範囲、主プログラム
    assert len(cd) == CD_HEAD
    cd += ident + b"\0"
    for i in range(n):
        cd += hashlib.sha256(image[i * SIGN_PAGE:(i + 1) * SIGN_PAGE]).digest()
    return struct.pack(">5I", 0xFADE0CC0, 20 + cd_len, 1, 0, 20) + cd


# --- 全体 ---

def make_dynamic(cpu, name, sign, uuid=True):
    gen = {"x64": code_x64, "arm64": code_arm64}[cpu]
    text = make_text(gen, b"Hello from %s\n" % name.encode())
    bind = bind_info()
    syms, strs = symbols()
    sym_off = LINK_OFF + len(bind)
    str_off = sym_off + len(syms)
    link = bind + syms + strs
    limit = align(LINK_OFF + len(link), 16)
    link = link.ljust(limit - LINK_OFF, b"\0")
    ident = name.encode()
    sig_len = sign_size(limit, ident) if sign else 0
    cmds = [
        segment("__PAGEZERO", 0, BASE, 0, 0, 0),
        segment("__TEXT", BASE, PAGE, 0, PAGE, RX,
                [("__text", CODE_OFF, len(text), 4, 0x80000400)]),
        segment("__DATA", BASE + DATA_OFF, PAGE, DATA_OFF, PAGE, RW,
                [("__data", DATA_OFF, 24, 3, 0)]),
        segment("__LINKEDIT", BASE + LINK_OFF, align(len(link) + sig_len, PAGE),
                LINK_OFF, len(link) + sig_len, R),
        struct.pack("<12I", 0x80000022, 48, 0, 0, LINK_OFF, len(bind), 0, 0, 0, 0, 0, 0),
        struct.pack("<6I", 2, 24, sym_off, len(IMPORTS), str_off, len(strs)),
        struct.pack("<20I", 0xB, 80, 0, 0, 0, 0, 0, len(IMPORTS), *[0] * 12),
        with_str(0xE, b"", b"/usr/lib/dyld"),
    ]
    if uuid:
        cmds.append(struct.pack("<II", 0x1B, 24) + hashlib.sha256(text).digest()[:16])
    cmds += [
        struct.pack("<6I", 0x32, 24, 1, 11 << 16, 11 << 16, 0),     # macOS 11.0
        struct.pack("<IIQQ", 0x80000028, 24, CODE_OFF, 0),          # LC_MAIN
        with_str(0xC, struct.pack("<III", 2, 1 << 16, 1 << 16), b"/usr/lib/libSystem.B.dylib"),
    ]
    if sign:
        cmds.append(struct.pack("<IIII", 0x1D, 16, limit, sig_len))
    # NOUNDEFS | DYLDLINK | TWOLEVEL | PIE
    image = macho(cpu, cmds, 0x200085) + text
    image = image.ljust(LINK_OFF, b"\0") + link
    assert len(image) == limit
    if sign:
        sig = signature(image, ident)
        assert len(sig) == sig_len
        image += sig
    return image


def make_static():
    text = make_text(code_x64_static, b"Hello from x64-static\n")
    regs = [0] * 21
    regs[16] = BASE + CODE_OFF      # rip
    cmds = [
        segment("__PAGEZERO", 0, BASE, 0, 0, 0),
        segment("__TEXT", BASE, PAGE, 0, PAGE, RX,
                [("__text", CODE_OFF, len(text), 4, 0x80000400)]),
        struct.pack("<IIII21Q", 5, 184, 4, 42, *regs),              # LC_UNIXTHREAD
    ]
    return (macho("x64", cmds, 1) + text).ljust(PAGE, b"\0")


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    files = {
        "x64": make_dynamic("x64", "x64", False),
        "x64-static": make_static(),
        "arm64": make_dynamic("arm64", "arm64", True),
        "arm64-nosign": make_dynamic("arm64", "arm64-nosign", False),
        "arm64-nouuid": make_dynamic("arm64", "arm64-nouuid", True, uuid=False),
    }
    bad = bytearray(make_dynamic("arm64", "arm64-badsign", True))
    bad[CODE_OFF - 1] ^= 1          # コードと同じセグメントの余白（動作には関係ない）
    files["arm64-badsign"] = bytes(bad)
    for name, data in files.items():
        path = os.path.join(out, name)
        with open(path, "wb") as f:
            f.write(data)
        os.chmod(path, 0o755)
        print("%-14s %6d bytes" % (name, len(data)))


if __name__ == "__main__":
    main()
