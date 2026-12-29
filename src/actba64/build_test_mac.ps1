# build_test_mac.ps1 - test\linux\*.abp を -mac でコンパイルする（動かすのは mac の run_test_mac.sh）
#
#   .\build_test_mac.ps1 -Out <フォルダー>           # bin\stage1\actba64.exe（既定）
#   .\build_test_mac.ps1 stage2 -Out <フォルダー>
#
# Linux の .so（libX11 など）を使うテストは作らない。

param(
    [Parameter(Position = 0)]
    [ValidateSet("stage1", "stage2")]
    [string]$Stage = "stage1",
    [string]$Out = (Join-Path $PSScriptRoot "bin\test_mac")
)

$ErrorActionPreference = "Continue"
$Root = $PSScriptRoot
$Compiler = Join-Path $Root "bin\$Stage\actba64.exe"
$Skip = @("lx_dynlib", "lx_so_ret_cb", "lx_forms", "lx_forms_ctl", "lx_n88_x11")
. (Join-Path $Root "run_test_meta.ps1")

New-Item -ItemType Directory -Force -Path $Out | Out-Null
$bad = 0
foreach ($file in (Get-ChildItem -LiteralPath (Join-Path $Root "test\linux") -Filter "*.abp" -File | Sort-Object Name)) {
    if ($Skip -contains $file.BaseName) { continue }
    $meta = Get-Meta $file.FullName
    $ccArgs = @($file.FullName, "-mac") + $meta.Options + @("-o", (Join-Path $Out $file.BaseName))
    $log = & $Compiler @ccArgs 2>&1
    if ($LASTEXITCODE -ne 0) {
        $bad++
        Write-Host ("[FAIL] {0}  {1}" -f $file.Name, (($log | Select-Object -Last 3) -join " / ")) -ForegroundColor Red
    }
}
Write-Host ("-mac: {0} files, {1} failed to compile" -f @(Get-ChildItem -LiteralPath $Out -File).Count, $bad)
if ($bad -gt 0) { exit 1 }
exit 0
