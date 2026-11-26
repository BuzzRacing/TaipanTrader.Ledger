@echo off
rem Paints Roxana Cama, the first mate, crying the port's news in ten town-crier moments (speaking, happy, angry,
rem sly), filed under Personas > Roxana by mood. Dressed, clean. Only what is missing is painted. Run on BIGBOX.
rem Extra options pass through, e.g.  --count 2   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py crier %*
echo.
pause
