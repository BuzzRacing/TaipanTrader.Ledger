@echo off
rem Paints every ship class in the roles the game shows beyond its card (from Atomic Ledger's fleet set): under sail
rem and in battle, plus a card for the Flagship. Wrecked ships are in Queue_Storm_Pictures.bat and top-down ships in
rem Queue_Table_Pictures.bat. Clean. Only what is missing is painted. Run on BIGBOX.
rem Extra options pass through, e.g.  --count 2   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py fleet %*
echo.
pause
