@echo off
rem Queue_Mayor_Tai_Pan_Coin_Shower.bat - a second, surprising Tai-Pan of the China Seas picture for all ten lady
rem mayors, on the live game (the Pi): instead of another posed portrait, she's caught mid-motion flinging open
rem a chest of silver dollars and laughing as she showers the Captain in coin and firecracker paper to crown him.
rem 10 mayors x 1 = 10 pictures, filed in Media Library > Ports > (port) as role "mayor_tai_pan_china_seas",
rem joining the standing picture queue_mayor_rank_pictures.py already made rather than replacing it.
rem Run it on BIGBOX with the Pi switched on. Extra options go straight through, e.g. --dry (print, queue nothing),
rem --port manila, --server http://192.168.1.69:8765
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\queue_mayor_tai_pan_coin_shower.py %*
echo.
pause
