@echo off
setlocal
title Desinstallation de bmau

rem Lanceur Windows double-clic / cmd, dans la meme fenetre.
rem Si lance par double-clic, attend une touche avant de fermer.
rem Options PowerShell transmises telles quelles, ex. : -DryRun

set "BMAU_DOUBLECLICK="
echo %CMDCMDLINE% | findstr /I /C:"uninstall.cmd" >nul 2>&1 && set "BMAU_DOUBLECLICK=1"

set "BMAU_SCRIPT_DIR=%~dp0"

where powershell.exe >nul 2>&1
if errorlevel 1 goto :no_powershell

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%BMAU_SCRIPT_DIR%uninstall.ps1" %*
set "BMAU_EXIT=%ERRORLEVEL%"

if not "%BMAU_EXIT%"=="0" goto :failed
echo.
echo Desinstallation terminee.
goto :end

:no_powershell
echo Erreur : PowerShell introuvable. Windows inclut PowerShell par defaut.
set "BMAU_EXIT=2"
goto :end

:failed
echo.
echo Echec de la desinstallation (code %BMAU_EXIT%).
goto :end

:end
if defined BMAU_DOUBLECLICK pause
endlocal & exit /b %BMAU_EXIT%
