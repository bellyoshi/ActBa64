# -*- coding: utf-8 -*-
r"""ab4_check.py - ツール群のソースが、ActiveBasic 4.20 / 4.24 で使えない書き方をしていないか調べる

    python tools/ab4_check.py                  # actba64 / rc / ProjectEditor。見つかれば終了コード 1
    python tools/ab4_check.py actba64          # 名前で選ぶ
    python tools/ab4_check.py path\to\x.pj     # .pj か .abp を渡す
    python tools/ab4_check.py --ab 424         # 4.24 で通ればよいとき（既定は両方）
    python tools/ab4_check.py --rules          # 項目と根拠の一覧

指摘は「ファイル(行): 内容 [項目] (版)」。使い方の誤りと、ファイルが開けないときは終了コード 2。
本物の AB4 を動かす代わりにはならない。見つけられないものは docs/build.md の「AB4 で通るかを調べる」に書いてある。
"""
import argparse
import os
import re
import sys

from ab4_literals import cp932_closes
from ab4_source import (Block, CALL_CONV, CLOSERS, OPENERS, Source, dim_items, global_defs, low,
                        matching, proc_head, read_bytes, read_text, split_commas, string_end, strip_block_comments)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAMES = os.path.join(ROOT, 'tools', 'ab4_names.txt')
VERS = ('420', '424')

# 既定で調べるもの。abdbg と ProjectCmd は AB4 用の .idx が無く、AB4 でビルドする決まりも無い
TARGETS = {
    'actba64': r'src\actba64\actba64.pj',
    'rc': r'src\rc\rc.pj',
    'projecteditor': r'src\projecteditor\ProjectEditor.pj',
}

# 項目: (内容, 根拠)。「実機」は BasicCompiler.exe で確かめたもの（2026-12）
RULES = {
    'name': ('AB4 の標準ヘッダーにも組み込みにも無い名前', 'AB4 の Include。実機 4.20 / 4.24（Lower$・StartsWithCI・MathPi）'),
    'include': ('AB4 に無いヘッダーの #include <...>', 'AB4 の Include'),
    'include-twice': ('同じファイルの 2 度目の #include（AB4 は都度展開し、二重定義になる）', '実機 4.24、docs/different.md'),
    'idx': ('.pj の #SOURCE にあるのに .idx に無いファイル（AB4 は .idx をたどる）', '実機 4.20（JsWriter.abp・Comp*.sbp が抜けた例）'),
    'andalso': ('演算子 AndAlso / OrElse', '実機 4.20 / 4.24'),
    'cdecl': ('手続きと関数ポインタの型の cdecl / stdcall', '実機 4.20 / 4.24（cdecl）。stdcall は AB4 の書式に無い'),
    'virtual': ('中身のある Virtual', '実機 4.20 / 4.24'),
    'override': ('Override', '実機 4.24、4.20 の BasicHelp に無い'),
    'strptr': ('StrPtr に渡した文字列リテラル（AB4 の StrPtr は ByRef の String を取る）', '実機 4.20（WasmEmit.abp の例）、AB4 の string.sbp'),
    'reserved': ('AB4 の予約語 Def を名前に使う', '実機 4.20（PathEnc.sbp の仮引数の例）'),
    'dim-init': ('Dim x As T = 値（AB4 は Dim x = 値 As T）', '実機 4.20 / 4.24'),
    'dim-string': ('String の Dim の初期値（AB4 では空になる）', '実機 4.24、docs/known.md。4.20 は未確認'),
    'nested-init': ('入れ子の Type や配列のメンバーの初期値', '実機 4.24、docs/language.md。4.20 は未確認'),
    'const-dup': ('同じ名前の Const（値が同じでも AB4 はエラー）', '実機 4.20 / 4.24'),
    'header-dup': ('AB4 の標準ヘッダーにある名前の定義し直し（Const / Type / Declare）', '実機 4.20（Const）、4.24（docs/different.md）'),
    'literal': ('Shift_JIS として読むと閉じない UTF-8 の文字列', '実機 4.20（tools/ab4_literals.py）'),
}
ONLY_424 = ('dim-string', 'nested-init')

# AB4 のコンパイラーが持つ名前。命令と基本型は綴りを区別しない
WORDS = set('''
    if then else elseif endif end select case selectcase endselect while wend for to step next do loop until
    exit exitsub exitfunction continue return goto gosub with let dim static const declare lib alias function sub
    endfunction endsub byval byref as type class enum typedef inherits public private protected virtual super this
    new delete export and or xor not mod
    print input open close field get put write using output append line circle pset paint color locate cls
    beep chdir mkdir kill exec msgbox window delwnd insmenu randomize sleep debug
    byte char integer word long dword int64 qword single double string any
    len varptr sizeof addressof fix getbyte getword getdword getqword getsingle getdouble
    setbyte setword setdword setqword setsingle setdouble
'''.split())
EXACT = {'TRUE', 'FALSE', 'VoidPtr'}
REPORTED = {'def', 'andalso', 'orelse', 'override', 'cdecl', 'stdcall'}     # ほかの項目で指摘する


class Names:
    """ab4_names.txt。ヘッダーごとの名前と、ヘッダーが読むヘッダー"""

    def __init__(self, path=NAMES):
        self.subs, self.defs, cur = {}, {}, None
        self.vers = {}
        for ln in read_text(path).splitlines():
            if ln.startswith('['):
                cur, vers = self.split(ln[1:-1])
                self.subs[cur], self.defs[cur], self.vers[cur] = [], [], vers
            elif ln.startswith('> '):
                self.subs[cur].append(self.split(ln[2:]))
            elif ln and not ln.startswith('#'):
                kind, rest = ln.split(' ', 1)
                self.defs[cur] += [(kind,) + self.split(w) for w in rest.split()]

    @staticmethod
    def split(word):
        name, _, ver = word.partition(':')
        return name, (ver,) if ver else VERS

    def closure(self, ver, roots):
        """版 ver で roots を読んだときに見える {名前: 種類}"""
        todo, seen, out = list(roots), set(), {}
        while todo:
            h = todo.pop()
            if h in seen or ver not in self.vers.get(h, ()):
                continue
            seen.add(h)
            todo += [s for s, v in self.subs[h] if ver in v]
            out.update((n, k) for k, n, v in self.defs[h] if ver in v)
        return out


class Checker:
    def __init__(self, src, names, vers=VERS):
        self.src, self.names, self.vers, self.found = src, names, vers, []
        self.stmts = list(src.statements())
        self.defs = global_defs(self.stmts)
        roots = ['basic.sbp']
        if 'console' in src.directives:
            roots.append('basic\\dos_console.sbp')
        if src.directives & {'prompt', 'n88basic'}:
            roots.append('basic\\prompt.sbp')
        roots += [s[0] for s in src.sys_includes]
        self.lib = {v: names.closure(v, roots) for v in vers}

    def add(self, rule, file, line, text, vers=None):
        vers = [v for v in vers or self.vers if v in self.vers and not (v == '420' and rule in ONLY_424)]
        if vers:
            self.found.append((file, line, rule, text, tuple(vers)))

    def at(self, rule, t, text, vers=None):
        self.add(rule, t.file, t.line, text, vers)

    def run(self):
        self.check_includes()
        self.check_dups()
        self.check_literals()
        self.check_blocks()
        self.check_names()
        order = {f: i for i, f in enumerate(self.src.show(p) for p in self.src.files)}
        self.found = sorted(set(self.found), key=lambda x: (order.get(x[0], 9999), x[1], x[2], x[3]))
        return self.found

    # ---- ファイルと定義 ----

    def check_includes(self):
        for name, file, line in self.src.sys_includes:
            bad = [v for v in self.vers if v not in self.names.vers.get(name, ())]
            if bad:
                self.add('include', file, line, '#include <%s> のヘッダーは AB4 に無い' % name, bad)
        seen = set()
        for path, file, line in self.src.includes:
            key = os.path.normcase(path)
            if key in seen:
                self.add('include-twice', file, line, '"%s" を 2 度 #include している' % os.path.basename(path))
            seen.add(key)

    def check_dups(self):
        consts = {}
        for d in self.defs:
            if d.kind == 'Const':
                if d.name in consts:
                    first = consts[d.name]
                    self.at('const-dup', d, 'Const "%s" は %s(%d) にもある' % (d.name, first.file, first.line))
                consts.setdefault(d.name, d)
            if d.kind in ('Const', 'Type', 'Declare'):
                bad = [v for v in self.vers if self.lib[v].get(d.name) == d.kind]
                if bad:
                    self.at('header-dup', d, '%s "%s" は AB4 の標準ヘッダーにもある' % (d.kind, d.name), bad)

    def check_literals(self):
        live = {}
        for toks in self.src.lines:
            live.setdefault(toks[0].file, set()).add(toks[0].line)
        for path in self.src.files:
            try:
                raw = read_bytes(path).decode('utf-8')
            except UnicodeDecodeError:
                continue                # Shift_JIS のファイルは AB4 がそのまま読める
            if raw.isascii():
                continue
            file = self.src.show(path)
            for no, line in enumerate(strip_block_comments(raw).split('\n'), 1):
                if not line.isascii() and no in live.get(file, ()):
                    self.literal_line(line, file, no)

    def literal_line(self, line, file, no):
        i = 0
        while i < len(line) and line[i] != "'":
            j = i + 1
            if line[i] == '"':
                j = string_end(line, i)
                if not cp932_closes(line[i + 1:j - 1].encode('utf-8')):
                    self.add('literal', file, no, '%s は Shift_JIS として読むと閉じない' % line[i:j])
            i = j

    # ---- 書き方 ----

    def check_blocks(self):
        blk = Block()
        for k, st in enumerate(self.stmts):
            role = blk.step(st)
            self.check_ops(st)
            self.check_head(st, role)
            self.check_conv_type(st)
            if role == 'virtual' and self.has_body(k):
                self.at('virtual', st[0], '中身のある Virtual "%s"' % proc_head(st).name.text)
            if low(st, 0) == 'dim':
                for name, rest in dim_items(st):
                    self.check_dim(name, rest)

    def check_ops(self, st):
        for i, t in enumerate(st):
            if low(st, i) in ('andalso', 'orelse') and low(st, i - 1) not in ('.', '->'):
                self.at('andalso', t, '演算子 %s' % t.text)
            if low(st, i) == 'def' and low(st, i - 1) not in ('.', '->'):
                self.at('reserved', t, '"%s" は AB4 の予約語' % t.text)
            if t.kind == 'str' and low(st, i - 1) == '(' and low(st, i - 2) == 'strptr' and low(st, i + 1) == ')':
                self.at('strptr', t, 'StrPtr("%s") は AB4 では使えない' % t.text)

    def check_head(self, st, role):
        head = proc_head(st) if role in ('proc', 'virtual') else None
        if head and head.conv:
            self.at('cdecl', head.conv, '手続き "%s" の %s' % (head.name.text, head.conv.text))
        if head and 'override' in head.mods:
            self.at('override', st[0], 'Override "%s"' % head.name.text)

    def check_conv_type(self, st):
        """*Function cdecl(...)。Declare の cdecl は AB4 にもある"""
        for i in range(1, len(st) - 1):
            if low(st, i) in ('function', 'sub') and low(st, i - 1) == '*' and low(st, i + 1) in CALL_CONV:
                self.at('cdecl', st[i + 1], '関数ポインタの型の %s' % st[i + 1].text)

    def has_body(self, k):
        """k 番目の文の Virtual に中身があるか（次の Virtual / End Class より先に End Sub が来るか）"""
        for st in self.stmts[k + 1:]:
            a, b = low(st, 0), low(st, 1)
            if (a == 'end' and b in ('sub', 'function')) or a in ('endsub', 'endfunction'):
                return True
            if (a == 'end' and b == 'class') or proc_head(st) or a in ('public', 'private', 'protected'):
                return False
        return False

    def check_dim(self, name, rest):
        dims = 0
        while low(rest, 0) in OPENERS:
            j = matching(rest, 0)
            dims += len(split_commas(rest[1:j]))
            rest = rest[j + 1:]
        tops = top_level(rest)
        eq = next((i for i in tops if low(rest, i) == '='), None)
        if eq is None:
            return
        as_at = [i for i in tops if low(rest, i) == 'as']
        if as_at and as_at[0] < eq:
            self.at('dim-init', name, 'Dim %s As 型 = 値' % name.text)
        last = low(rest, as_at[-1] + 1) if as_at else ''
        if dims == 0 and (last == 'string' or name.text.endswith('$')):
            self.at('dim-string', name, 'String の変数 "%s" の初期値' % name.text)
        if low(rest, eq + 1) == '[' and depth_of(rest[eq + 1:]) > (dims + 1 if dims else 1):
            self.at('nested-init', name, '"%s" の入れ子の初期値' % name.text)

    # ---- 名前 ----

    def check_names(self):
        known = {d.name for d in self.defs}
        folded = {d.name.lower() for d in self.defs if d.kind == 'Type'}
        members = self.class_members()
        local, blk = set(), Block()
        for k, st in enumerate(self.stmts):
            was = blk.proc
            role = blk.step(st)
            if blk.proc != was:
                local = self.locals_of(k) if blk.proc else set()
                if blk.outer == 'class':
                    local |= members
            for t in uses(st, role):
                if t.text not in known and t.text not in local and t.text.lower() not in folded:
                    self.check_name(t)

    def check_name(self, t):
        if t.text.lower() in WORDS or t.text in EXACT or t.text.lower() in REPORTED:
            return
        bad = [v for v in self.vers if t.text not in self.lib[v]]
        if bad:
            self.at('name', t, '"%s" は AB4 に無い名前' % t.text, bad)

    def class_members(self):
        blk, out = Block(), set()
        for st in self.stmts:
            role = blk.step(st)
            if blk.outer != 'class' or role not in ('member', 'proc', 'virtual'):
                continue
            head = proc_head(st)
            t = head.name if head else st[1] if low(st, 0) in ('public', 'private', 'protected') and len(st) > 1 else st[0]
            out.add(t.text)
        return out

    def locals_of(self, k):
        """k 番目の文で始まる手続きの、仮引数・Dim・戻り値の変数"""
        head = proc_head(self.stmts[k])
        out = {p[0].text for p in head.params} | {head.name.text}
        blk = Block()
        blk.proc = 1
        for st in self.stmts[k + 1:]:
            if low(st, 0) == 'end' and low(st, 1) in ('sub', 'function') or low(st, 0) in ('endsub', 'endfunction'):
                break
            if low(st, 0) in ('dim', 'static'):
                out |= {name.text for name, _ in dim_items(st)}
        return out


def top_level(toks):
    out, depth = [], 0
    for i, t in enumerate(toks):
        depth += (t.kind == 'op') * ((t.text in OPENERS) - (t.text in CLOSERS))
        if depth == 0:
            out.append(i)
    return out


def depth_of(toks):
    depth = best = 0
    for t in toks:
        if t.kind == 'op':
            depth += (t.text == '[') - (t.text == ']')
            best = max(best, depth)
    return best


def type_uses(toks):
    """仮引数や宣言の中の、As の後ろの型の名前"""
    return [toks[j] for i in range(len(toks)) if low(toks, i) == 'as'
            for j in [i + 1 + (low(toks, i + 1) == '*')] if j < len(toks) and toks[j].kind == 'id']


def uses(st, role):
    """文の中で使われている名前。ここで名付けているものと、. / -> の後ろのメンバーは除く"""
    head = proc_head(st) if role in ('proc', 'virtual') else None
    if head:
        return type_uses(st)
    if role in ('type', 'class', 'enum', 'end'):
        return []
    if role == 'declare' or (role == 'member' and low(st, 0) != 'inherits'):
        return type_uses(st)
    skip = set()
    if role == 'const' or role == 'typedef':
        skip.add(1)
    if role == 'const' and low(st, 2) == '(':
        params = {t.text for t in st[3:matching(st, 2)]}
        skip |= {i for i, t in enumerate(st) if t.text in params}
    if role in ('dim', 'code') and low(st, 0) in ('dim', 'static'):
        names = {id(name) for name, _ in dim_items(st)}
        skip |= {i for i, t in enumerate(st) if id(t) in names}
    if low(st, 0) in ('goto', 'gosub') or low(st, 0) == '*':
        skip |= {1, 2}
    for i in range(1, len(st) - 1):         # *Function(a As Long) の仮引数の名前
        if low(st, i) in ('function', 'sub') and low(st, i - 1) == '*':
            k = i + 1 + (low(st, i + 1) in CALL_CONV)
            types = {id(t) for t in type_uses(st[k:matching(st, k) + 1])}
            skip |= {j for j in range(k, matching(st, k)) if id(st[j]) not in types}
    return [t for i, t in enumerate(st)
            if t.kind == 'id' and i not in skip and low(st, i - 1) not in ('.', '->', '#')]


# ---- 対象のファイル ----

def pj_sources(pj):
    text = read_text(pj).replace('\r', '')
    if '#SOURCE\n' not in text:
        raise OSError('%s: #SOURCE が無い' % pj)
    return [s.strip() for s in text.split('#SOURCE\n', 1)[1].split('\n') if s.strip()]


def load(path, root=ROOT):
    """.pj か .abp を読む。戻り値は (Source, .idx の抜けの一覧)"""
    src = Source(root)
    if not path.lower().endswith('.pj'):
        src.read(path)
        return src, []
    base = os.path.dirname(os.path.abspath(path))
    files = [os.path.join(base, s.replace('\\', os.sep)) for s in pj_sources(path)]
    main = main_of(path, files)
    src.read(main)
    lost = []
    if re.search(r'(?im)^\s*#include\s+"[^"]*\.idx"', read_text(main)):
        lost = [f for f in files if os.path.normcase(os.path.abspath(f)) not in src.all_includes
                and os.path.normcase(os.path.abspath(f)) not in src.seen]
    for f in files:
        if os.path.isfile(f) and (f in lost or not src.all_includes):
            src.read(f)                 # .idx の無い .pj は #SOURCE をつないで読む
    src.missing += [(f, src.show(path), 1) for f in files if not os.path.isfile(f)]
    return src, lost


def main_of(pj, files):
    stem = os.path.splitext(os.path.basename(pj))[0].lower()
    for f in files:
        if os.path.splitext(os.path.basename(f))[0].lower() == stem:
            return f
    return files[0]


def check(path, vers=VERS, root=ROOT, names=None):
    """path を調べて [(file, line, rule, text, vers)] を返す"""
    src, lost = load(path, root)
    if src.missing:
        name, file, line = src.missing[0]
        raise FileNotFoundError('%s(%d): "%s" を開けない' % (file, line, name))
    c = Checker(src, names or Names(), vers)
    pj = src.show(path)
    lines = read_text(path).replace('\r', '').split('\n')
    for f in lost:
        no = next((i for i, s in enumerate(lines, 1) if s and os.path.basename(s.replace('\\', os.sep)) == os.path.basename(f)), 1)
        c.add('idx', pj, no, '"%s" が .idx に無い' % os.path.basename(f))
    return c.run()


def show_rules():
    for k, (text, basis) in RULES.items():
        print('%-14s %s\n%-14s   根拠: %s' % (k, text, '', basis))


def ver_text(vers):
    return ' / '.join('AB%s.%s' % (v[0], v[1:]) for v in vers)


def main():
    ap = argparse.ArgumentParser(description='AB4 で使えない書き方を調べる')
    ap.add_argument('target', nargs='*', help='actba64 / rc / projecteditor か、.pj / .abp のパス')
    ap.add_argument('--ab', choices=VERS + ('all',), default='all')
    ap.add_argument('--rules', action='store_true', help='項目と根拠の一覧')
    a = ap.parse_args()
    sys.stdout.reconfigure(errors='replace')
    if a.rules:
        return show_rules()
    vers, names, total = VERS if a.ab == 'all' else (a.ab,), Names(), {}
    for t in a.target or TARGETS:
        path = os.path.join(ROOT, TARGETS[t.lower()].replace('\\', os.sep)) if t.lower() in TARGETS else t
        try:
            total.update(dict.fromkeys(check(path, vers, names=names)))
        except OSError as e:
            print('error: %s' % e)
            return 2
    for file, line, rule, text, bad in total:
        print('%s(%d): %s [%s] (%s)' % (file, line, text, rule, ver_text(bad)))
    print('%d 件（%s）' % (len(total), ver_text(vers)))
    return 1 if total else 0


if __name__ == '__main__':
    sys.exit(main())
