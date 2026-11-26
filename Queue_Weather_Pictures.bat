@echo off
rem Paints the pictures behind the Newspaper's weather glass: Tommy Marsh, the Gazette Crier, on the quay in calm,
rem fair weather, squalls and a typhoon, five poses each, from the game's own weather prompts. Personas > Tommy
rem Marsh, role weather, tagged weather-calm (and so on). Dressed, clean. Only what is missing is painted.
rem Run on BIGBOX. Extra options pass through, e.g.  --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py weather %*
echo.
pause
