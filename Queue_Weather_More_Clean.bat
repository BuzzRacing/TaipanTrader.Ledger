@echo off
rem A second round of weather-glass pictures: each of the five poses for calm, fair, squalls and typhoon painted
rem once more (20 pictures), so the forecast has more to rotate. Run Queue_Weather_Pictures.bat first.
rem Only what is missing is painted. Run on BIGBOX. Extra options pass through, e.g.  --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py weather --count 10 %*
echo.
pause
