@echo off
rem Queue_Mayor_Congratulations_Videos.bat - the ten lady mayors celebrating the Captain's promotion, as moving
rem 15-second, 24 fps looping clips on the live game (the Pi), made on the farm (MiniMax H3 on BIGBOX).
rem Per mayor FIVE clips, one per level of promotion, each a bigger celebration than the last:
rem   1 Trader / Merchant               applause        2 Senior Merchant / Merchant Prince   a toast
rem   3 Taipan                          a twirling dance 4 Tai-Pan of the China Seas / Merchant Lord   coin shower
rem   5 Hong Master                     fireworks and a run to embrace the Captain
rem First the NSFW five (10 mayors x 5 = 50 clips), then it asks whether to queue the clean five as well.
rem Extra options go straight through, e.g. --dry (print, queue nothing), --port manila, --level 3,
rem --server http://127.0.0.1:8765
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\queue_mayor_congrats_videos.py --only nsfw %*
echo.
choice /c YN /m "Queue the CLEAN five for every mayor too"
if errorlevel 2 goto done
echo.
%PY% tools\queue_mayor_congrats_videos.py --only clean %*
:done
echo.
pause
