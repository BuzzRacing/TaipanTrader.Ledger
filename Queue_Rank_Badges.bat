@echo off
rem Paints a round jewelled medallion badge for each of the ten ranks, Debtor to Hong Master, in Taipan's jade and
rem porcelain blue (Media Library > Rank Badges, 2 each). Star your favourite for each rank afterwards.
rem Only what is missing is painted. Run on BIGBOX. Extra options pass through, e.g.  --count 3   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py ranks %*
echo.
pause
