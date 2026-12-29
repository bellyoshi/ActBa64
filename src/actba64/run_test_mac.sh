#!/bin/bash
# run_test_mac.sh - -mac で作った test/linux/*.abp を mac で動かし、期待と比べる
#
#   bash run_test_mac.sh 実行ファイルのフォルダー
#
# 実行ファイルは Windows で作っておく（build_test_mac.ps1）。コンパイラーはまだ mac で動かさない。
# メタと期待する出力は run_test_linux.ps1 と同じ（Expect / Args / Stdin / Env、.out.txt / .stderr.txt）。
# Linux の .so を使うテストは対象外（build_test_mac.ps1 が作らない）。
root=$(cd "$(dirname "$0")" && pwd)
bin=$(cd "$1" && pwd)
tests="$root/test/linux"
sum=${GITHUB_STEP_SUMMARY:-/dev/null}
work=$(mktemp -d)
pass=0
fail=0

# UTF-8 の途中を不正な文字とみなさないように
export LC_ALL=C

meta() { tr -d '\r' < "$2" | sed -n "s/^' $1: *//p"; }

echo "macOS $(sw_vers -productVersion) $(uname -m)"
printf '### -mac: macOS %s %s\n\n' "$(sw_vers -productVersion)" "$(uname -m)" >> "$sum"
cd "$bin" || exit 2
for exe in *; do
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
echo "Summary: $pass passed, $fail failed"
echo "$pass passed, $fail failed" >> "$sum"
[ "$fail" = 0 ] && [ "$pass" -gt 0 ]
