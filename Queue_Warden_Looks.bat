@echo off
rem Queues the looks the jail wardens are missing (angry, sly, hungry, speaking, idle) on the live game (the Pi),
rem as the usual NSFW + clean pair. Reads the live Media Library first, so nothing is queued twice.
rem Run on BIGBOX: double-click for the menu, or pass options straight through, e.g.
rem   Queue_Warden_Looks.bat --dry   or   --only clean --look sly
setlocal
cd /d "%~dp0"
chcp 65001 >nul
set "PYTHONIOENCODING=utf-8"
set "PY=python"
where python >nul 2>nul || set "PY=py"
if not "%~1"=="" (
    %PY% tools\queue_warden_looks.py %*
    echo.
    pause
    exit /b
)
title Crimson Ledger - Warden Looks
color 0E
mode con: cols=96 lines=40 >nul 2>nul

:menu
cls
echo.
echo   ======================================================================
echo        C R I M S O N   L E D G E R   -   T H E   W A R D E N S
echo             Ten jailers. Not one of them happy. Several hungry.
echo   ======================================================================
echo.
%PY% tools\queue_warden_looks.py --table
echo.
echo     [1]  Fill every gap
echo     [2]  Hungry only
echo     [3]  NSFW only
echo     [4]  Clean only
echo     [5]  Preview the prompts (queues nothing)
echo     [R]  Refresh the table
echo     [Q]  Quit
echo.
choice /c 12345RQ /n /m "  Your orders, Captain: "
set "PICK=%errorlevel%"
set "ARGS="
if "%PICK%"=="1" goto run
if "%PICK%"=="2" set "ARGS=--look hungry" & goto run
if "%PICK%"=="3" set "ARGS=--only nsfw" & goto run
if "%PICK%"=="4" set "ARGS=--only clean" & goto run
if "%PICK%"=="5" set "ARGS=--dry" & goto run
if "%PICK%"=="6" goto menu
exit /b

:run
echo.
%PY% tools\queue_warden_looks.py %ARGS%
echo.
pause
goto menu
