@echo off
rem Queue_Mayor_Commission_Pictures.bat - pictures of all ten lady mayors asking for the Captain's help, for the
rem Mayor's Commission Notification, on the live game (the Pi).
rem Per mayor: ONE clean picture and TWO flirtatious, clothed ones (filed NSFW, hidden from family-friendly screens).
rem 10 mayors x 3 = 30 pictures, filed in Media Library > Ports > (port) as role "mayor_ask".
rem Run Deploy_To_Pi.bat FIRST (an older Pi drops the new role), then run this on BIGBOX with the Pi switched on.
rem Extra options go straight through, e.g. --dry (print, queue nothing), --only clean, --only nsfw, --port manila,
rem --server http://192.168.1.69:8765
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\queue_mayor_commission_pictures.py %*
echo.
pause
