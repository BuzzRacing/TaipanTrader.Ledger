@echo off
rem Paints Madam Shek Yu-lan (key agent) in ten NEW sea-battle scenes, each a different pose in the thick of a real
rem fight: burning rigging, cannon fire, boarding, duels, a sinking enemy ship. Her clothes are scorched and
rem battle-torn at the sleeves and hem but stay buttoned and fully covering (Taipan Trader is clean only).
rem Filed under Personas > Madam Shek by mood, tagged battle-scene, shek-battle, shek-fight, so the sea battle uses them.
rem Only what is missing is painted. Run on BIGBOX. Extra options pass through, e.g.  --count 2   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py fights --who agent %*
echo.
pause
