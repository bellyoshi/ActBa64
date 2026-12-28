# build.ps1 - actba64 ブートストラップ
#
#   stage0: ActiveBasic 4.20 で actba64.pj をビルドした 32bit ホスト
#           （bin\stage0\actba64.exe。#PLATFORM=32 は AB4.20 用で、出力ターゲットではない）
#   stage0 -> stage1: stage0 の actba64 で 64bit actba64.exe をビルド（-actba32 なし）
#   stage1 -> stage2: 自己コンパイル
#   stage1 vs stage2: バイナリ一致（自己ホスト固定点）
#
# 使い方:
#   .\build.ps1
#   .\build.ps1 -SkipCopy       # Include を stage0/1/2 へコピーしない
#   .\build.ps1 -Stage1Only
#   .\build.ps1 -SkipStage1
#   .\build.ps1 -SkipCompare

param(
    [switch]$SkipCopy,
    [switch]$Stage1Only,
    [switch]$SkipStage1,
    [switch]$SkipCompare
)

$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
Set-Location $Root

$IncludeSrc = Join-Path $Root "..\Include"
$Stage0 = Join-Path $Root "bin\stage0"
$Pj = "actba64.pj"
$ExeName = "actba64.exe"
$IncludeStages = @("stage0", "stage1", "stage2")

function Get-StageDir([string]$stage) {
    return Join-Path $Root "bin\$stage"
}

function Ensure-Dir([string]$dir) {
    if (-not (Test-Path -LiteralPath $dir)) {
        New-Item -ItemType Directory -Path $dir | Out-Null
    }
}

# 正本 src\Include を各 stage の exe 隣へ置く（検索の最優先パス）
function Copy-IncludeToStages {
    if (-not (Test-Path -LiteralPath $IncludeSrc)) {
        Write-Error "Include not found: $IncludeSrc"
        exit 2
    }
    $src = (Resolve-Path -LiteralPath $IncludeSrc).Path
    foreach ($stage in $IncludeStages) {
        $stageDir = Get-StageDir $stage
        Ensure-Dir $stageDir
        $incDst = Join-Path $stageDir "Include"
        if (Test-Path -LiteralPath $incDst) {
            Remove-Item -LiteralPath $incDst -Recurse -Force
        }
        Write-Host "=== copy Include -> bin\$stage\Include ==="
        Copy-Item -LiteralPath $src -Destination $incDst -Recurse
        # -js が出力の先頭に入れる実行時ライブラリー（actba64.exe の隣に置く）
        Copy-Item -LiteralPath (Join-Path $Root "actba64_jsrt.js") -Destination (Join-Path $stageDir "actba64_jsrt.js") -Force
    }
}

function Test-Actba64Driver([string]$path) {
    if (-not (Test-Path -LiteralPath $path)) {
        return $false
    }
    $len = (Get-Item -LiteralPath $path).Length
    if ($len -lt 80000) {
        Write-Host ("note: $path is ${len} bytes (too small for a compiler)")
        return $false
    }
    return $true
}

# PE32+ で SizeOfImage が末尾セクションを覆うか（AB4.20 / AB4.24 の切り詰め検知）
function Test-Pe64Runnable([string]$path) {
    if (-not (Test-Path -LiteralPath $path)) { return $false }
    try {
        $b = [IO.File]::ReadAllBytes($path)
        if ($b.Length -lt 0x200) { return $false }
        if ([BitConverter]::ToUInt16($b, 0) -ne 0x5A4D) { return $false }
        $pe = [BitConverter]::ToInt32($b, 0x3C)
        if ($pe -lt 0 -or ($pe + 24 + 68) -gt $b.Length) { return $false }
        if ([BitConverter]::ToUInt32($b, $pe) -ne 0x4550) { return $false }
        $mach = [BitConverter]::ToUInt16($b, $pe + 4)
        if ($mach -ne 0x8664) { return $true } # non-x64 host (stage0) — skip this check
        $nSec = [BitConverter]::ToUInt16($b, $pe + 6)
        $optSize = [BitConverter]::ToUInt16($b, $pe + 20)
        $opt = $pe + 24
        if ([BitConverter]::ToUInt16($b, $opt) -ne 0x20B) { return $false }
        $soi = [BitConverter]::ToUInt32($b, $opt + 56)
        if ($soi -lt 0x2000) { return $false }
        $sec = $opt + $optSize
        $end = [uint32]0
        for ($i = 0; $i -lt $nSec; $i++) {
            $o = $sec + $i * 40
            if (($o + 40) -gt $b.Length) { return $false }
            $va = [BitConverter]::ToUInt32($b, $o + 12)
            $vs = [BitConverter]::ToUInt32($b, $o + 8)
            $e = $va + [Math]::Max($vs, [uint32]1)
            if ($e -gt $end) { $end = $e }
        }
        return ($soi -ge $end)
    } catch {
        return $false
    }
}

function Invoke-Actba64Build([string]$driverStage, [string]$outStage) {
    $driver = Join-Path (Get-StageDir $driverStage) $ExeName
    $outDir = Get-StageDir $outStage
    $relOut = "bin\$outStage\$ExeName"
    $outPath = Join-Path $outDir $ExeName
    # 相対パスで渡す（全ソースをつなぐバッファーが 2 MB の v0.3.8 までのコンパイラーでは、長いパスの分であふれる）
    $pjPath = $Pj

    if (-not (Test-Path -LiteralPath $driver)) {
        Write-Error "driver not found: $driver"
        exit 1
    }

    Ensure-Dir $outDir
    if (Test-Path -LiteralPath $outPath) {
        Remove-Item -LiteralPath $outPath -Force
    }

    Write-Host ""
    Write-Host "=== $driverStage -> $outStage ==="
    Write-Host "driver: $driver"
    Write-Host "-- $ExeName $Pj -o $relOut"
    $sw = [Diagnostics.Stopwatch]::StartNew()
    & $driver $pjPath -o $relOut
    $code = [int]$LASTEXITCODE
    $sw.Stop()

    if ($code -ne 0 -or -not (Test-Path -LiteralPath $outPath)) {
        Write-Error "build failed: $driverStage -> $outStage exit=$code (no output at $outPath)"
        exit 1
    }

    $fi = Get-Item -LiteralPath $outPath
    Write-Host ("OK: {0} ({1} bytes, {2}s)" -f $outPath, $fi.Length, [math]::Round($sw.Elapsed.TotalSeconds, 2))
}

# If stage0 is missing/too old (e.g. SYM_MAX=512), promote stage2/stage1 into stage0.
function Ensure-CapableStage0 {
    $stage0Exe = Join-Path $Stage0 $ExeName
    Ensure-Dir $Stage0

    function Get-FallbackDriver {
        foreach ($cand in @("stage3", "stage2", "stage1", "stage2d")) {
            $p = Join-Path (Get-StageDir $cand) $ExeName
            if (-not (Test-Actba64Driver $p)) { continue }
            if ((Test-Path -LiteralPath $stage0Exe) -and ((Resolve-Path $p).Path -eq (Resolve-Path $stage0Exe).Path)) {
                continue
            }
            return $p
        }
        return $null
    }

    if (-not (Test-Actba64Driver $stage0Exe)) {
        $fallback = Get-FallbackDriver
        if ($null -eq $fallback) {
            Write-Error @"
stage0 missing or invalid: $stage0Exe
Rebuild actba64.pj with ActiveBasic 4.20 into bin\stage0\actba64.exe
(#USEWINDOW=0 / CUI). A ~24KB GUI exe is not the compiler.
"@
            exit 2
        }
        Write-Host "=== stage0 actba64.exe is not a usable compiler; using $fallback ==="
        Copy-Item -LiteralPath $fallback -Destination $stage0Exe -Force
        return
    }

    Ensure-Dir (Get-StageDir "stage1")
    $probeRel = "bin\stage1\_bootstrap_probe.exe"
    $probeOut = Join-Path $Root $probeRel
    if (Test-Path -LiteralPath $probeOut) {
        Remove-Item -LiteralPath $probeOut -Force
    }
    $probeLines = & $stage0Exe $Pj -o $probeRel 2>&1 | ForEach-Object { "$_" }
    $probeCode = [int]$LASTEXITCODE
    $probeOk = ($probeCode -eq 0) -and (Test-Path -LiteralPath $probeOut)
    $probePeOk = $false
    if ($probeOk) {
        # 古い stage0 は無効な PE32+ を出すことがある
        # （AB4.20: SizeOfImage の 16bit 切り詰め / AB4.24: セクション表の位置の 8bit 切り詰め）
        $probePeOk = Test-Pe64Runnable $probeOut
        if (-not $probePeOk) {
            Write-Host "=== stage0 probe PE is not a valid runnable x64 image (broken SizeOfImage or section table) ==="
            Write-Host "    stage0 was likely built from older sources. Rebuild bin\stage0\actba64.exe with AB4.20 or AB4.24 from current sources."
        }
    }
    Remove-Item -LiteralPath $probeOut -Force -ErrorAction SilentlyContinue
    if ($probeOk -and $probePeOk) {
        return
    }

    $joined = $probeLines -join "`n"
    $replacement = Get-FallbackDriver
    if ($null -eq $replacement) {
        Write-Error @"
stage0 cannot produce a runnable compiler: $stage0Exe
$joined
Rebuild actba64.pj with ActiveBasic 4.20 into bin\stage0\actba64.exe (current tree),
or place a working self-hosted binary in bin\stage3|stage2|stage1.
"@
        exit 2
    }
    Write-Host "=== stage0 unusable for bootstrap; promoting $replacement -> stage0 ==="
    if ($joined -match "too many functions") {
        Write-Host "    (old stage0 still has a fixed function limit; current sources need a dyn-capacity compiler)"
    }
    Copy-Item -LiteralPath $replacement -Destination $stage0Exe -Force
}

function Compare-StageExes([string]$a, [string]$b) {
    Write-Host ""
    Write-Host "=== compare $a vs $b ==="
    $pa = Join-Path (Get-StageDir $a) $ExeName
    $pb = Join-Path (Get-StageDir $b) $ExeName

    if (-not (Test-Path -LiteralPath $pa) -or -not (Test-Path -LiteralPath $pb)) {
        Write-Error "compare missing: $pa / $pb"
        exit 1
    }

    $ha = (Get-FileHash -Algorithm SHA256 -LiteralPath $pa).Hash
    $hb = (Get-FileHash -Algorithm SHA256 -LiteralPath $pb).Hash
    $sa = (Get-Item -LiteralPath $pa).Length
    $sb = (Get-Item -LiteralPath $pb).Length

    if ($ha -eq $hb) {
        Write-Host ("MATCH {0} ({1} bytes)" -f $ExeName, $sa)
        Write-Host "PASS: $a and $b binaries match (SHA256)"
        return 0
    }

    Write-Host ("DIFF  {0} ({1} vs {2} bytes)" -f $ExeName, $sa, $sb)
    Write-Host ("  {0}: {1}" -f $a, $ha)
    Write-Host ("  {0}: {1}" -f $b, $hb)
    Write-Error "FAIL: $a and $b binaries differ"
    exit 1
}

if (-not (Test-Path -LiteralPath (Join-Path $Root $Pj))) {
    Write-Error "project not found: $Pj"
    exit 2
}

if (-not $SkipCopy) {
    Copy-IncludeToStages
}

if ($SkipStage1) {
    $stage1Exe = Join-Path (Get-StageDir "stage1") $ExeName
    if (-not (Test-Path -LiteralPath $stage1Exe)) {
        Write-Error "stage1 not found: $stage1Exe (build without -SkipStage1 first)"
        exit 2
    }
    Write-Host "=== skip stage1 (reuse $stage1Exe) ==="
} else {
    Ensure-CapableStage0
    Invoke-Actba64Build -driverStage "stage0" -outStage "stage1"
}

function Publish-RcExe([string]$driverStage) {
    $driver = Join-Path (Get-StageDir $driverStage) $ExeName
    $rcDir = Join-Path $Root "..\rc"
    $rcPj = Join-Path $rcDir "rc.pj"
    $rcOut = Join-Path $rcDir "rc.exe"
    if (-not (Test-Path -LiteralPath $rcPj)) {
        Write-Error "rc project not found: $rcPj"
        exit 2
    }
    if (Test-Path -LiteralPath $rcOut) {
        Remove-Item -LiteralPath $rcOut -Force
    }
    Write-Host ""
    Write-Host "=== rc.pj ($driverStage) ==="
    & $driver $rcPj -o $rcOut
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $rcOut)) {
        Write-Error "rc.pj build failed exit=$LASTEXITCODE"
        exit 1
    }
    foreach ($stage in $IncludeStages) {
        $dir = Get-StageDir $stage
        Ensure-Dir $dir
        Copy-Item -LiteralPath $rcOut -Destination (Join-Path $dir "rc.exe") -Force
    }
}

if ($Stage1Only) {
    Publish-RcExe "stage1"
    Write-Host ""
    Write-Host "build done (stage1 only)."
    exit 0
}

Invoke-Actba64Build -driverStage "stage1" -outStage "stage2"

if (-not $SkipCompare) {
    Compare-StageExes "stage1" "stage2"
}

Publish-RcExe "stage2"

Write-Host ""
Write-Host "build done."
exit 0
