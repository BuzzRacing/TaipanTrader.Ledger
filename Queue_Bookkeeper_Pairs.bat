@echo off
rem Paints the House's bookkeeper, Mademoiselle Celeste Vautrin, for the Accounting Ledger: speaking (reading her
rem line), happy (a profit), angry (a loss), sly (nothing either way) and idle. Dressed, clean, from her Cast card.
rem Only what is missing is painted. Run on BIGBOX. Extra options pass through, e.g.  --count 2   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py moods --who bookkeeper %*
echo.
pause
