# check.ps1 - コミット前は unit、プッシュ前は integration
#
#   .\check.ps1              # unit（src\unittest\rununittest.ps1）
#   .\check.ps1 unit       # + src\dbgtest\rundbgtest.ps1（デバッガーのユニットテスト）
#   .\check.ps1 integration  # src\actba64\run_test2.ps1（既定 stage1・64bit）+ run_test_linux.ps1 + run_selfhost_linux.ps1（WSL）
#   .\check.ps1 ab4          # tools\ab4_check.py（ツール群のソースが AB4 で使えない書き方をしていないか）と
#                            # tools\ab4_slim.py --check（AB4 の行数の上限に収まるか）。unit でも回す
#   .\check.ps1 docs         # check-links.ps1（.md / .mdc の相対リンクと #見出し）

param(
    [Parameter(Position = 0)]
    [ValidateSet("unit", "integration", "docs", "ab4")]
    [string]$Kind = "unit"
)

$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot

if ($Kind -eq "docs") {
    Write-Host "=== check docs ==="
    & (Join-Path $Root "check-links.ps1")
    exit $LASTEXITCODE
}

# AB4 で使えない書き方を調べる
if ($Kind -eq "ab4" -or $Kind -eq "unit") {
    Write-Host "=== check ab4 ==="
    if (Get-Command python -ErrorAction SilentlyContinue) {
        & python (Join-Path $Root "tools\test_ab4_check.py")
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        & python (Join-Path $Root "tools\ab4_check.py")
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        & python (Join-Path $Root "tools\ab4_slim.py") --check
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    } elseif ($Kind -eq "ab4") {
        Write-Host "python not found"
        exit 2
    } else {
        Write-Host "SKIP: python not found"
    }
    if ($Kind -eq "ab4") { exit 0 }
}

if ($Kind -eq "unit") {
    $script = Join-Path $Root "src\unittest\rununittest.ps1"
} else {
    $script = Join-Path $Root "src\actba64\run_test2.ps1"
}

if (-not (Test-Path -LiteralPath $script)) {
    Write-Error "not found: $script"
    exit 2
}

Write-Host "=== check $Kind ==="
& powershell -NoProfile -ExecutionPolicy Bypass -File $script
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
if ($Kind -eq "unit") {
    & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Root "src\dbgtest\rundbgtest.ps1")
    exit $LASTEXITCODE
}

# -linux の出力を WSL で実行（WSL が無ければ SKIP で 0）
$linux = Join-Path $Root "src\actba64\run_test_linux.ps1"
& powershell -NoProfile -ExecutionPolicy Bypass -File $linux
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

# Linux 版の actba64 が自分自身・rc・PE を Windows と同じバイト列で出すか（WSL が無ければ SKIP で 0）
$selfhost = Join-Path $Root "src\actba64\run_selfhost_linux.ps1"
& powershell -NoProfile -ExecutionPolicy Bypass -File $selfhost
exit $LASTEXITCODE
