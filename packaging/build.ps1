#requires -Version 5.1
<#
.SYNOPSIS
    Construit et empaquette bmau pour Windows, sans publier.

.DESCRIPTION
    Genere les icones, lance PyInstaller, execute les verifications, puis
    depose le binaire, la configuration et l'archive dans release\windows.
    Les dossiers temporaires build\ et dist\ sont supprimes a la fin.

    Options :
      -SkipSmoke  ne pas compiler l'exemple de verification
      -NoPackage  construire le binaire sans alimenter release\
      -KeepWork   conserver build\ et dist\ apres la construction
#>
[CmdletBinding()]
param(
    [switch]$SkipSmoke,
    [switch]$NoPackage,
    [switch]$KeepWork
)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$Platform = 'windows'
$Asset = 'bmau-windows-x64.zip'
$ReleaseDir = Join-Path $Root "release\$Platform"
$Succeeded = $false

Push-Location $Root
try {
    Write-Host '==> Verification de Python'
    python -c "import PyInstaller, PIL" 2>$null
    if ($LASTEXITCODE -ne 0) {
        throw "PyInstaller et Pillow sont requis : python -m pip install --upgrade pyinstaller pillow"
    }

    Write-Host '==> Generation des icones'
    python packaging\make_icons.py
    if ($LASTEXITCODE -ne 0) { throw 'make_icons.py a echoue' }

    Write-Host '==> PyInstaller'
    python -m PyInstaller --clean --noconfirm packaging\bmau.spec
    if ($LASTEXITCODE -ne 0) { throw 'PyInstaller a echoue' }

    if (-not $SkipSmoke) {
        Write-Host '==> Verification du binaire'
        & .\dist\bmau.exe --version
        if ($LASTEXITCODE -ne 0) { throw 'bmau --version a echoue' }
        & .\dist\bmau.exe --help > $null
        if ($LASTEXITCODE -ne 0) { throw 'bmau --help a echoue' }
        $smokeOut = 'build\smoke'
        $smokeAwl = 'Examples\Ctrl_simpleV0\build\smoke\program.awl'
        if (Test-Path $smokeAwl) { Remove-Item -Recurse -Force (Split-Path -Parent $smokeAwl) }
        & .\dist\bmau.exe Examples\Ctrl_simpleV0\main.bm --out $smokeOut
        if ($LASTEXITCODE -ne 0) { throw 'la compilation de verification a echoue' }
        # --out relatif est resolu depuis le dossier du main.bm (spec chemins relatifs).
        if (-not (Test-Path $smokeAwl)) {
            throw "program.awl absent de la compilation de verification ($smokeAwl)"
        }
        Write-Host '==> Verification OK'
    }

    if ($NoPackage) {
        $Succeeded = $true
        Write-Host '==> Empaquetage ignore (-NoPackage)'
        return
    }

    Write-Host '==> Preparation de release\windows'
    New-Item -ItemType Directory -Path (Join-Path $ReleaseDir 'examples') -Force | Out-Null

    Copy-Item .\dist\bmau.exe $ReleaseDir -Force
    Copy-Item .\packaging\README.txt (Join-Path $ReleaseDir 'README.txt') -Force
    Copy-Item .\conf.toml (Join-Path $ReleaseDir 'conf.toml.example') -Force
    Copy-Item .\Examples\Ctrl_simpleV0\main.bm (Join-Path $ReleaseDir 'examples\hello.bm') -Force
    foreach ($name in @('logo-bm.svg', 'logo-bm.png', 'logo-bm-app.png', 'logo-bm.ico')) {
        Copy-Item (Join-Path '.\assets' $name) $ReleaseDir -Force
    }

    $archive = Join-Path $ReleaseDir $Asset
    $sumFile = Join-Path $ReleaseDir 'SHA256SUMS'
    $sigFile = "$archive.sha256"
    foreach ($stale in @($archive, $sumFile, $sigFile)) {
        if (Test-Path $stale) { Remove-Item -Force $stale }
    }

    $items = Get-ChildItem $ReleaseDir -Force | Where-Object {
        $_.Name -notin @($Asset, 'SHA256SUMS', '.gitkeep') -and
        -not $_.Name.EndsWith('.sha256')
    } | ForEach-Object { $_.FullName }
    Compress-Archive -Path $items -DestinationPath $archive -Force

    $hash = (Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash.ToLowerInvariant()
    Set-Content -LiteralPath $sumFile -Value "$hash  $Asset" -Encoding ASCII
    Set-Content -LiteralPath $sigFile -Value "$hash  $Asset" -Encoding ASCII

    $Succeeded = $true
    Write-Host ''
    Write-Host 'Paquet Windows pret :'
    Write-Host "  dossier : $ReleaseDir"
    Write-Host "  archive : $archive"
    Write-Host "  sommes  : $sumFile"
    Write-Host 'Aucune publication GitHub effectuee.'
} finally {
    if ($Succeeded -and -not $KeepWork) {
        foreach ($tmp in @('build', 'dist')) {
            $path = Join-Path $Root $tmp
            if (Test-Path $path) { Remove-Item -Recurse -Force $path }
        }
    }
    Pop-Location
}
