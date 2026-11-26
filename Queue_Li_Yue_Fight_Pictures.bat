@echo off
rem Paints Admiral Li Yue (key pirate) in ten NEW sea-battle scenes, each a different pose in the thick of a real
rem fight: burning rigging, broadsides, boarding, a duel with the enemy admiral, a sinking fleet. Her robe is scorched and
rem battle-torn at the sleeves and hem but stay buttoned and fully covering (Taipan Trader is clean only).
rem Filed under Personas > Admiral Li Yue by mood, tagged battle-scene, li-yue-battle, li-yue-fight, so the sea battle uses them.
rem Only what is missing is painted. Run on BIGBOX. Extra options pass through, e.g.  --count 2   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py fights --who pirate %*
echo.
pause
