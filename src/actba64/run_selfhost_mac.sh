#!/bin/bash
# run_selfhost_mac.sh - mac の上でのセルフホスト
#
#   bash run_selfhost_mac.sh build_selfhost_mac.ps1 で作ったフォルダー [arm64]
#   arm64 なら、下の -mac は -mac-arm64
#
# mac で動く actba64 が、次のものをバイト単位で同じに出すことを確かめる:
#   gen2         actba64.pj -mac   … 動かしている actba64 そのもの（不動点）
#   gen3         gen2 で同じことをする（出したファイルが chmod なしで動くことも）
#   rc2          rc.pj -mac        … Windows で作った rc
#   actba64.exe  actba64.pj（PE）  … Windows の同じコンパイラーが出すもの
#   actba64.elf  actba64.pj -linux … 同上
#   t_*.exe      #resource のテスト … 同上（隣の rc を起動する）
# 最後に、mac で訳したプログラムを mac で動かす。
root=$(cd "$(dirname "$0")" && pwd)
bin=$(cd "$1" && pwd)
opt=-mac
[ "${2:-x64}" = arm64 ] && opt=-mac-arm64
out=$(mktemp -d)
sum=${GITHUB_STEP_SUMMARY:-/dev/null}
export LC_ALL=C
pass=0
fail=0

result() {
    if [ "$1" = 0 ]; then
        pass=$((pass + 1))
        echo "[PASS] $2"
    else
        fail=$((fail + 1))
        echo "[FAIL] $2"
        echo "- selfhost $2" >> "$sum"
    fi
}

# same 名前 作業フォルダー コンパイラー 比べる相手 引数...
same() {
    name=$1 dir=$2 cc=$3 ref=$4
    shift 4
    t0=$SECONDS
    (cd "$dir" && perl -e 'alarm 120; exec @ARGV' "$cc" "$@" -o "$out/$name") > "$out/$name.log" 2>&1
    code=$?
    cmp "$out/$name" "$ref" > "$out/$name.cmp" 2>&1
    r=$?
    [ "$code" = 0 ] || r=1
    result $r "$name exit=$code $((SECONDS - t0))s"
    if [ "$r" != 0 ]; then
        tail -5 "$out/$name.log"
        cat "$out/$name.cmp"
    fi
}

echo "macOS $(sw_vers -productVersion) $(uname -m)"
chmod +x "$bin/actba64" "$bin/rc"
cp -R "$root/../Include" "$bin/Include"
same gen2 "$root" "$bin/actba64" "$bin/actba64" actba64.pj $opt
cp -R "$root/../Include" "$out/Include"
same gen3 "$root" "$out/gen2" "$bin/actba64" actba64.pj $opt
same rc2 "$root/../rc" "$bin/actba64" "$bin/rc" rc.pj $opt
same actba64.exe "$root" "$bin/actba64" "$bin/ref/actba64.exe" actba64.pj
same actba64.elf "$root" "$bin/actba64" "$bin/ref/actba64.elf" actba64.pj -linux
for t in t_resource t_iconres t_bmpres; do
    same $t.exe "$root" "$bin/actba64" "$bin/ref/$t.exe" test/$t.abp
done

"$bin/actba64" "$root/test/linux/lx_hello.abp" $opt -o "$out/hello" && "$out/hello" > "$out/hello.txt"
cmp "$out/hello.txt" "$root/test/linux/lx_hello.out.txt"
result $? "hello（mac で訳して mac で動かす）"
echo "Selfhost: $pass passed, $fail failed"
echo "selfhost: $pass passed, $fail failed" >> "$sum"
[ "$fail" = 0 ]
