@echo off
rem Paints the Voyage Chronicle's poster: the cast on the quay before a port-to-ship gun battle, wide for screens and
rem tall for phones, 2 of each. The game writes the prompt and paints each person from their own picture.
rem Default cast, left to right: Roxana, Powder, Lau and Malcolm. Choose 2 to 6 others with --who, e.g.
rem     Queue_Chronicle_Poster.bat --who lender,bosun,pirate,taxlady
rem A changed cast counts as already painted once 2 posters exist: add --count 4 to paint 2 more of each.
rem Run on BIGBOX with the Pi switched on.
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py finale %*
echo.
pause
