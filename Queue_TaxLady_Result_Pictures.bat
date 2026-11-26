@echo off
rem Paints the Port Authority's wide 16:9 TAX-RESULT pictures: for the Registrar and every port's officer, a good
rem result (delighted) and a bad one (furious), from the game's own prompts. Personas > name, role "Tax result,
rem good" / "Tax result, bad", tagged tax-result. Dressed, clean. Only what is missing is painted. Run on BIGBOX.
rem Extra options pass through, e.g.  --who officer_saigon   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py tax %*
echo.
pause
