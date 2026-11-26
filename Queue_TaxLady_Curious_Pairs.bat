@echo off
rem Paints every Port Authority officer's "curious" face at the customs desk (the tell for a small lie: Pay Less),
rem from the game's own desk prompts. Dressed, clean, the men as men. Only what is missing is painted. Run on BIGBOX.
rem Extra options pass through, e.g.  --who officer_saigon   or   --count 2   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py desk --moods curious %*
echo.
pause
