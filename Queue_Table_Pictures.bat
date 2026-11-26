@echo off
rem Paints the Table (Harbor View) pictures: every ship class painted top-down on white (Ships, role topdown, 2 each),
rem four luxurious period fabrics for the player mat (Scenes > "Table: the period fabric"), and Madame Anahit at the
rem head of the gaming table (host, sly, happy). Clean. Only what is missing is painted. Run on BIGBOX.
rem Extra options pass through, e.g.  --count 3   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py table %*
echo.
pause
