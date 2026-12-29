# make_msix.ps1 - make_dist.ps1 の一式から MSIX を作る（署名しない。Store には送らない）
#
#   powershell -ExecutionPolicy Bypass -File store\make_msix.ps1 [-Compiler <actba64.exe>] [-OutDir <dir>]
#
# <OutDir>\viewerby2nd.msix と、同じ中身のフォルダー <OutDir>\layout ができる。
# 手元で試すには（開発者モードが要る）: Add-AppxPackage -Register <OutDir>\layout\AppxManifest.xml
#
# Store に出すときは、アプリ名を予約したあと、Partner Center の「製品 ID」に出る値を
# -Identity / -Publisher / -PublisherName に渡す。初めの値は手元で試すためのもの。
# 署名は Store がするので要らない。

param(
    [string]$Compiler,
    [string]$OutDir,
    [string]$Identity = "ViewerBy2nd.LocalTest",
    [string]$Publisher = "CN=ViewerBy2nd Local Test",
    [string]$PublisherName = "bellyoshi",
    [string]$DisplayName = "Viewer By 2nd Monitor"
)

$ErrorActionPreference = "Stop"
$sample = Split-Path -Parent $PSScriptRoot
if (-not $OutDir) { $OutDir = Join-Path (Resolve-Path (Join-Path $sample "..\..")).Path "bin\viewerby2nd_msix" }
$layout = Join-Path $OutDir "layout"
$msix = Join-Path $OutDir "viewerby2nd.msix"

# いちばん新しい Windows SDK の道具
$kits = Join-Path ${env:ProgramFiles(x86)} "Windows Kits\10\bin"
$sdk = Get-ChildItem -Path (Join-Path $kits "10.*\x64\makeappx.exe") -ErrorAction SilentlyContinue | Sort-Object { [version]$_.Directory.Parent.Name } | Select-Object -Last 1
if (-not $sdk) { Write-Host "Windows SDK の makeappx.exe がありません"; exit 2 }
$makepri = Join-Path $sdk.DirectoryName "makepri.exe"

# 前に作った中身が残っていると混ざるので、AppxManifest.xml のある（このスクリプトが作った）ときだけ消す
if (Test-Path -LiteralPath $layout) {
    if (-not (Test-Path -LiteralPath (Join-Path $layout "AppxManifest.xml"))) { Write-Host "このスクリプトが作ったものではないフォルダーがあります: $layout"; exit 2 }
    Remove-Item -LiteralPath $layout -Recurse -Force
}

$opt = @{ OutDir = $layout }
if ($Compiler) { $opt.Compiler = $Compiler }
& (Join-Path $PSScriptRoot "make_dist.ps1") @opt
if ($LASTEXITCODE -ne 0) { exit 1 }

$assets = Join-Path $layout "assets"
New-Item -ItemType Directory -Force -Path $assets | Out-Null
Get-ChildItem -Path (Join-Path $PSScriptRoot "assets\*.png") -Exclude "ListingLogo300.png" | Copy-Item -Destination $assets

$version = (Get-Item -LiteralPath (Join-Path $layout "viewerby2nd.exe")).VersionInfo.FileVersion
$xml = Get-Content -Raw -Encoding UTF8 (Join-Path $PSScriptRoot "AppxManifest.xml")
$values = @{ IDENTITY = $Identity; PUBLISHER = $Publisher; VERSION = $version; DISPLAYNAME = $DisplayName; PUBLISHERNAME = $PublisherName }
foreach ($k in $values.Keys) { $xml = $xml.Replace("@$k@", [Security.SecurityElement]::Escape($values[$k])) }
$manifest = Join-Path $layout "AppxManifest.xml"
[IO.File]::WriteAllText($manifest, $xml, (New-Object Text.UTF8Encoding($false)))

# 拡大率ごとのロゴを選ぶための resources.pri
$config = Join-Path $OutDir "priconfig.xml"
& $makepri createconfig /cf $config /dq ja-JP /pv 10.0.0 /o | Out-Null
if ($LASTEXITCODE -ne 0) { Write-Host "makepri createconfig に失敗しました"; exit 1 }
# 言語や拡大率で分けた別のパッケージは作らないので、packaging の指定を外す
$c = [xml](Get-Content -Raw -LiteralPath $config)
$p = $c.resources.SelectSingleNode("packaging")
if ($p) { [void]$c.resources.RemoveChild($p); $c.Save($config) }
& $makepri new /pr $layout /cf $config /mn $manifest /of (Join-Path $layout "resources.pri") /o | Out-Null
if ($LASTEXITCODE -ne 0) { Write-Host "makepri new に失敗しました"; exit 1 }

& $sdk.FullName pack /d $layout /p $msix /o | Out-Null
if ($LASTEXITCODE -ne 0) { Write-Host "makeappx に失敗しました"; exit 1 }
Write-Host "できました: $msix"
exit 0
