@echo off
rem Paints wide 16:9 wallpaper shots of the Table's Game Master, Madame Anahit Sarkissian (key gamemaster), dressed.
rem Only what is missing is painted. Run on BIGBOX. Extra options pass through, e.g.  --count 2   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py wallpapers --who gamemaster %*
echo.
pause
