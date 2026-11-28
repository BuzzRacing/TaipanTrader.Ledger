@echo off
rem Queue_Legend_Story_Pictures.bat - the pictures ONE Legend story needs, on the live game (the Pi). Run on BIGBOX.
rem   1. A background for each chapter, 2 of each (Media Library > Scenes > "Legend: ...").
rem   2. CLEAN pictures of the story's own characters: portrait x3, speaking x3, sly x2 (Personas > her name).
rem      No adult-rated pictures are queued here.
rem Run Deploy_To_Pi.bat FIRST, then:
rem   Queue_Legend_Story_Pictures.bat <story> --dry      print the prompts, queue nothing
rem   Queue_Legend_Story_Pictures.bat <story>            queue them
rem Other options: --count 3, --scenes-only, --people-only, --who legend_name, --server http://192.168.1.69:8765
rem Double-clicked with no story, it asks for one.
setlocal
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
set "TALE="
if "%~1"=="" set /p "TALE=Story id (palace, jonah, bond, hunger, robe, ledger or your new one): "
%PY% tools\queue_one_legend.py %TALE% %*
set "RC=%ERRORLEVEL%"
echo.
pause
exit /b %RC%
