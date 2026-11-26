@echo off
rem Paints wide pictures for the Dashboard masthead: Madame Anahit and Celeste the bookkeeper leaning back at ease in
rem a great carved chair across the banner (tagged masthead, reclining). Dressed, clean. Run on BIGBOX.
rem Only what is missing is painted. Extra options pass through, e.g.  --who gamemaster   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py masthead %*
echo.
pause
