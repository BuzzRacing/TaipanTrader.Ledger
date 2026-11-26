@echo off
rem Paints the Mayor's commissions picture for the Services card: the Mayor's lacquered desk in the town hall with a
rem sealed commission, a sea chart and a strongbox (Services > The Mayor's commissions, role background, 2 pictures).
rem Clean. Only what is missing is painted. Run on BIGBOX. Extra options pass through, e.g.  --count 3   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py services --subjects mayor_work %*
echo.
pause
