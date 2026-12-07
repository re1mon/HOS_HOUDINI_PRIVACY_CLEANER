@echo off
chcp 65001 >nul
setlocal EnableExtensions EnableDelayedExpansion

rem Drag Houdini files or folders onto this BAT file.
rem With no arguments, files in the Input folder are processed.

set "ROOT=%~dp0"
set "SCRIPT=%ROOT%Scripts\houdini_privacy_cleaner.py"
set "CONFIG=%ROOT%houdini_privacy_config.txt"
set "BANNER=%ROOT%Scripts\banner.txt"
set "OUTPUT_DIR=%ROOT%Output"
set "PYTHON_CMD=python"
set "USER_NAME="
set "MACHINE_NAME="
set "REMOVE_PATHS=false"
set "IN_PLACE=false"
set "DRY_RUN=false"
set "RECURSIVE=true"
set "PROFILE=safe"
set "CONFIRM_PATHS=false"
set "NORMALIZE_TIMES=false"
set "MANIFEST=true"
set "FLAGS=--output-dir "%OUTPUT_DIR%""
set "RELATIVE_ARG="

if not exist "%SCRIPT%" (
    echo ERROR: Missing %SCRIPT%
    pause
    exit /b 1
)
if not exist "%CONFIG%" (
    echo ERROR: Missing %CONFIG%
    pause
    exit /b 1
)
if not exist "%BANNER%" set "BANNER=%ROOT%banner.txt"

for /f "usebackq eol=# tokens=1,* delims==" %%A in ("%CONFIG%") do (
    if /i "%%A"=="PYTHON" set "PYTHON_CMD=%%B"
    if /i "%%A"=="USER" set "USER_NAME=%%B"
    if /i "%%A"=="MACHINE" set "MACHINE_NAME=%%B"
    if /i "%%A"=="REMOVE_PATHS" set "REMOVE_PATHS=%%B"
    if /i "%%A"=="IN_PLACE" set "IN_PLACE=%%B"
    if /i "%%A"=="DRY_RUN" set "DRY_RUN=%%B"
    if /i "%%A"=="RECURSIVE" set "RECURSIVE=%%B"
    if /i "%%A"=="PROFILE" set "PROFILE=%%B"
    if /i "%%A"=="CONFIRM_PATHS" set "CONFIRM_PATHS=%%B"
    if /i "%%A"=="NORMALIZE_TIMES" set "NORMALIZE_TIMES=%%B"
    if /i "%%A"=="MANIFEST" set "MANIFEST=%%B"
    if /i "%%A"=="PATH_ROOT" set "FLAGS=!FLAGS! --path-root "%%B""
)

if /i "%REMOVE_PATHS%"=="true" set "FLAGS=%FLAGS% --remove-paths"
if /i "%IN_PLACE%"=="true" set "FLAGS=%FLAGS% --in-place"
if /i "%DRY_RUN%"=="true" set "FLAGS=%FLAGS% --dry-run"
set "FLAGS=%FLAGS% --profile "%PROFILE%""
if /i "%CONFIRM_PATHS%"=="true" set "FLAGS=%FLAGS% --remove-paths --confirm-paths"
if /i "%NORMALIZE_TIMES%"=="true" set "FLAGS=%FLAGS% --normalize-times"
if /i "%MANIFEST%"=="true" set "FLAGS=%FLAGS% --manifest "%OUTPUT_DIR%\privacy_manifest.tsv""

if exist "%BANNER%" powershell -NoProfile -ExecutionPolicy Bypass -Command "$OutputEncoding = [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding; $text = Get-Content -LiteralPath '%BANNER%' -Raw -Encoding UTF8; Write-Host $text -ForegroundColor White -NoNewline"
echo.
echo  HOS - pyHouCleaner
echo  Privacy cleanup for Houdini files
echo.

if "%~1"=="" (
    call :process_input "%ROOT%Input"
) else (
    for %%I in (%*) do call :process_input "%%~fI"
)
goto finished

:process_input
set "INPUT=%~1"
set "RELATIVE_ARG="
if exist "%INPUT%\*" (
    set "RELATIVE_ARG=--relative-root "%INPUT%""
    if /i "%RECURSIVE%"=="true" (
        for /r "%INPUT%" %%F in (*.hip *.hiplc *.hda *.hdalc) do call :clean_one "%%~fF"
    ) else (
        for %%F in ("%INPUT%\*.hip" "%INPUT%\*.hiplc" "%INPUT%\*.hda" "%INPUT%\*.hdalc") do if exist "%%~fF" call :clean_one "%%~fF"
    )
) else (
    if exist "%INPUT%" call :clean_one "%INPUT%"
)
exit /b 0

:clean_one
echo.
echo  ----------------------------------------
echo  Source: %~nx1
%PYTHON_CMD% "%SCRIPT%" "%~1" --user "%USER_NAME%" --machine "%MACHINE_NAME%" %FLAGS% %RELATIVE_ARG% --quiet
if errorlevel 1 (
    echo  Status: ERROR - cleanup failed
) else (
    echo  Status: COMPLETED
    echo  Output: Output folder
    echo  Report: Privacy report generated
)
echo  ----------------------------------------
exit /b 0

:finished
echo.
echo  HOS - pyHouCleaner finished.
echo  Cleaned files are in the Output folder.
pause
exit /b 0
