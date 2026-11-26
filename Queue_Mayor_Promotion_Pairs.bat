@echo off
rem Paints the Promotion Story pictures: the Mayor congratulating a captain on a hard-won promotion, hands open
rem in welcome beside a sealed commission, in every port (Ports > port, role mayor_congrats). Dressed, clean.
rem Only what is missing is painted. Run on BIGBOX.
rem Extra options pass through, e.g.  --ports manila   or   --count 2   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py promotions %*
echo.
pause
