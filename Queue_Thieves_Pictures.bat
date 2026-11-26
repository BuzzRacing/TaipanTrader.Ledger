@echo off
rem Paints Kamala "Magpie" Pillai (key thieves), the face of the Accounting Ledger's Thieves tile: wide wallpapers,
rem and speaking and sly portraits. Dressed, clean. Only what is missing is painted. Run on BIGBOX.
rem Extra options pass through, e.g.  --count 2   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py wallpapers moods --who thieves --moods speaking,sly %*
echo.
pause
