@echo off
rem Paints Madame Anahit Sarkissian (key gamemaster, Mistress of the Table) for the Dashboard: wide wallpapers for her
rem spotlight, and speaking and sly portraits for the line under the timing tower. Dressed, clean.
rem Only what is missing is painted. Run on BIGBOX. Extra options pass through, e.g.  --count 2   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py wallpapers moods --who gamemaster --moods speaking,sly %*
echo.
pause
