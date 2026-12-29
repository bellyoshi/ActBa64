# -*- coding: utf-8 -*-
"""ActiveBasic の標準ヘッダーにある名前の一覧 tools/ab4_names.txt を作る

  python tools/gen_ab4_names.py --ab420 <4.20 の Include> --ab424 <4.24 の Include>

ab4_check.py は、この一覧に無い名前を「AB4 に無い」とみなす。ActiveBasic の無い機械（CI など）でも
チェックできるように、名前だけを書き出しておく。作り直すのは、このスクリプトを直したときだけ。

書式: [ヘッダー] の後ろに、そのヘッダーで定義された名前を種類ごとに並べる。
  > a.sbp      そのヘッダーが #include するヘッダー
  Const A B    両方の版にある名前。片方だけなら A:420 / A:424
"""
import argparse
import os
import textwrap

from ab4_source import Source, global_defs

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ab4_names.txt')
# basic.sbp はいつも読まれる。あとの 2 つは #console と #prompt（#n88basic）が読む
ROOTS = ('basic.sbp', 'basic\\dos_console.sbp', 'basic\\prompt.sbp')
KINDS = ('Const', 'Type', 'TypeDef', 'Declare', 'Func', 'Dim')


def headers(inc):
    """調べるヘッダー。ROOTS から届くものと、自分で #include して使う api_*.sbp"""
    todo = list(ROOTS) + sorted(f.lower() for f in os.listdir(inc) if f.lower().startswith('api_'))
    done = {}
    while todo:
        name = todo.pop(0)
        path = os.path.join(inc, name.replace('\\', os.sep))
        if name in done or not os.path.isfile(path):
            continue
        src = Source(inc)
        src.read(path)
        subs = [s[0] for s in src.sys_includes]
        done[name] = (subs, {(d.kind, d.name) for d in global_defs(src.statements())})
        todo += subs
    return done


def mark(item, ver, has):
    """両方にあれば名前だけ、片方だけなら 名前:版"""
    return item if all(has) else '%s:%s' % (item, [v for v, h in zip(ver, has) if h][0])


def section(name, vers, tables):
    subs = [t.get(name, ([], set()))[0] for t in tables]
    defs = [t.get(name, ([], set()))[1] for t in tables]
    out = ['[%s]' % mark(name, vers, [name in t for t in tables])]
    for s in dict.fromkeys(subs[0] + subs[1]):
        out.append('> ' + mark(s, vers, [s in x for x in subs]))
    for k in KINDS:
        names = sorted({n for d in defs for kk, n in d if kk == k})
        words = ' '.join(mark(n, vers, [(k, n) in d for d in defs]) for n in names)
        out += textwrap.wrap(words, 110, initial_indent=k + ' ', subsequent_indent=k + ' ',
                             break_long_words=False, break_on_hyphens=False)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ab420', required=True)
    ap.add_argument('--ab424', required=True)
    a = ap.parse_args()
    tables = [headers(a.ab420), headers(a.ab424)]
    out = ['# ActiveBasic 4.20 / 4.24 の標準ヘッダーにある名前（tools/gen_ab4_names.py が作る。手で直さない）']
    for name in dict.fromkeys(list(tables[0]) + list(tables[1])):
        out += section(name, ('420', '424'), tables)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(out) + '\n')
    print('%d headers, %d lines -> %s' % (len(tables[0]), len(out), OUT))


if __name__ == '__main__':
    main()
