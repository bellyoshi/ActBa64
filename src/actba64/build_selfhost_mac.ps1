# build_selfhost_mac.ps1 - mac の上でのセルフホストの準備（確かめるのは mac の run_selfhost_mac.sh）
#
#   .\build_selfhost_mac.ps1 -Out <フォルダー>           # bin\stage1\actba64.exe（既定）
#   .\build_selfhost_mac.ps1 stage2 -Out <フォルダー>
#
# <Out>\actba64, rc … actba64.pj と ..\rc\rc.pj を -mac で作ったもの（mac で動くコンパイラーと rc）
# <Out>\ref         … 比べる相手。同じコンパイラーが Windows で出す PE と ELF

param(
    [Parameter(Position = 0)]
    [ValidateSet("stage1", "stage2")]
    [string]$Stage = "stage1",
    [string]$Out = (Join-Path $PSScriptRoot "bin\selfhost_mac")
)

$ErrorActionPreference = "Continue"
$Root = $PSScriptRoot
$RcDir = Join-Path $Root "..\rc"
$Compiler = Join-Path $Root "bin\$Stage\actba64.exe"
New-Item -ItemType Directory -Force -Path (Join-Path $Out "ref") | Out-Null
$Out = (Resolve-Path -LiteralPath $Out).Path
$Ref = Join-Path $Out "ref"

function Invoke-Cc([string]$dir, [string[]]$ccArgs) {
    Push-Location $dir
    $log = & $Compiler @ccArgs 2>&1
    $code = $LASTEXITCODE
    Pop-Location
    if ($code -ne 0) {
        Write-Host ("FAIL: {0}: {1}" -f ($ccArgs -join " "), (($log | Select-Object -Last 3) -join " / ")) -ForegroundColor Red
        exit 1
    }
}

Invoke-Cc $Root @("actba64.pj", "-mac", "-o", (Join-Path $Out "actba64"))
Invoke-Cc $RcDir @("rc.pj", "-mac", "-o", (Join-Path $Out "rc"))
Invoke-Cc $Root @("actba64.pj", "-o", (Join-Path $Ref "actba64.exe"))
Invoke-Cc $Root @("actba64.pj", "-linux", "-o", (Join-Path $Ref "actba64.elf"))
foreach ($t in @("t_resource", "t_iconres", "t_bmpres")) {
    Invoke-Cc $Root @("test\$t.abp", "-o", (Join-Path $Ref "$t.exe"))
}
Write-Host "selfhost_mac: OK"
exit 0
