@echo off
rem Paints Patrick "Powder" O'Rourke (key bosun, Bosun and Master Gunner, our own commentator in a sea battle) in ten
rem battle moments: speaking, happy, angry and sly, filed under Personas > Powder, tagged battle-scene, powder-battle.
rem Dressed, clean, painted as a man. Only what is missing is painted. Run on BIGBOX.
rem Extra options pass through, e.g.  --count 2   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py battles --who bosun %*
echo.
pause
