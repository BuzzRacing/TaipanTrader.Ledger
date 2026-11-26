@echo off
rem Regional weather pictures for the Newspaper's weather glass: the Gazette Crier reporting from each sea's own
rem shore (Nagasaki, Hong Kong, Singapore, Calcutta) in calm, fair, squalls and a typhoon = 16 pictures, tagged
rem weather-(kind) and region-(sea). Dressed, clean. Only what is missing is painted. Run on BIGBOX.
rem Extra options pass through, e.g.  --count 2   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py regions %*
echo.
pause
