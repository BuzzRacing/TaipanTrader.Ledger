@echo off
rem Paints the jail pictures: each port's warden (Personas, roles portrait and speaking, tagged jail warden),
rem from their Cast card, the men as men, and each port's jail cell (Ports, role jail_cell). 20 pictures.
rem Only what is missing is painted. Run on BIGBOX.
rem Extra options pass through, e.g.  --ports manila,saigon   or   --count 2   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py jail %*
echo.
pause
