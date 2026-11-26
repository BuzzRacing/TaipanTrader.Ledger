@echo off
rem Paints each port's own pictures beyond its banner (from Atomic Ledger's facility set): arrival (the captain's log
rem after landing), night (the page background while in port) and board (the harbor board gallery). 10 ports x 3.
rem Clean. Only what is missing is painted. Run on BIGBOX.
rem Extra options pass through, e.g.  --ports manila   or   --count 2   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py ports %*
echo.
pause
