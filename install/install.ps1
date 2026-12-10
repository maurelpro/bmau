#requires -Version 5.1
<#
.SYNOPSIS
    Installe la CLI bmau sur Windows, sans pip et sans nouvelle fenetre.

.DESCRIPTION
    Deux modes, dans cet ordre :
      1. local  : si un executable est deja present dans ce depot
         (release\windows\bmau.exe, dist\bmau.exe ou
         build\package\windows\bmau.exe), il est copie tel quel.
         Aucun telechargement, aucun Python, aucun pip.
      2. online : sinon, l'archive de la derniere release GitHub est
         telechargee, son SHA256 est verifie, puis installee.

    L'installation par defaut est utilisateur (sans admin, sans UAC,
    sans ouvrir d'autre fenetre). Le dossier est ajoute au PATH
    utilisateur, puis --version, --help et une compilation reelle
    sont verifies.

    Depuis cmd, preferez install\install.cmd : il appelle ce script
    dans la meme fenetre, rafraichit le PATH de la session cmd,
    et pause avant de fermer si lance par double-clic.

.PARAMETER Repo
    Slug GitHub owner/repo (defaut : maurelpro/bmau, ou BMAU_REPO).

.PARAMETER Version
    Version a installer (ex. 1.0.0) ou latest.

.PARAMETER Scope
    User (defaut, sans admin) ou Machine (UAC demande, fenetre elevee).

.PARAMETER LocalOnly
    Echoue si aucun executable local n'est trouve (aucun telechargement).

.EXAMPLE
    irm https://raw.githubusercontent.com/maurelpro/bmau/main/install/install.ps1 | iex

.EXAMPLE
    .\install\install.cmd            (depuis cmd, meme fenetre)
    .\install\install.ps1 -DryRun    (aperçu, ne rien installer)
#>
[CmdletBinding()]
param(
    [string]$Repo = $(if ($env:BMAU_REPO) { $env:BMAU_REPO } else { 'maurelpro/bmau' }),
    [string]$Version = $(if ($env:BMAU_VERSION) { $env:BMAU_VERSION } else { 'latest' }),
    [ValidateSet('User', 'Machine')]
    [string]$Scope = 'User',
    [string]$InstallDir = '',
    [string]$BaseUrl = $(if ($env:BMAU_BASE_URL) { $env:BMAU_BASE_URL } else { '' }),
    [switch]$NoPath,
    [switch]$LocalOnly,
    [switch]$NoBackendPrompt,
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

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
    if ($DryRun) {
        Write-Host 'DryRun : une elevation UAC sera necessaire pour -Scope Machine.'
    } elseif ($PSScriptRoot) {
        $parts = @(
            '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`"",
            '-Repo', "`"$Repo`"", '-Version', "`"$Version`"", '-Scope', 'Machine',
            '-InstallDir', "`"$InstallDir`""
        )
        if ($BaseUrl) { $parts += @('-BaseUrl', "`"$BaseUrl`"") }
        if ($NoPath) { $parts += '-NoPath' }
        if ($LocalOnly) { $parts += '-LocalOnly' }
        Write-Step "Elevation UAC demandee pour installer dans $InstallDir"
        $process = Start-Process -FilePath 'powershell.exe' -Verb RunAs -ArgumentList ($parts -join ' ') -Wait -PassThru
        if ($null -eq $process) { Fail 'Elevation annulee.' }
        exit $process.ExitCode
    } else {
        Fail "L'installation -Scope Machine necessite PowerShell en administrateur. Relancez la commande dans une fenetre elevee, ou utilisez -Scope User (recommande)."
    }
}

# --- Mode local : executable deja present dans le depot (sans pip) ---
$repoRoot = ''
if ($PSScriptRoot) {
    $candidateRoot = Split-Path -Parent $PSScriptRoot
    if ((Test-Path -LiteralPath (Join-Path $candidateRoot 'packaging\bmau.spec')) -or
        (Test-Path -LiteralPath (Join-Path $candidateRoot 'release\windows'))) {
        $repoRoot = $candidateRoot
    }
}

$localBinary = $null
if ($repoRoot) {
    foreach ($candidate in @(
        (Join-Path $repoRoot 'release\windows\bmau.exe'),
        (Join-Path $repoRoot 'dist\bmau.exe'),
        (Join-Path $repoRoot 'build\package\windows\bmau.exe')
    )) {
        if (Test-Path -LiteralPath $candidate -PathType Leaf) {
            $localBinary = Get-Item -LiteralPath $candidate
            break
        }
    }
}

$mode = if ($localBinary) { 'local' } else { 'online' }
if ($LocalOnly -and -not $localBinary) {
    Fail "Aucun executable local trouve (release\windows\bmau.exe, dist\bmau.exe, build\package\windows\bmau.exe). Compilez d'abord sur cette machine (packaging\build.ps1, reservé au developpeur) ou retirez -LocalOnly pour telecharger la release GitHub. Aucun pip n'est requis dans les deux cas."
}

$asset = 'bmau-windows-x64.zip'

if (-not $localBinary -and -not $BaseUrl) {
    if (-not $Repo) {
        Fail "Depot GitHub non configure : definissez BMAU_REPO=maurelpro/bmau ou passez -Repo maurelpro/bmau."
    }
    if ($Version -eq 'latest') {
        $BaseUrl = "https://github.com/$Repo/releases/latest/download"
    } else {
        $cleanVersion = $Version.TrimStart('v')
        $BaseUrl = "https://github.com/$Repo/releases/download/v$cleanVersion"
    }
}
if ($BaseUrl) { $BaseUrl = $BaseUrl.TrimEnd('/') }

$arch = if ($env:PROCESSOR_ARCHITEW6432) { $env:PROCESSOR_ARCHITEW6432 } else { $env:PROCESSOR_ARCHITECTURE }
if ($arch -eq 'x86') {
    Fail 'Windows 32 bits non supporte ; un systeme 64 bits est requis.'
}
if ($arch -eq 'ARM64') {
    Write-Warning 'Windows ARM64 : le binaire x64 est utilise via emulation.'
}

if ($DryRun) {
    Write-Host 'DryRun : aucune modification ne sera faite.'
    Write-Host "  mode      : $mode$(if ($localBinary) { ' (' + $localBinary.FullName + ')' } else { '' })"
    if (-not $localBinary) { Write-Host "  URL       : $BaseUrl" }
    Write-Host "  version   : $Version"
    Write-Host "  asset     : $asset"
    Write-Host "  dossier   : $InstallDir"
    Write-Host "  portee    : $Scope"
    Write-Host "  PATH      : $(if ($NoPath) { 'non modifie' } else { 'ajout de ' + $InstallDir })"
    Write-Host '  pip       : non utilise'
    return
}

$workDir = Join-Path $env:TEMP ("bmau-install-" + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $workDir -Force | Out-Null

try {
    if ($localBinary) {
        $sourceRoot = $localBinary.Directory.FullName
        Write-Step "Mode local : copie de $sourceRoot"
        Write-Step 'Aucun telechargement, aucun Python, aucun pip.'
        New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null
        Get-ChildItem -LiteralPath $sourceRoot -Force |
            Where-Object {
                $_.Name -notin @('bmau-windows-x64.zip', 'SHA256SUMS', '.gitkeep') -and
                -not $_.Name.EndsWith('.sha256') -and
                -not $_.Name.EndsWith('.zip')
            } |
            ForEach-Object {
                Copy-Item -LiteralPath $_.FullName -Destination $InstallDir -Recurse -Force
            }
    } else {
        $archivePath = Join-Path $workDir $asset
        $sumsPath = Join-Path $workDir 'SHA256SUMS'

        Write-Step "Telechargement de $BaseUrl/$asset"
        Invoke-WebRequest -Uri "$BaseUrl/$asset" -OutFile $archivePath -UseBasicParsing

        $checksumAvailable = $false
        try {
            Invoke-WebRequest -Uri "$BaseUrl/SHA256SUMS" -OutFile $sumsPath -UseBasicParsing
            $checksumAvailable = $true
        } catch {
            if ($env:BMAU_SKIP_CHECKSUM -eq '1') {
                Write-Warning 'SHA256SUMS indisponible ; verification ignoree (BMAU_SKIP_CHECKSUM=1).'
            } else {
                Fail "SHA256SUMS indisponible. Definissez BMAU_SKIP_CHECKSUM=1 pour ignorer la verification (non recommande)."
            }
        }

        if ($checksumAvailable) {
            $line = Get-Content -LiteralPath $sumsPath |
                Where-Object { $_ -match "\s+(?:\./)?\*?$([regex]::Escape($asset))\s*$" } |
                Select-Object -First 1
            if (-not $line) { Fail "Entree $asset absente de SHA256SUMS." }
            $expected = ($line -split '\s+')[0].ToLowerInvariant()
            $actual = (Get-FileHash -LiteralPath $archivePath -Algorithm SHA256).Hash.ToLowerInvariant()
            if ($expected -ne $actual) { Fail "Checksum SHA256 invalide pour $asset." }
            Write-Step 'Checksum SHA256 verifie.'
        }

        $extractDir = Join-Path $workDir 'extract'
        Expand-Archive -LiteralPath $archivePath -DestinationPath $extractDir -Force
        $binary = Get-ChildItem -LiteralPath $extractDir -Filter 'bmau.exe' -Recurse -File |
            Select-Object -First 1
        if (-not $binary) { Fail "bmau.exe absent de l'archive $asset." }

        $sourceRoot = $binary.Directory.FullName
        Write-Step "Installation dans $InstallDir"
        New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null
        Copy-Item -Path (Join-Path $sourceRoot '*') -Destination $InstallDir -Recurse -Force
    }

    if (-not $NoPath) {
        $target = if ($Scope -eq 'Machine') { 'Machine' } else { 'User' }
        $currentPath = [Environment]::GetEnvironmentVariable('Path', $target)
        if ($null -eq $currentPath) { $currentPath = '' }
        $entries = @($currentPath -split ';' | Where-Object { $_ -ne '' })
        $normalizedInstall = $InstallDir.TrimEnd('\')
        $alreadyInPath = $false
        foreach ($entry in $entries) {
            if ($entry.TrimEnd('\') -ieq $normalizedInstall) {
                $alreadyInPath = $true
                break
            }
        }
        if (-not $alreadyInPath) {
            $newPath = (@($entries) + $InstallDir) -join ';'
            [Environment]::SetEnvironmentVariable('Path', $newPath, $target)
            Write-Step "PATH $target : ajout de $InstallDir"
        } else {
            Write-Step "PATH $target : $InstallDir deja present"
        }

        if ($null -eq $env:Path) { $env:Path = '' }
        $processEntries = @($env:Path -split ';' | Where-Object { $_ -ne '' })
        $inProcessPath = $false
        foreach ($entry in $processEntries) {
            if ($entry.TrimEnd('\') -ieq $normalizedInstall) {
                $inProcessPath = $true
                break
            }
        }
        if (-not $inProcessPath) { $env:Path = "$InstallDir;$env:Path" }
    } else {
        Write-Step 'PATH non modifie (-NoPath).'
    }

    Write-Step "Verification de l'installation"
    $exe = Join-Path $InstallDir 'bmau.exe'
    $versionOutput = & $exe --version 2>&1
    if ($LASTEXITCODE -ne 0) { Fail "bmau --version a echoue (code $LASTEXITCODE)." }
    $versionText = ($versionOutput | Out-String).Trim()
    if ($versionText -notmatch '^bmau\s+\d') {
        Fail "Sortie --version inattendue : $versionText"
    }

    $null = & $exe --help 2>&1
    if ($LASTEXITCODE -ne 0) { Fail "bmau --help a echoue (code $LASTEXITCODE)." }

    $smokeSource = Join-Path $InstallDir 'examples\hello.bm'
    if (-not (Test-Path -LiteralPath $smokeSource) -and $repoRoot) {
        $repoExample = Join-Path $repoRoot 'Examples\Ctrl_simpleV0\main.bm'
        if (Test-Path -LiteralPath $repoExample) { $smokeSource = $repoExample }
    }
    if (Test-Path -LiteralPath $smokeSource) {
        $smokeOut = Join-Path $workDir 'smoke-out'
        $null = & $exe $smokeSource --out $smokeOut 2>&1
        if ($LASTEXITCODE -ne 0) {
            Fail "Compilation de verification echouee (code $LASTEXITCODE)."
        }
        if (-not (Test-Path -LiteralPath (Join-Path $smokeOut 'program.awl'))) {
            Fail 'program.awl absent de la compilation de verification.'
        }
        Write-Step 'Compilation de verification OK (program.awl).'
    } else {
        Write-Warning "examples\hello.bm absent ; compilation de verification ignoree."
    }

    $command = Get-Command 'bmau.exe' -ErrorAction SilentlyContinue
    if ($command) {
        Write-Step "Commande disponible : $($command.Source)"
    } else {
        Write-Warning "bmau.exe n'est pas encore visible dans le PATH de cette session."
    }

    Write-Host ''
    Write-Host "$versionText installe (mode $mode)."
    Write-Host "  dossier  : $InstallDir"
    Write-Host "  commande : bmau --help"
    if ($NoPath) {
        Write-Host "  PATH     : ajoutez manuellement $InstallDir"
    } elseif ($Scope -eq 'Machine') {
        Write-Host '  PATH     : machine (redemarrez le terminal)'
    } else {
        Write-Host '  PATH     : utilisateur (redemarrez le terminal ; install.cmd le rafraichit dans la meme fenetre cmd)'
    }

    if (-not $NoBackendPrompt -and -not $DryRun) {
        $answer = $null
        try {
            $answer = Read-Host "Installer les backend(s) par défaut maintenant ? [o/N]"
        } catch {
            $answer = $null
        }
        if ($answer -match '^(o|y|yes|oui)$') {
            Write-Step "Installation des backends par défaut"
            & $exe --install-default-backends
            if ($LASTEXITCODE -ne 0) {
                Write-Warning "Installation des backends par défaut en échec (code $LASTEXITCODE). Relancez : bmau --install-default-backends"
            }
        } else {
            Write-Host "Vous pouvez les installer à tout moment : bmau --install-default-backends"
        }
    }
} finally {
    if (Test-Path -LiteralPath $workDir) {
        Remove-Item -LiteralPath $workDir -Recurse -Force -ErrorAction SilentlyContinue
    }
}
