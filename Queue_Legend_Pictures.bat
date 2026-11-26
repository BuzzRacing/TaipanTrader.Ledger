@echo off
rem Paints the Legends: the picture behind each chapter (Scenes > "Legend: ...", 19 scenes x 2, nobody in them),
rem and the three storytellers and each Legend's own people looking at you, telling the tale, and sly (portrait,
rem speaking, sly). Dressed, clean. Only what is missing is painted. Run on BIGBOX.
rem Extra options pass through, e.g.  --who teller_   or   --count 3   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py legends %*
echo.
pause
