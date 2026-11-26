@echo off
rem Paints Admiral Li Yue (key pirate, the enemy voice for the war junks) in ten sea-battle moments:
rem speaking, happy, angry and sly, filed under Personas > Admiral Li Yue, tagged battle-scene, li-yue-battle.
rem Dressed, clean, mixed crews. Only what is missing is painted. Run on BIGBOX.
rem (Crimson Ledger's Third and Fourth Set bats are this one with --count 2 or 3.)
rem Extra options pass through, e.g.  --count 2   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py battles --who pirate %*
echo.
pause
