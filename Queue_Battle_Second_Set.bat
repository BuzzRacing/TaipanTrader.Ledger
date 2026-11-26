@echo off
rem Sea-battle scenes: a second picture of every moment for the pirate junks and the war junks, copied from the
rem moment's own picture with a fresh camera angle (and a mixed crew), plus every moment for the flagship, which
rem has none yet (Scenes > "Sea battle: ...", 30 jobs). Only what is missing is painted. Run on BIGBOX.
rem Extra options pass through, e.g.  --count 2   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py seafights %*
echo.
pause
