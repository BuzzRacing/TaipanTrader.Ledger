@echo off
rem Paints the Voyage Chronicle's twelve places: Roxana, the bookmaker, Lau, Madam Wu, Powder, Inspector Vane,
rem Malcolm and the Registrar on the last evening of the voyage, each turned to face into the page, 2 per place.
rem Only what is missing is painted. Run on BIGBOX with the Pi switched on. Extra options pass through (--dry, --list).
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py chronicle %*
echo.
pause
