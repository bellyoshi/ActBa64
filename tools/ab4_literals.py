r"""ab4_literals.py - UTF-8 の文字列リテラルを ActiveBasic 4.20 が CP932 として読んでも閉じるようにする

AB4 はソースを CP932 として読む。UTF-8 の文字の最後のバイトがたまたま CP932 の 1 バイト目
（0x81-0x9F / 0xE0-0xFC）の位置に来ると、AB4 はその後ろの閉じの " を 2 バイト目として食べ、
文字列が閉じない（行の残りが文字列になる。続きに : があるとコンパイラが止まることもある）。

そういうリテラルを Ex"..." にして、閉じを食べてしまう文字だけを \xhh（UTF-8 のバイト）で書く。
ほかの文字はそのまま残す。できる文字列のバイトは変わらない（AB4 も ActBa64 も同じバイトになる）。

    python tools/ab4_literals.py          # 見つけた場所を出す（あれば終了コード 1）
    python tools/ab4_literals.py --fix    # 直す

対象は ProjectEditor.pj の #SOURCE（Lx* / UiX11* は AB4 で読まないので除く）と Callback.wbp / MakeWindow.wbp。
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PE = os.path.join(ROOT, 'src', 'projecteditor')


def lead(b):
    return 0x81 <= b <= 0x9F or 0xE0 <= b <= 0xFC


def cp932_closes(bs):
    """bs を CP932 として先頭から読んで、ちょうど末尾で終わるなら True（閉じの " を食べない）"""
    i = 0
    while i < len(bs):
        i += 2 if lead(bs[i]) else 1
    return i == len(bs)


def ex_literal(text):
    r"""text（str）を Ex"..." の中身にする。CP932 として読むと閉じの " か \ を食べてしまう
    文字だけを \xhh に、ほかの UTF-8 の文字はそのまま残す（\xhh にするバイトがいちばん少ない形）"""
    chars = list(text)
    n = len(chars)
    INF = 10 ** 9
    cost = [INF] * (n + 1)   # i 文字目までを、どの生の続きもちょうど閉じる形で書くときの \x の数
    how = [None] * (n + 1)
    cost[0] = 0
    for i in range(n):
        if cost[i] == INF:
            continue
        # i から j まで生のまま（ASCII 以外を含む続き）
        for j in range(i + 1, n + 1):
            if cp932_closes(''.join(chars[i:j]).encode('utf-8')) and cost[i] < cost[j]:
                cost[j] = cost[i]
                how[j] = ('raw', i)
        # i の 1 文字を \xhh で
        b = chars[i].encode('utf-8')
        c = cost[i] + (len(b) if len(b) > 1 else 0)
        if c < cost[i + 1]:
            cost[i + 1] = c
            how[i + 1] = ('esc', i)
    out, j = [], n
    while j > 0:
        kind, i = how[j]
        seg = ''.join(chars[i:j])
        if kind == 'esc' and len(seg.encode('utf-8')) > 1:
            out.append(''.join('\\x%02x' % x for x in seg.encode('utf-8')))
        else:
            out.append(seg.replace('\\', '\\\\'))
        j = i
    return ''.join(reversed(out))


def scan_line(ln):
    """行の中の文字列リテラル（" から " まで）の位置。' より後ろ（注釈）は見ない"""
    out, i, n = [], 0, len(ln)
    while i < n:
        c = ln[i]
        if c == "'":
            break
        if c == '"':
            j = ln.find('"', i + 1)
            if j < 0:
                break
            out.append((i, j))
            i = j + 1
            continue
        i += 1
    return out


def files():
    pj = open(os.path.join(PE, 'ProjectEditor.pj'), 'rb').read().decode('ascii', 'replace').replace('\r', '')
    src = [s for s in pj.split('#SOURCE\n', 1)[1].split('\n') if s.strip()]
    src = [s for s in src if not re.match(r'(Lx|UiX11)', os.path.basename(s))]
    return src + ['Callback.wbp', 'MakeWindow.wbp']


def main():
    fix = '--fix' in sys.argv
    found = 0
    for f in files():
        p = os.path.normpath(os.path.join(PE, f))
        raw = open(p, 'rb').read()
        try:
            text = raw.decode('utf-8')
        except UnicodeDecodeError:
            continue  # CP932 のファイル（Callback.wbp など）は AB4 がそのまま読める
        nl = '\r\n' if '\r\n' in text else '\n'
        lines = text.split(nl)
        changed = False
        for k, ln in enumerate(lines):
            pieces = []
            last = 0
            for a, b in reversed(scan_line(ln)):
                body = ln[a + 1:b]
                if cp932_closes(body.encode('utf-8')):
                    continue
                found += 1
                print('%s(%d): "%s"' % (f, k + 1, body))
                if fix:
                    if a > 1 and ln[a - 2:a].lower() == 'ex':
                        sys.exit('%s(%d): already Ex"..."' % (f, k + 1))
                    if '""' in body:
                        sys.exit('%s(%d): "" in the literal' % (f, k + 1))
                    ln = ln[:a] + 'Ex"' + ex_literal(body) + '"' + ln[b + 1:]
                    changed = True
            lines[k] = ln
        if changed:
            open(p, 'wb').write(nl.join(lines).encode('utf-8'))
    print('%d literal(s)%s' % (found, ' fixed' if fix else ''))
    sys.exit(1 if found and not fix else 0)


if __name__ == '__main__':
    main()
