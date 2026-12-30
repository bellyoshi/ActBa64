# -*- coding: utf-8 -*-
r"""test_big_source.py - 大きなソースをコンパイルし、できた exe の答えまで確かめる

    python tools/test_big_source.py                                     # src\actba64\bin\stage2\actba64.exe
    python tools/test_big_source.py path\to\actba64.exe -actba32

- code    : 33 万行。機械語が 8 MB、中間命令が約 420 万個を超える（どちらも前は上限だった）
- literals: 文字列リテラルの合計が 1 MB を超える（前はコンパイラが落ちた）
"""
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIMIT = 200         # 手元で 20〜30 秒。広げられずに回り続けると終わらない
STAGE2 = os.path.join(ROOT, 'src', 'actba64', 'bin', 'stage2', 'actba64.exe')


def code(subs=3300, body=98):
    src = ['#console', 'Dim a As Long']
    for i in range(subs):
        src += ['Sub S%d()' % i] + ['    a = a + 1'] * body + ['End Sub']
    return src + ['S%d()' % i for i in range(subs)] + ['Print a'], subs * body


def literals(n=6500):
    src = ['#console', 'Dim s As String', 'Dim t As Long']
    for i in range(n):
        src += ['s = "%06d%s"' % (i, 'x' * 190), 't = t + Len(s) + Val(Left$(s, 6))']
    return src + ['Print t'], sum(196 + i for i in range(n))


def run(compiler, opts, name, src, want, folder):
    path, exe = os.path.join(folder, name + '.abp'), os.path.join(folder, name + '.exe')
    with open(path, 'w', encoding='utf-8', newline='\r\n') as f:
        f.write('\n'.join(src) + '\n')
    try:
        c = subprocess.run([compiler, path] + opts + ['-o', exe], capture_output=True, timeout=LIMIT)
    except subprocess.TimeoutExpired:
        return 'compiler did not finish in %d s' % LIMIT
    if c.returncode != 0 or not os.path.exists(exe):
        return 'compiler exit %d: %s' % (c.returncode, c.stdout.decode('utf-8', 'replace')[-300:])
    r = subprocess.run([exe], capture_output=True, timeout=60)
    got = r.stdout.decode('utf-8', 'replace').strip()
    return '' if r.returncode == 0 and got == str(want) else 'exit %d, printed %r, expected %s' % (r.returncode, got[-60:], want)


def main():
    args = sys.argv[1:]
    opts = [a for a in args if a.startswith('-')]
    compiler = os.path.abspath(([a for a in args if not a.startswith('-')] or [STAGE2])[0])
    failed = 0
    with tempfile.TemporaryDirectory() as folder:
        for name, (src, want) in (('code', code()), ('literals', literals())):
            err = run(compiler, opts, name, src, want, folder)
            print('%s %s (%d lines) %s' % ('FAIL' if err else 'PASS', name, len(src), err))
            failed += err != ''
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
