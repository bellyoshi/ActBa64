#!/usr/bin/env python3
"""端末（pty）の中でプログラムを動かし、キーを 1 つずつ送る。mac と Linux の両方で動く。

    python3 run_pty.py ./lx_n88_input

test/linux/lx_n88_input.abp 用。INKEY$ と INPUT$ が、改行を待たずに 1 文字で受け取れることと、
終わった後に端末のモードが元へ戻ることを確かめる。成功なら終了コード 0。
"""
import os
import pty
import select
import sys
import termios
import time

STEPS = [(b"NAME? ", b"TARO\n"), (b"? ", b"21\n"), (b"TARO 42", b"q"), (b"113", b"ab")]


NAMES = ["iflag", "oflag", "cflag", "lflag", "ispeed", "ospeed", "cc"]


def mode_diff(a, b):
    """違う項目。PENDIN は、mac のカーネルが行単位の入力へ戻すときに自分で立てる印なので数えない。"""
    pendin = getattr(termios, "PENDIN", 0x20000000 if sys.platform == "darwin" else 0)
    a, b = list(a), list(b)
    if a[3] != b[3]:
        print("lflag: %#x -> %#x" % (a[3], b[3]))
    a[3] &= ~pendin
    b[3] &= ~pendin
    return ["%s: %r -> %r" % (n, x, y) for n, x, y in zip(NAMES, a, b) if x != y]


def main():
    master, slave = pty.openpty()
    before = termios.tcgetattr(slave)
    pid = os.fork()
    if pid == 0:
        os.setsid()
        for fd in (0, 1, 2):
            os.dup2(slave, fd)
        os.environ["DISPLAY"] = ""
        os.execv(sys.argv[1], [sys.argv[1]])
    out = b""
    at = 0
    step = 0
    code = None
    end = time.time() + 15
    while time.time() < end and code is None:
        if select.select([master], [], [], 0.1)[0]:
            out += os.read(master, 4096)
        if step < len(STEPS) and STEPS[step][0] in out[at:]:
            at = len(out)
            os.write(master, STEPS[step][1])
            step += 1
        got, status = os.waitpid(pid, os.WNOHANG)
        if got:
            code = os.waitstatus_to_exitcode(status)
    after = termios.tcgetattr(slave)
    while select.select([master], [], [], 0.1)[0]:
        out += os.read(master, 4096)
    if code is None:
        os.kill(pid, 9)
    diff = mode_diff(before, after)
    ok = code == 0 and step == len(STEPS) and b"ab" in out[at:] and not diff
    print("%s pty: exit=%s step=%d/%d restored=%s" % ("[PASS]" if ok else "[FAIL]", code, step, len(STEPS), not diff))
    if not ok:
        print(repr(out), diff)
    sys.exit(0 if ok else 1)


main()
