"""ParseWatchExpr から届くコンパイラのファイルを、abdbg.pj と dbgtest.pj の #SOURCE に書く。
  python deps.py --cut=parsecastfnptr,parsefactortrymacro
  python pjlist.py            # 書き換える
  python pjlist.py --check    # 足りない / 余分なファイルがあれば 1 で終わる（書き換えない）
abdbg.pj のうち "' -- parser --" と "' -- end parser --" の間ではなく、
既に並んでいるもの（..\\common\\*, ..\\actba64\\*）を見て、無いものを Ad*.sbp の前に足す。
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import probe

STUBBED = {"ParserCastFnPtr.abp", "ParserFactorMacro.abp"}
HERE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(HERE, "deps.json")))
want = [f for f in d["order"] if os.path.basename(f) not in STUBBED]
check = "--check" in sys.argv
bad = 0

for pj, stub in ((r"..\abdbg\abdbg.pj", "AdParseStub.sbp"), (r"..\dbgtest\dbgtest.pj", r"..\abdbg\AdParseStub.sbp")):
    path = os.path.normpath(os.path.join(HERE, pj))
    txt = open(path, "rb").read().decode("cp932")
    nl = "\r\n" if "\r\n" in txt else "\n"
    head, src = txt.split("#SOURCE" + nl, 1)
    lines = [l.strip() for l in src.split(nl)]
    have = [l for l in lines if l.strip()]
    ours = [l for l in have if l.startswith("..\\actba64\\") or l == stub]
    common = [l for l in have if l.startswith("..\\common\\")]
    need = [f for f in want if f.startswith("..\\actba64\\")]
    needc = [f for f in want if f.startswith("..\\common\\") and f not in common]
    missing = [f for f in need if f not in have] + needc + ([stub] if stub not in have else [])
    extra = [f for f in ours if f not in need and f != stub]
    print(os.path.basename(pj), "missing", missing, "extra", extra)
    if check:
        bad |= bool(missing or extra)
        continue
    rest = [l for l in have if l not in ours]
    # common の後ろ・最初の Ad / ..\abdbg の前に入れる
    i = max([k + 1 for k, l in enumerate(rest) if l.startswith("..\\common\\")] + [0])
    rest[i:i] = needc + need + [stub]
    open(path, "wb").write((head + "#SOURCE" + nl + nl.join(rest) + nl).encode("cp932"))

sys.exit(1 if bad else 0)
