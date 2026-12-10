#requires -Version 5.1
<#
.SYNOPSIS
    Prépare la publication bmau : transfère les développements séparés
    (backends dans bmau_Backend, exemples dans Bmau_Project Examples)
    dans le dépôt bmau (Backend/, Examples/).

.DESCRIPTION
    bmau (langage + compilateur) est universel et multi-backend : les
    implémentations de backends et les exemples se développent dans des
    dossiers séparés, hors dépôt. Ce script les recopie dans le dépôt au
    moment de la publication, sans rien supprimer du dépôt et sans
    aucun appel git (commit/tag/push restent manuels, après relecture).

.PARAMETER BackendSource
    Dossier des backends séparés (défaut : ..\bmau_Backend par rapport
    au dépôt). Chaque sous-dossier contenant plc_backend.py est copié
    vers Backend\<nom>.

.PARAMETER ExamplesSource
    Dossier des exemples séparés (défaut : ..\Bmau_Project Examples).
    Chaque sous-dossier est copié vers Examples\<nom>, hors out/ et
    __pycache__.

.PARAMETER DryRun
    Affiche les copies sans rien écrire.

.EXAMPLE
    .\packaging\publish.ps1
    .\packaging\publish.ps1 -DryRun
#>
[CmdletBinding()]
param(
    [string]$BackendSource = '',
    [string]$ExamplesSource = '',
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$Parent = Split-Path -Parent $Root
if (-not $BackendSource) { $BackendSource = Join-Path $Parent 'bmau_Backend' }
if (-not $ExamplesSource) { $ExamplesSource = Join-Path $Parent 'Bmau_Project Examples' }

function Sync-Children([string]$Label, [string]$Source, [string]$Dest) {
    if (-not (Test-Path -LiteralPath $Source -PathType Container)) {
        Write-Host "IGNORE ($Label) : source absente : $Source"
        return
    }
    $children = Get-ChildItem -LiteralPath $Source -Directory |
        Where-Object { $_.Name -ne '__pycache__' }
    foreach ($child in $children) {
        $files = @(Get-ChildItem -LiteralPath $child.FullName -Recurse -File |
            Where-Object {
                $_.FullName -notmatch '__pycache__' -and
                $_.Name -notlike '*.pyc' -and
                $_.Directory.Name -ne 'out'
            })
        $target = Join-Path $Dest $child.Name
        Write-Host "$Label $($child.Name) -> $target ($($files.Count) fichiers)"
        if ($DryRun) { continue }
        New-Item -ItemType Directory -Path $target -Force | Out-Null
        foreach ($file in $files) {
            $relative = $file.FullName.Substring($child.FullName.Length + 1)
            $destFile = Join-Path $target $relative
            New-Item -ItemType Directory -Path (Split-Path -Parent $destFile) -Force | Out-Null
            Copy-Item -LiteralPath $file.FullName -Destination $destFile -Force
        }
    }
}

Write-Host "==> Backends séparés -> Backend/"
Sync-Children 'backend' $BackendSource (Join-Path $Root 'Backend')
Write-Host "==> Exemples séparés -> Examples/"
Sync-Children 'exemple' $ExamplesSource (Join-Path $Root 'Examples')
if ($DryRun) {
    Write-Host 'DryRun : aucune copie effectuee.'
} else {
    Write-Host 'Transfert termine. Relisez (git status) avant tout commit/push.'
}
