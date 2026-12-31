# release_build.ps1 - リリース一式を release\ に揃える
#
#   既定: actba64 ブートストラップ → rc.exe → ProjectEditor → ProjectCmd → abdbg → コピー
#   -SkipSelfHost: 既存 stage2 を使い、rc.exe と ProjectEditor の再コンパイルとコピーのみ
#   -SkipCompare: 子スクリプトのバイナリ比較をスキップ
#
# 使い方:
#   .\release_build.ps1
#   .\release_build.ps1 -SkipSelfHost
#   .\release_build.ps1 -SkipCompare

param(
    [switch]$SkipSelfHost,
    [switch]$SkipCompare
)

$ErrorActionPreference = "Stop"
$StartDir = (Get-Location).Path
$Root = $PSScriptRoot

# build.ps1 が src\actba64 へ Set-Location するため、終了時に起動時の場所へ戻す
try {
Set-Location $Root

$Actba64Dir = Join-Path $Root "src\actba64"
$EditorDir = Join-Path $Root "src\projecteditor"
$ReleaseDir = Join-Path $Root "release"

$Actba64Stage2 = Join-Path $Actba64Dir "bin\stage2"
$Actba64Exe = Join-Path $Actba64Stage2 "actba64.exe"
$IncludeSrc = Join-Path $Root "src\Include"
$HelpSrc = Join-Path $EditorDir "help"
$EditorPj = Join-Path $EditorDir "ProjectEditor.pj"
$RcDir = Join-Path $Root "src\rc"
$RcPj = Join-Path $RcDir "rc.pj"

$EditorWbp = @("Callback.wbp", "MakeWindow.wbp")

function Invoke-ChildScript([string]$scriptPath, [string[]]$scriptArgs) {
    Write-Host ""
    Write-Host "=== $scriptPath $($scriptArgs -join ' ') ==="
    & $scriptPath @scriptArgs
    if ($LASTEXITCODE -ne 0) {
        Write-Error "failed: $scriptPath exit=$LASTEXITCODE"
        exit 1
    }
}

function Assert-File([string]$path, [string]$hint) {
    if (-not (Test-Path -LiteralPath $path)) {
        Write-Error "$hint : $path"
        exit 2
    }
}

function Copy-LockedAware([string]$src, [string]$dst) {
    try {
        Copy-Item -LiteralPath $src -Destination $dst -Force
    } catch {
        Write-Error "copy failed (close ProjectEditor if it is running from release\): $dst`n$($_.Exception.Message)"
        exit 1
    }
}

if (-not $SkipSelfHost) {
    $actba64Args = @()
    if ($SkipCompare) {
        $actba64Args += "-SkipCompare"
    }
    Invoke-ChildScript (Join-Path $Actba64Dir "build.ps1") $actba64Args
}

Assert-File $Actba64Exe "actba64 stage2 missing (run without -SkipSelfHost; need src\actba64\bin\stage0\actba64.exe from AB4.20)"
Assert-File (Join-Path $Actba64Stage2 "rc.exe") "rc.exe missing next to stage2 (build.ps1 compiles src\rc\rc.pj)"
Assert-File $IncludeSrc "Include missing"
Assert-File $EditorPj "ProjectEditor project missing"
Assert-File $HelpSrc "help missing"

foreach ($w in $EditorWbp) {
    Assert-File (Join-Path $EditorDir $w) "ProjectEditor RAD file missing (not in repo; needed to compile the editor)"
}

$tmpRc = Join-Path $RcDir "_release_rc.exe"
if (Test-Path -LiteralPath $tmpRc) {
    Remove-Item -LiteralPath $tmpRc -Force
}

Write-Host ""
Write-Host "=== rc.pj -> $tmpRc ==="
Push-Location $RcDir
try {
    $log = & $Actba64Exe $RcPj -o $tmpRc 2>&1 | ForEach-Object { "$_" }
    $code = [int]$LASTEXITCODE
} finally {
    Pop-Location
}
foreach ($line in $log) { Write-Host $line }
if ($code -ne 0 -or -not (Test-Path -LiteralPath $tmpRc)) {
    Write-Error "rc.exe build failed exit=$code"
    exit 1
}

$tmpEditor = Join-Path $EditorDir "_release_ProjectEditor.exe"
if (Test-Path -LiteralPath $tmpEditor) {
    Remove-Item -LiteralPath $tmpEditor -Force
}

Write-Host ""
Write-Host "=== ProjectEditor.pj -> $tmpEditor ==="
Push-Location $EditorDir
try {
    $log = & $Actba64Exe $EditorPj -o $tmpEditor 2>&1 | ForEach-Object { "$_" }
    $code = [int]$LASTEXITCODE
} finally {
    Pop-Location
}
foreach ($line in $log) { Write-Host $line }
if ($code -ne 0 -or -not (Test-Path -LiteralPath $tmpEditor)) {
    Write-Error "ProjectEditor build failed exit=$code"
    exit 1
}

$tmpCmd = Join-Path $EditorDir "_release_ProjectCmd.exe"
if (Test-Path -LiteralPath $tmpCmd) {
    Remove-Item -LiteralPath $tmpCmd -Force
}
Write-Host ""
Write-Host "=== ProjectCmd.pj -> $tmpCmd ==="
Push-Location $EditorDir
try {
    $log = & $Actba64Exe (Join-Path $EditorDir "ProjectCmd.pj") -o $tmpCmd 2>&1 | ForEach-Object { "$_" }
    $code = [int]$LASTEXITCODE
} finally {
    Pop-Location
}
foreach ($line in $log) { Write-Host $line }
if ($code -ne 0 -or -not (Test-Path -LiteralPath $tmpCmd)) {
    Write-Error "ProjectCmd build failed exit=$code"
    exit 1
}

# デバッガー（abdbg.exe。actba64 -debug の .abdbg を読む。docs/debugger.md）
$DbgDir = Join-Path $Root "src\abdbg"
$tmpDbg = Join-Path $DbgDir "_release_abdbg.exe"
if (Test-Path -LiteralPath $tmpDbg) {
    Remove-Item -LiteralPath $tmpDbg -Force
}
Write-Host ""
Write-Host "=== abdbg.pj -> $tmpDbg ==="
Push-Location $DbgDir
try {
    $log = & $Actba64Exe (Join-Path $DbgDir "abdbg.pj") -o $tmpDbg 2>&1 | ForEach-Object { "$_" }
    $code = [int]$LASTEXITCODE
} finally {
    Pop-Location
}
foreach ($line in $log) { Write-Host $line }
if ($code -ne 0 -or -not (Test-Path -LiteralPath $tmpDbg)) {
    Write-Error "abdbg build failed exit=$code"
    exit 1
}

try {
    if (Test-Path -LiteralPath $ReleaseDir) {
        Remove-Item -LiteralPath $ReleaseDir -Recurse -Force
    }
    New-Item -ItemType Directory -Path $ReleaseDir | Out-Null
} catch {
    Write-Error "cannot recreate release\ (close ProjectEditor if it is running from release\): $($_.Exception.Message)"
    exit 1
}

Copy-LockedAware $tmpEditor (Join-Path $ReleaseDir "ProjectEditor.exe")
Remove-Item -LiteralPath $tmpEditor -Force
Copy-LockedAware $tmpCmd (Join-Path $ReleaseDir "ProjectCmd.exe")
Remove-Item -LiteralPath $tmpCmd -Force
Copy-LockedAware $tmpDbg (Join-Path $ReleaseDir "abdbg.exe")
Remove-Item -LiteralPath $tmpDbg -Force

Copy-Item -LiteralPath $Actba64Exe -Destination (Join-Path $ReleaseDir "actba64.exe") -Force
# actba64.exe は #resource の .rc を隣の rc.exe で .res にする
Copy-Item -LiteralPath $tmpRc -Destination (Join-Path $ReleaseDir "rc.exe") -Force
Remove-Item -LiteralPath $tmpRc -Force
# actba64.exe の隣にあればメッセージを日本語で出す（消せば英語）
Copy-Item -LiteralPath (Join-Path $Actba64Dir "actba_lang_ja.csv") -Destination (Join-Path $ReleaseDir "actba_lang_ja.csv") -Force
# -js が出力に埋め込む実行時ライブラリー（actba64.exe の隣から読む）
Copy-Item -LiteralPath (Join-Path $Actba64Dir "actba64_jsrt.js") -Destination (Join-Path $ReleaseDir "actba64_jsrt.js") -Force
Copy-Item -LiteralPath (Join-Path $Root "LICENSE") -Destination (Join-Path $ReleaseDir "LICENSE") -Force
# 利用者向けの説明書（Vector の掲載基準で必須の項目を書いてある）
Copy-Item -LiteralPath (Join-Path $Root "readme.txt") -Destination (Join-Path $ReleaseDir "readme.txt") -Force
Copy-Item -LiteralPath $IncludeSrc -Destination (Join-Path $ReleaseDir "Include") -Recurse -Force
Copy-Item -LiteralPath $HelpSrc -Destination (Join-Path $ReleaseDir "help") -Recurse -Force
Copy-Item -LiteralPath (Join-Path $EditorDir "templates") -Destination (Join-Path $ReleaseDir "templates") -Recurse -Force
Get-ChildItem -LiteralPath $EditorDir -Filter "ProjectEditor_lang_*.csv" | ForEach-Object {
    Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $ReleaseDir $_.Name) -Force
}
$keywordsTxt = Join-Path $EditorDir "keywords.txt"
if (Test-Path -LiteralPath $keywordsTxt) {
    Copy-Item -LiteralPath $keywordsTxt -Destination (Join-Path $ReleaseDir "keywords.txt") -Force
}
$settingIni = Join-Path $EditorDir "setting.ini"
if (Test-Path -LiteralPath $settingIni) {
    Copy-Item -LiteralPath $settingIni -Destination (Join-Path $ReleaseDir "setting.ini") -Force
}

Write-Host ""
Write-Host "release ready: $ReleaseDir"
Get-ChildItem -LiteralPath $ReleaseDir | ForEach-Object { Write-Host ("  {0}" -f $_.Name) }
exit 0
} finally {
    Set-Location -LiteralPath $StartDir
}
