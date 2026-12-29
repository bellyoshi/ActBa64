#!/bin/bash
# run_gui_mac.sh - -mac の窓のプログラムを mac の画面で動かす
#
#   bash run_gui_mac.sh build_test_mac.ps1 で作ったフォルダー [画像の出し先]
#
# gui/   … 窓を開いて自分で閉じるテスト。出力を test/linux か test/mac の .out.txt と比べる
# shots/ … サンプルを数秒動かして、画面全体を撮る（人が見る。動いたままで落ちていないことだけを確かめる）
root=$(cd "$(dirname "$0")" && pwd)
bin=$(cd "$1" && pwd)
mkdir -p "${2:-gui_shots}"
shots=$(cd "${2:-gui_shots}" && pwd)
sum=${GITHUB_STEP_SUMMARY:-/dev/null}
work=$(mktemp -d)
export LC_ALL=C
unset DISPLAY
pass=0
fail=0

result() {
    if [ -z "$2" ]; then
        pass=$((pass + 1))
        echo "[PASS] $1"
    else
        fail=$((fail + 1))
        echo "[FAIL] $1 $2"
        echo "- gui $1: $2" >> "$sum"
        cat "$work/err"
        [ -f "$work/diff" ] && cat "$work/diff"
    fi
    rm -f "$work/diff"
}

cd "$bin/gui" || exit 2
for exe in *; do
    want="$root/test/linux/$exe.out.txt"
    [ -f "$want" ] || want="$root/test/mac/$exe.out.txt"
    perl -e 'alarm 30; exec @ARGV' "./$exe" > "$work/out" 2> "$work/err" < /dev/null
    code=$?
    why=
    [ "$code" = 0 ] || why="exit=$code"
    diff "$want" "$work/out" > "$work/diff" || why="$why stdout differs"
    result "$exe" "$why"
done

cd "$bin/shots" || exit 2
for exe in *; do
    "./$exe" > "$work/out" 2> "$work/err" < /dev/null &
    pid=$!
    sleep 5
    screencapture -x "$shots/$exe.png"
    why=
    kill -0 $pid 2> /dev/null || why="ended early"
    kill -9 $pid 2> /dev/null
    wait $pid 2> /dev/null
    result "shot $exe" "$why"
done
echo "Gui: $pass passed, $fail failed"
echo "gui: $pass passed, $fail failed" >> "$sum"
[ "$fail" = 0 ]
