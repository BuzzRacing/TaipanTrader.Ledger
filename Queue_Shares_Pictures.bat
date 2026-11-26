@echo off
rem Paints the Port Shares picture for the Services card in every port: the harbour board's share office, with its
rem chalked board of share prices and sealed certificates (Services > Port Shares, role background, 2 pictures).
rem Clean. Only what is missing is painted. Run on BIGBOX. Extra options pass through, e.g.  --count 3   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py services --subjects shares %*
echo.
pause
