@echo off
rem Paints Madam Shek Yu-lan (key agent, the enemy voice for ordinary pirate junks) in ten sea-battle moments:
rem speaking, happy, angry and sly, filed under Personas > Madam Shek, tagged battle-scene, shek-battle.
rem Dressed, clean, mixed crews. Only what is missing is painted. Run on BIGBOX.
rem Extra options pass through, e.g.  --count 2   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py battles --who agent %*
echo.
pause
