@echo off
rem Queue_Mayor_Hong_Master_Kneeling.bat - the epic capstone Hong Master picture for all ten lady mayors, on the
rem live game (the Pi): she is overwhelmed with gratitude, down on both knees, arms raised to the heavens in
rem praise of the Captain's ascension to Hong Master, the highest rank in all the China Seas.
rem 10 mayors x 1 = 10 pictures, filed in Media Library > Ports > (port) as role "mayor_hong_master", joining the
rem standing picture queue_mayor_rank_pictures.py already made rather than replacing it.
rem Run it on BIGBOX with the Pi switched on. Extra options go straight through, e.g. --dry (print, queue nothing),
rem --port manila, --server http://192.168.1.69:8765
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\queue_mayor_hong_master_kneeling.py %*
echo.
pause
