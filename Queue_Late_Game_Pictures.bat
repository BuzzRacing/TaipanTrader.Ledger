@echo off
rem Paints the late-game Services cards: the Great House at all four sizes (empty plot, townhouse, mansion, palace),
rem the port share office and the Mayor's commissions (Services, role background, 2 each). The flagship's own
rem pictures are in Queue_Fleet_Pictures.bat and Queue_Battle_Second_Set.bat. Only what is missing is painted.
rem Run on BIGBOX. Extra options pass through, e.g.  --count 3   or   --dry
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py"
%PY% tools\taipan_pictures.py services %*
echo.
pause
