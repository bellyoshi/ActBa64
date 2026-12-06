"""deps.json のファイルだけで watchprobe をビルドし、動かす。足りなければ足りない名前を出す。
python verify.py [追加ファイル(actba64 から見たパス) ...]
"""
import os, sys, json, subprocess, re
sys.path.insert(0, os.path.dirname(__file__))
import probe

d = json.load(open(os.path.join(os.path.dirname(__file__), "deps.json")))
files = list(d["order"])
extra = [probe.rel(x) for x in sys.argv[1:]]
allf = probe.all_files()
want = set(files) | set(extra)
files = [f for f in allf if f in want]
# 切った枝（pjlist.py と同じ）は abdbg の空の版で置き換える
STUBBED = {"ParserCastFnPtr.abp", "ParserFactorMacro.abp"}
if any(os.path.basename(f) in STUBBED for f in files):
    files = [f for f in files if os.path.basename(f) not in STUBBED] + [r"..\abdbg\AdParseStub.sbp"]
probe.write_pj(files)
code, out = probe.build()
print("files", len(files), "exit", code)
print(out[:4000])
exe = os.path.join(probe.PROBE, "watchprobe.exe")
if code == 0:
    r = subprocess.run([exe], capture_output=True)
    print("run:", r.returncode, r.stdout.decode("cp932", "replace").strip())
    print("size", os.path.getsize(exe))
