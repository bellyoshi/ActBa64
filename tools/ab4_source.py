# -*- coding: utf-8 -*-
"""ActiveBasic のソースを字句に分け、定義された名前を集める（ab4_check.py と gen_ab4_names.py の部品）

コメントと文字列の中は見ない。#ifdef は AB4 と同じに読む（_AB_VER4 だけが定義済みで、
_ACTBA64 / _LINUX / _WIN64 / _DEBUG は未定義）。
"""
import os
import re
from collections import namedtuple

# kind: id / num / str / op。text は綴り（str は中身）。file は表示用のパス
Tok = namedtuple('Tok', 'kind text file line')
Def = namedtuple('Def', 'kind name file line')

AB4_DEFINES = {'_ab_ver4'}

TOKEN = re.compile(r'''
    (?P<num>&[Hh][0-9A-Fa-f]+|&[Oo][0-7]+|\d+\.?\d*(?:[eE][-+]?\d+)?|\.\d+(?:[eE][-+]?\d+)?)
  | (?P<id>[A-Za-z_][A-Za-z0-9_]*\$?)
  | (?P<op>->|<>|><|<=|>=|=>|=<|<<|>>|.)
''', re.X)
DIRECTIVE = re.compile(r'^\s*#\s*(\w+)\s*(.*)$')
COMMENT_START = re.compile(r'"|\'|/\*')
INCLUDE = re.compile(r'(?:"([^"]*)"|<([^>]*)>)')
OPENERS, CLOSERS = ('(', '['), (')', ']')


def read_bytes(path):
    with open(path, 'rb') as f:
        return f.read()


def read_text(path):
    raw = read_bytes(path)
    if raw.startswith(b'\xef\xbb\xbf'):
        raw = raw[3:]
    try:
        return raw.decode('utf-8')
    except UnicodeDecodeError:
        return raw.decode('cp932', 'replace')


def strip_block_comments(text):
    """/* */ を空白にする（改行は残す）。文字列と ' の中の /* は見ない"""
    if '/*' not in text:
        return text
    out, i = [], 0
    while True:
        m = COMMENT_START.search(text, i)
        if not m:
            return ''.join(out) + text[i:]
        k = m.start()
        out.append(text[i:k])
        if m.group() == '/*':
            j = text.find('*/', k + 2)
            i = len(text) if j < 0 else j + 2
            out.append(' ' + '\n' * text.count('\n', k, i))
            continue
        i = string_end(text, k) if m.group() == '"' else text.find('\n', k)
        i = len(text) if i < 0 else i
        out.append(text[k:i])


def string_end(s, i):
    """s[i] の " で始まる文字列の終わりの次の位置。Ex"..." の中の \\" は閉じではない"""
    esc = i >= 2 and s[i - 2:i].lower() == 'ex' and (i == 2 or not (s[i - 3].isalnum() or s[i - 3] == '_'))
    j = i + 1
    while j < len(s) and s[j] != '\n':
        if esc and s[j] == '\\':
            j += 2
            continue
        if s[j] == '"':
            return j + 1
        j += 1
    return min(j, len(s))


def tokenize_line(line, file, no):
    out, i = [], 0
    while i < len(line):
        c = line[i]
        if c.isspace():
            i += 1
        elif c == "'":
            break
        elif c == '"':
            j = string_end(line, i)
            if out and out[-1].kind == 'id' and out[-1].text.lower() == 'ex':
                out.pop()
            out.append(Tok('str', line[i + 1:j - 1], file, no))
            i = j
        else:
            m = TOKEN.match(line, i)
            out.append(Tok(m.lastgroup, m.group(), file, no))
            i = m.end()
    return out


class Source:
    """1 つのプログラム。main から #include をたどり、字句の行の並びにする"""

    def __init__(self, root, include_dir=None, defines=AB4_DEFINES):
        self.root = root                # 表示するパスの基準
        self.include_dir = include_dir  # <...> を開くフォルダー（None なら開かない）
        self.defines = set(defines)
        self.lines = []                 # 字句のリスト（1 行 = 1 要素）
        self.sys_includes = []          # (<...> の中のパス, file, line)
        self.includes = []              # (絶対パス, file, line)  有効な分岐だけ
        self.all_includes = set()       # 無効な分岐の #include も
        self.missing = []               # 開けない "..."
        self.files = []                 # 読んだファイル（絶対パス）
        self.seen = set()
        self.directives = set()

    def show(self, path):
        try:
            path = os.path.relpath(path, self.root)
        except ValueError:
            pass                        # ドライブが違えば絶対パスのまま
        return path.replace('\\', '/')

    def read(self, path):
        path = os.path.abspath(path)
        if os.path.normcase(path) in self.seen:
            return                      # 二重の取り込みは includes を見て調べる
        self.seen.add(os.path.normcase(path))
        self.files.append(path)
        file, live = self.show(path), []
        for no, line in enumerate(strip_block_comments(read_text(path)).split('\n'), 1):
            m = DIRECTIVE.match(line.rstrip('\r'))
            if m:
                self.directive(m.group(1).lower(), m.group(2), path, file, no, live)
            elif all(live):
                toks = tokenize_line(line.rstrip('\r'), file, no)
                if toks:
                    self.lines.append(toks)

    def directive(self, word, rest, path, file, no, live):
        name = (re.match(r'\w+', rest) or [''])[0].lower()
        if word in ('ifdef', 'ifndef'):
            live.append((name in self.defines) == (word == 'ifdef'))
        elif word == 'else' and live:
            live[-1] = not live[-1]
        elif word == 'endif' and live:
            live.pop()
        elif word == 'include':
            self.include(rest, path, file, no, all(live))
        elif all(live):
            self.directives.add(word)
            if word == 'define':
                self.defines.add(name)

    def include(self, rest, path, file, no, live):
        m = INCLUDE.match(rest)
        if not m:
            return
        if m.group(1) is None:
            if live:
                self.sys_includes.append((m.group(2).replace('/', '\\').lower(), file, no))
                self.open_sys(m.group(2))
            return
        p = os.path.abspath(os.path.join(os.path.dirname(path), m.group(1).replace('\\', os.sep)))
        self.all_includes.add(os.path.normcase(p))
        if not live:
            return
        self.includes.append((p, file, no))
        if os.path.isfile(p):
            self.read(p)
        else:
            self.missing.append((m.group(1), file, no))

    def open_sys(self, name):
        if self.include_dir:
            p = os.path.join(self.include_dir, name.replace('\\', os.sep))
            if os.path.isfile(p):
                self.read(p)

    def statements(self):
        """文ごとの字句のリスト。行末の _ と、括弧の中の改行は続きとして読む。
        : と、単行 If の Then / Else の後ろで分ける"""
        cur, depth = [], 0
        for toks in self.lines:
            cont = toks[-1].kind == 'id' and toks[-1].text == '_'
            for t in toks[:-1] if cont else toks:
                if t.kind == 'op' and t.text in OPENERS:
                    depth += 1
                elif t.kind == 'op' and t.text in CLOSERS:
                    depth = max(0, depth - 1)
                if t.kind == 'op' and t.text == ':' and depth == 0:
                    if cur:
                        yield cur
                    cur = []
                    continue
                cur.append(t)
                if t.kind == 'id' and t.text.lower() in ('then', 'else') and depth == 0:
                    yield cur
                    cur = []
            if cont or (depth > 0 and toks[-1].text in OPENERS + (',',)):
                continue
            if depth > 0 and cur and cur[-1].text not in CLOSERS:
                continue                # 最後のパラメータの行。次の行に閉じ括弧がある
            depth = 0
            if cur:
                yield cur
            cur = []
        if cur:
            yield cur


def low(toks, i):
    """i 番目の字句の小文字の綴り。無ければ ''（文字列の中身は返さない）"""
    return toks[i].text.lower() if 0 <= i < len(toks) and toks[i].kind != 'str' else ''


def matching(toks, i):
    """toks[i] の ( か [ に対応する閉じ括弧の位置"""
    depth = 0
    for j in range(i, len(toks)):
        if toks[j].kind == 'op' and toks[j].text in OPENERS:
            depth += 1
        elif toks[j].kind == 'op' and toks[j].text in CLOSERS:
            depth -= 1
            if depth == 0:
                return j
    return len(toks) - 1


def split_commas(toks):
    """括弧の外の , で分ける"""
    parts, cur, depth = [], [], 0
    for t in toks:
        if t.kind == 'op' and t.text in OPENERS:
            depth += 1
        elif t.kind == 'op' and t.text in CLOSERS:
            depth -= 1
        if t.kind == 'op' and t.text == ',' and depth == 0:
            parts.append(cur)
            cur = []
        else:
            cur.append(t)
    return [p for p in parts + [cur] if p]


PROC_MODS = ('private', 'public', 'protected', 'static', 'virtual', 'override')
CALL_CONV = ('cdecl', 'stdcall')

# 手続きの見出し。name は字句（~ のときは後ろの名前）、params は [(名前の字句, 仮引数の字句)]
Head = namedtuple('Head', 'mods word conv name params rest')


def proc_head(st):
    """文 st が手続きの見出しなら Head、そうでなければ None"""
    i, mods = 0, []
    while low(st, i) in PROC_MODS:
        mods.append(low(st, i))
        i += 1
    if low(st, i) not in ('function', 'sub') or i + 1 >= len(st):
        return None
    word, i, conv = low(st, i), i + 1, None
    if low(st, i) == 'export':
        i += 1
    if low(st, i) == '~':
        i += 1
    if i >= len(st) or st[i].kind != 'id':
        return None
    name, i = st[i], i + 1
    if low(st, i) in CALL_CONV:
        conv, i = st[i], i + 1
    params, i = param_lists(st, i)
    return Head(mods, word, conv, name, params, st[i:])


def param_lists(st, i):
    params = []
    while low(st, i) == '(':
        j = matching(st, i)
        for p in split_commas(st[i + 1:j]):
            k = 1 if low(p, 0) in ('byval', 'byref') else 0
            if k < len(p) and p[k].kind == 'id':
                params.append((p[k], p[k + 1:]))
        i = j + 1
    return params, i


def dim_items(st):
    """Dim 文の [(名前の字句, 名前の後ろの字句)]"""
    body = st[1:]
    if low(body, 0) == 'shared':
        body = body[1:]
    return [(p[0], p[1:]) for p in split_commas(body) if p[0].kind == 'id']


class Block:
    """文をたどるときの今の場所（Type / Class / Enum の中か、手続きの中か）"""

    def __init__(self):
        self.outer = None      # 'type' / 'class' / 'enum'
        self.proc = 0          # 手続きの通し番号。外なら 0
        self.count = 0

    def step(self, st):
        """文 st を読み、その文の役割を返す"""
        a, b = low(st, 0), low(st, 1)
        if a == 'end' and b in ('type', 'class', 'enum'):
            self.outer = None
            return 'end'
        if (a == 'end' and b in ('function', 'sub')) or (a in ('endfunction', 'endsub') and len(st) == 1):
            self.proc = 0
            return 'end'
        if self.outer is None and self.proc == 0 and a in ('type', 'class', 'enum') and len(st) > 1:
            self.outer = a
            return a
        if self.outer in ('type', 'enum'):
            return 'member'
        return self.step_code(st, a)

    def step_code(self, st, a):
        if self.proc == 0:
            head = proc_head(st)
            if head and 'virtual' in head.mods and self.outer == 'class':
                return 'virtual'       # 本体があるかは次の End Sub まで分からない（AB4 では宣言だけ）
            if head:
                self.count += 1
                self.proc = self.count
                return 'proc'
        if a in ('declare', 'const', 'typedef', 'dim'):
            return a
        if self.outer == 'class' and self.proc == 0:
            return 'member'
        return 'code'


KINDS = {'type': 'Type', 'class': 'Type', 'enum': 'Type', 'const': 'Const', 'typedef': 'TypeDef'}


def global_defs(stmts):
    """最上位で定義された名前。手続きの中のものと、Type / Class のメンバーは入れない"""
    blk, out = Block(), []

    def add(kind, t):
        out.append(Def(kind, t.text, t.file, t.line))
    for st in stmts:
        role = blk.step(st)
        if role in KINDS and len(st) > 1:
            add(KINDS[role], st[1])
        elif role == 'member' and blk.outer == 'enum' and st[0].kind == 'id':
            add('Const', st[0])
        elif role == 'proc' and blk.outer is None:
            add('Func', proc_head(st).name)
        elif role == 'declare' and len(st) > 2:
            add('Declare', st[2])
        elif role == 'dim' and blk.proc == 0:
            for name, _ in dim_items(st):
                add('Dim', name)
    return out
