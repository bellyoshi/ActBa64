"""deps.json で届く関数のうち、Print / Input / MessageBox など画面に出すものを含む関数を挙げる
（abdbg は標準出力を ProjectEditor との通信に使うので、パーサが勝手に出すと壊れる）
python deps.py --cut=... の後に python prints.py
"""
import os, re, json, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import probe, deps

d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "deps.json")))
reached = set(d["defs"].keys())
BAD = re.compile(r"^\s*(Print\b|Input\b|.*\bMessageBox[AW]?\s*\(|.*\bDiagPrint)", re.I)
for f in d["order"]:
    path = os.path.normpath(os.path.join(probe.PROBE, f))
    lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
    cur = None
    for i, ln in enumerate(lines, 1):
        s = deps.strip(ln)
        m = re.match(r"\s*(Function|Sub)\s+([A-Za-z_][A-Za-z0-9_]*\$?)", s, re.I)
        if m:
            cur = m.group(2).lower()
            continue
        if re.match(r"\s*End\s+(Function|Sub)\b", s, re.I):
            cur = None
            continue
        if cur in reached and (BAD.match(s) or re.search(r"(:|Then)\s*Print\b", s, re.I)):
            print(f"{os.path.basename(f)}:{i}: {cur}: {s.strip()[:110]}")
