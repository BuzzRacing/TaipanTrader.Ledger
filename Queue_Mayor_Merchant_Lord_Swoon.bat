@echo off
rem Queue_Mayor_Merchant_Lord_Swoon.bat - a second Merchant Lord picture for all ten lady mayors, on the live
rem game (the Pi): the news has simply flattened her, and she's swooned backward onto a luohan ta (罗汉榻, a low
rem carved rosewood daybed) in her reception hall - not hurt, just theatrically, deliciously overcome and worn
rem out with disbelief that the Captain is now a Merchant Lord.
rem 10 mayors x 1 = 10 pictures, filed in Media Library > Ports > (port) as role "mayor_merchant_lord", joining
rem the standing picture queue_mayor_rank_pictures.py already made rather than replacing it.
rem Run it on BIGBOX with the Pi switched on. Extra options go straight through, e.g. --dry (print, queue nothing),
rem --port manila, --server http://192.168.1.69:8765
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\queue_mayor_merchant_lord_swoon.py %*
echo.
pause
