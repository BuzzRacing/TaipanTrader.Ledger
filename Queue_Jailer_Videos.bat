@echo off
rem Queues the Jailer clips on the live game (the Pi), made on the farm (BIGBOX): the ten jail wardens, one
rem 10-second looping clip per look (angry, sly, hungry, speaking, idle), from her own picture of that look.
rem Up to 50 clips a set. Run the NSFW set first; run this again later and pick the clean set.
rem A warden and look that already has a clip is skipped, so running a set twice only fills the gaps.
rem Run on BIGBOX: double-click for the menu, or pass options straight through, e.g.
rem   Queue_Jailer_Videos.bat --only nsfw --dry   or   --only clean --who warden_manila --look sly
setlocal
cd /d "%~dp0"
chcp 65001 >nul
set "PYTHONIOENCODING=utf-8"
set "PY=python"
where python >nul 2>nul || set "PY=py"
if not "%~1"=="" (
    %PY% tools\queue_jailer_videos.py %*
    echo.
    pause
    exit /b
)
title Crimson Ledger - Jailer Videos
color 0E
mode con: cols=100 lines=40 >nul 2>nul

:menu
cls
echo.
echo   ======================================================================
echo        C R I M S O N   L E D G E R   -   T H E   J A I L E R S
echo            Ten wardens, five looks, and nobody is getting out early.
echo   ======================================================================
echo.
%PY% tools\queue_jailer_videos.py --table
echo.
echo     [1]  Queue the NSFW set
echo     [2]  Queue the clean set
echo     [3]  Preview the NSFW movements (queues nothing)
echo     [4]  Preview the clean movements (queues nothing)
echo     [R]  Refresh the table
echo     [Q]  Quit
echo.
choice /c 1234RQ /n /m "  Your orders, Captain: "
set "PICK=%errorlevel%"
set "ARGS="
if "%PICK%"=="1" set "ARGS=--only nsfw" & goto run
if "%PICK%"=="2" set "ARGS=--only clean" & goto run
if "%PICK%"=="3" set "ARGS=--only nsfw --dry" & goto run
if "%PICK%"=="4" set "ARGS=--only clean --dry" & goto run
if "%PICK%"=="5" goto menu
exit /b

:run
echo.
%PY% tools\queue_jailer_videos.py %ARGS%
echo.
pause
goto menu
