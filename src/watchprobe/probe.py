import os, re, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ACT = os.path.join(ROOT, "actba64")
PROBE = os.path.join(ROOT, "watchprobe")
COMPILER = os.path.join(ACT, r"bin\stage2\actba64.exe")

HEAD = ("' ActiveBasic Project file.\r\n\r\n#VERSION=9\r\n\r\n#MODULETYPE=0\r\n\r\n"
        "#NAME=watchprobe\r\n\r\n#PLATFORM=64\r\n\r\n#USEWINDOW=0\r\n\r\n#OPTION=&H00010000\r\n\r\n"
        "#OUTPUT_RELEASE=.\\watchprobe.exe\r\n\r\n#OUTPUT_DEBUG=.\\watchprobe_debug.exe\r\n\r\n"
        "#RESOURCE=0\r\n\r\n#SOURCE\r\n")


def pj_sources():
    txt = open(os.path.join(ACT, "actba64.pj"), encoding="cp932", errors="replace").read()
    src = txt.split("#SOURCE", 1)[1]
    return [l.strip() for l in src.splitlines() if l.strip()]


def rel(s):
    # actba64.pj から見たパスを watchprobe から見たパスに
    p = os.path.normpath(os.path.join(ACT, s))
    return os.path.relpath(p, PROBE)


def write_pj(files):
    with open(os.path.join(PROBE, "watchprobe.pj"), "w", encoding="cp932", newline="") as f:
        f.write(HEAD)
        f.write("watchprobe.abp\r\n")
        for x in files:
            f.write(x + "\r\n")


def build():
    r = subprocess.run([COMPILER, "watchprobe.pj", "-o", "watchprobe.exe"], cwd=PROBE,
                       capture_output=True)
    out = (r.stdout + r.stderr).decode("cp932", errors="replace")
    return r.returncode, out


def all_files():
    return [rel(s) for s in pj_sources() if s != "actba64.abp"] + [rel("ParserWatch.abp")]


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "all":
        files = all_files()
    else:
        files = [rel(s) for s in sys.argv[2:]]
    write_pj(files)
    code, out = build()
    print("files", len(files), "exit", code)
    print(out[:6000])
