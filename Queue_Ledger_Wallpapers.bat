@echo off
rem Paints the Accounting Ledger's faded page backdrops: a wide wallpaper shot of each person its pages use
rem (The Purse: Bookkeeper, Banker. The Counting House: Moneylender, Shipwright. Dues and Duties: Comprador,
rem Registrar. Also the Mayor and Madam Shek). Dressed, clean. Only what is missing is painted. Run on BIGBOX.
rem Extra options pass through, e.g.  --count 2   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py wallpapers --who bookkeeper,banker,lender,shipwright,comprador,taxlady,mayor,agent %*
echo.
pause
