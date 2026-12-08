@echo off
setlocal
rem Queues the 10-second Celeste Vautrin Harbor Activity clip on the SeaTrader Pi.
rem Run on BIGBOX. An existing clip or render is reported when run again.
rem Use --dry to preview the source art and motion without contacting the Pi.
rem Use --nsfw for the NSFW version: the first run paints its stills, the next animates the newest.
cd /d "%~dp0"
chcp 65001 >nul
set "PYTHONIOENCODING=utf-8"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\queue_stats_persona_video.py %*
set "RESULT=%ERRORLEVEL%"
echo.
pause
exit /b %RESULT%
