#!/bin/bash
# run_test_mac.sh - -mac で作った test/linux/*.abp を mac で動かし、期待と比べる
#
#   bash run_test_mac.sh 実行ファイルのフォルダー [arm64]
#
# arm64 は -mac-arm64 で作ったもの。動かす前に、全部の署名を codesign で確かめる
#（CI の mac は SIP が無効で、署名が壊れていても動いてしまうため）
#
# フォルダーの os/ は出力と終了コード、common/ は終了コード（256 で割った余り）を見る。
# 最後に N88 のキー入力を端末（pty）の中で確かめる（run_pty.py）。
# 実行ファイルは Windows で作っておく（build_test_mac.ps1）。コンパイラーはまだ mac で動かさない。
# メタと期待する出力は run_test_linux.ps1 と同じ（Expect / Args / Stdin / Env、.out.txt / .stderr.txt）。
# 窓を開くものは run_gui_mac.sh。ここでは DISPLAY を空にして、N88 を端末で動かす。
root=$(cd "$(dirname "$0")" && pwd)
bin=$(cd "$1" && pwd)
arch=${2:-x64}
sum=${GITHUB_STEP_SUMMARY:-/dev/null}
work=$(mktemp -d)
pass=0
fail=0

# UTF-8 の途中を不正な文字とみなさないように
export LC_ALL=C
export DISPLAY=

meta() { tr -d '\r' < "$2" | sed -n "s/^' $1: *//p"; }

echo "macOS $(sw_vers -productVersion) $(uname -m)"
printf '### -mac %s: macOS %s %s\n\n' "$arch" "$(sw_vers -productVersion)" "$(uname -m)" >> "$sum"
# ---- 署名 ----
if [ "$arch" = arm64 ]; then
    n=0
    for f in "$bin"/os/* "$bin"/common/* "$bin"/gui/* "$bin"/shots/*; do
        case $f in *.in|*/list) continue;; esac
        n=$((n + 1))
        codesign --verify --strict "$f" 2>> "$work/sign" || fail=$((fail + 1))
        [ "$(lipo -archs "$f")" = arm64 ] || { fail=$((fail + 1)); echo "$f: not arm64" >> "$work/sign"; }
    done
    echo "codesign: $n files, $fail bad"
    head -20 "$work/sign"
    echo "codesign: $n files, $fail bad" >> "$sum"
fi

cd "$bin/os" || exit 2
for exe in *; do
    tests="$root/test/linux"
    [ -f "$tests/$exe.abp" ] || tests="$root/test/mac"
    src="$tests/$exe.abp"
    [ -f "$src" ] || continue
    expect=$(meta Expect "$src")
    envs=$(meta Env "$src" | tr '\n' ' ')
    meta Stdin "$src" > "$work/in"
    # Args は引用符を含むので、sh のファイルに書いて読ませる
    echo "${envs}perl -e 'alarm 10; exec @ARGV' ./$exe $(meta Args "$src")" > "$work/run"
    sh "$work/run" < "$work/in" > "$work/out" 2> "$work/err"
    code=$?
    # mac の /tmp は /private/tmp の別名
    grep -q '^/private/tmp/' "$work/out" && sed -i '' 's#^/private/tmp/#/tmp/#' "$work/out"
    why=
    [ "$code" = "${expect:-0}" ] || why="exit=$code expect=${expect:-0}"
    if [ -z "$why" ] && [ -f "$tests/$exe.out.txt" ]; then
        cmp -s "$work/out" "$tests/$exe.out.txt" || why="stdout differs"
    fi
    if [ -z "$why" ] && [ -f "$tests/$exe.stderr.txt" ]; then
        cmp -s "$work/err" "$tests/$exe.stderr.txt" || why="stderr differs"
    fi
    if [ -z "$why" ]; then
        pass=$((pass + 1))
        echo "[PASS] $exe"
    else
        fail=$((fail + 1))
        echo "[FAIL] $exe $why"
        echo "- $exe: $why" >> "$sum"
        echo "  stdout:"; head -c 1500 "$work/out"
        echo "  stderr:"; head -c 1500 "$work/err"
    fi
done
if python3 "$root/run_pty.py" ./lx_n88_input; then
    pass=$((pass + 1))
else
    fail=$((fail + 1))
    echo "- pty" >> "$sum"
fi

# ---- 共通のテスト ----
one() {
    perl -e 'alarm 20; exec @ARGV' "./$1" < "$1.in" > "$work/$1.o" 2> "$work/$1.e"
    c=$?
    if [ "$c" = $(($2 & 255)) ]; then
        echo "[PASS] $1"
    else
        echo "[FAIL] $1 exit=$c expect=$(($2 & 255)) $(head -c 300 "$work/$1.e" | tr '\n' ' ')"
    fi
}
export -f one
export work
cd "$bin/common" || exit 2
mkdir -p bin/test_out
xargs -P 4 -n 2 bash -c 'one "$0" "$1"' < list > "$work/common" 2> /dev/null
grep -v '^\[PASS\]' "$work/common"
grep '^\[FAIL\]' "$work/common" | sed 's/^\[FAIL\]/-/' >> "$sum"
p=$(grep -c '^\[PASS\]' "$work/common")
n=$(wc -l < list | tr -d ' ')
echo "common: $p of $n passed"
pass=$((pass + p))
fail=$((fail + n - p))

echo "Summary: $pass passed, $fail failed"
echo "$pass passed, $fail failed" >> "$sum"
[ "$fail" = 0 ] && [ "$pass" -gt 0 ]
