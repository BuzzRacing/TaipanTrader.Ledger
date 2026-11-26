@echo off
rem Paints Tang Wai-lun, Master Shipwright and Master of the Keel, at work in his Whampoa yard: ten moments
rem (portrait, speaking, happy, angry, sly), Personas > Tang Wai-lun, tagged shipyard. Dressed, painted as a man.
rem Only what is missing is painted. Run on BIGBOX. Extra options pass through, e.g.  --count 2   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py shipyard %*
echo.
pause
