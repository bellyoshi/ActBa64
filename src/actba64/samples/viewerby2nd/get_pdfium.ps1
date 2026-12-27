# get_pdfium.ps1 - ビューアーが使う 64bit の pdfium.dll をダウンロードして置く
#
#   powershell -ExecutionPolicy Bypass -File get_pdfium.ps1                    # このフォルダに置く
#   powershell -ExecutionPolicy Bypass -File get_pdfium.ps1 -Destination <dir> # exe のあるフォルダに置く
#
# 取得元: https://github.com/bblanchon/pdfium-binaries （第三者が配布している PDFium のビルド。約 3 MB）
# 動作を確かめた版だけを取り、SHA-256 が合わなければ何も置かない。pdfium.dll がもうあれば何もしない。
# ライセンス文は pdfium-licenses フォルダに置く。pdfium.dll を exe と一緒に配るときは、これも添える。

param(
    [string]$Destination = $PSScriptRoot
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"   # PowerShell 5.1 は進み具合の表示でとても遅くなる

$Url = "https://github.com/bblanchon/pdfium-binaries/releases/download/chromium/7401/pdfium-win-x64.tgz"
$Sha256 = "366bda4382f009c3cf9607beca5d422a6293f2bcc617c6633282c413045ca86e"

if (-not (Test-Path -LiteralPath $Destination -PathType Container)) {
    Write-Host "フォルダがありません: $Destination"
    exit 2
}
$Destination = (Resolve-Path -LiteralPath $Destination).ProviderPath
$dll = Join-Path $Destination "pdfium.dll"
$licenses = Join-Path $Destination "pdfium-licenses"
if (Test-Path -LiteralPath $dll) {
    Write-Host "もうあります: $dll"
    exit 0
}

$work = Join-Path ([IO.Path]::GetTempPath()) ("get_pdfium_" + [Guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $work | Out-Null
try {
    $tgz = Join-Path $work "pdfium.tgz"
    Write-Host "ダウンロード: $Url"
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    Invoke-WebRequest -Uri $Url -OutFile $tgz -UseBasicParsing

    $actual = (Get-FileHash -LiteralPath $tgz -Algorithm SHA256).Hash
    if ($actual -ne $Sha256) { throw "SHA-256 が違います（$actual）" }

    # Windows 10 からの標準の tar（PATH の先にある別の tar は C: をホスト名と読むことがある）
    & (Join-Path $env:SystemRoot "System32\tar.exe") -xzf $tgz -C $work
    if ($LASTEXITCODE -ne 0) { throw "展開できませんでした（tar の終了コード $LASTEXITCODE）" }

    New-Item -ItemType Directory -Force -Path $licenses | Out-Null
    Copy-Item -LiteralPath (Join-Path $work "LICENSE") -Destination $licenses -Force
    Copy-Item -Path (Join-Path $work "licenses\*") -Destination $licenses -Force
    # DLL は最後に置く（途中で失敗したら、次の実行でやり直せる）
    Copy-Item -LiteralPath (Join-Path $work "bin\pdfium.dll") -Destination $dll
    Write-Host "置きました: $dll"
    Write-Host "ライセンス: $licenses"
} catch {
    Write-Host "失敗しました: $($_.Exception.Message)"
    exit 1
} finally {
    Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue
}
exit 0
