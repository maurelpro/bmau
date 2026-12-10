@echo off
setlocal
title Installation de bmau

rem ---------------------------------------------------------------------------
rem Lanceur Windows double-clic / cmd, dans la meme fenetre.
rem   - N'ouvre aucune nouvelle fenetre de commande (pas de "start").
rem   - Si lance par double-clic, attend une touche avant de fermer.
rem   - Apres une installation reussie, rafraichit le PATH de cette
rem     session cmd : "bmau" est utilisable immediatement, dans la meme
rem     fenetre, sans fermer/rouvrir le terminal.
rem   - Aucun pip, aucun Python requis.
rem Options PowerShell transmises telles quelles, ex. : -DryRun -LocalOnly
rem ---------------------------------------------------------------------------

set "BMAU_DOUBLECLICK="
echo %CMDCMDLINE% | findstr /I /C:"install.cmd" >nul 2>&1 && set "BMAU_DOUBLECLICK=1"

set "BMAU_DRYRUN="
echo %* | findstr /I /C:"DryRun" >nul 2>&1 && set "BMAU_DRYRUN=1"

set "BMAU_SCRIPT_DIR=%~dp0"

where powershell.exe >nul 2>&1
if errorlevel 1 goto :no_powershell

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%BMAU_SCRIPT_DIR%install.ps1" %*
set "BMAU_EXIT=%ERRORLEVEL%"

if not "%BMAU_EXIT%"=="0" goto :failed

rem Rafraichit le PATH utilisateur dans cette session cmd.
set "BMAU_USER_PATH="
for /f "delims=" %%P in ('powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "[Environment]::GetEnvironmentVariable('Path','User')"') do set "BMAU_USER_PATH=%%P"
if defined BMAU_USER_PATH set "PATH=%PATH%;%BMAU_USER_PATH%"

echo.
if defined BMAU_DRYRUN echo DryRun termine : rien n'a ete installe.
if not defined BMAU_DRYRUN echo Installation terminee. Dans cette meme fenetre, vous pouvez utiliser :
if not defined BMAU_DRYRUN echo   bmau --version
if not defined BMAU_DRYRUN echo   bmau --help
if not defined BMAU_DRYRUN echo   bmau main.bm
if not defined BMAU_DRYRUN echo   bmau --install-default-backends  (backends par defaut, si vous avez refuse la proposition)
goto :end

:no_powershell
echo Erreur : PowerShell introuvable. Windows inclut PowerShell par defaut.
set "BMAU_EXIT=2"
goto :end

:failed
echo.
echo Echec de l'installation (code %BMAU_EXIT%).
echo Aucun message n'est affiche dans une autre fenetre : relisez ci-dessus.
goto :end

:end
if defined BMAU_DOUBLECLICK pause
rem "endlocal & set ..." : les variables sont expansees avant la ligne,
rem donc le PATH rafraichi survit a endlocal et reste actif dans la
rem session cmd appelante (meme fenetre).
endlocal & set "PATH=%PATH%" & exit /b %BMAU_EXIT%
