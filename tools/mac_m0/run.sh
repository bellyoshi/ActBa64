#!/bin/bash
# M0: 作った Mach-O を mac で動かし、出力と終了コードを表にする。
#   bash tools/mac_m0/run.sh フォルダー 必ず動くべき物の名前
# 必ず動くべき物が動かなければ 1 で終わる。ほかは結果を記録するだけ。
dir=$1
must=$2
sum=${GITHUB_STEP_SUMMARY:-/dev/null}
arch=$(uname -m)
bad=0

echo "macOS $(sw_vers -productVersion) $arch"
# 署名の検査が緩められた mac では「署名なしでも動く」が当てにならない
csrutil status
echo "boot-args: $(nvram boot-args 2>&1)"
spctl --status 2>&1
printf '### macOS %s %s\n\n| 物 | 出力 | 終了コード |\n|---|---|---|\n' \
    "$(sw_vers -productVersion)" "$arch" >> "$sum"

for f in "$dir"/*; do
    name=$(basename "$f")
    if [ "$arch" = x86_64 ] && [ "${name#arm64}" != "$name" ]; then continue; fi
    # 止まったままになったら 20 秒で切る（SIGALRM = 142）
    out=$(perl -e 'alarm 20; exec @ARGV or (print("exec: $!"), exit 126)' "$f" 2>&1)
    code=$?
    out=${out//$'\n'/ }
    verdict=ng
    if [ "$code" = 42 ] && [ "$out" = "Hello from $name" ]; then verdict=ok; fi
    echo "RESULT $verdict $name exit=$code out=[$out]"
    echo "| $name | $out | $code ($verdict) |" >> "$sum"
    if [ "$name" = "$must" ] && [ "$verdict" = ng ]; then bad=1; fi
done

echo "--- codesign"
codesign -dvv "$dir/arm64" 2>&1
codesign --verify --strict -v "$dir/arm64" 2>&1
codesign --verify --strict -v "$dir/arm64-badsign" 2>&1
if [ "$bad" = 1 ]; then
    echo "--- otool $must"
    otool -hlv "$dir/$must"
    sleep 5
    find ~/Library/Logs/DiagnosticReports /Library/Logs/DiagnosticReports \
        -name '*.ips' -exec head -c 6000 {} \; 2>/dev/null
fi
exit $bad
