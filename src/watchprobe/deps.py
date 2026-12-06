"""ParseWatchExpr から届く関数・型・定数・大域変数を調べる（名前の出現だけを見るおおまかな解析）。
使い方: python deps.py [根の名前 ...]
"""
import os, re, sys, collections, json
sys.path.insert(0, os.path.dirname(__file__))
import probe

ID = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\$?")


def strip(line):
    # 文字列とコメントを消す
    out, i, n = [], 0, len(line)
    while i < n:
        c = line[i]
        if c == '"':
            j = line.find('"', i + 1)
            i = n if j < 0 else j + 1
            out.append(' ')
            continue
        if c == "'":
            break
        out.append(c)
        i += 1
    s = "".join(out)
    m = re.match(r"\s*Rem\b", s, re.I)
    return "" if m else s


KW = set("""if then else elseif end function sub dim as long byte word dword integer int64 qword double single
string while wend for to next step do loop until exit return byval byref and or not xor mod const type
select case print goto gosub null with new delete ptr voidptr lpstr static is""".split())


def parse(files):
    defs = {}            # name -> (file, kind)
    uses = collections.defaultdict(set)  # name -> names used
    tops = []            # (file, line) top-level code
    for f in files:
        path = os.path.normpath(os.path.join(probe.PROBE, f))
        try:
            lines = open(path, encoding="cp932", errors="replace").read().splitlines()
        except FileNotFoundError:
            continue
        cur = None
        curType = None
        for ln in lines:
            s = strip(ln).strip()
            if not s:
                continue
            low = s.lower()
            m = re.match(r"(function|sub)\s+([A-Za-z_][A-Za-z0-9_]*\$?)", low)
            if m and cur is None:
                cur = m.group(2)
                defs.setdefault(cur, (f, m.group(1)))
                uses[cur] |= {t.lower() for t in ID.findall(s[m.end():])}
                continue
            if re.match(r"end\s+(function|sub)\b", low):
                cur = None
                continue
            if cur is not None:
                uses[cur] |= {t.lower() for t in ID.findall(s)}
                continue
            m = re.match(r"type\s+([A-Za-z_][A-Za-z0-9_]*)\s*$", low)
            if m:
                curType = m.group(1)
                defs.setdefault(curType, (f, "type"))
                continue
            if low.startswith("end type"):
                curType = None
                continue
            if curType is not None:
                uses[curType] |= {t.lower() for t in ID.findall(s)}
                continue
            m = re.match(r"typedef\s+([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)", low)
            if m:
                defs.setdefault(m.group(1), (f, "typedef"))
                uses[m.group(1)] |= set(ID.findall(m.group(2)))
                continue
            m = re.match(r"const\s+([A-Za-z_][A-Za-z0-9_]*\$?)(.*)", low)
            if m:
                defs.setdefault(m.group(1), (f, "const"))
                uses[m.group(1)] |= set(ID.findall(m.group(2)))
                continue
            m = re.match(r"dim\s+(.*)", low)
            if m:
                body = m.group(1)
                # Dim a As X, b(N) As Y
                for part in re.split(r",(?![^(]*\))", body):
                    mm = re.match(r"\s*([A-Za-z_][A-Za-z0-9_]*\$?)(.*)", part)
                    if mm:
                        defs.setdefault(mm.group(1), (f, "dim"))
                        uses[mm.group(1)] |= set(ID.findall(mm.group(2)))
                continue
            if low.startswith("#"):
                continue
            tops.append((f, s))
    return defs, uses, tops


def reach(defs, uses, roots):
    seen, parent, todo = set(), {}, list(roots)
    for r in roots:
        parent[r] = None
    while todo:
        x = todo.pop()
        if x in seen or x not in defs:
            continue
        seen.add(x)
        for u in uses.get(x, ()):
            if u in defs and u not in seen and u not in KW:
                parent.setdefault(u, x)
                todo.append(u)
    return seen, parent


def chain(parent, x):
    out = []
    while x is not None:
        out.append(x)
        x = parent.get(x)
    return " <- ".join(out)


if __name__ == "__main__":
    files = probe.all_files()
    defs, uses, tops = parse(files)
    args = sys.argv[1:]
    fileClosure = "--files" in args
    args = [a for a in args if a != "--files"]
    # --cut=a,b : その関数をスタブにした（中身を呼ばない）ことにする
    for a in [a for a in args if a.startswith("--cut=")]:
        for c in a[6:].lower().split(","):
            uses[c] = set()
    args = [a for a in args if not a.startswith("--cut=")]
    roots = [r.lower() for r in (args or ["ParseWatchExpr", "AstCreate"])]
    seen, parent = reach(defs, uses, roots)
    while fileClosure:
        fs = {defs[x][0] for x in seen}
        more = [k for k, v in defs.items() if v[0] in fs and k not in seen]
        if not more:
            break
        for k in more:
            parent.setdefault(k, "(same file)")
        s2, p2 = reach(defs, uses, list(seen) + more)
        for k, v in p2.items():
            parent.setdefault(k, v)
        seen = s2
    byfile = collections.defaultdict(lambda: collections.Counter())
    for x in seen:
        f, k = defs[x]
        byfile[f][k] += 1
    totalFn = sum(1 for x in defs.values() if x[1] in ("function", "sub"))
    reachFn = sum(1 for x in seen if defs[x][1] in ("function", "sub"))
    print("functions reached", reachFn, "of", totalFn, "; files", len(byfile), "of", len(files))
    order = [f for f in files if f in byfile]
    for f in order:
        c = byfile[f]
        allFn = sum(1 for x in defs.values() if x[0] == f and x[1] in ("function", "sub"))
        print(f"{os.path.basename(f):28s} fn {c['function'] + c['sub']:3d}/{allFn:3d}  const {c['const']:3d} dim {c['dim']:3d} type {c['type'] + c['typedef']:2d}")
    print("top-level code lines (outside functions):", len(tops))
    for f, s in tops[:20]:
        print("  ", os.path.basename(f), s[:80])
    json.dump({"order": order, "parent": parent, "defs": {k: v for k, v in defs.items() if k in seen}},
              open(os.path.join(os.path.dirname(__file__), "deps.json"), "w"))
