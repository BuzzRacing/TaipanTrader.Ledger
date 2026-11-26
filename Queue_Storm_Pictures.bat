@echo off
rem Paints the storm pictures: Roxana Cama, the first mate, battered but dressed after a storm (Personas > Roxana,
rem role storm, 6 pictures) and every ship class wrecked (Ships, role wrecked, 8 pictures, mixed crews).
rem Only what is missing is painted. Run on BIGBOX. Extra options pass through, e.g.  --count 2   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py storm %*
echo.
pause
