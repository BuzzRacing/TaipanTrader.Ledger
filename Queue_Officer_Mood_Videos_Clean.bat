@echo off
rem Queue_Officer_Mood_Videos_Clean.bat - the Clean set of Officer Mood clips on the live game (the Pi), made on the farm
rem (MiniMax H3 on BIGBOX): the ten port customs officers, the bookmaker and the bookkeeper, one 10-second
rem looping clip per mood (portrait, idle, happy, angry, sly) = up to 60 clips. Run one set at a time.
rem Extra options go straight through, e.g. --dry (print, queue nothing), --who officer_manila, --mood angry,
rem --server http://127.0.0.1:8765
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\queue_officer_mood_videos.py --only clean %*
echo.
pause
