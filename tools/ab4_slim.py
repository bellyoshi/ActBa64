# -*- coding: utf-8 -*-
r"""ab4_slim.py - コンパイラー本体が AB4 の行数の上限に収まるかを調べる。行を減らした写しも作れる

    python tools/ab4_slim.py --check        # 元のソースの行数を調べる
    python tools/ab4_slim.py                # bin\ab4src\src に、行を減らした写しを作る

AB4 は、標準ヘッダーを含めて約 65,536 行を超えるソースで落ちる（空行とコメントも数える。
無効な #ifdef の中の #include は数えない）。元のソースは AB4 でそのままビルドできる状態を保つ。
写しは、途中で上限を超えたときのためのもの。
src\actba64 と src\common の .abp から、空行とコメントだけの行を除いて写す。元のソースは変えない。
AB4 には bin\ab4src\src\actba64\actba64.abp を絶対パスで渡す。エラーの行番号は写しのもの。

上限を超えていれば終了コード 1。上限に近ければ警告を出す（終了コードは 0）。
"""
import argparse
import os
import shutil
import sys

from ab4_source import Source, read_bytes

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'src')
OUT = os.path.join(ROOT, 'bin', 'ab4src', 'src')
DIRS = ('actba64', 'common')
MAIN = os.path.join('actba64', 'actba64.abp')

# 標準ヘッダーを除いた行数の上限。2026-12-30 に実機で測った（4.24 は 59,354 行まで、4.20 は 59,612 行まで通った）
LIMIT = 59300
NEAR = 2000         # 残りがこれより少なければ知らせる


def slim(data):
    """空行とコメントだけの行を除く。行の継続（_）の次の行は残す"""
    out, cont = [], False
    for line in data.splitlines(keepends=True):
        text = line.strip()
        if cont or (text and not text.startswith(b"'")):
            out.append(line)
            cont = text.endswith(b'_') and not text.startswith(b"'")
    return b''.join(out)


def read(path):
    data = read_bytes(path)
    return slim(data) if path.lower().endswith('.abp') else data


def count(main, load=read_bytes):
    """AB4 が読む行数（標準ヘッダーは除く）。load に read を渡すと、行を減らした後の数"""
    src = Source(ROOT)
    src.read(main)
    return sum(load(path).count(b'\n') for path in src.files)


def write_copy(src=SRC, out=OUT):
    for d in DIRS:
        dst = os.path.join(out, d)
        shutil.rmtree(dst, ignore_errors=True)      # 前の写しに残った、もう無いファイルを消す
        os.makedirs(dst)
        for name in sorted(os.listdir(os.path.join(src, d))):
            path = os.path.join(src, d, name)
            if os.path.isfile(path):
                with open(os.path.join(dst, name), 'wb') as f:
                    f.write(read(path))


def judge(n, limit=LIMIT):
    """(終了コード, 表示する文)"""
    left = limit - n
    if left < 0:
        return 1, 'error: %d 行。AB4 の上限（約 %d 行）を %d 行超えていて、実機では落ちる' % (n, limit, -left)
    if left < NEAR:
        return 0, 'warning: %d 行。AB4 の上限（約 %d 行）まで残り %d 行' % (n, limit, left)
    return 0, '%d 行（AB4 の上限まで残り約 %d 行）' % (n, left)


def main():
    ap = argparse.ArgumentParser(description='AB4 の行数の上限に収まるかを調べる。行を減らした写しも作る')
    ap.add_argument('--check', action='store_true', help='写しは作らず、元のソースの行数を調べる')
    a = ap.parse_args()
    sys.stdout.reconfigure(errors='replace')
    code, text = judge(count(os.path.join(SRC, MAIN), read_bytes if a.check else read))
    print(text)
    if not a.check:
        write_copy()
        print(os.path.join(OUT, MAIN))
    return code


if __name__ == '__main__':
    sys.exit(main())
