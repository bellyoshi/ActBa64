"""deps.json の各ファイルについて、最初に届いた関数への経路を出す"""
import os, json, sys
d = json.load(open(os.path.join(os.path.dirname(__file__), "deps.json")))
parent, defs = d["parent"], d["defs"]


def chain(x):
    out = []
    while x is not None and len(out) < 30:
        out.append(x)
        x = parent.get(x)
    return " <- ".join(out)


def depth(x):
    n = 0
    while x is not None and n < 99:
        x = parent.get(x)
        n += 1
    return n


want = [w.lower() for w in sys.argv[1:]]
for f in d["order"]:
    base = os.path.basename(f)
    if want and base.lower().replace(".abp", "") not in want:
        continue
    fns = [k for k, v in defs.items() if v[0] == f and v[1] in ("function", "sub")]
    if not fns:
        fns = [k for k, v in defs.items() if v[0] == f]
    best = min(fns, key=depth)
    print(f"{base}: {chain(best)}")
