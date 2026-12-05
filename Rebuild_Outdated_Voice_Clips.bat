@echo off
setlocal
cd /d "%~dp0"
rem Double-click to rebuild outdated clips on the live Pi using its saved settings.
rem Run with check for a free preview, or --apply --limit 5 for a small first batch.
rem The old recordings stay in the Bin. No deployment or game restart is needed.
if not defined SEATRADER_SSH_HOST set "SEATRADER_SSH_HOST=madlively@192.168.1.69"
set "OPTIONS=%*"
if "%~1"=="" set "OPTIONS=--apply"
if /i "%~1"=="check" set "OPTIONS="
echo Crimson Ledger - rebuild outdated voice clips
echo New recordings use Inworld credit. Old takes are kept in the Bin.
echo Keep this window open until the work finishes. Rerunning resumes unfinished work.
echo.
ssh -o BatchMode=yes -o ConnectTimeout=10 -o ServerAliveInterval=15 -o ServerAliveCountMax=3 %SEATRADER_SSH_HOST% "python3 -u - %OPTIONS%" < "%~dp0tools\rebuild_outdated_voice_clips.py"
set "RESULT=%ERRORLEVEL%"
echo.
if not "%RESULT%"=="0" echo Stopped or some clips need attention. Read the message above before rerunning.
pause
exit /b %RESULT%
