"""ab4_stage.py - ActiveBasic 4.20 でコンパイルが止まる場所を探すための ProjectEditor の写し

src/projecteditor と src/common を bin/ab4min/src/ に写し、ProjectEditor.idx に並ぶファイルのうち
「残す」もの以外は Function / Sub の中身をコメントにする（行の頭に '@ を付ける）。
名前と宣言（Const / Type / Declare / Dim）はそのまま残すので、エラーにならずにビルドできる。

    python tools/ab4_stage.py                  # 全部の中身をコメントにする
    python tools/ab4_stage.py --keep 20        # .idx の上から 20 ファイルは中身を残す
    python tools/ab4_stage.py --keep MainWnd.sbp,3-7
    python tools/ab4_stage.py --bare --drop 48-94   # 48〜94 番を .idx から外す（#include をコメントに）
    python tools/ab4_stage.py --list           # .idx の順の番号つき一覧

--keep / --drop には番号（--list の番号）・範囲・名前をカンマで並べて渡す。--drop には
いつも入るファイル（Callback.wbp / AB4Compat.sbp / MakeWindow.wbp / resource.sbp）と
#resource 行（rc と書く）も渡せる。
--bare は Callback.wbp の中身、MakeWindow.wbp の全部、ProjectEditor.abp の 2 行目から後ろもコメントにする。

AB4.20 の IDE で bin/ab4min/src/projecteditor/ProjectEditor.pj を開いてビルドする。
何をしたかは同じフォルダの ab4_stage.txt に書く。
"""
import argparse, os, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'src')
OUT = os.path.join(ROOT, 'bin', 'ab4min', 'src')
PE = 'projecteditor'
FIXED = ['Callback.wbp', 'AB4Compat.sbp', 'MakeWindow.wbp', 'resource.sbp', 'rc']

HDR = re.compile(rb'^\s*(?:(?:Private|Public|Static)\s+)*(Function|Sub)\s+\w', re.I)
END = re.compile(rb'^\s*End\s+(Function|Sub)\b', re.I)
MARK = b"'@ "


def idx_files():
    """ProjectEditor.idx の本体（MainWndInput.sbp から Setting.sbp まで）の順"""
    data = open(os.path.join(SRC, PE, 'ProjectEditor.idx'), 'rb').read()
    names = [m.group(1).decode('cp932') for m in re.finditer(rb'^#include "([^"]+)"', data, re.M)]
    i, j = names.index('MainWndInput.sbp'), names.index('Setting.sbp')
    return names[i:j + 1]


def newline(data):
    return b'\r\n' if b'\r\n' in data else b'\n'


def comment_bodies(data):
    nl = newline(data)
    out, inb, n = [], False, 0
    for ln in data.split(nl):
        if inb:
            if END.match(ln):
                inb = False
                out.append(ln)
            else:
                out.append(MARK + ln if ln.strip() else ln)
                n += 1
            continue
        out.append(ln)
        if HDR.match(ln) and not re.search(rb'\bEnd\s+(Function|Sub)\b', ln, re.I):
            inb = True
    if inb:
        raise ValueError('End Function / End Sub が見つからない')
    return nl.join(out), n


def pick(spec, files, extra=()):
    """'20' / '3-7' / 名前 をカンマで並べたもの。数は .idx の番号（1 から）"""
    out = set()
    for x in (s.strip() for s in spec.split(',')):
        if not x:
            continue
        m = re.fullmatch(r'(\d+)(?:-(\d+))?', x)
        if m:
            a = int(m.group(1))
            b = int(m.group(2) or a)
            out.update(files[a - 1:b])
        elif x in files or x in extra:
            out.add(x)
        else:
            sys.exit('not in ProjectEditor.idx: %s' % x)
    return out


def rewrite(path, fn):
    data = open(path, 'rb').read()
    data, n = fn(data)
    open(path, 'wb').write(data)
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--keep', default='', help='中身を残すファイル: 数（.idx の上から）か、番号・範囲・名前のカンマ区切り')
    ap.add_argument('--drop', default='', help='.idx から外すもの: 番号・範囲・名前（Callback.wbp などと rc も）')
    ap.add_argument('--bare', action='store_true', help='Callback.wbp / MakeWindow.wbp の中身とメインのコードもコメントに')
    ap.add_argument('--list', action='store_true')
    a = ap.parse_args()
    files = idx_files()
    if a.list:
        for k, f in enumerate(files, 1):
            print('%3d %s' % (k, f))
        return
    keep = set(files[:int(a.keep)]) if a.keep.isdigit() else pick(a.keep, files)
    drop = pick(a.drop, files, FIXED)

    # フォルダーは消さずに中身を上書きする（AB4 の IDE が開いていてもよいように）
    for d in (PE, 'common'):
        shutil.copytree(os.path.join(SRC, d), os.path.join(OUT, d), dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns('*.exe', '*.mdl', 'help', 'templates'))
    pe = os.path.join(OUT, PE)

    total = 0
    for f in files:
        if f in keep or f in drop:
            continue
        try:
            total += rewrite(os.path.normpath(os.path.join(pe, f)), comment_bodies)
        except ValueError as e:
            sys.exit('%s: %s' % (f, e))

    if a.bare:
        total += rewrite(os.path.join(pe, 'Callback.wbp'), comment_bodies)

        def all_lines(data):
            nl = newline(data)
            ls = data.split(nl)
            return nl.join(MARK + ln if ln.strip() else ln for ln in ls), len(ls)
        # 窓を作る起動時のコード。MdiFrameProc などを参照するので全部コメントにする
        total += rewrite(os.path.join(pe, 'MakeWindow.wbp'), all_lines)

        def main_code(data):
            nl = newline(data)
            ls = data.split(nl)
            return nl.join(ls[:1] + [MARK + ln if ln.strip() else ln for ln in ls[1:]]), len(ls) - 1
        total += rewrite(os.path.join(pe, 'ProjectEditor.abp'), main_code)

    # .idx から外す: #include（rc は #resource）の行をコメントに
    def idx(data):
        out = []
        for ln in data.split(b'\r\n'):
            m = re.match(rb'#include "([^"]+)"', ln)
            name = m.group(1).decode('cp932') if m else ('rc' if ln.startswith(b'#resource') else None)
            out.append(MARK + ln if name in drop else ln)
        return b'\r\n'.join(out), 0
    rewrite(os.path.join(pe, 'ProjectEditor.idx'), idx)

    kept = [f for f in files if f in keep and f not in drop]
    with open(os.path.join(pe, 'ab4_stage.txt'), 'w', encoding='utf-8') as fp:
        fp.write('args: %s\n' % ' '.join(sys.argv[1:]))
        fp.write('kept (%d/%d):\n' % (len(kept), len(files)))
        fp.writelines('  %s\n' % f for f in kept)
        fp.write('dropped (%d):\n' % len(drop))
        fp.writelines('  %s\n' % f for f in files + FIXED if f in drop)
    print('kept %d/%d, dropped %d, commented %d lines' % (len(kept), len(files), len(drop), total))
    print(os.path.join(pe, 'ProjectEditor.pj'))


if __name__ == '__main__':
    main()
