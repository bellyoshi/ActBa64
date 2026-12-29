# build_test_mac.ps1 - テストを -mac でコンパイルする（動かすのは mac の run_test_mac.sh）。PowerShell 7 用
#
#   .\build_test_mac.ps1 -Out <フォルダー>           # bin\stage1\actba64.exe（既定）
#   .\build_test_mac.ps1 stage2 -Out <フォルダー>
#   .\build_test_mac.ps1 -Arch arm64 -Out <フォルダー>   # -mac-arm64
#
# <Out>\os      … test\linux\*.abp と test\mac\*.abp。1 本でもコンパイルできなければ終了コード 1
# <Out>\gui     … そのうち窓を開くもの。<Out>\shots … 画面を撮るサンプル（run_gui_mac.sh が動かす）
# <Out>\common  … 共通のテスト test\*.abp。次のものは作らない:
#                  窓を使う / コンパイルの失敗を確かめる / Prebuild が要る / .pj の一部 / -sjis / -stack / -debug（.abdbg は Windows だけ）、
#                  Windows だけの API を呼ぶ（"has no macOS version" の警告が出る）
#                  標準入力は <base>.in、期待する終了コードは common\list（名前 コード）
# コンパイルできなかった共通のテストは $CommonSkip にあるものだけ許す。

param(
    [Parameter(Position = 0)]
    [ValidateSet("stage1", "stage2")]
    [string]$Stage = "stage1",
    [string]$Out = (Join-Path $PSScriptRoot "bin\test_mac"),
    [ValidateSet("x64", "arm64")]
    [string]$Arch = "x64",
    [int]$Jobs = 4
)

$ErrorActionPreference = "Continue"
$MacOpt = if ($Arch -eq "arm64") { "-mac-arm64" } else { "-mac" }
$Root = $PSScriptRoot
$Compiler = Join-Path $Root "bin\$Stage\actba64.exe"
# glibc の rand の値を見る（mac 版は mc_dylib）
$OsSkip = @("lx_dynlib")
# 窓を開くもの。<Out>\gui へ
$GuiTests = @("lx_forms", "lx_forms_ctl", "lx_n88_x11", "mc_event")
# 画面を撮るサンプル。<Out>\shots へ
$Shots = @{ forms = "samples\forms\project1.abp"; n88_shapes = "samples\n88_shapes.abp"; badon = "samples\badon\badon.abp"; forms_ctl = "test\mac\shots\forms_ctl.abp"; n88_text = "test\mac\shots\n88_text.abp" }
# Windows 版の N88 / Forms の中の名前を使う
$CommonSkip = @("t_forms_openfile", "t_n88_input_ask", "t_n88_input_q", "t_n88_input_utf16", "t_n88_key_input")
. (Join-Path $Root "run_test_meta.ps1")

$osDir = Join-Path $Out "os"
$cmDir = Join-Path $Out "common"
$guiDir = Join-Path $Out "gui"
$shotDir = Join-Path $Out "shots"
foreach ($d in @($osDir, $cmDir, $guiDir, $shotDir)) {
    if (Test-Path -LiteralPath $d) { Remove-Item -LiteralPath $d -Recurse -Force }
    New-Item -ItemType Directory -Force -Path $d | Out-Null
}

# .pj の #SOURCE にあるファイル名
function Get-PjOwned {
    foreach ($pj in (Get-ChildItem -LiteralPath (Join-Path $Root "test") -Filter "*.pj" -File)) {
        $in = $false
        foreach ($line in (Get-Content -LiteralPath $pj.FullName)) {
            $t = $line.Trim()
            if ($t -match '^#SOURCE\s*$') { $in = $true } elseif ($t -match '^#') { $in = $false } elseif ($in -and $t) { $t }
        }
    }
}

function Test-Common($meta, [string]$name) {
    return $meta.Target -and $meta.Gui -ne 1 -and -not $meta.CompileFail -and -not $meta.Prebuild -and
        ($meta.Options -notcontains "-sjis") -and ($meta.Options -notcontains "-debug") -and -not ($meta.Options -match "^-stack") -and ($owned -notcontains $name)
}

$owned = @(Get-PjOwned)
$work = @()
foreach ($dir in @("test\linux", "test\mac")) {
    foreach ($f in (Get-ChildItem -LiteralPath (Join-Path $Root $dir) -Filter "*.abp" -File)) {
        if ($OsSkip -contains $f.BaseName) { continue }
        $to = if ($GuiTests -contains $f.BaseName) { $guiDir } else { $osDir }
        $work += @{ Src = $f.FullName; Base = $f.BaseName; Dir = $to; Common = $false; Meta = (Get-Meta $f.FullName) }
    }
}
foreach ($f in (Get-ChildItem -LiteralPath (Join-Path $Root "test") -Filter "*.abp" -File)) {
    $m = Get-Meta $f.FullName
    if (Test-Common $m $f.Name) { $work += @{ Src = $f.FullName; Base = $f.BaseName; Dir = $cmDir; Common = $true; Meta = $m } }
}

foreach ($k in $Shots.Keys) {
    $src = Join-Path $Root $Shots[$k]
    $work += @{ Src = $src; Base = $k; Dir = $shotDir; Common = $false; Meta = (Get-Meta $src) }
}

$results = $work | ForEach-Object -ThrottleLimit $Jobs -Parallel {
    $w = $_
    $exe = Join-Path $w.Dir $w.Base
    $ccArgs = @($w.Src, $using:MacOpt) + $w.Meta.Options + @("-o", $exe)
    $log = & $using:Compiler @ccArgs 2>&1
    $state = "ok"
    if ($LASTEXITCODE -ne 0) { $state = "fail" }
    elseif ($w.Common -and ("$log" -match 'has no macOS version')) { $state = "winonly"; Remove-Item -LiteralPath $exe }
    [pscustomobject]@{ Base = $w.Base; Common = $w.Common; State = $state; Meta = $w.Meta; Log = (($log | Select-Object -Last 3) -join " / ") }
}

$bad = 0
$list = ""
$utf8 = New-Object System.Text.UTF8Encoding $false
foreach ($r in ($results | Sort-Object Base)) {
    if ($r.State -eq "fail" -and -not ($r.Common -and $CommonSkip -contains $r.Base)) {
        $bad++
        Write-Host ("[FAIL] {0}  {1}" -f $r.Base, $r.Log) -ForegroundColor Red
    }
    if ($r.Common -and $r.State -eq "ok") {
        $list += "{0} {1}`n" -f $r.Base, $r.Meta.Expect
        $text = -join ($r.Meta.Stdin | ForEach-Object { $_ + "`n" })
        [System.IO.File]::WriteAllText((Join-Path $cmDir "$($r.Base).in"), $text, $utf8)
    }
}
[System.IO.File]::WriteAllText((Join-Path $cmDir "list"), $list, $utf8)
Write-Host ("$MacOpt`: os {0}, common {1}, windows only {2}, failed to compile {3}" -f
    @($results | Where-Object { -not $_.Common -and $_.State -eq "ok" }).Count,
    @($results | Where-Object { $_.Common -and $_.State -eq "ok" }).Count,
    @($results | Where-Object { $_.State -eq "winonly" }).Count, $bad)
if ($bad -gt 0) { exit 1 }
exit 0
