@echo off
rem Queues every look a jail warden is missing (angry, sly, hungry, speaking, idle) on the live game (the Pi),
rem as the usual NSFW + clean pair. Reads the live Media Library first, so nothing is queued twice.
rem Run on BIGBOX. Options go straight through, e.g.  Queue_Warden_Looks.bat --dry   or   --only clean
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\queue_warden_looks.py %*
echo.
pause
