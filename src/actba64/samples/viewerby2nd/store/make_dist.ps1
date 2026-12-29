# make_dist.ps1 - ViewerBy2nd の配る一式を作る（Store には送らない）
#
#   powershell -ExecutionPolicy Bypass -File store\make_dist.ps1 [-Compiler <actba64.exe>] [-OutDir <dir>]
#
# 先に get_pdfium.ps1 で、サンプルのフォルダに pdfium.dll を置いておく。

param(
    [string]$Compiler,
    [string]$OutDir
)

$ErrorActionPreference = "Stop"
$sample = Split-Path -Parent $PSScriptRoot
$actba = (Resolve-Path (Join-Path $sample "..\..")).Path
$repo = (Resolve-Path (Join-Path $actba "..\..")).Path
if (-not $Compiler) { $Compiler = Join-Path $actba "bin\stage2\actba64.exe" }
if (-not $OutDir) { $OutDir = Join-Path $actba "bin\viewerby2nd" }

$pdfium = Join-Path $sample "pdfium.dll"
foreach ($f in $Compiler, $pdfium) {
    if (-not (Test-Path -LiteralPath $f)) { Write-Host "ありません: $f"; exit 2 }
}

# get_pdfium.ps1 が置いた文を使う。無ければ、同じ版（7401）のものがリポジトリーにある
$licenses = Join-Path $sample "pdfium-licenses"
if (-not (Test-Path -LiteralPath $licenses)) {
    if ((Get-Item -LiteralPath $pdfium).VersionInfo.FileVersion -ne "142.0.7401.0") { Write-Host "pdfium-licenses がありません"; exit 2 }
    $licenses = Join-Path $repo "licenses\pdfium"
}

New-Item -ItemType Directory -Force -Path (Join-Path $OutDir "pdfium-licenses") | Out-Null
& $Compiler (Join-Path $sample "project1.abp") -o (Join-Path $OutDir "viewerby2nd.exe")
if ($LASTEXITCODE -ne 0) { Write-Host "ビルドに失敗しました"; exit 1 }

# 版の番号は 3 か所にある。食い違っていたら止める
$version = [regex]::Match((Get-Content -Raw -Encoding UTF8 (Join-Path $sample "Version.sbp")), 'APP_VERSION = "([\d.]+)"').Groups[1].Value + ".0"
$info = (Get-Item -LiteralPath (Join-Path $OutDir "viewerby2nd.exe")).VersionInfo
$manifest = [xml](Get-Content -Raw -Encoding UTF8 (Join-Path $sample "viewerby2nd.exe.manifest"))
$found = @($info.FileVersion, $info.ProductVersion, $info.FileVersionRaw.ToString(), $info.ProductVersionRaw.ToString(), $manifest.assembly.assemblyIdentity.version)
if (@($found | Where-Object { $_ -ne $version }).Count -gt 0) { Write-Host "版が Version.sbp（$version）と違います: $($found -join ' / ')"; exit 1 }

Copy-Item -LiteralPath $pdfium -Destination $OutDir -Force
Copy-Item -LiteralPath (Join-Path $sample "viewerby2nd.exe.manifest") -Destination $OutDir -Force
Copy-Item -LiteralPath (Join-Path $PSScriptRoot "README.txt") -Destination $OutDir -Force
Copy-Item -LiteralPath (Join-Path $repo "LICENSE") -Destination (Join-Path $OutDir "LICENSE.txt") -Force
Get-ChildItem -LiteralPath $licenses -File | Where-Object Name -ne "README.md" | Copy-Item -Destination (Join-Path $OutDir "pdfium-licenses") -Force
Write-Host "できました: $OutDir"
exit 0
