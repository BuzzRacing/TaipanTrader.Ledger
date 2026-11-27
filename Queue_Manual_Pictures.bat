@echo off
rem Queues the Captain's Manual's pictures of the Comprador, Lau Siu-wah, on the live game (the Pi):
rem portrait, happy, sly and angry, each as a house picture (filed NSFW) and a fully dressed family twin.
rem = 16 pictures. Run on BIGBOX. Check them in Admin > Media Library before keeping them.
rem Extra options go straight through, e.g.  Queue_Manual_Pictures.bat --dry   or   --only clean   or   --count 1
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\queue_manual_pictures.py %*
echo.
pause
