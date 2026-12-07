@echo off
rem Queues weather-report clips of Tommy Marsh, the Gazette weather reporter: 10-second looping clips made from his
rem own regional weather pictures, family-friendly only. calm (fanning himself in the heat), fair (breeze, rings
rem his bell), squalls (leaning into wind and rain, laughing), typhoon (braced against the storm, shouting a warning).
rem Default: every sea x every weather, 1 take each = 16 clips, sent to the Pi (http://taipantrader.ledger).
rem Try one first:   Queue_Weather_Videos.bat --kinds typhoon --regions china
rem   --dry                     show the pictures and movements, queue nothing
rem   --server http://127.0.0.1:8775   use the copy on this PC
rem New clips need their tick in Admin ^> Media Library before the game shows them.
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\queue_weather_videos.py %*
echo.
pause
