"""mac の上で、フォルダーの中の *.MAC を 1 つずつ動かし、出力・終了コード・書いたファイルを JSON に残す。
使い方: python3 record.py <フォルダー> <出力.json>    送るまでの準備は record.ps1"""
import datetime
import hashlib
import json
import os
import platform
import subprocess
import sys
import tempfile

# キー入力の代わりにパイプで渡すもの
STDIN = {'F_INPUT': b'Taro\n3,4\n'}


def written(top):
    out = {}
    for folder, _, names in os.walk(top):
        for n in names:
            p = os.path.join(folder, n)
            with open(p, 'rb') as f:
                out[os.path.relpath(p, top).replace(os.sep, '/')] = f.read().hex()
    return dict(sorted(out.items()))


def run(path, name):
    with open(path, 'rb') as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    with tempfile.TemporaryDirectory() as cwd:
        start = datetime.datetime.now(datetime.timezone.utc)
        r = subprocess.run([path], cwd=cwd, input=STDIN.get(name, b''), stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, timeout=60)
        # シグナルで落ちたものは exit が負になる
        return {'sha256': sha, 'exit': r.returncode, 'utc': start.isoformat(timespec='seconds'),
                'output': r.stdout.decode('utf-8', 'backslashreplace'), 'files': written(cwd)}


def main():
    folder = os.path.abspath(sys.argv[1])
    with open(os.path.join(folder, 'sources.json'), encoding='utf-8') as f:
        sources = json.load(f)
    apps = {}
    for f in sorted(os.listdir(folder)):
        name, ext = os.path.splitext(f)
        if ext == '.MAC':
            path = os.path.join(folder, f)
            os.chmod(path, 0o755)
            apps[name] = {'source': sources[name], **run(path, name)}
            print(f"--- {f}: exit {apps[name]['exit']}, {len(apps[name]['files'])} files")
            print(apps[name]['output'])
    if not apps:
        raise SystemExit('no apps')
    info = {'system': platform.system(), 'version': platform.mac_ver()[0] or platform.release(), 'machine': platform.machine()}
    with open(sys.argv[2], 'w', encoding='utf-8', newline='\n') as f:
        json.dump({'mac': info, 'apps': apps}, f, ensure_ascii=False, indent=1)
        f.write('\n')


main()
