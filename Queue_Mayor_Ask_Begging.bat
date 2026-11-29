@echo off
rem Queue_Mayor_Ask_Begging.bat - a third "Mayor asking for help" picture for all ten lady mayors, on the live
rem game (the Pi): past composed, she's climbed onto the desk itself and is on her knees begging outright, both
rem hands pressed together as if in prayer.
rem 10 mayors x 1 = 10 pictures, filed in Media Library > Ports > (port) as role "mayor_ask", joining the clean
rem and two glamour pictures queue_mayor_commission_pictures.py already made rather than replacing them.
rem Run it on BIGBOX with the Pi switched on. Extra options go straight through, e.g. --dry (print, queue nothing),
rem --port manila, --server http://192.168.1.69:8765
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\queue_mayor_ask_begging.py %*
echo.
pause
