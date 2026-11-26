@echo off
rem Paints the sea battle's commentators dozing against the mainmast, for the "Still fighting" waiting screen:
rem Powder O'Rourke (bosun), Admiral Li Yue (pirate) and Madam Shek (agent). Personas > name, role idle, tag asleep.
rem Only what is missing is painted. Run on BIGBOX. Extra options pass through, e.g.  --count 2   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py asleep %*
echo.
pause
