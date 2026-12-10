#requires -Version 5.1
<#
.SYNOPSIS
    Désinstalle bmau de Windows.

.DESCRIPTION
    Retire le dossier d'installation et l'entrée PATH. Les fichiers de
    configuration et les sorties de l'utilisateur ne sont pas touchés.

.PARAMETER Scope
    User (défaut) ou Machine.

.PARAMETER InstallDir
    Dossier d'installation à retirer. Par défaut, le même que install.ps1.

.PARAMETER DryRun
    Affiche les actions sans les exécuter.
#>
[CmdletBinding()]
param(
    [ValidateSet('User', 'Machine')]
    [string]$Scope = 'User',
    [string]$InstallDir = '',
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'

function Write-Step([string]$Message) {
    Write-Host "==> $Message"
}

function Fail([string]$Message) {
    throw $Message
}

function Test-Admin {
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($identity)
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

if (-not $InstallDir) {
    $InstallDir = if ($Scope -eq 'Machine') {
        Join-Path $env:ProgramFiles 'bmau'
    } else {
        Join-Path $env:LOCALAPPDATA 'Programs\bmau'
    }
}

if ($Scope -eq 'Machine' -and -not (Test-Admin)) {
    Fail "La désinstallation -Scope Machine nécessite PowerShell en administrateur."
}

if ($DryRun) {
    Write-Host 'DryRun : aucune modification ne sera faite.'
    Write-Host "  portée  : $Scope"
    Write-Host "  dossier : $InstallDir"
    Write-Host '  PATH    : retrait de ce dossier'
    return
}

$target = if ($Scope -eq 'Machine') { 'Machine' } else { 'User' }
$currentPath = [Environment]::GetEnvironmentVariable('Path', $target)
if ($null -eq $currentPath) { $currentPath = '' }
$normalizedInstall = $InstallDir.TrimEnd('\')
$entries = @($currentPath -split ';' | Where-Object { $_ -ne '' })
$kept = @($entries | Where-Object { $_.TrimEnd('\') -ine $normalizedInstall })

if ($kept.Count -ne $entries.Count) {
    [Environment]::SetEnvironmentVariable('Path', ($kept -join ';'), $target)
    Write-Step "PATH $target : $InstallDir retiré"
} else {
    Write-Step "PATH $target : $InstallDir absent"
}

if (Test-Path -LiteralPath $InstallDir) {
    Remove-Item -LiteralPath $InstallDir -Recurse -Force
    Write-Step "Dossier supprimé : $InstallDir"
} else {
    Write-Step "Dossier déjà absent : $InstallDir"
}

if ($null -eq $env:Path) { $env:Path = '' }
$processEntries = @($env:Path -split ';' | Where-Object {
    $_ -ne '' -and $_.TrimEnd('\') -ine $normalizedInstall
})
$env:Path = $processEntries -join ';'

if (Test-Path -LiteralPath $InstallDir) {
    Fail "Le dossier $InstallDir existe encore."
}
Write-Host ''
Write-Host 'bmau désinstallé.'
Write-Host 'Les fichiers de configuration et les sorties utilisateur sont conservés.'
